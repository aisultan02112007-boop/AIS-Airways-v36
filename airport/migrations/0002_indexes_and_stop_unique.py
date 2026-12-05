from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("airport", "0001_initial"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="flight",
            index=models.Index(fields=["active"], name="flight_active_idx"),
        ),
        migrations.AddIndex(
            model_name="flight",
            index=models.Index(fields=["number"], name="flight_number_idx"),
        ),
        migrations.AddIndex(
            model_name="departure",
            index=models.Index(fields=["scheduled_at"], name="departure_scheduled_idx"),
        ),
        migrations.AddIndex(
            model_name="departure",
            index=models.Index(fields=["status"], name="departure_status_idx"),
        ),
        migrations.AddConstraint(
            model_name="stop",
            constraint=models.UniqueConstraint(
                fields=("flight", "airport"),
                name="unique_stop_airport",
                violation_error_message="Этот аэропорт уже добавлен в промежуточные посадки.",
            ),
        ),
    ]
