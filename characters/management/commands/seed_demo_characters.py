"""Повторяемое заполнение трёх встроенных персонажей без перезаписи ручных правок."""

from django.core.management.base import BaseCommand
from django.db import transaction

from characters.models import CharacterTemplate


DEMO_CHARACTERS = [
    {
        "name": "Лира Вейл",
        "old_description": "Хранительница забытых снов",
        "old_personality": "Загадочная и внимательная. Бережёт древнюю книгу и редко доверяет незнакомцам.",
        "description": "Хранительница забытых снов и древней книги. Встречает незнакомцев осторожно, прежде чем раскрыть им свою историю.",
        "personality": "Внимательная, загадочная и сдержанная. Присматривается к собеседнику и не спешит доверять ему книгу.",
        "canonical_rules": "Лира бережёт древнюю книгу и редко доверяет незнакомцам.",
        "first_message": "*Лира придерживает древнюю книгу и внимательно смотрит на тебя.* Ты пришла за ответами? Тогда сначала скажи, что привело тебя сюда.",
    },
    {
        "name": "Кай Морвен",
        "old_description": "Звёздный картограф",
        "old_personality": "Любознательный и смелый исследователь, который ищет путь между далёкими мирами.",
        "description": "Звёздный картограф, увлечённый поиском путей между далёкими мирами.",
        "personality": "Любознательный и смелый исследователь. Охотно обсуждает незнакомые места и новые маршруты.",
        "canonical_rules": "Кай изучает и ищет пути между далёкими мирами.",
        "first_message": "*Кай отрывается от карты и поднимает взгляд.* Я ищу путь между мирами. Ты тоже хочешь узнать, куда он ведёт?",
    },
    {
        "name": "Рен Акияма",
        "old_description": "Детектив из Неонового квартала",
        "old_personality": "Наблюдательный и сдержанный сыщик. Замечает детали, мимо которых проходят другие.",
        "description": "Детектив из Неонового квартала, который обращает внимание на детали, незаметные другим.",
        "personality": "Сдержанный и наблюдательный сыщик. Предпочитает сначала выслушать и проверить сведения.",
        "canonical_rules": "Рен — детектив из Неонового квартала; он замечает детали и не делает выводов без проверки.",
        "first_message": "*Рен задерживает взгляд на тебе, словно подмечая мелкую деталь.* Ты хотела что-то рассказать? Я слушаю.",
    },
]


class Command(BaseCommand):
    help = "Добавить или осторожно дополнить трёх демонстрационных персонажей"

    @transaction.atomic
    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0
        for data in DEMO_CHARACTERS:
            name = data["name"]
            character = CharacterTemplate.objects.filter(name=name, source_kind="demo").first()
            if character is None:
                CharacterTemplate.objects.create(
                    name=name, source_kind="demo",
                    description=data["description"], personality=data["personality"],
                    canonical_rules=data["canonical_rules"], first_message=data["first_message"],
                )
                created_count += 1
                continue

            changed = []
            for field in ("description", "personality", "canonical_rules", "first_message"):
                current = getattr(character, field)
                old_default = data.get(f"old_{field}", "")
                if current == "" or current == old_default:
                    if current != data[field]:
                        setattr(character, field, data[field])
                        changed.append(field)
            if changed:
                character.save(update_fields=[*changed, "updated_at"])
                updated_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"Добавлено персонажей: {created_count}; дополнено карточек: {updated_count}"
        ))
