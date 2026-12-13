# Проектируемая схема SQLite

**Актуализация 13.12.2026.** Реальная схема Django включает `CharacterTemplate.first_message` (`characters.0003`), `CharacterTemplate.owner` и `is_archived` (`characters.0004`), `CharacterTemplate.photo` (`characters.0005`), `RoleplaySession.owner` и `title` (`stories.0005`), `UserProfile` (`accounts.0001`), а также встроенные таблицы `auth_user` и `django_session`. Дочерние `Message`, `MemoryFact` и `RelationshipState` принадлежат конкретной истории; доступ к ним проверяется через её владельца. Старые пользовательские карточки и истории переданы явно выбранному аккаунту. Демонстрационные карточки сохраняют `owner_id = NULL` как общие.

Ниже приведена исходная проектная схема для базовых 45 историй. Не все перечисленные перспективные поля реализованы. Фактическое состояние определяется Django Models и применёнными миграциями; перспективные расширения появляются только в соответствующем релизе.

## characters

CharacterTemplate соответствует таблице characters. Карточка хранит авторский оригинал. Короткая форма — MVP; расширенные сведения и речь — Release 1. Изображение демо не означает требования загрузки аватара.

```text
id INTEGER PRIMARY KEY;
name TEXT NOT NULL;
description TEXT;
personality TEXT;
first_message TEXT; -- необязательное авторское вступление; не равно stories.opening_situation
photo TEXT; -- путь к необязательному файлу изображения в локальном хранилище; выдача через проверку владельца
biography TEXT;
motivation TEXT;
forbidden_actions TEXT;
speech_style TEXT;
speech_examples TEXT;
canonical_rules TEXT;
avatar_path TEXT;
source_kind TEXT NOT NULL DEFAULT local; -- local/demo
owner_id INTEGER NULL REFERENCES auth_user(id); -- владелец своей карточки; демо без владельца
is_archived BOOLEAN NOT NULL DEFAULT 0; -- мягкое удаление, истории сохраняются
initial_relationship_type TEXT NOT NULL DEFAULT strangers;
initial_relationship_custom_label TEXT;
initial_relationship_backstory TEXT;
initial_friendship INTEGER NOT NULL DEFAULT 0 CHECK(initial_friendship BETWEEN -100 AND 100);
initial_trust INTEGER NOT NULL DEFAULT 0 CHECK(initial_trust BETWEEN -100 AND 100);
initial_romance INTEGER NOT NULL DEFAULT 0 CHECK(initial_romance BETWEEN -100 AND 100);
allow_user_relationship_override INTEGER NOT NULL DEFAULT 1 CHECK(allow_user_relationship_override IN (0,1));
relationship_revision INTEGER NOT NULL DEFAULT 1
```

## stories

RoleplaySession соответствует таблице stories. Независимые истории. interaction_mode: обычный чат; личная сцена — Release 1, имитация звонка текстом — Release 2. content_mode в MVP SFW.

```text
id INTEGER PRIMARY KEY;
character_id INTEGER NOT NULL REFERENCES characters(id);
owner_id INTEGER NULL REFERENCES auth_user(id); -- владелец истории; старые записи назначаются явно
title TEXT NOT NULL DEFAULT ''; -- необязательное пользовательское название
scene_place TEXT;
opening_situation TEXT;
world_rules TEXT;
canon_override TEXT;
interaction_mode TEXT;
content_mode TEXT DEFAULT SFW;
initial_relationship_type TEXT;
initial_relationship_custom_label TEXT;
relationship_backstory_snapshot TEXT;
initial_friendship_snapshot INTEGER CHECK(initial_friendship_snapshot BETWEEN -100 AND 100);
initial_trust_snapshot INTEGER CHECK(initial_trust_snapshot BETWEEN -100 AND 100);
initial_romance_snapshot INTEGER CHECK(initial_romance_snapshot BETWEEN -100 AND 100);
allow_user_relationship_override_snapshot INTEGER NOT NULL CHECK(allow_user_relationship_override_snapshot IN (0,1));
relationship_revision_snapshot INTEGER;
created_at TEXT
```

## messages

Сообщения. Порядок: created_at, затем id. role: user/character. status: waiting/success/error. request_key группирует одну логическую отправку и повтор; отдельно различаются записи пользователя и персонажа, поэтому одна уникальность ключа для всех строк не задаётся.

При создании новой истории непустое `characters.first_message` один раз копируется в `messages.content` с `role=character` внутри той же транзакции. Старые истории не дополняются и не меняются при редактировании карточки.

```text
id INTEGER PRIMARY KEY;
story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE;
role TEXT;
content TEXT;
created_at TEXT;
status TEXT;
request_key TEXT
```

## memory_facts

MVP: ручной текст факта и явный выбор для контекста (0/1). Время/порядок — Release 1; разделение world/personal — Release 2. Неизвестные значения остаются NULL, не подменяются догадкой. Для личного воспоминания связь со знающим персонажем хранится в fact_knowledge; общий тип world сам по себе не даёт всем героям знание.

```text
id INTEGER PRIMARY KEY;
story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE;
text TEXT NOT NULL;
include_in_context INTEGER DEFAULT 0;
event_time TEXT;
event_order INTEGER;
location TEXT;
kind TEXT
```

## fact_knowledge

Release 2: кто знает факт. Ссылка не создаёт дополнительного ИИ-агента или аккаунт.

