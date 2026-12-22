from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Memory, Schedule


class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = [
            "username",
            "password1",
            "password2",
        ]


class ScheduleForm(forms.ModelForm):
    WEEKDAY_CHOICES = [
        (0, "Senin"),
        (1, "Selasa"),
        (2, "Rabu"),
        (3, "Kamis"),
        (4, "Jumat"),
        (5, "Sabtu"),
        (6, "Minggu"),
    ]

    repeat_days = forms.TypedMultipleChoiceField(
        choices=WEEKDAY_CHOICES,
        required=False,
        label="Ulangi pada",
        coerce=int,
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = Schedule
        fields = [
            "title",
            "detail",
            "date",
            "time",
            "repeat_type",
            "repeat_days",
        ]

        widgets = {
            "title": forms.TextInput(
                attrs={"maxlength": 80}
            ),
            "detail": forms.TextInput(
                attrs={"maxlength": 120}
            ),
            "date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "time": forms.TimeInput(
                attrs={"type": "time"}
            ),
            "repeat_type": forms.Select(),
        }

        labels = {
            "repeat_type": "Pengulangan",
        }

    def save(self, commit=True):
        schedule = super().save(commit=False)
        repeat_type = self.cleaned_data["repeat_type"]
        schedule.repeat_days = (
            self.cleaned_data["repeat_days"]
            if repeat_type == Schedule.REPEAT_WEEKLY
            else []
        )

        if commit:
            schedule.save()
            self.save_m2m()

        return schedule


class MemoryForm(forms.ModelForm):
    class Meta:
        model = Memory
        fields = [
            "title",
            "description",
            "date",
            "category",
            "file",
        ]

        widgets = {
            "title": forms.TextInput(
                attrs={"maxlength": 80}
            ),
            "description": forms.Textarea(
                attrs={
                    "maxlength": 300,
                    "rows": 3,
                }
            ),
            "date": forms.DateInput(
                attrs={"type": "date"}
            ),
        }

    def clean_file(self):
        uploaded = self.cleaned_data["file"]

        allowed_types = {
            "image/jpeg",
            "image/png",
            "image/webp",
            "image/gif",
            "video/mp4",
            "video/webm",
        }

        if uploaded.content_type not in allowed_types:
            raise forms.ValidationError(
                "Pilih file gambar atau video yang didukung."
            )

        if uploaded.size > 50 * 1024 * 1024:
            raise forms.ValidationError(
                "Ukuran maksimal file adalah 50 MB."
            )

        return uploaded