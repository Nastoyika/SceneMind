"""Простая проверка только двух явно записанных фактов, без догадок о сюжете."""

import re


RULES = [
    ("Код двери", r"[0-9]{2,8}"),
    ("Цвет двери", r"[А-Яа-яЁё]+"),
]


def find_conflicts(story, reply):
    conflicts = []
    facts = story.memory_facts.filter(include_in_context=True).order_by("-updated_at", "-id")[:10]
    for fact in facts:
        for label, value_pattern in RULES:
            saved = re.fullmatch(rf"{label}:\s*({value_pattern})\s*", fact.text, flags=re.IGNORECASE)
            said = re.search(rf"\b{label}\s*:\s*({value_pattern})\b", reply, flags=re.IGNORECASE)
            if saved and said and saved.group(1).casefold() != said.group(1).casefold():
                conflicts.append((
                    fact,
                    fact.text,
                    f"В памяти: «{saved.group(1)}», в ответе: «{said.group(1)}». Проверь это расхождение.",
                ))
    return conflicts
