# Требования SceneMind — лабораторная работа 5

Детализация 45 существующих User Stories по шаблону лабораторной работы 5. Источник: предоставленный файл **Подогова А.М. УЖЦ ПО.docx** (SHA-256 `a2f808d9a423bc1873f798770fad025cce661053d6ee5dcca7e986edf057dea4`), исходные Issues и согласованные пользователем уточнения. Дата фиксации: 01.12.2026.

Первый выпуск: локальное учебное приложение для одного пользователя; схема SQLite проектируется. Число историй по релизам сохранено: **MVP 22 / Alpha 14 / Beta 8 / Reserve 1**. Чекбоксы не означают выполненную реализацию.

- [Общие определения, роли и ограничения](shared.md)
- [Проектируемые таблицы SQLite](data-model.md)
- [Экспорты FigCraft](../prototype/README.md)
- [Расхождения и вопросы для последующей редакции](discrepancies.md)

Каждая спецификация содержит макеты, терминологию, цель, роли/права, путь, основной и альтернативный сценарий, таблицу элементов с обязательностью/значением по умолчанию/полем БД. Повторы вынесены в общие разделы со ссылками. В исходной Issue сохранены формулировка, релиз, реализация и прежние критерии, добавлен блок детализации. Документы — версия для обсуждения последующих правок, не программная реализация.

