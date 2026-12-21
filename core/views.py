from datetime import date

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import MemoryForm, RegisterForm, ScheduleForm
from .models import Memory, Schedule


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
        selected_date = date.today()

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

    schedules = Schedule.objects.filter(
        owner=request.user,
        date=selected_date,
    )

    memories = Memory.objects.filter(
        owner=request.user,
    ).order_by("-date")[:3]

    total = schedules.count()
    completed = schedules.filter(done=True).count()
    progress = round(completed / total * 100) if total else 0

    return render(
        request,
        "dashboard.html",
        {
            "selected_date": selected_date,
            "schedules": schedules,
            "memories": memories,
            "schedule_form": schedule_form,
            "memory_form": memory_form,
            "completed": completed,
            "total": total,
            "progress": progress,
        },
    )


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

    schedule.done = not schedule.done
    schedule.save(update_fields=["done"])

    return redirect(
        request.META.get("HTTP_REFERER", "dashboard")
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

    messages.success(request, "Kenangan berhasil dihapus.")

    return redirect(
        request.META.get("HTTP_REFERER", "memories")
    )