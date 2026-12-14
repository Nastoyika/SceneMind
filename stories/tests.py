from django.db import IntegrityError, transaction
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from unittest.mock import patch
from uuid import uuid4

from characters.models import CharacterTemplate
from .llm import ReplyError, build_messages, generate_reply
from .templatetags.rp_format import rp_text
from .models import MemoryFact, Message, RelationshipState, RoleplaySession, StoryWarning
from .services import create_story


class RoleplayRenderingTests(TestCase):
    def test_action_is_italic_and_html_is_escaped(self):
        rendered = str(rp_text('*Поворачивается.* Привет! <script>alert(1)</script>'))
        self.assertIn('<em>Поворачивается.</em> Привет!', rendered)
        self.assertIn('&lt;script&gt;', rendered)
        self.assertNotIn('<script>', rendered)

    def test_unmatched_stars_and_line_breaks_remain_readable(self):
        self.assertEqual(str(rp_text('Первая\n*вторая*\nтретья*')),
                         'Первая<br><em>вторая</em><br>третья*')


@override_settings(PAWAN_API_KEY='test-key', LLM_PROVIDER='pawan',
                   LLM_BASE_URL='https://example.invalid/v1', LLM_MODEL='test-model')
class ProviderContextTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("provider-test", password="safe-test-password-2026")
        self.client.force_login(self.user)
        self.character = CharacterTemplate.objects.create(
            name='Саймон', description='Военный специалист', personality='Сдержанный и подозрительный',
            canonical_rules='На базу допускаются только проверенные посетители.',
            initial_trust=-60, initial_friendship=-25, initial_romance=70,
            allow_user_relationship_override=True,
            owner=self.user,
        )
        self.story = create_story(self.character, self.user)
        self.story.world_rules = 'Действие происходит на закрытой базе.'
        self.story.canon_override = 'Саймон пока не знает пользователя лично.'
        self.story.scene_place = 'Архив базы'
        self.story.opening_situation = 'Посетитель потерял группу.'
        self.story.save()
        self.other = create_story(self.character, self.user)

    def request_messages(self):
        with patch('stories.llm.OpenAI') as client_class:
            client = client_class.return_value
            client.chat.completions.create.return_value.choices = [
                type('Choice', (), {'message': type('Reply', (), {'content': '*Кивает.* Поговорим.'})()})()
            ]
            self.assertEqual(generate_reply(self.story), '*Кивает.* Поговорим.')
            kwargs = client.chat.completions.create.call_args.kwargs
            self.assertEqual(kwargs['model'], 'test-model')
            self.assertEqual(kwargs['temperature'], 0.7)
            return kwargs['messages']

    def test_memory_add_edit_delete_changes_actual_provider_payload(self):
        MemoryFact.objects.create(story=self.other, text='Чужой факт', include_in_context=True)
        url = reverse('stories:memory', args=[self.story.pk])
        self.client.post(url, {'text': 'Подруга возле восточных башен', 'include_in_context': 'on'})
        fact = self.story.memory_facts.get()
        payload = self.request_messages()[0]['content']
        self.assertIn('Подруга возле восточных башен', payload)
        self.assertNotIn('Чужой факт', payload)

        edit = reverse('stories:edit_memory', args=[self.story.pk, fact.pk])
        self.client.post(edit, {'text': 'Подруга возле западных башен', 'include_in_context': 'on'})
        payload = self.request_messages()[0]['content']
        self.assertIn('Подруга возле западных башен', payload)
        self.assertNotIn('Подруга возле восточных башен', payload)

        delete = reverse('stories:delete_memory', args=[self.story.pk, fact.pk])
        self.client.post(delete)
        self.assertNotIn('Подруга возле западных башен', self.request_messages()[0]['content'])

    def test_authored_opening_reaches_next_provider_request(self):
        self.character.first_message = '*Поднимает взгляд.* Кто ты?'
        self.character.save()
        story = create_story(self.character, self.user)
        Message.objects.create(story=story, role='user', content='Я ищу свою группу.', status='waiting')
        self.story = story
        messages = self.request_messages()
        self.assertEqual(messages[1], {'role': 'assistant', 'content': '*Поднимает взгляд.* Кто ты?'})
        self.assertEqual(messages[2], {'role': 'user', 'content': 'Я ищу свою группу.'})

    def test_character_canon_relations_and_recent_history_reach_provider(self):
        Message.objects.create(story=self.story, role='character', content='Кто ты?')
        Message.objects.create(story=self.story, role='user', content='Я потеряла группу.')
        Message.objects.create(story=self.other, role='user', content='Чужой разговор')
        messages = self.request_messages()
        prompt = messages[0]['content']
        for expected in ('Сдержанный и подозрительный', 'На базу допускаются',
                         'Авторский канон', 'Саймон пока не знает', 'Архив базы',
                         'доверие -60', 'дружба/враждебность -25', 'романтика 70',
                         'Не вставляй случайные английские фразы',
                         'непроверенные слова или предположения'):
            self.assertIn(expected, prompt)
        self.assertEqual([item['role'] for item in messages], ['system', 'assistant', 'user'])
        self.assertEqual(messages[-1]['content'], 'Я потеряла группу.')
        self.assertNotIn('Чужой разговор', str(messages))

    def test_extreme_hostility_guides_the_next_provider_reply(self):
        state = self.story.relationships
        state.friendship = -100
        state.trust = -100
        state.save()
        prompt = self.request_messages()[0]['content']
        self.assertIn('враждебность очень сильная', prompt)
        self.assertIn('Простое приветствие пользователя не делает персонажа приветливым', prompt)
        self.assertIn('почти не доверяет пользователю', prompt)
        self.assertIn('ограничение касается содержания сцены, а не отношений', prompt)

        state.friendship = 0
        state.trust = 0
        state.save()
        neutral_prompt = self.request_messages()[0]['content']
        self.assertNotIn('враждебность очень сильная', neutral_prompt)
        self.assertNotIn('почти не доверяет пользователю', neutral_prompt)

    @patch('stories.llm.OpenAI')
    def test_stray_english_triggers_one_russian_rewrite(self, client_class):
        client = client_class.return_value
        def result(content):
            return type('Response', (), {'choices': [
                type('Choice', (), {'message': type('Reply', (), {'content': content})()})()
            ]})()
        client.chat.completions.create.side_effect = [
            result('Это should be easy.'), result('Это будет несложно.'),
        ]
        self.assertEqual(generate_reply(self.story), 'Это будет несложно.')
        self.assertEqual(client.chat.completions.create.call_count, 2)
        rewrite = client.chat.completions.create.call_args.kwargs
        self.assertEqual(rewrite['temperature'], 0.5)
        self.assertIn('Перепиши', rewrite['messages'][-1]['content'])

    @patch('stories.llm.OpenAI')
    def test_russian_reply_does_not_make_second_request(self, client_class):
        client = client_class.return_value
        client.chat.completions.create.return_value.choices = [
            type('Choice', (), {'message': type('Reply', (), {'content': 'Проходи.'})()})()
        ]
        self.assertEqual(generate_reply(self.story), 'Проходи.')
        self.assertEqual(client.chat.completions.create.call_count, 1)


class StoryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("story-test", password="safe-test-password-2026")
        self.client.force_login(self.user)
        self.character = CharacterTemplate.objects.create(
            name="Лира", initial_friendship=25, initial_trust=-10,
            initial_romance=5, allow_user_relationship_override=False,
            owner=self.user,
        )

    def test_start_creates_separate_story_and_relationship_snapshot(self):
        response = self.client.post(reverse("stories:start", args=[self.character.pk]))
        story = RoleplaySession.objects.get()
        self.assertRedirects(response, story.get_absolute_url())
        self.assertEqual(story.character, self.character)
        self.assertEqual(story.initial_friendship_snapshot, 25)
        self.assertEqual(story.relationships.friendship, 25)
        self.assertEqual(story.relationships.trust, -10)
        self.assertFalse(story.allow_user_relationship_override_snapshot)
        self.assertEqual(story.content_mode, "SFW")

    @patch("stories.services.generate_reply")
    def test_authored_first_message_is_saved_once_without_api_call(self, generate):
        self.character.first_message = "*Открывает книгу.* Добро пожаловать."
        self.character.save()
        response = self.client.post(reverse("stories:start", args=[self.character.pk]))
        story = RoleplaySession.objects.get()
        self.assertRedirects(response, story.get_absolute_url())
        opening = story.messages.get()
        self.assertEqual(opening.role, "character")
        self.assertEqual(opening.content, "*Открывает книгу.* Добро пожаловать.")
        self.assertContains(self.client.get(story.get_absolute_url()), "<em>Открывает книгу.</em>", html=False)
        self.client.get(story.get_absolute_url())
        story.refresh_from_db()
        self.assertEqual(story.messages.count(), 1)
        self.assertEqual(build_messages(story)[1], {
            "role": "assistant", "content": opening.content,
        })
        generate.assert_not_called()

    def test_empty_first_message_and_second_story(self):
        empty_story = create_story(self.character, self.user)
        self.assertFalse(empty_story.messages.exists())
        self.character.first_message = "Привет, я Лира."
        self.character.save()
        first = create_story(self.character, self.user)
        second = create_story(self.character, self.user)
        self.assertEqual(first.messages.get().content, "Привет, я Лира.")
        self.assertEqual(second.messages.get().content, "Привет, я Лира.")
        self.assertFalse(empty_story.messages.exists())

    def test_editing_template_changes_only_future_first_messages(self):
        self.character.first_message = "Старое вступление"
        self.character.save()
        older = create_story(self.character, self.user)
        response = self.client.post(reverse("characters:edit", args=[self.character.pk]), {
            "name": self.character.name, "description": "", "personality": "",
            "canonical_rules": "", "first_message": "Новое вступление",
        })
        self.assertRedirects(response, self.character.get_absolute_url())
        self.character.refresh_from_db()
        newer = create_story(self.character, self.user)
        self.assertEqual(older.messages.get().content, "Старое вступление")
        self.assertEqual(newer.messages.get().content, "Новое вступление")
        older.opening_situation = "Отдельная исходная ситуация"
        older.save()
        prompt = build_messages(older)
        self.assertIn("Отдельная исходная ситуация", prompt[0]["content"])
        self.assertEqual(prompt[1]["content"], "Старое вступление")

    def test_get_request_does_not_create_story(self):
        response = self.client.get(reverse("stories:start", args=[self.character.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertEqual(RoleplaySession.objects.count(), 0)

    def test_card_edit_keeps_story_and_messages(self):
        story = create_story(self.character, self.user)
        message = Message.objects.create(story=story, role="user", content="Привет")
        self.client.post(reverse("characters:edit", args=[self.character.pk]), {
            "name": "Лира Вейл", "description": "Новое описание", "personality": "Осторожная"
        })
        story.refresh_from_db()
        self.assertEqual(story.character.name, "Лира Вейл")
        self.assertEqual(story.messages.get().pk, message.pk)
        self.assertEqual(story.initial_friendship_snapshot, 25)

    def test_two_stories_do_not_mix_messages_or_relationships(self):
        first = create_story(self.character, self.user)
        second = create_story(self.character, self.user)
        Message.objects.create(story=first, role="user", content="Только первая история")
        first.relationships.friendship = 80
        first.relationships.save()
        self.assertEqual(second.messages.count(), 0)
        self.assertEqual(second.relationships.friendship, 25)
        self.assertContains(self.client.get(first.get_absolute_url()), "Только первая история")
        self.assertNotContains(self.client.get(second.get_absolute_url()), "Только первая история")

    def test_relationship_values_are_limited_in_database(self):
        story = create_story(self.character, self.user)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                RelationshipState.objects.filter(story=story).update(trust=101)
        story.relationships.refresh_from_db()
        self.assertEqual(story.relationships.trust, -10)

    def test_deleting_story_does_not_delete_character(self):
        story = create_story(self.character, self.user)
        Message.objects.create(story=story, role="user", content="Тест")
        story.delete()
        self.assertTrue(CharacterTemplate.objects.filter(pk=self.character.pk).exists())
        self.assertFalse(Message.objects.exists())


class ChatTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("chat-test", password="safe-test-password-2026")
        self.client.force_login(self.user)
        self.character = CharacterTemplate.objects.create(
            name="Лира", description="Хранительница библиотеки", personality="Осторожная", owner=self.user,
        )
        self.story = create_story(self.character, self.user)

    def send(self, content="Я вернулась", key=None):
        return self.client.post(reverse("stories:send", args=[self.story.pk]), {
            "content": content,
            "request_key": str(key or uuid4()),
        })

    @patch("stories.services.generate_reply", return_value="Я рада тебя видеть.")
    def test_send_saves_both_messages_in_order(self, generate):
        response = self.send()
        self.assertRedirects(response, self.story.get_absolute_url())
        self.assertEqual(list(self.story.messages.values_list("role", flat=True)), ["user", "character"])
        self.assertEqual(list(self.story.messages.values_list("content", flat=True)), ["Я вернулась", "Я рада тебя видеть."])
        self.assertEqual(self.story.messages.first().status, "success")
        generate.assert_called_once()
        reopened = self.client.get(self.story.get_absolute_url())
        self.assertContains(reopened, "Я вернулась")
        self.assertContains(reopened, "Я рада тебя видеть.")

    @patch("stories.services.generate_reply", return_value="Ответ")
    def test_duplicate_submit_does_not_duplicate_messages_or_call(self, generate):
        key = uuid4()
        self.send(key=key)
        self.send(content="другой текст", key=key)
        self.assertEqual(self.story.messages.count(), 2)
        self.assertEqual(self.story.messages.first().content, "Я вернулась")
        generate.assert_called_once()

    @patch("stories.services.generate_reply")
    def test_error_keeps_user_message_and_retry_adds_only_reply(self, generate):
        generate.side_effect = [ReplyError("Сервис недоступен"), "Теперь я здесь."]
        self.send()
        user_message = self.story.messages.get()
        self.assertEqual(user_message.status, "error")
        page = self.client.get(self.story.get_absolute_url())
        self.assertContains(page, "Сервис недоступен")
        self.assertContains(page, "Повторить ответ")

        retry_url = reverse("stories:retry", args=[self.story.pk, user_message.pk])
        self.assertRedirects(self.client.post(retry_url), self.story.get_absolute_url())
        self.assertEqual(self.story.messages.count(), 2)
        user_message.refresh_from_db()
        self.assertEqual(user_message.status, "success")
        self.assertEqual(user_message.error_text, "")
        self.client.post(retry_url)
        self.assertEqual(self.story.messages.count(), 2)

    @patch("stories.services.generate_reply", return_value="Ответ")
    def test_invalid_message_does_not_call_provider(self, generate):
        response = self.send(content="   ")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.story.messages.count(), 0)
        generate.assert_not_called()

    def test_get_cannot_send_or_retry(self):
        self.assertEqual(self.client.get(reverse("stories:send", args=[self.story.pk])).status_code, 405)
        self.assertEqual(self.story.messages.count(), 0)

    def test_context_contains_only_this_story_in_order(self):
        Message.objects.create(story=self.story, role="user", content="Первая")
        Message.objects.create(story=self.story, role="character", content="Вторая")
        other = create_story(self.character, self.user)
        Message.objects.create(story=other, role="user", content="Чужая история")
        context = build_messages(self.story)
        self.assertEqual([item["role"] for item in context], ["system", "user", "assistant"])
        self.assertEqual([item["content"] for item in context[1:]], ["Первая", "Вторая"])
        self.assertIn("Хранительница библиотеки", context[0]["content"])
        self.assertNotIn("Чужая история", str(context))

    def test_sfw_and_user_role_instructions_are_sent(self):
        prompt = build_messages(self.story)[0]["content"]
        self.assertIn("Режим SFW", prompt)
        self.assertIn("реплики, действия или мысли персонажа пользователя", prompt)
        self.assertContains(self.client.get(self.story.get_absolute_url()), "SFW")
        help_page = self.client.get(reverse("help"))
        self.assertContains(help_page, "окончательное решение о сюжете принимаешь ты")


class StorySettingsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("settings-test", password="safe-test-password-2026")
        self.client.force_login(self.user)
        self.character = CharacterTemplate.objects.create(
            name="Лира", canonical_rules="Библиотека находится на севере.", owner=self.user,
        )
        self.story = create_story(self.character, self.user)

    def test_scene_and_author_canon_are_saved_for_one_story(self):
        other = create_story(self.character, self.user)
        url = reverse("stories:settings", args=[self.story.pk])
        response = self.client.post(url, {
            "scene_place": "Южная библиотека",
            "opening_situation": "Начался дождь",
            "world_rules": "Книги умеют говорить",
            "canon_override": "В этой истории библиотека на юге.",
        })
        self.assertRedirects(response, self.story.get_absolute_url())
        self.story.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual(self.story.scene_place, "Южная библиотека")
        self.assertEqual(other.scene_place, "")
        prompt = build_messages(self.story)[0]["content"]
        self.assertIn("Начался дождь", prompt)
        self.assertIn("Книги умеют говорить", prompt)
        self.assertIn("Исходный канон персонажа: Библиотека находится на севере", prompt)
        self.assertIn("Авторский канон: В этой истории библиотека на юге", prompt)
        self.assertIn("авторский канон этой истории важнее", prompt)
        self.assertNotIn("Южная библиотека", build_messages(other)[0]["content"])

    def test_cancel_does_not_change_scene(self):
        self.story.scene_place = "Старая башня"
        self.story.save()
        self.client.get(reverse("stories:settings", args=[self.story.pk]))
        self.story.refresh_from_db()
        self.assertEqual(self.story.scene_place, "Старая башня")

    def test_canon_can_be_added_to_own_character(self):
        response = self.client.post(reverse("characters:edit", args=[self.character.pk]), {
            "name": "Лира", "description": "", "personality": "",
            "canonical_rules": "Новая версия мира",
        })
        self.assertRedirects(response, self.character.get_absolute_url())
        self.character.refresh_from_db()
        self.assertEqual(self.character.canonical_rules, "Новая версия мира")


class MemoryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("memory-test", password="safe-test-password-2026")
        self.client.force_login(self.user)
        character = CharacterTemplate.objects.create(name="Лира", owner=self.user)
        self.story = create_story(character, self.user)
        self.other = create_story(character, self.user)

    def test_add_and_reopen_fact_in_correct_story(self):
        url = reverse("stories:memory", args=[self.story.pk])
        response = self.client.post(url, {"text": "Нашли карту", "include_in_context": "on"})
        self.assertRedirects(response, url)
        fact = MemoryFact.objects.get()
        self.assertEqual(fact.story, self.story)
        self.assertTrue(fact.include_in_context)
        self.assertContains(self.client.get(url), "Нашли карту")
        self.assertNotContains(self.client.get(reverse("stories:memory", args=[self.other.pk])), "Нашли карту")

    def test_empty_fact_does_not_save(self):
        response = self.client.post(reverse("stories:memory", args=[self.story.pk]), {"text": "   "})
        self.assertContains(response, "Обязательное поле")
        self.assertEqual(MemoryFact.objects.count(), 0)

    def test_only_selected_facts_enter_context(self):
        MemoryFact.objects.create(story=self.story, text="Важная карта", include_in_context=True)
        MemoryFact.objects.create(story=self.story, text="Личная заметка")
        MemoryFact.objects.create(story=self.other, text="Чужой факт", include_in_context=True)
        context = build_messages(self.story)[0]["content"]
        self.assertIn("Важная карта", context)
        self.assertNotIn("Личная заметка", context)
        self.assertNotIn("Чужой факт", context)

    def test_context_limits_long_fact_and_old_messages(self):
        MemoryFact.objects.create(story=self.story, text="ф" * 5000, include_in_context=True)
        for number in range(14):
            Message.objects.create(story=self.story, role="user", content=f"Реплика {number}")
        context = build_messages(self.story)
        self.assertEqual(len(context), 13)
        self.assertNotIn("Реплика 0", str(context))
        self.assertIn("Реплика 13", str(context))
        self.assertNotIn("ф" * 1001, context[0]["content"])

    def test_edit_then_delete_fact_without_touching_messages(self):
        fact = MemoryFact.objects.create(story=self.story, text="Старый факт", include_in_context=True)
        another = MemoryFact.objects.create(story=self.other, text="Другая история")
        message = Message.objects.create(story=self.story, role="user", content="Исходная реплика")
        edit_url = reverse("stories:edit_memory", args=[self.story.pk, fact.pk])
        self.assertRedirects(self.client.post(edit_url, {"text": "Новый факт"}), reverse("stories:memory", args=[self.story.pk]))
        fact.refresh_from_db()
        self.assertEqual(fact.text, "Новый факт")
        self.assertFalse(fact.include_in_context)
        self.assertNotIn("Старый факт", build_messages(self.story)[0]["content"])

        delete_url = reverse("stories:delete_memory", args=[self.story.pk, fact.pk])
        self.client.get(delete_url)
        self.assertTrue(MemoryFact.objects.filter(pk=fact.pk).exists())
        self.client.post(delete_url)
        self.assertFalse(MemoryFact.objects.filter(pk=fact.pk).exists())
        self.assertTrue(MemoryFact.objects.filter(pk=another.pk).exists())
        self.assertTrue(Message.objects.filter(pk=message.pk).exists())

    def test_cannot_edit_fact_from_another_story(self):
        fact = MemoryFact.objects.create(story=self.other, text="Не мой факт")
        url = reverse("stories:edit_memory", args=[self.story.pk, fact.pk])
        self.assertEqual(self.client.post(url, {"text": "Чужая правка"}).status_code, 404)
        fact.refresh_from_db()
        self.assertEqual(fact.text, "Не мой факт")


class RelationshipTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("relationship-test", password="safe-test-password-2026")
        self.client.force_login(self.user)
        self.character = CharacterTemplate.objects.create(name="Лира", initial_trust=-10, owner=self.user)
        self.story = create_story(self.character, self.user)

    def test_scales_show_three_named_values_and_range_positions(self):
        state = self.story.relationships
        state.trust = -100
        state.friendship = 0
        state.romance = 100
        state.save()
        self.assertEqual((state.trust_percent, state.friendship_percent, state.romance_percent), (0, 50, 100))
        page = self.client.get(self.story.get_absolute_url())
        self.assertContains(page, "Дружба / враждебность")
        self.assertContains(page, "--position:0%")
        self.assertContains(page, "--position:50%")
        self.assertContains(page, "--position:100%")
        self.assertContains(page, "scale-trust")
        self.assertContains(page, "scale-friendship")
        self.assertContains(page, "scale-romance")

    def test_manual_change_is_isolated_and_in_model_context(self):
        other = create_story(self.character, self.user)
        url = reverse("stories:relationships", args=[self.story.pk])
        self.assertRedirects(self.client.post(url, {
            "trust": 40, "friendship": -25, "romance": 12,
        }), self.story.get_absolute_url())
        self.story.relationships.refresh_from_db()
        other.relationships.refresh_from_db()
        self.assertEqual(self.story.relationships.trust, 40)
        self.assertEqual(other.relationships.trust, -10)
        self.assertIn("доверие 40", build_messages(self.story)[0]["content"])

    def test_out_of_range_value_is_rejected(self):
        response = self.client.post(reverse("stories:relationships", args=[self.story.pk]), {
            "trust": 101, "friendship": 0, "romance": 0,
        })
        self.assertEqual(response.status_code, 200)
        self.story.relationships.refresh_from_db()
        self.assertEqual(self.story.relationships.trust, -10)
        self.assertContains(response, "100")

    def test_author_lock_is_enforced_by_view(self):
        self.character.allow_user_relationship_override = False
        self.character.save()
        locked = create_story(self.character, self.user)
        url = reverse("stories:relationships", args=[locked.pk])
        page = self.client.get(url)
        self.assertContains(page, "Автор персонажа запретил")
        self.assertNotContains(page, "Сохранить отношения")
        response = self.client.post(url, {"trust": 80, "friendship": 80, "romance": 80})
        self.assertEqual(response.status_code, 403)
        locked.relationships.refresh_from_db()
        self.assertEqual(locked.relationships.trust, -10)

    def test_cancel_does_not_save_relationships(self):
        url = reverse("stories:relationships", args=[self.story.pk])
        self.client.get(url)
        self.story.relationships.refresh_from_db()
        self.assertEqual(self.story.relationships.trust, -10)


class StoryDeletionTests(TestCase):
    def test_confirmed_deletion_cascades_only_selected_story(self):
        user = get_user_model().objects.create_user("delete-test", password="safe-test-password-2026")
        self.client.force_login(user)
        character = CharacterTemplate.objects.create(name="Лира", owner=user)
        first = create_story(character, user)
        second = create_story(character, user)
        first_message = Message.objects.create(story=first, role="user", content="Исчезнет")
        first_fact = MemoryFact.objects.create(story=first, text="Исчезнет")
        first_warning = StoryWarning.objects.create(
            story=first, message=first_message, memory_fact=first_fact,
            rule_text="Тест", explanation="Тестовое расхождение",
        )
        second_message = Message.objects.create(story=second, role="user", content="Останется")
        second_fact = MemoryFact.objects.create(story=second, text="Останется")

        url = reverse("stories:delete_story", args=[first.pk])
        page = self.client.get(url)
        self.assertContains(page, "Удалить «")
        self.assertTrue(RoleplaySession.objects.filter(pk=first.pk).exists())
        self.assertRedirects(self.client.post(url), reverse("stories:index"))

        self.assertFalse(RoleplaySession.objects.filter(pk=first.pk).exists())
        self.assertFalse(Message.objects.filter(pk=first_message.pk).exists())
        self.assertFalse(MemoryFact.objects.filter(pk=first_fact.pk).exists())
        self.assertFalse(StoryWarning.objects.filter(pk=first_warning.pk).exists())
        self.assertFalse(RelationshipState.objects.filter(story_id=first.pk).exists())
        self.assertTrue(CharacterTemplate.objects.filter(pk=character.pk).exists())
        self.assertTrue(RoleplaySession.objects.filter(pk=second.pk).exists())
        self.assertTrue(Message.objects.filter(pk=second_message.pk).exists())
        self.assertTrue(MemoryFact.objects.filter(pk=second_fact.pk).exists())


class ConflictWarningTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("conflict-test", password="safe-test-password-2026")
        self.client.force_login(self.user)
        character = CharacterTemplate.objects.create(name="Лира", owner=self.user)
        self.story = create_story(character, self.user)
        self.url = reverse("stories:send", args=[self.story.pk])

    def send(self):
        return self.client.post(self.url, {"content": "Какой код?", "request_key": str(uuid4())})

    @patch("stories.services.generate_reply", return_value="Код двери: 5678. Попробуем открыть.")
    def test_explicit_conflict_shows_warning_and_keeps_answer(self, generate):
        fact = MemoryFact.objects.create(story=self.story, text="Код двери: 1234", include_in_context=True)
        self.send()
        answer = self.story.messages.get(role="character")
        warning = StoryWarning.objects.get(message=answer)
        self.assertEqual(warning.memory_fact, fact)
        self.assertContains(self.client.get(self.story.get_absolute_url()), "Возможное противоречие")
        self.assertContains(self.client.get(self.story.get_absolute_url()), "Код двери: 5678")
        fact.delete()
        warning.refresh_from_db()
        self.assertIsNone(warning.memory_fact)

    @patch("stories.services.generate_reply", return_value="Код двери: 1234. Входи.")
    def test_matching_explicit_fact_has_no_warning(self, generate):
        MemoryFact.objects.create(story=self.story, text="Код двери: 1234", include_in_context=True)
        self.send()
        self.assertFalse(StoryWarning.objects.exists())

    @patch("stories.services.generate_reply", return_value="Код двери: 5678.")
    def test_unselected_fact_has_no_warning(self, generate):
        MemoryFact.objects.create(story=self.story, text="Код двери: 1234", include_in_context=False)
        self.send()
        self.assertFalse(StoryWarning.objects.exists())

    @patch("stories.services.generate_reply", return_value="Цвет двери: синий.")
    def test_color_rule_is_supported(self, generate):
        MemoryFact.objects.create(story=self.story, text="Цвет двери: красный", include_in_context=True)
        self.send()
        self.assertEqual(StoryWarning.objects.count(), 1)
