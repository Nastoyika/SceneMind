"""Один выбранный сервис ответов. Ключ остаётся только на сервере."""

import re

from django.conf import settings
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI


class ReplyError(Exception):
    """Ответ сервиса сейчас недоступен."""


LATIN_WORD = re.compile(r"\b[a-z]{3,}\b")


def unexpected_english_count(text):
    """Оцениваем случайные английские слова, не трогая имена и аббревиатуры."""
    return len(LATIN_WORD.findall(text))


def build_messages(story):
    character = story.character
    parts = [
        f"Ты — {character.name}, персонаж текстовой ролевой истории.",
        "Пиши ответ по-русски. Иностранный язык используй только для имён, установленных терминов "
        "или явно предусмотренных сюжетом реплик. Не вставляй случайные английские фразы.",
        "Отвечай от лица персонажа, сохраняя его характер. Персонаж может действовать, "
        "предлагать следующий шаг и менять обстановку, но не пиши реплики, действия или мысли "
        "персонажа пользователя за него и не решай, что он чувствует или делает дальше.",
        "Действия персонажа и краткое описание сцены выделяй одинарными звёздочками: "
        "*Персонаж поворачивается к двери.* Прямую речь оставляй без звёздочек.",
        "Продолжай события последовательно. Не повторяй уже выполненное действие и не выдавай "
        "непроверенные слова или предположения пользователя за подтверждённые факты. "
        "Если пользователь заявляет о событии, невозможном по канону, не признавай его свершившимся: "
        "персонаж может усомниться и проверить заявление. "
        "Если просьба не согласуется с характером, отношениями или правилами мира, "
        "персонаж может сомневаться, уточнять или предложить иной правдоподобный шаг. "
        "Необычные события допустимы, если они следуют из установленного канона.",
        "Режим SFW: без откровенного сексуального содержания. Это ограничение касается "
        "содержания сцены, а не отношений: персонаж может говорить холодно или враждебно.",
        f"Персонаж: {character.name}.",
    ]
    if character.description:
        parts.append(f"Описание: {character.description}")
    if character.personality:
        parts.append(f"Характер: {character.personality}")
    if character.canonical_rules:
        parts.append(f"Исходный канон персонажа: {character.canonical_rules}")
    if story.world_rules:
        parts.append(f"Правила мира: {story.world_rules}")
    if story.canon_override:
        parts.append(
            "Приоритет: авторский канон этой истории важнее противоречащих ему "
            "исходных сведений о персонаже. Соблюдай авторскую версию."
        )
        parts.append(f"Авторский канон: {story.canon_override}")
    if story.scene_place:
        parts.append(f"Место действия: {story.scene_place}")
    if story.opening_situation:
        parts.append(f"Начало истории: {story.opening_situation}")
    if story.relationship_backstory_snapshot:
        parts.append(f"Предыстория отношений: {story.relationship_backstory_snapshot}")
    relationship_names = dict(character.RELATIONSHIP_CHOICES)
    relationship_type = relationship_names.get(story.initial_relationship_type, "Незнакомцы")
    if story.initial_relationship_type == "other" and story.initial_relationship_custom_label:
        relationship_type = story.initial_relationship_custom_label
    parts.append(f"Начальный тип отношений: {relationship_type}.")
    parts.append(
        f"Текущие отношения (-100…+100): доверие {story.relationships.trust}, "
        f"дружба/враждебность {story.relationships.friendship}, "
        f"романтика {story.relationships.romance}. Учитывай каждую шкалу отдельно; "
        "привязанность не отменяет недоверие или вражду."
    )
    if story.relationships.friendship <= -80:
        parts.append(
            "Сейчас дружба почти отсутствует, враждебность очень сильная. В следующей "
            "реплике отвечай холодно, резко или с явным раздражением, сохраняя характер "
            "персонажа. Простое приветствие пользователя не делает персонажа приветливым: "
            "не встречай его улыбкой, не предлагай помощь без веской причины. "
            "Враждебность не обязывает нападать или нарушать правила мира."
        )
    elif story.relationships.friendship <= -40:
        parts.append(
            "Сейчас персонаж неприязненно относится к пользователю: говори сдержанно "
            "и недружелюбно, пока события истории не дадут причину смягчиться."
        )
    if story.relationships.trust <= -80:
        parts.append(
            "Персонаж почти не доверяет пользователю: не принимай его слова на веру "
            "и не раскрывай важные сведения без убедительной причины."
        )
    parts.append(
        "Текущее состояние отношений важнее прежнего тона диалога и стартового "
        "сообщения. Не меняй значения шкал самостоятельно."
    )

    facts = list(story.memory_facts.filter(include_in_context=True).order_by("-updated_at", "-id")[:10])
    if facts:
        parts.append("Выбранные факты памяти этой истории:")
        for fact in reversed(facts):
            parts.append(f"- {fact.text[:1000]}")

    prompt = "\n".join(parts)

    history = list(story.messages.filter(status__in=["waiting", "success"]).order_by("-id")[:12])
    messages = [{"role": "system", "content": prompt}]
    messages.extend(
        {"role": "assistant" if item.role == "character" else "user", "content": item.content[:1600]}
        for item in reversed(history)
    )
    return messages


def generate_reply(story):
    if settings.LLM_PROVIDER != "pawan" or not settings.PAWAN_API_KEY:
        raise ReplyError("Ключ сервиса ответов не настроен. Добавьте его в локальный .env.")
    client = OpenAI(
        api_key=settings.PAWAN_API_KEY,
        base_url=settings.LLM_BASE_URL,
        timeout=30.0,
        max_retries=1,
    )
    try:
        request = dict(
            model=settings.LLM_MODEL,
            messages=build_messages(story),
            temperature=0.7,
            max_tokens=450,
        )
        response = client.chat.completions.create(**request)
        content = response.choices[0].message.content
        if not isinstance(content, str) or not content.strip():
            raise ReplyError("Сервис вернул пустой ответ. Попробуйте ещё раз.")
        content = content.strip()
        if unexpected_english_count(content):
            revised = dict(request)
            revised["temperature"] = 0.5
            revised["messages"] = [
                *request["messages"],
                {"role": "assistant", "content": content},
                {"role": "system", "content": (
                    "Перепиши только что созданный ответ на естественном русском языке. "
                    "Сохрани характер, смысл, действия и установленный канон; не дописывай "
                    "новых событий и не управляй персонажем пользователя. Убери случайные "
                    "английские слова из обычной речи. Верни только исправленную реплику."
                )},
            ]
            try:
                retry = client.chat.completions.create(**revised)
                candidate = retry.choices[0].message.content
            except (APIStatusError, APIConnectionError, APITimeoutError,
                    AttributeError, IndexError, TypeError):
                candidate = None
            if isinstance(candidate, str) and candidate.strip():
                candidate = candidate.strip()
                if unexpected_english_count(candidate) < unexpected_english_count(content):
                    content = candidate
        return content
    except APIStatusError as exc:
        if exc.status_code in (401, 403):
            raise ReplyError("Сервис отклонил ключ или доступ к модели.") from exc
        raise ReplyError(f"Сервис временно недоступен (код {exc.status_code}). Попробуйте ещё раз.") from exc
    except (APIConnectionError, APITimeoutError) as exc:
        raise ReplyError("Не удалось связаться с сервисом. Попробуйте ещё раз.") from exc
    except (AttributeError, IndexError, TypeError) as exc:
        raise ReplyError("Сервис вернул неожиданный ответ. Попробуйте ещё раз.") from exc
