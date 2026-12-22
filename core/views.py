import json
from datetime import date, timedelta
from urllib.parse import urlparse

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import MemoryForm, RegisterForm, ScheduleForm
from .models import (
    Memory,
    PushSubscription,
    Schedule,
    ScheduleCompletion,
)


PUSH_ENDPOINT_SUFFIXES = (
    "fcm.googleapis.com",
    "push.services.mozilla.com",
    "push.apple.com",
    "notify.windows.com",
)


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Akun berhasil dibuat.")
            return redirect("dashboard")
    else:
        form = RegisterForm()

    return render(
        request,
        "auth/register.html",
        {"form": form},
    )


@login_required
def dashboard(request):
    selected_date = request.GET.get("date")

    try:
        selected_date = date.fromisoformat(selected_date)
    except (TypeError, ValueError):
        selected_date = timezone.localdate()

    schedule_form = ScheduleForm(
        initial={
            "date": selected_date,
            "time": "09:00",
        }
    )
    memory_form = MemoryForm(initial={"date": selected_date})

    if request.method == "POST":
        form_type = request.POST.get("form_type")

        if form_type == "schedule":
            schedule_form = ScheduleForm(request.POST)

            if schedule_form.is_valid():
                schedule = schedule_form.save(commit=False)
                schedule.owner = request.user
                schedule.save()

                messages.success(
                    request,
                    "Kegiatan berhasil ditambahkan.",
                )

                return redirect(
                    f"{request.path}?date={schedule.date}"
                )

        elif form_type == "memory":
            memory_form = MemoryForm(
                request.POST,
                request.FILES,
            )

            if memory_form.is_valid():
                memory = memory_form.save(commit=False)
                memory.owner = request.user
                memory.save()

                messages.success(
                    request,
                    "Kenangan berhasil disimpan.",
                )

                return redirect("memories")

    schedule_candidates = Schedule.objects.filter(
        owner=request.user,
        date__lte=selected_date,
    ).filter(
        Q(
            repeat_type=Schedule.REPEAT_ONCE,
            date=selected_date,
        )
        | Q(
            repeat_type__in=[
                Schedule.REPEAT_DAILY,
                Schedule.REPEAT_WEEKLY,
            ]
        )
    )

    schedules = [
        schedule
        for schedule in schedule_candidates
        if schedule.occurs_on(selected_date)
    ]

    recurring_ids = [
        schedule.id
        for schedule in schedules
        if schedule.repeat_type != Schedule.REPEAT_ONCE
    ]

    completed_recurring_ids = set(
        ScheduleCompletion.objects.filter(
            schedule_id__in=recurring_ids,
            date=selected_date,
        ).values_list("schedule_id", flat=True)
    )

    for schedule in schedules:
        if schedule.repeat_type != Schedule.REPEAT_ONCE:
            schedule.done = schedule.id in completed_recurring_ids

    upcoming_start = timezone.localdate() + timedelta(days=1)
    upcoming_dates = [
        upcoming_start + timedelta(days=offset)
        for offset in range(7)
    ]
    upcoming_end = upcoming_dates[-1]

    upcoming_candidates = Schedule.objects.filter(
        owner=request.user,
        date__lte=upcoming_end,
    ).filter(
        Q(
            repeat_type=Schedule.REPEAT_ONCE,
            date__range=(upcoming_start, upcoming_end),
        )
        | Q(
            repeat_type__in=[
                Schedule.REPEAT_DAILY,
                Schedule.REPEAT_WEEKLY,
            ]
        )
    )

    upcoming_schedule_ids = [
        schedule.id for schedule in upcoming_candidates
    ]

    upcoming_completions = set(
        ScheduleCompletion.objects.filter(
            schedule_id__in=upcoming_schedule_ids,
            date__range=(upcoming_start, upcoming_end),
        ).values_list("schedule_id", "date")
    )

    upcoming_schedules_by_date = {
        upcoming_date: []
        for upcoming_date in upcoming_dates
    }

    for schedule in upcoming_candidates:
        for upcoming_date in upcoming_dates:
            if not schedule.occurs_on(upcoming_date):
                continue

            if schedule.repeat_type == Schedule.REPEAT_ONCE:
                done = schedule.done
            else:
                done = (
                    schedule.id,
                    upcoming_date,
                ) in upcoming_completions

            upcoming_schedules_by_date[upcoming_date].append(
                {
                    "schedule": schedule,
                    "done": done,
                }
            )

    upcoming_days = [
        {
            "date": upcoming_date,
            "schedules": day_schedules,
        }
        for upcoming_date, day_schedules
        in upcoming_schedules_by_date.items()
        if day_schedules
    ]

    for day in upcoming_days:
        day["schedules"].sort(
            key=lambda occurrence: occurrence["schedule"].time
        )

    memories = Memory.objects.filter(
        owner=request.user,
    ).order_by("-date")[:3]

    total = len(schedules)
    completed = sum(schedule.done for schedule in schedules)
    progress = round(completed / total * 100) if total else 0

    return render(
        request,
        "dashboard.html",
        {
            "selected_date": selected_date,
            "schedules": schedules,
            "upcoming_days": upcoming_days,
            "memories": memories,
            "schedule_form": schedule_form,
            "memory_form": memory_form,
            "completed": completed,
            "total": total,
            "progress": progress,
            "push_public_key": settings.VAPID_PUBLIC_KEY,
            "push_configured": bool(
                settings.VAPID_PUBLIC_KEY
                and settings.VAPID_PRIVATE_KEY
            ),
        },
    )


