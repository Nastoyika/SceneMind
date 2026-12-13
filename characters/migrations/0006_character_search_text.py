from django.db import migrations, models


def fill_search_text(apps, schema_editor):
    CharacterTemplate = apps.get_model("characters", "CharacterTemplate")
    for character in CharacterTemplate.objects.all().iterator():
        character.search_text = f"{character.name} {character.description}".casefold()
        character.save(update_fields=["search_text"])


class Migration(migrations.Migration):
    dependencies = [("characters", "0005_charactertemplate_photo")]

    operations = [
        migrations.AddField(
            model_name="charactertemplate",
            name="search_text",
            field=models.TextField(default="", editable=False, db_index=True),
        ),
        migrations.RunPython(fill_search_text, migrations.RunPython.noop),
    ]
