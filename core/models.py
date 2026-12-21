from django.contrib.auth.models import User
from django.db import models


class Schedule(models.Model):
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="schedules",
    )
    title = models.CharField(max_length=80)
    detail = models.CharField(max_length=120, blank=True)
    date = models.DateField(db_index=True)
    time = models.TimeField()
    done = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "time"]

    def __str__(self):
        return self.title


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