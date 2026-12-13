# Проектируемая схема SQLite

**Актуализация 13.12.2026.** Поле `characters.first_message` добавлено миграцией `characters.0003` в локальный MVP. Ниже сохранена исходная проектная схема; это уточнение фиксирует реализованное расширение, не меняя исходные 45 историй.

Схема описывает будущую реализацию. В репозитории до этой работы не было кода или миграций; документация не является выполненной миграцией. Имена полей — единый словарь для всех 45 описаний. Расширенные таблицы/поля появляются только в релизе соответствующей истории.

## characters

CharacterTemplate соответствует таблице characters. Карточка хранит авторский оригинал. Короткая форма — MVP; расширенные сведения и речь — Alpha. Изображение демо не означает требования загрузки аватара.

```text
id INTEGER PRIMARY KEY;
name TEXT NOT NULL;
description TEXT;
personality TEXT;
first_message TEXT; -- необязательное авторское вступление; не равно stories.opening_situation
biography TEXT;
motivation TEXT;
forbidden_actions TEXT;
speech_style TEXT;
speech_examples TEXT;
canonical_rules TEXT;
avatar_path TEXT;
source_kind TEXT NOT NULL DEFAULT local; -- local/demo, принадлежность в локальном MVP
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

RoleplaySession соответствует таблице stories. Независимые истории. interaction_mode: обычный чат; личная сцена — Alpha, имитация звонка текстом — Beta. content_mode в MVP SFW.

```text
id INTEGER PRIMARY KEY;
character_id INTEGER NOT NULL REFERENCES characters(id);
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

MVP: ручной текст факта и явный выбор для контекста (0/1). Время/порядок — Alpha; разделение world/personal — Beta. Неизвестные значения остаются NULL, не подменяются догадкой. Для личного воспоминания связь со знающим персонажем хранится в fact_knowledge; общий тип world сам по себе не даёт всем героям знание.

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

Beta: кто знает факт. Ссылка не создаёт дополнительного ИИ-агента или аккаунт.

```text
fact_id INTEGER REFERENCES memory_facts(id) ON DELETE CASCADE;
character_id INTEGER REFERENCES characters(id);
PRIMARY KEY(fact_id, character_id)
```

## scene_participants

Alpha: ручные местоположения участников. character_id может отсутствовать для пользовательской личности.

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

Alpha: простые правила по персонажам. Сопоставление события ограничено явно поддержанными типами.

```text
id INTEGER PRIMARY KEY;
character_id INTEGER REFERENCES characters(id);
event_type TEXT;
trust_delta INTEGER DEFAULT 0;
friendship_delta INTEGER DEFAULT 0;
romance_delta INTEGER DEFAULT 0
```

## relationship_changes

Alpha: причина и фактическая разница. UI-поле deltas — представление трёх полей, а не дополнительная колонка SQLite.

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

MVP: ограниченное предупреждение. Alpha: источник и решение pending/accepted/dismissed. Более сложные проверки — Beta. При удалении исходного факта ссылка становится NULL.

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

Beta: повторы, пересказы и артефакты. Подключение/развитие языкового анализатора может продолжаться после Beta. Не является обещанием идеальной грамматики.

```text
id INTEGER PRIMARY KEY;
message_id INTEGER REFERENCES messages(id) ON DELETE CASCADE;
kind TEXT;
excerpt TEXT;
suggestion TEXT;
user_decision TEXT
```

## feedback

Alpha: локальная запись обратной связи. Связи могут быть NULL для общего обращения; удаление истории удаляет принадлежащие ей записи. Внешняя доставка не заявлена.

```text
id INTEGER PRIMARY KEY;
story_id INTEGER REFERENCES stories(id) ON DELETE CASCADE;
message_id INTEGER REFERENCES messages(id) ON DELETE CASCADE;
text TEXT NOT NULL;
created_at TEXT
```

## Связи и целостность

`characters 1 → N stories`; `stories 1 → N messages / memory_facts / warnings / relationship_changes`; `stories 1 → 1 relationship_state`. В SQLite включается контроль внешних ключей. Выбранная история удаляется транзакционно с зависимыми данными; общая карточка героя и другие истории остаются. Ссылки и каскады следует проверять при реализации миграций.

Для кнопок и вычисляемых подписей отдельная колонка не нужна. Физические enum/CHECK, индексы и стратегия фиксации запросов уточняются в реализации без изменения пользовательского смысла. Не вводятся произвольные максимальные длины полей, аккаунты, пароли или облачные таблицы. Текстовые поля формы, не объявленные обязательными, могут оставаться пустыми.


## Инициализация и обновление отношений

В одной транзакции создаются stories, снимок начальных отношений и relationship_state. Поле интерфейса allowUserRelationshipOverride соответствует characters.allow_user_relationship_override; сессия читает собственное allow_user_relationship_override_snapshot. Флажок «Запретить пользователю изменять начальные отношения» показывает обратное значение. Для запрета сохраняется 0.

Доступ к исходному шаблону проверяется по принадлежности. Сервис будущего Django-приложения проверяет снимок разрешения перед ручной записью, даже если запрос отправлен вне интерфейса. Отмена не вызывает сохранение. Ошибка валидации сохраняет введённые данные формы для исправления.

Редактирование шаблона повышает relationship_revision и влияет только на новые сессии. Существующие снимки и текущие значения остаются прежними. Это выбранное проектное правило. В Alpha копия правил отношений также сохраняется для ветки; событие применяется к её состоянию независимо от ручного запрета. Поля причин содержат фактическую разницу после ограничения диапазона.

Начальный пресет MVP и вычисляемый текущий статус Beta хранятся и отображаются раздельно. Текущий статус вычисляется по нескольким шкалам и правилам персонажа. Приведённые определения являются проектной схемой, а не готовыми Django-моделями или миграциями.
