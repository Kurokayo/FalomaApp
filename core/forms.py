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
    class Meta:
        model = Schedule
        fields = [
            "title",
            "detail",
            "date",
            "time",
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
        }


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