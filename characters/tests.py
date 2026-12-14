from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from io import BytesIO
from tempfile import TemporaryDirectory

from .models import CharacterTemplate
from stories.services import create_story


class CharacterPagesTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("tester", password="safe-test-password-2026")
        self.client.force_login(self.user)

    def test_character_photo_upload_display_and_public_access(self):
        image_bytes = BytesIO()
        Image.new("RGB", (40, 50), "orange").save(image_bytes, format="PNG")
        with TemporaryDirectory() as media_dir, override_settings(MEDIA_ROOT=media_dir):
            upload = SimpleUploadedFile("portrait.png", image_bytes.getvalue(), content_type="image/png")
            response = self.client.post(reverse("characters:create"), {"name": "Нова", "photo": upload})
            character = CharacterTemplate.objects.get(name="Нова")
            self.assertRedirects(response, character.get_absolute_url())
            self.assertTrue(character.photo.name.startswith("character_photos/"))
            photo_url = reverse("characters:photo", args=[character.pk])
            photo_response = self.client.get(photo_url)
            self.assertEqual(photo_response.status_code, 200)
            photo_response.close()
            self.assertContains(self.client.get(reverse("characters:catalog")), photo_url)
            self.assertContains(self.client.get(character.get_absolute_url()), photo_url)
            self.client.post(reverse("characters:edit", args=[character.pk]), {"name": "Нова после правки"})
            character.refresh_from_db()
            self.assertTrue(character.photo.name)
            replacement_bytes = BytesIO()
            Image.new("RGB", (60, 60), "blue").save(replacement_bytes, format="JPEG")
            replacement = SimpleUploadedFile("new-photo.jpg", replacement_bytes.getvalue(), content_type="image/jpeg")
            self.client.post(reverse("characters:edit", args=[character.pk]), {"name": "Нова после правки", "photo": replacement})
            character.refresh_from_db()
            self.assertIn("new-photo", character.photo.name)
            other = get_user_model().objects.create_user("other", password="safe-test-password-2026")
            self.client.force_login(other)
            other_photo = self.client.get(photo_url)
            self.assertEqual(other_photo.status_code, 200)
            other_photo.close()
            self.client.logout()
            guest_photo = self.client.get(photo_url)
            self.assertEqual(guest_photo.status_code, 200)
            guest_photo.close()
            self.client.force_login(self.user)
            saved_photo_name = character.photo.name
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(reverse("characters:delete", args=[character.pk]))
            self.assertFalse(character.photo.storage.exists(saved_photo_name))

    def test_invalid_photo_is_rejected(self):
        fake = SimpleUploadedFile("fake.png", b"not an image", content_type="image/png")
        response = self.client.post(reverse("characters:create"), {"name": "Нова", "photo": fake})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(CharacterTemplate.objects.filter(name="Нова").exists())

    def test_demo_cards_are_loaded_without_duplicates(self):
        call_command("seed_demo_characters", verbosity=0)
        call_command("seed_demo_characters", verbosity=0)
        self.assertEqual(CharacterTemplate.objects.filter(source_kind="demo").count(), 3)
        response = self.client.get(reverse("characters:catalog"))
        self.assertContains(response, "Лира Вейл")
        self.assertContains(response, "Кай Морвен")
        for character in CharacterTemplate.objects.filter(source_kind="demo"):
            self.assertTrue(character.description)
            self.assertTrue(character.personality)
            self.assertTrue(character.canonical_rules)
            self.assertTrue(character.first_message)

    def test_catalog_search_filters_visible_characters(self):
        demo = CharacterTemplate.objects.create(name="Лира Вейл", description="Хранительница снов", source_kind="demo")
        own = CharacterTemplate.objects.create(name="Саймон", description="Секретная база", source_kind="local", owner=self.user)
        other_user = get_user_model().objects.create_user("someone_else", password="safe-test-password-2026")
        CharacterTemplate.objects.create(name="Саймон чужой", description="Секретная база", source_kind="local", owner=other_user)
        response = self.client.get(reverse("characters:catalog"), {"q": "сАЙМОН"})
        self.assertContains(response, own.name)
        self.assertNotContains(response, demo.name)
        self.assertContains(response, "Саймон чужой")
        response = self.client.get(reverse("characters:catalog"), {"q": "снов"})
        self.assertContains(response, demo.name)
        self.assertNotContains(response, own.name)
        response = self.client.get(reverse("characters:catalog"), {"q": "никого"})
        self.assertContains(response, "персонажи не найдены")

    def test_seed_preserves_changed_demo_and_local_card(self):
        call_command("seed_demo_characters", verbosity=0)
        lyra = CharacterTemplate.objects.get(name="Лира Вейл", source_kind="demo")
        lyra.description = "Моя ручная правка"
        lyra.first_message = "Мой вариант вступления"
        lyra.save()
        local = CharacterTemplate.objects.create(name="Кай Морвен", source_kind="local", first_message="Локальное вступление")
        call_command("seed_demo_characters", verbosity=0)
        lyra.refresh_from_db()
        local.refresh_from_db()
        self.assertEqual(lyra.description, "Моя ручная правка")
        self.assertEqual(lyra.first_message, "Мой вариант вступления")
        self.assertEqual(local.first_message, "Локальное вступление")
        self.assertEqual(CharacterTemplate.objects.filter(source_kind="demo").count(), 3)

    def test_first_message_can_be_created_and_edited_in_form(self):
        create = self.client.post(reverse("characters:create"), {
            "name": "Нова", "description": "Путешественница", "personality": "Смелая",
            "first_message": "*Машет рукой.* Привет!",
        })
        character = CharacterTemplate.objects.get(name="Нова")
        self.assertRedirects(create, character.get_absolute_url())
        self.assertEqual(character.first_message, "*Машет рукой.* Привет!")
        edit = self.client.post(reverse("characters:edit", args=[character.pk]), {
            "name": "Нова", "description": "Путешественница", "personality": "Смелая",
            "first_message": "*Улыбается.* С возвращением!",
            "canonical_rules": "",
        })
        self.assertRedirects(edit, character.get_absolute_url())
        character.refresh_from_db()
        self.assertEqual(character.first_message, "*Улыбается.* С возвращением!")

    def test_create_and_edit_local_character(self):
        response = self.client.post(reverse("characters:create"), {
            "name": "  Нова  ", "description": "Путешественница", "personality": "Смелая"
        })
        character = CharacterTemplate.objects.get(source_kind="local")
        self.assertRedirects(response, character.get_absolute_url())
        self.assertEqual(character.name, "Нова")
        edit_url = reverse("characters:edit", args=[character.pk])
        self.client.post(edit_url, {"name": "Нова", "description": "Исследовательница", "personality": "Смелая"})
        character.refresh_from_db()
        self.assertEqual(character.description, "Исследовательница")

    def test_empty_name_is_rejected(self):
        response = self.client.post(reverse("characters:create"), {"name": "   "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(CharacterTemplate.objects.count(), 0)
        self.assertContains(response, "Укажите имя персонажа")

    def test_demo_character_cannot_be_edited(self):
        demo = CharacterTemplate.objects.create(name="Демо", source_kind="demo")
        url = reverse("characters:edit", args=[demo.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, {"name": "Новое имя"}).status_code, 404)
        demo.refresh_from_db()
        self.assertEqual(demo.name, "Демо")

    def test_missing_character_cannot_start_story(self):
        response = self.client.post(reverse("stories:start", args=[999]))
        self.assertEqual(response.status_code, 404)

    def test_initial_relationship_changes_only_new_stories(self):
        character = CharacterTemplate.objects.create(name="Нова", owner=self.user)
        older = create_story(character, self.user)
        url = reverse("characters:initial_relationships", args=[character.pk])
        response = self.client.post(url, {
            "initial_relationship_type": "friends",
            "initial_relationship_custom_label": "",
            "initial_relationship_backstory": "Вместе нашли книгу.",
            "initial_trust": 45,
            "initial_friendship": 65,
            "initial_romance": 0,
        })
        self.assertRedirects(response, character.get_absolute_url())
        character.refresh_from_db()
        newer = create_story(character, self.user)
        self.assertEqual(character.relationship_revision, 2)
        self.assertEqual(newer.initial_relationship_type, "friends")
        self.assertEqual(newer.relationship_backstory_snapshot, "Вместе нашли книгу.")
        self.assertEqual(newer.relationships.friendship, 65)
        self.assertFalse(newer.allow_user_relationship_override_snapshot)
        self.assertEqual(older.relationships.friendship, 0)
        self.assertTrue(older.allow_user_relationship_override_snapshot)
        self.assertEqual(self.client.post(reverse("stories:relationships", args=[newer.pk]), {
            "trust": 0, "friendship": 0, "romance": 0,
        }).status_code, 403)

    def test_initial_relationship_validation_and_demo_lock(self):
        character = CharacterTemplate.objects.create(name="Нова", owner=self.user)
        url = reverse("characters:initial_relationships", args=[character.pk])
        response = self.client.post(url, {
            "initial_relationship_type": "other",
            "initial_relationship_custom_label": "",
            "initial_relationship_backstory": "",
            "initial_trust": 101,
            "initial_friendship": 0,
            "initial_romance": 0,
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Укажи название своего варианта")
        character.refresh_from_db()
        self.assertEqual(character.relationship_revision, 1)
        demo = CharacterTemplate.objects.create(name="Демо", source_kind="demo")
        demo_url = reverse("characters:initial_relationships", args=[demo.pk])
        self.assertEqual(self.client.get(demo_url).status_code, 404)
        self.assertEqual(self.client.post(demo_url, {}).status_code, 404)
