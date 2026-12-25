from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0004_center_is_demo"),
    ]

    operations = [
        migrations.AddField(
            model_name="center",
            name="plan",
            field=models.CharField(
                choices=[
                    ("trial", "Sinov (Trial)"),
                    ("start", "Start"),
                    ("pro", "Pro"),
                    ("business", "Business"),
                ],
                db_index=True,
                default="start",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="center",
            name="subscription_ends_at",
            field=models.DateField(blank=True, null=True),
        ),
    ]
