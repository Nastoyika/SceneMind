from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("characters", "0002_charactertemplate_canonical_rules"),
    ]

    operations = [
        migrations.AddField(
            model_name="charactertemplate",
            name="first_message",
            field=models.TextField(blank=True, verbose_name="Первое сообщение персонажа"),
        ),
    ]