```text
fact_id INTEGER REFERENCES memory_facts(id) ON DELETE CASCADE;
character_id INTEGER REFERENCES characters(id);
PRIMARY KEY(fact_id, character_id)
```

## scene_participants

Release 1: ручные местоположения участников. character_id может отсутствовать для пользовательской личности.

```text
id INTEGER PRIMARY KEY;
story_id INTEGER REFERENCES stories(id) ON DELETE CASCADE;
character_id INTEGER REFERENCES characters(id);
display_name TEXT;
location TEXT
```

## relationship_state

MVP: текущие целочисленные значения с CHECK от -100 до +100. При создании истории они копируются из стартовых настроек автора. Ноль используется только для нейтрального шаблона. Четвёртая шкала настороженности не вводится.

```text
story_id INTEGER PRIMARY KEY REFERENCES stories(id) ON DELETE CASCADE;
trust INTEGER NOT NULL CHECK(trust BETWEEN -100 AND 100);
friendship INTEGER NOT NULL CHECK(friendship BETWEEN -100 AND 100);
romance INTEGER DEFAULT 0
```

## relationship_rules

Release 1: простые правила по персонажам. Сопоставление события ограничено явно поддержанными типами.

```text
id INTEGER PRIMARY KEY;
character_id INTEGER REFERENCES characters(id);
event_type TEXT;
trust_delta INTEGER DEFAULT 0;
friendship_delta INTEGER DEFAULT 0;
romance_delta INTEGER DEFAULT 0
```

## relationship_changes

Release 1: причина и фактическая разница. UI-поле deltas — представление трёх полей, а не дополнительная колонка SQLite.

```text
id INTEGER PRIMARY KEY;
story_id INTEGER REFERENCES stories(id) ON DELETE CASCADE;
rule_id INTEGER REFERENCES relationship_rules(id);
event_description TEXT;
trust_delta INTEGER;
friendship_delta INTEGER;
romance_delta INTEGER;
created_at TEXT
```

## warnings

MVP: ограниченное предупреждение. Release 1: источник и решение pending/accepted/dismissed. Более сложные проверки — Release 2. При удалении исходного факта ссылка становится NULL.

```text
id INTEGER PRIMARY KEY;
story_id INTEGER REFERENCES stories(id) ON DELETE CASCADE;
message_id INTEGER REFERENCES messages(id) ON DELETE CASCADE;
type TEXT;
explanation TEXT;
conflict_fact_id INTEGER REFERENCES memory_facts(id) ON DELETE SET NULL;
rule_text TEXT;
decision TEXT
```

## text_quality_findings

Release 2: повторы, пересказы и артефакты. Подключение/развитие языкового анализатора может продолжаться после Release 2. Не является обещанием идеальной грамматики.

```text
id INTEGER PRIMARY KEY;
message_id INTEGER REFERENCES messages(id) ON DELETE CASCADE;
kind TEXT;
excerpt TEXT;
suggestion TEXT;
user_decision TEXT
```

## feedback

Release 1: локальная запись обратной связи. Связи могут быть NULL для общего обращения; удаление истории удаляет принадлежащие ей записи. Внешняя доставка не заявлена.

```text
id INTEGER PRIMARY KEY;
story_id INTEGER REFERENCES stories(id) ON DELETE CASCADE;
message_id INTEGER REFERENCES messages(id) ON DELETE CASCADE;
text TEXT NOT NULL;
created_at TEXT
```

## Связи и целостность

`characters 1 → N stories`; `stories 1 → N messages / memory_facts / warnings / relationship_changes`; `stories 1 → 1 relationship_state`. В SQLite включается контроль внешних ключей. Выбранная история удаляется транзакционно с зависимыми данными; общая карточка героя и другие истории остаются. Ссылки и каскады следует проверять при реализации миграций.

Для кнопок и вычисляемых подписей отдельная колонка не нужна. Физические enum/CHECK, индексы и стратегия фиксации запросов уточняются в реализации без изменения пользовательского смысла. Текстовые поля формы, не объявленные обязательными, могут оставаться пустыми. Пароли хранятся во встроенной модели пользователя Django с её механизмом хеширования; собственной криптографии нет. Облачные таблицы не вводятся.


## Инициализация и обновление отношений

В одной транзакции создаются stories, снимок начальных отношений и relationship_state. Поле интерфейса allowUserRelationshipOverride соответствует characters.allow_user_relationship_override; сессия читает собственное allow_user_relationship_override_snapshot. Флажок «Запретить пользователю изменять начальные отношения» показывает обратное значение. Для запрета сохраняется 0.

Доступ к исходному шаблону проверяется по принадлежности. Сервис будущего Django-приложения проверяет снимок разрешения перед ручной записью, даже если запрос отправлен вне интерфейса. Отмена не вызывает сохранение. Ошибка валидации сохраняет введённые данные формы для исправления.

Редактирование шаблона повышает relationship_revision и влияет только на новые сессии. Существующие снимки и текущие значения остаются прежними. Это выбранное проектное правило. В Release 1 копия правил отношений также сохраняется для ветки; событие применяется к её состоянию независимо от ручного запрета. Поля причин содержат фактическую разницу после ограничения диапазона.

Начальный пресет MVP и вычисляемый текущий статус Release 2 хранятся и отображаются раздельно. Текущий статус вычисляется по нескольким шкалам и правилам персонажа. Приведённые определения являются проектной схемой, а не готовыми Django-моделями или миграциями.

