import json
import logging
from datetime import datetime, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
from django.utils import timezone
from pywebpush import WebPushException, webpush

from core.models import (
    ReminderDelivery,
    Schedule,
    ScheduleCompletion,
)


logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Send web push reminders one hour before scheduled activities."

    def add_arguments(self, parser):
        parser.add_argument(
            "--window-minutes",
            type=int,
            default=2,
            help=(
                "Look-back interval to tolerate scheduler delays "
                "(default: 2)."
            ),
        )

    def handle(self, *args, **options):
        if not settings.VAPID_PUBLIC_KEY or not settings.VAPID_PRIVATE_KEY:
            raise CommandError(
                "Set VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY "
                "before sending reminders."
            )

        window_minutes = options["window_minutes"]
        if window_minutes < 1:
            raise CommandError("--window-minutes must be at least 1.")

        now = timezone.localtime()
        window_start = now - timedelta(minutes=window_minutes)

        first_occurrence_date = (
            window_start + timedelta(hours=1)
        ).date()
        last_occurrence_date = (
            now + timedelta(hours=1)
        ).date()

        schedules = (
            Schedule.objects.filter(
                owner__push_subscriptions__isnull=False,
                date__lte=last_occurrence_date,
            )
            .filter(
                Q(
                    repeat_type=Schedule.REPEAT_ONCE,
                    date__range=(
                        first_occurrence_date,
                        last_occurrence_date,
                    ),
                )
                | Q(
                    repeat_type__in=[
                        Schedule.REPEAT_DAILY,
                        Schedule.REPEAT_WEEKLY,
                    ]
                )
            )
            .select_related("owner")
            .prefetch_related("owner__push_subscriptions")
            .distinct()
        )

        sent_count = 0
        expired_count = 0
        failure_count = 0
        current_date = first_occurrence_date

        while current_date <= last_occurrence_date:
            for schedule in schedules:
                if not schedule.occurs_on(current_date):
                    continue

                if (
                    schedule.repeat_type == Schedule.REPEAT_ONCE
                    and schedule.done
                ):
                    continue

                if (
                    schedule.repeat_type != Schedule.REPEAT_ONCE
                    and ScheduleCompletion.objects.filter(
                        schedule=schedule,
                        date=current_date,
                    ).exists()
                ):
                    continue

                occurrence_at = timezone.make_aware(
                    datetime.combine(current_date, schedule.time),
                    timezone.get_current_timezone(),
                )
                reminder_at = occurrence_at - timedelta(hours=1)

                if not window_start < reminder_at <= now:
                    continue

                payload = json.dumps(
                    {
                        "title": f"Pengingat: {schedule.title}",
                        "body": (
                            "Jadwalmu dimulai satu jam lagi "
                            f"({schedule.time.strftime('%H:%M')})."
                        ),
                        "tag": (
                            f"schedule-{schedule.id}-"
                            f"{current_date.isoformat()}"
                        ),
                        "url": f"/?date={current_date.isoformat()}",
                    }
                )

                for subscription in schedule.owner.push_subscriptions.all():
                    already_sent = ReminderDelivery.objects.filter(
                        schedule=schedule,
                        subscription=subscription,
                        occurrence_date=current_date,
                    ).exists()

                    if already_sent:
                        continue

                    try:
                        webpush(
                            subscription_info={
                                "endpoint": subscription.endpoint,
                                "keys": {
                                    "p256dh": subscription.p256dh,
                                    "auth": subscription.auth,
                                },
                            },
                            data=payload,
                            vapid_private_key=settings.VAPID_PRIVATE_KEY,
                            vapid_claims={
                                "sub": settings.VAPID_ADMIN_EMAIL,
                            },
                            ttl=3600,
                            timeout=10,
                        )
                    except WebPushException as error:
                        response = getattr(error, "response", None)
                        status_code = getattr(
                            response,
                            "status_code",
                            None,
                        )

                        if status_code in (404, 410):
                            subscription_id = subscription.pk
                            subscription.delete()
                            expired_count += 1
                            logger.info(
                                "Removed expired push subscription %s",
                                subscription_id,
                            )
                            continue

                        failure_count += 1
                        logger.exception(
                            "Push delivery failed for schedule %s "
                            "and subscription %s",
                            schedule.pk,
                            subscription.pk,
                        )
                        continue

                    ReminderDelivery.objects.create(
                        schedule=schedule,
                        subscription=subscription,
                        occurrence_date=current_date,
                    )
                    sent_count += 1

            current_date += timedelta(days=1)

        self.stdout.write(
            self.style.SUCCESS(
                f"Sent {sent_count} reminder(s); "
                f"removed {expired_count} expired subscription(s)."
            )
        )

        if failure_count:
            raise CommandError(
                f"{failure_count} push delivery(ies) failed; "
                "see server logs."
            )