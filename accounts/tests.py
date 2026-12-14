from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import DatabaseError
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from unittest.mock import patch

from characters.models import CharacterTemplate
from stories.models import MemoryFact, Message, RoleplaySession
from stories.services import create_story


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class AccountAndOwnershipTests(TestCase):
    def setUp(self):
        self.alice = get_user_model().objects.create_user("alice", password="safe-test-password-2026")
        self.bob = get_user_model().objects.create_user("bob", password="safe-test-password-2026")
        self.demo = CharacterTemplate.objects.create(name="Демо", source_kind="demo")
        self.character = CharacterTemplate.objects.create(name="Лира", owner=self.alice)
        self.story = create_story(self.character, self.alice)
        self.message = Message.objects.create(story=self.story, role="user", content="Секрет Алисы")
        self.fact = MemoryFact.objects.create(story=self.story, text="Память Алисы")

    def test_guest_catalog_and_authentication_gate(self):
        self.assertContains(self.client.get(reverse("characters:catalog")), "Демо")
        self.assertContains(self.client.get(reverse("characters:catalog")), "Лира")
        self.assertEqual(self.client.get(self.story.get_absolute_url()).status_code, 302)
        self.assertEqual(self.client.get(reverse("characters:mine")).status_code, 302)
        self.assertEqual(self.client.post(reverse("stories:start", args=[self.demo.pk])).status_code, 302)
        self.assertFalse(RoleplaySession.objects.filter(owner__isnull=True).exists())
        self.assertEqual(self.client.get(self.demo.get_absolute_url()).status_code, 200)
        self.assertEqual(self.client.get(self.character.get_absolute_url()).status_code, 200)

    def test_registration_login_logout_and_profile(self):
        response = self.client.post(reverse("accounts:register"), {
            "username": "carol", "email": "", "password1": "safe-password-2026-Carol", "password2": "safe-password-2026-Carol",
        })
        self.assertRedirects(response, reverse("home"))
        self.assertTrue(get_user_model().objects.filter(username="carol").exists())
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 200)
        self.client.post(reverse("accounts:profile"), {"display_name": "Кэрол", "description": "О себе"})
        self.assertContains(self.client.get(reverse("accounts:profile")), "Кэрол")
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.client.post(reverse("accounts:logout"))
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 302)
        self.assertRedirects(self.client.post(reverse("accounts:login"), {
            "username": "carol", "password": "safe-password-2026-Carol",
        }), reverse("home"))
        self.assertContains(self.client.get(reverse("accounts:profile")), "Кэрол")

    def test_unsafe_next_is_ignored(self):
        response = self.client.post(reverse("accounts:register"), {
            "username": "carol", "password1": "safe-password-2026-Carol", "password2": "safe-password-2026-Carol",
            "next": "https://attacker.example/steal",
        })
        self.assertRedirects(response, reverse("home"))

    def test_other_user_cannot_read_or_change_private_data(self):
        self.client.force_login(self.bob)
        self.assertContains(self.client.get(reverse("characters:catalog")), "Лира")
        self.assertContains(self.client.get(self.character.get_absolute_url()), "Лира")
        self.assertNotContains(self.client.get(reverse("characters:mine")), "Лира")
        self.assertNotContains(self.client.get(reverse("stories:index")), "Секрет Алисы")
        for url in [
            reverse("characters:edit", args=[self.character.pk]),
            reverse("characters:initial_relationships", args=[self.character.pk]),
            reverse("characters:delete", args=[self.character.pk]), self.story.get_absolute_url(),
            reverse("stories:settings", args=[self.story.pk]), reverse("stories:memory", args=[self.story.pk]),
            reverse("stories:relationships", args=[self.story.pk]), reverse("stories:delete_story", args=[self.story.pk]),
            reverse("stories:rename", args=[self.story.pk]),
        ]:
            self.assertEqual(self.client.get(url).status_code, 404, url)
        self.assertEqual(self.client.post(reverse("stories:send", args=[self.story.pk]), {"content": "Взлом", "request_key": "bad"}).status_code, 404)
        self.assertEqual(self.client.post(reverse("characters:delete", args=[self.character.pk])).status_code, 404)
        response = self.client.post(reverse("stories:start", args=[self.character.pk]))
        new_story = RoleplaySession.objects.get(owner=self.bob)
        self.assertRedirects(response, new_story.get_absolute_url())
        self.assertEqual(new_story.character_id, self.character.pk)
        self.assertTrue(CharacterTemplate.objects.filter(pk=self.character.pk, is_archived=False).exists())
        self.assertEqual(self.story.messages.count(), 1)

    def test_unclaimed_and_archived_characters_stay_out_of_public_catalog(self):
        unclaimed = CharacterTemplate.objects.create(name="Без владельца")
        archived = CharacterTemplate.objects.create(name="Архивный", owner=self.alice, is_archived=True)
        for character in [unclaimed, archived]:
            self.assertNotContains(self.client.get(reverse("characters:catalog")), character.name)
            self.assertEqual(self.client.get(character.get_absolute_url()).status_code, 404)
        self.client.force_login(self.bob)
        self.assertEqual(self.client.post(reverse("stories:start", args=[unclaimed.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("stories:start", args=[archived.pk])).status_code, 404)

    def test_deleting_character_removes_its_stories_for_every_user(self):
        bob_story = create_story(self.character, self.bob)
        bob_message = Message.objects.create(story=bob_story, role="user", content="Секрет Боба")
        unrelated_story = create_story(self.demo, self.bob)
        self.client.force_login(self.alice)
        url = reverse("characters:delete", args=[self.character.pk])
        self.assertContains(self.client.get(url), "в том числе у других пользователей")
        self.assertFalse(CharacterTemplate.objects.get(pk=self.character.pk).is_archived)
        self.assertRedirects(self.client.post(url), reverse("characters:mine"))
        self.assertFalse(CharacterTemplate.objects.filter(pk=self.character.pk).exists())
        self.assertNotContains(self.client.get(reverse("characters:mine")), "Лира")
        self.assertEqual(self.client.get(self.character.get_absolute_url()).status_code, 404)
        self.assertFalse(RoleplaySession.objects.filter(pk__in=[self.story.pk, bob_story.pk]).exists())
        self.assertFalse(Message.objects.filter(pk__in=[self.message.pk, bob_message.pk]).exists())
        self.assertFalse(MemoryFact.objects.filter(pk=self.fact.pk).exists())
        self.assertTrue(RoleplaySession.objects.filter(pk=unrelated_story.pk).exists())
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(bob_story.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 404)

    def test_failed_character_deletion_keeps_its_stories(self):
        self.client.force_login(self.alice)
        with patch.object(CharacterTemplate, "delete", side_effect=DatabaseError("test failure")):
            response = self.client.post(reverse("characters:delete", args=[self.character.pk]))
        self.assertEqual(response.status_code, 500)
        self.assertTrue(CharacterTemplate.objects.filter(pk=self.character.pk).exists())
        self.assertTrue(RoleplaySession.objects.filter(pk=self.story.pk).exists())
        self.assertTrue(Message.objects.filter(pk=self.message.pk).exists())

    def test_story_rename_keeps_id_and_other_stories(self):
        self.client.force_login(self.alice)
        other = create_story(self.demo, self.alice)
        self.assertRedirects(self.client.post(reverse("stories:rename", args=[self.story.pk]), {"title": "Первая встреча"}), reverse("stories:index"))
        self.story.refresh_from_db()
        self.assertEqual(self.story.title, "Первая встреча")
        self.assertContains(self.client.get(reverse("stories:index")), "Первая встреча")
        self.assertEqual(self.story.pk, self.message.story_id)
        self.assertTrue(RoleplaySession.objects.filter(pk=other.pk).exists())

    def test_legacy_claim_is_explicit_and_preserves_demo(self):
        legacy = CharacterTemplate.objects.create(name="Старый персонаж")
        old_story = create_story(self.demo, None)
        call_command("claim_legacy_data", "alice", verbosity=0)
        legacy.refresh_from_db()
        old_story.refresh_from_db()
        self.assertIsNone(legacy.owner_id)
        self.assertIsNone(old_story.owner_id)
        call_command("claim_legacy_data", "alice", "--apply", verbosity=0)
        legacy.refresh_from_db()
        old_story.refresh_from_db()
        self.assertEqual(legacy.owner, self.alice)
        self.assertEqual(old_story.owner, self.alice)
        self.demo.refresh_from_db()
        self.assertIsNone(self.demo.owner_id)

    def test_delete_requires_csrf_token(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.alice)
        url = reverse("characters:delete", args=[self.character.pk])
        self.assertEqual(strict.post(url).status_code, 403)
        self.assertTrue(CharacterTemplate.objects.filter(pk=self.character.pk).exists())
