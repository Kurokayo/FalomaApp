from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models


class Schedule(models.Model):
    REPEAT_ONCE = "once"
    REPEAT_DAILY = "daily"
    REPEAT_WEEKLY = "weekly"
    REPEAT_CHOICES = [
        (REPEAT_ONCE, "Sekali saja"),
        (REPEAT_DAILY, "Setiap hari"),
        (REPEAT_WEEKLY, "Hari tertentu"),
    ]
    WEEKDAY_NAMES = [
        "Senin",
        "Selasa",
        "Rabu",
        "Kamis",
        "Jumat",
        "Sabtu",
        "Minggu",
    ]

    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="schedules",
    )
    title = models.CharField(max_length=80)
    detail = models.CharField(max_length=120, blank=True)
    date = models.DateField(db_index=True)
    time = models.TimeField()
    repeat_type = models.CharField(
        max_length=10,
        choices=REPEAT_CHOICES,
        default=REPEAT_ONCE,
    )
    repeat_days = models.JSONField(default=list, blank=True)
    done = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "time"]

    def __str__(self):
        return self.title

    def clean(self):
        if self.repeat_type == self.REPEAT_WEEKLY and not self.repeat_days:
            raise ValidationError(
                {
                    "repeat_days": (
                        "Pilih minimal satu hari untuk jadwal berulang."
                    )
                }
            )

        if any(day not in range(7) for day in self.repeat_days):
            raise ValidationError(
                {"repeat_days": "Pilihan hari jadwal tidak valid."}
            )

    def occurs_on(self, selected_date):
        if selected_date < self.date:
            return False

        if self.repeat_type == self.REPEAT_ONCE:
            return selected_date == self.date

        if self.repeat_type == self.REPEAT_DAILY:
            return True

        if self.repeat_type == self.REPEAT_WEEKLY:
            return selected_date.weekday() in self.repeat_days

        return False

    @property
    def recurrence_description(self):
        if self.repeat_type == self.REPEAT_DAILY:
            return "Setiap hari"

        if self.repeat_type == self.REPEAT_WEEKLY:
            days = ", ".join(
                self.WEEKDAY_NAMES[day] for day in self.repeat_days
            )
            return f"Setiap {days}"

        return ""


class ScheduleCompletion(models.Model):
    schedule = models.ForeignKey(
        Schedule,
        on_delete=models.CASCADE,
        related_name="completions",
    )
    date = models.DateField(db_index=True)
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["schedule", "date"],
                name="unique_schedule_completion_per_date",
            )
        ]


class PushSubscription(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="push_subscriptions",
    )
    endpoint = models.URLField(max_length=2048, unique=True)
    p256dh = models.CharField(max_length=255)
    auth = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Push subscription for {self.user.username}"


class ReminderDelivery(models.Model):
    schedule = models.ForeignKey(
        Schedule,
        on_delete=models.CASCADE,
        related_name="reminder_deliveries",
    )
    subscription = models.ForeignKey(
        PushSubscription,
        on_delete=models.CASCADE,
        related_name="reminder_deliveries",
    )
    occurrence_date = models.DateField()
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["schedule", "subscription", "occurrence_date"],
                name="unique_schedule_push_reminder_per_device",
            )
        ]


class Memory(models.Model):
    CATEGORY_CHOICES = [
        ("Perjalanan", "Perjalanan"),
        ("Keluarga", "Keluarga"),
        ("Teman", "Teman"),
        ("Pencapaian", "Pencapaian"),
        ("Sehari-hari", "Sehari-hari"),
        ("Lainnya", "Lainnya"),
    ]

    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="memories",
    )
    title = models.CharField(max_length=80)
    description = models.TextField(
        max_length=300,
        blank=True,
    )
    date = models.DateField(db_index=True)
    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default="Lainnya",
    )
    file = models.FileField(
        upload_to="memories/%Y/%m/"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return self.title