@require_POST
@login_required
def save_push_subscription(request):
    if not settings.VAPID_PUBLIC_KEY or not settings.VAPID_PRIVATE_KEY:
        return JsonResponse(
            {"error": "Notifikasi push belum dikonfigurasi di server."},
            status=503,
        )

    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Data langganan tidak valid."},
            status=400,
        )

    if not isinstance(payload, dict):
        return JsonResponse(
            {"error": "Data langganan tidak valid."},
            status=400,
        )

    endpoint = payload.get("endpoint")
    keys = payload.get("keys")

    if not isinstance(endpoint, str) or not isinstance(keys, dict):
        return JsonResponse(
            {"error": "Data langganan tidak lengkap."},
            status=400,
        )

    parsed_endpoint = urlparse(endpoint)
    endpoint_host = (parsed_endpoint.hostname or "").lower()
    p256dh = keys.get("p256dh")
    auth = keys.get("auth")

    if (
        parsed_endpoint.scheme != "https"
        or not parsed_endpoint.netloc
        or len(endpoint) > 2048
        or not any(
            endpoint_host == suffix
            or endpoint_host.endswith(f".{suffix}")
            for suffix in PUSH_ENDPOINT_SUFFIXES
        )
        or not isinstance(p256dh, str)
        or not isinstance(auth, str)
        or not p256dh
        or not auth
        or len(p256dh) > 255
        or len(auth) > 255
    ):
        return JsonResponse(
            {"error": "Endpoint atau kunci push tidak valid."},
            status=400,
        )

    subscription = PushSubscription.objects.filter(
        endpoint=endpoint
    ).first()

    if subscription and subscription.user_id != request.user.id:
        return JsonResponse(
            {
                "error": (
                    "Langganan push ini sudah terhubung ke akun lain."
                )
            },
            status=409,
        )

    if subscription:
        subscription.p256dh = p256dh
        subscription.auth = auth
        subscription.save(update_fields=["p256dh", "auth"])
    else:
        subscription = PushSubscription.objects.create(
            user=request.user,
            endpoint=endpoint,
            p256dh=p256dh,
            auth=auth,
        )

    return JsonResponse(
        {"ok": True, "subscription_id": subscription.id},
        status=201,
    )


@require_POST
@login_required
def delete_push_subscription(request):
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Data langganan tidak valid."},
            status=400,
        )

    if not isinstance(payload, dict):
        return JsonResponse(
            {"error": "Data langganan tidak valid."},
            status=400,
        )

    endpoint = payload.get("endpoint")

    if not isinstance(endpoint, str) or not endpoint:
        return JsonResponse(
            {"error": "Endpoint langganan tidak ditemukan."},
            status=400,
        )

    PushSubscription.objects.filter(
        user=request.user,
        endpoint=endpoint,
    ).delete()

    return JsonResponse({"ok": True})


@login_required
def memories(request):
    if request.method == "POST":
        memory_form = MemoryForm(
            request.POST,
            request.FILES,
        )

        if memory_form.is_valid():
            memory = memory_form.save(commit=False)
            memory.owner = request.user
            memory.save()

            messages.success(
                request,
                "Kenangan berhasil disimpan.",
            )

            return redirect("memories")
    else:
        memory_form = MemoryForm()

    query = request.GET.get("q", "").strip()

    items = Memory.objects.filter(
        owner=request.user,
    ).order_by("-date")

    if query:
        items = items.filter(title__icontains=query)

    return render(
        request,
        "memories.html",
        {
            "memories": items,
            "query": query,
            "memory_form": memory_form,
        },
    )


@require_POST
@login_required
def toggle_schedule(request, schedule_id):
    schedule = get_object_or_404(
        Schedule,
        id=schedule_id,
        owner=request.user,
    )

    try:
        selected_date = date.fromisoformat(
            request.POST.get("date", "")
        )
    except ValueError:
        return HttpResponseBadRequest(
            "Tanggal jadwal tidak valid."
        )

    if not schedule.occurs_on(selected_date):
        return HttpResponseBadRequest(
            "Jadwal tidak berlaku pada tanggal tersebut."
        )

    if schedule.repeat_type == Schedule.REPEAT_ONCE:
        schedule.done = not schedule.done
        schedule.save(update_fields=["done"])
    else:
        completion, created = ScheduleCompletion.objects.get_or_create(
            schedule=schedule,
            date=selected_date,
        )

        if not created:
            completion.delete()

    return redirect(
        f"{reverse('dashboard')}?date={selected_date}"
    )


@require_POST
@login_required
def delete_schedule(request, schedule_id):
    schedule = get_object_or_404(
        Schedule,
        id=schedule_id,
        owner=request.user,
    )

    schedule.delete()

    return redirect(
        request.META.get("HTTP_REFERER", "dashboard")
    )


@require_POST
@login_required
def delete_memory(request, memory_id):
    memory = get_object_or_404(
        Memory,
        id=memory_id,
        owner=request.user,
    )

    memory.file.delete(save=False)
    memory.delete()

    messages.success(
        request,
        "Kenangan berhasil dihapus.",
    )

    return redirect(
        request.META.get("HTTP_REFERER", "memories")
    )