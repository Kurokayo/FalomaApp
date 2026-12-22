from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="schedule",
            name="repeat_days",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="schedule",
            name="repeat_type",
            field=models.CharField(
                choices=[
                    ("once", "Sekali saja"),
                    ("daily", "Setiap hari"),
                    ("weekly", "Hari tertentu"),
                ],
                default="once",
                max_length=10,
            ),
        ),
        migrations.CreateModel(
            name="ScheduleCompletion",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("date", models.DateField(db_index=True)),
                ("completed_at", models.DateTimeField(auto_now_add=True)),
                (
                    "schedule",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="completions",
                        to="core.schedule",
                    ),
                ),
            ],
        ),
        migrations.AddConstraint(
            model_name="schedulecompletion",
            constraint=models.UniqueConstraint(
                fields=("schedule", "date"),
                name="unique_schedule_completion_per_date",
            ),
        ),
    ]