| ID | История / Issue | Релиз | Версионное описание |
| --- | --- | --- | --- |
| US-1.1 | [Каталог доступных персонажей](https://github.com/Nastoyika/SceneMind/issues/1) | MVP | [Спецификация](stories/US-1.1.md) |
| US-1.2 | [Создание персонажа через короткую форму](https://github.com/Nastoyika/SceneMind/issues/2) | MVP | [Спецификация](stories/US-1.2.md) |
| US-1.3 | [Расширенные параметры персонажа](https://github.com/Nastoyika/SceneMind/issues/3) | Альфа | [Спецификация](stories/US-1.3.md) |
| US-1.4 | [Манера речи и примеры реплик](https://github.com/Nastoyika/SceneMind/issues/4) | Альфа | [Спецификация](stories/US-1.4.md) |
| US-1.5 | [Место действия, исходная ситуация и правила мира](https://github.com/Nastoyika/SceneMind/issues/5) | MVP | [Спецификация](stories/US-1.5.md) |
| US-1.6 | [Приоритет авторского канона](https://github.com/Nastoyika/SceneMind/issues/6) | MVP | [Спецификация](stories/US-1.6.md) |
| US-1.7 | [Редактирование персонажа после начала сессии](https://github.com/Nastoyika/SceneMind/issues/7) | MVP | [Спецификация](stories/US-1.7.md) |
| US-1.8 | [Независимые истории с одним персонажем](https://github.com/Nastoyika/SceneMind/issues/8) | Альфа | [Спецификация](stories/US-1.8.md) |
| US-2.1 | [Текстовый ролевой чат с ИИ-персонажем](https://github.com/Nastoyika/SceneMind/issues/9) | MVP | [Спецификация](stories/US-2.1.md) |
| US-2.2 | [Хронологическая история сообщений](https://github.com/Nastoyika/SceneMind/issues/10) | MVP | [Спецификация](stories/US-2.2.md) |
| US-2.3 | [Продолжение сохранённого диалога](https://github.com/Nastoyika/SceneMind/issues/11) | MVP | [Спецификация](stories/US-2.3.md) |
| US-2.4 | [Режимы переписки и личной сцены](https://github.com/Nastoyika/SceneMind/issues/12) | Альфа | [Спецификация](stories/US-2.4.md) |
| US-2.5 | [Текстовая имитация телефонного разговора](https://github.com/Nastoyika/SceneMind/issues/13) | Бета | [Спецификация](stories/US-2.5.md) |
| US-2.6 | [Перегенерация ответа персонажа](https://github.com/Nastoyika/SceneMind/issues/14) | Альфа | [Спецификация](stories/US-2.6.md) |
| US-2.7 | [Редактирование последней пользовательской реплики](https://github.com/Nastoyika/SceneMind/issues/15) | Альфа | [Спецификация](stories/US-2.7.md) |
| US-2.8 | [Состояния генерации и безопасный повтор](https://github.com/Nastoyika/SceneMind/issues/16) | MVP | [Спецификация](stories/US-2.8.md) |
| US-3.1 | [Ручное добавление важных событий](https://github.com/Nastoyika/SceneMind/issues/17) | MVP | [Спецификация](stories/US-3.1.md) |
| US-3.2 | [Редактирование и удаление событий памяти](https://github.com/Nastoyika/SceneMind/issues/18) | MVP | [Спецификация](stories/US-3.2.md) |
| US-3.3 | [Сводка установленных фактов](https://github.com/Nastoyika/SceneMind/issues/19) | Альфа | [Спецификация](stories/US-3.3.md) |
| US-3.4 | [Время и порядок событий](https://github.com/Nastoyika/SceneMind/issues/20) | Альфа | [Спецификация](stories/US-3.4.md) |
| US-3.5 | [Текущие местоположения участников сцены](https://github.com/Nastoyika/SceneMind/issues/21) | Альфа | [Спецификация](stories/US-3.5.md) |
| US-3.6 | [Знания персонажей о конкретном факте](https://github.com/Nastoyika/SceneMind/issues/22) | Бета | [Спецификация](stories/US-3.6.md) |
| US-3.7 | [Факты мира и личные воспоминания](https://github.com/Nastoyika/SceneMind/issues/23) | Бета | [Спецификация](stories/US-3.7.md) |
| US-3.8 | [Сохранённые факты в контексте генерации](https://github.com/Nastoyika/SceneMind/issues/24) | MVP | [Спецификация](stories/US-3.8.md) |
| US-4.1 | [Отдельные показатели отношений](https://github.com/Nastoyika/SceneMind/issues/25) | MVP | [Спецификация](stories/US-4.1.md) |
| US-4.2 | [Диапазон и цветные градиенты шкал](https://github.com/Nastoyika/SceneMind/issues/26) | MVP | [Спецификация](stories/US-4.2.md) |
| US-4.3 | [Разные цветовые акценты шкал](https://github.com/Nastoyika/SceneMind/issues/27) | MVP | [Спецификация](stories/US-4.3.md) |
| US-4.4 | [Правила влияния событий на отношения](https://github.com/Nastoyika/SceneMind/issues/28) | Альфа | [Спецификация](stories/US-4.4.md) |
| US-4.5 | [Причина последнего изменения шкалы](https://github.com/Nastoyika/SceneMind/issues/29) | Альфа | [Спецификация](stories/US-4.5.md) |
| US-4.6 | [Текстовый статус отношений](https://github.com/Nastoyika/SceneMind/issues/30) | Бета | [Спецификация](stories/US-4.6.md) |
| US-4.7 | [Ручная коррекция значений отношений](https://github.com/Nastoyika/SceneMind/issues/31) | MVP | [Спецификация](stories/US-4.7.md) |
| US-5.1 | [Ограничение действий ИИ от имени пользователя](https://github.com/Nastoyika/SceneMind/issues/32) | MVP | [Спецификация](stories/US-5.1.md) |
| US-5.2 | [Базовые предупреждения о противоречиях](https://github.com/Nastoyika/SceneMind/issues/33) | MVP | [Спецификация](stories/US-5.2.md) |
| US-5.3 | [Объяснение предупреждения о конфликте](https://github.com/Nastoyika/SceneMind/issues/34) | Альфа | [Спецификация](stories/US-5.3.md) |
| US-5.4 | [Учёт доступных персонажу знаний](https://github.com/Nastoyika/SceneMind/issues/35) | Бета | [Спецификация](stories/US-5.4.md) |
| US-5.5 | [Проверка времени и местоположения](https://github.com/Nastoyika/SceneMind/issues/36) | Бета | [Спецификация](stories/US-5.5.md) |
| US-5.6 | [Снижение повторов в ответах](https://github.com/Nastoyika/SceneMind/issues/37) | Бета | [Спецификация](stories/US-5.6.md) |
| US-5.7 | [Принятие и отклонение предупреждений](https://github.com/Nastoyika/SceneMind/issues/38) | Альфа | [Спецификация](stories/US-5.7.md) |
| US-5.8 | [Повторная генерация после исправления конфликта](https://github.com/Nastoyika/SceneMind/issues/39) | Бета | [Спецификация](stories/US-5.8.md) |
| US-6.1 | [Режим SFW по умолчанию](https://github.com/Nastoyika/SceneMind/issues/40) | MVP | [Спецификация](stories/US-6.1.md) |
| US-6.2 | [Резерв: условия доступа к контенту для взрослых](https://github.com/Nastoyika/SceneMind/issues/41) | Резерв / отдельно | [Спецификация](stories/US-6.2.md) |
| US-6.3 | [Раздельное хранение персонажей и историй](https://github.com/Nastoyika/SceneMind/issues/42) | MVP | [Спецификация](stories/US-6.3.md) |
| US-6.4 | [Удаление истории и связанных данных](https://github.com/Nastoyika/SceneMind/issues/43) | MVP | [Спецификация](stories/US-6.4.md) |
| US-6.5 | [Пояснение ограничений автоматической проверки](https://github.com/Nastoyika/SceneMind/issues/44) | MVP | [Спецификация](stories/US-6.5.md) |
| US-6.6 | [Обратная связь об ошибках и ответах](https://github.com/Nastoyika/SceneMind/issues/45) | Альфа | [Спецификация](stories/US-6.6.md) |


## Уточнение системы отношений

[Авторские настройки, права, снимок сессии и границы релизов](relationships.md). Сохраняются 45 историй: 22 MVP, 14 Alpha, 8 Beta и 1 Reserve.
