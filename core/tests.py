from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import ScheduleForm
from .models import Schedule, ScheduleCompletion


class ScheduleRecurrenceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="faloma-user",
            password="test-password",
        )

    def test_schedule_occurrence_respects_recurrence_type(self):
        once = Schedule(
            owner=self.user,
            title="Sekali",
            date=date(2026, 3, 2),
            time="09:00",
        )
        daily = Schedule(
            owner=self.user,
            title="Harian",
            date=date(2026, 3, 2),
            time="09:00",
            repeat_type=Schedule.REPEAT_DAILY,
        )
        weekly = Schedule(
            owner=self.user,
            title="Senin",
            date=date(2026, 3, 2),
            time="09:00",
            repeat_type=Schedule.REPEAT_WEEKLY,
            repeat_days=[0],
        )

        self.assertTrue(once.occurs_on(date(2026, 3, 2)))
        self.assertFalse(once.occurs_on(date(2026, 3, 3)))
        self.assertTrue(daily.occurs_on(date(2026, 3, 3)))
        self.assertFalse(daily.occurs_on(date(2026, 3, 1)))
        self.assertTrue(weekly.occurs_on(date(2026, 3, 9)))
        self.assertFalse(weekly.occurs_on(date(2026, 3, 10)))

    def test_weekly_schedule_requires_at_least_one_day(self):
        form = ScheduleForm(
            data={
                "title": "Olahraga",
                "detail": "",
                "date": "2026-03-02",
                "time": "09:00",
                "repeat_type": Schedule.REPEAT_WEEKLY,
                "repeat_days": [],
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("repeat_days", form.errors)

    def test_weekly_schedule_form_converts_weekdays_to_integers(self):
        form = ScheduleForm(
            data={
                "title": "Olahraga",
                "detail": "",
                "date": "2026-03-02",
                "time": "09:00",
                "repeat_type": Schedule.REPEAT_WEEKLY,
                "repeat_days": ["0", "2"],
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        schedule = form.save(commit=False)

        self.assertEqual(schedule.repeat_days, [0, 2])

    def test_dashboard_shows_recurring_schedule_and_daily_completion(self):
        schedule = Schedule.objects.create(
            owner=self.user,
            title="Olahraga",
            date=date(2026, 3, 2),
            time="09:00",
            repeat_type=Schedule.REPEAT_DAILY,
        )
        ScheduleCompletion.objects.create(
            schedule=schedule,
            date=date(2026, 3, 3),
        )
        self.client.login(username="faloma-user", password="test-password")

        completed_day = self.client.get(
            reverse("dashboard"),
            {"date": "2026-03-03"},
        )
        next_day = self.client.get(
            reverse("dashboard"),
            {"date": "2026-03-04"},
        )

        self.assertContains(completed_day, "Olahraga")
        self.assertTrue(completed_day.context["schedules"][0].done)
        self.assertFalse(next_day.context["schedules"][0].done)

    def test_dashboard_saves_weekly_schedule(self):
        self.client.login(username="faloma-user", password="test-password")

        response = self.client.post(
            reverse("dashboard"),
            {
                "form_type": "schedule",
                "title": "Olahraga",
                "detail": "",
                "date": "2026-03-02",
                "time": "09:00",
                "repeat_type": Schedule.REPEAT_WEEKLY,
                "repeat_days": ["0", "2"],
            },
        )

        self.assertRedirects(
            response,
            f"{reverse('dashboard')}?date=2026-03-02",
            fetch_redirect_response=False,
        )
        schedule = Schedule.objects.get(title="Olahraga")
        self.assertEqual(schedule.repeat_days, [0, 2])

    def test_dashboard_shows_schedules_for_the_next_seven_days(self):
        tomorrow = timezone.localdate() + timedelta(days=1)
        once = Schedule.objects.create(
            owner=self.user,
            title="Sekali besok",
            date=tomorrow,
            time="08:00",
        )
        daily = Schedule.objects.create(
            owner=self.user,
            title="Jadwal harian",
            date=tomorrow,
            time="09:00",
            repeat_type=Schedule.REPEAT_DAILY,
        )
        ScheduleCompletion.objects.create(
            schedule=daily,
            date=tomorrow + timedelta(days=1),
        )
        self.client.login(username="faloma-user", password="test-password")

        response = self.client.get(reverse("dashboard"))

        upcoming_days = response.context["upcoming_days"]
        self.assertEqual(len(upcoming_days), 7)
        self.assertEqual(upcoming_days[0]["date"], tomorrow)
        self.assertEqual(
            [item["schedule"] for item in upcoming_days[0]["schedules"]],
            [once, daily],
        )
        self.assertTrue(upcoming_days[0]["schedules"][0]["done"] is False)
        self.assertTrue(upcoming_days[1]["schedules"][0]["done"])

    def test_toggle_marks_only_the_selected_occurrence_complete(self):
        schedule = Schedule.objects.create(
            owner=self.user,
            title="Olahraga",
            date=date(2026, 3, 2),
            time="09:00",
            repeat_type=Schedule.REPEAT_DAILY,
        )
        self.client.login(username="faloma-user", password="test-password")

        response = self.client.post(
            reverse("toggle_schedule", args=[schedule.id]),
            {"date": "2026-03-03"},
        )

        self.assertRedirects(
            response,
            f"{reverse('dashboard')}?date=2026-03-03",
            fetch_redirect_response=False,
        )
        self.assertTrue(
            ScheduleCompletion.objects.filter(
                schedule=schedule,
                date=date(2026, 3, 3),
            ).exists()
        )
        self.assertFalse(
            ScheduleCompletion.objects.filter(
                schedule=schedule,
                date=date(2026, 3, 4),
            ).exists()
        )
