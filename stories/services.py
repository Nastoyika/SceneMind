from django.db import transaction

from .llm import ReplyError, generate_reply
from .checks import find_conflicts
from .models import Message, RelationshipState, RoleplaySession, StoryWarning


@transaction.atomic
def create_story(character, owner):
    """Копируем настройки героя: старые истории не меняются при правке карточки."""
    story = RoleplaySession.objects.create(
        character=character,
        owner=owner,
        initial_relationship_type=character.initial_relationship_type,
        initial_relationship_custom_label=character.initial_relationship_custom_label,
        relationship_backstory_snapshot=character.initial_relationship_backstory,
        initial_friendship_snapshot=character.initial_friendship,
        initial_trust_snapshot=character.initial_trust,
        initial_romance_snapshot=character.initial_romance,
        allow_user_relationship_override_snapshot=character.allow_user_relationship_override,
        relationship_revision_snapshot=character.relationship_revision,
    )
    RelationshipState.objects.create(
        story=story,
        friendship=character.initial_friendship,
        trust=character.initial_trust,
        romance=character.initial_romance,
    )
    if character.first_message.strip():
        Message.objects.create(
            story=story, role="character", content=character.first_message.strip(),
        )
    return story


def complete_reply(user_message):
    """Сохраняем ответ отдельно от реплики: сбой не стирает текст пользователя."""
    try:
        reply = generate_reply(user_message.story)
    except ReplyError as exc:
        Message.objects.filter(pk=user_message.pk).update(status="error", error_text=str(exc))
        return False

    with transaction.atomic():
        answer = Message.objects.create(story=user_message.story, role="character", content=reply)
        for fact, rule_text, explanation in find_conflicts(user_message.story, reply):
            StoryWarning.objects.create(
                story=user_message.story,
                message=answer,
                memory_fact=fact,
                rule_text=rule_text,
                explanation=explanation,
            )
        Message.objects.filter(pk=user_message.pk).update(status="success", error_text="")
    return True
