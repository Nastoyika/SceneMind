from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from characters.models import CharacterTemplate
from stories.models import RoleplaySession


class Command(BaseCommand):
    help = "Передать старые личные данные явно выбранному аккаунту; без --apply ничего не меняет."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        user = get_user_model().objects.filter(username=options["username"]).first()
        if user is None:
            raise CommandError("Аккаунт с таким username не найден. Сначала зарегистрируйтесь.")
        characters = CharacterTemplate.objects.filter(source_kind="local", owner__isnull=True)
        stories = RoleplaySession.objects.filter(owner__isnull=True)
        demo_owned = CharacterTemplate.objects.filter(source_kind="demo", owner__isnull=False).count()
        if demo_owned:
            raise CommandError("Найдены демонстрационные карточки с владельцем. Проверьте данные вручную.")
        self.stdout.write(f"Получатель: {user.username}; старых персонажей: {characters.count()}; историй: {stories.count()}")
        if not options["apply"]:
            self.stdout.write("Это предварительный просмотр. Для переноса добавьте --apply.")
            return
        with transaction.atomic():
            characters.update(owner=user)
            stories.update(owner=user)
        self.stdout.write(self.style.SUCCESS("Старые личные данные переданы выбранному аккаунту."))
