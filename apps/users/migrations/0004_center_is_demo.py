from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0003_alter_customuser_role"),
    ]

    operations = [
        migrations.AddField(
            model_name="center",
            name="is_demo",
            field=models.BooleanField(db_index=True, default=False),
        ),
    ]
