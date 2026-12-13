# Требования SceneMind — лабораторная работа 5

Исходная детализация 45 User Stories подготовлена по шаблону лабораторной работы 5. Источник базовой редакции: **Подогова А.М. УЖЦ ПО.docx** (SHA-256 `a2f808d9a423bc1873f798770fad025cce661053d6ee5dcca7e986edf057dea4`), Issues #1–45 и уточнения на 01.12.2026. **Новая согласованная редакция от 13.12.2026** добавляет пять историй US-7.1–US-7.5 об аккаунтах, приватности, собственных персонажах и названиях чатов. Исходные формулировки и релизы первых 45 историй сохранены.

Теперь MVP — локальное учебное Django-приложение с несколькими аккаунтами и раздельными личными данными. Итого **50 историй: MVP 27 / Release 1 14 / Release 2 8 / Reserve 1**. Предварительная оценка MVP-историй выросла с 87 до **111 часов**; с 8 часами общих работ план составляет **119 часов**. S1–S6 остаются исходным календарным планом для первых 22 MVP-историй; пять новых задач находятся в Backlog без ретроспективного назначения в прошедший спринт. Для них предложена дополнительная итерация S7 после проверки зависимостей.

[Единая карта 50 историй](../prototype/story-mapping-50.png) показывает 45 исходных требований и отдельную строку для пяти дополнений MVP. Это план релизов, а не утверждение о готовности всех функций.

- [Общие определения, роли и ограничения](shared.md)
- [Проектируемые таблицы SQLite](data-model.md)
- [Экспорты FigCraft](../prototype/README.md)
- [Расхождения и вопросы для последующей редакции](discrepancies.md)

Исходные спецификации содержат макеты, терминологию, цель, роли и права, сценарии и элементы интерфейса. Новые спецификации US-7.1–US-7.5 фиксируют согласованное расширение. Реализованность каждой функции проверяется по Django-коду и тестам; чекбоксы исходных Issues сами по себе не подтверждают выполнение.

| ID | История / Issue | Релиз | Версионное описание |
| --- | --- | --- | --- |
| US-1.1 | [Каталог доступных персонажей](https://github.com/Nastoyika/SceneMind/issues/1) | MVP | [Спецификация](stories/US-1.1.md) |
| US-1.2 | [Создание персонажа через короткую форму](https://github.com/Nastoyika/SceneMind/issues/2) | MVP | [Спецификация](stories/US-1.2.md) |
| US-1.3 | [Расширенные параметры персонажа](https://github.com/Nastoyika/SceneMind/issues/3) | Release 1 | [Спецификация](stories/US-1.3.md) |
| US-1.4 | [Манера речи и примеры реплик](https://github.com/Nastoyika/SceneMind/issues/4) | Release 1 | [Спецификация](stories/US-1.4.md) |
| US-1.5 | [Место действия, исходная ситуация и правила мира](https://github.com/Nastoyika/SceneMind/issues/5) | MVP | [Спецификация](stories/US-1.5.md) |
| US-1.6 | [Приоритет авторского канона](https://github.com/Nastoyika/SceneMind/issues/6) | MVP | [Спецификация](stories/US-1.6.md) |
| US-1.7 | [Редактирование персонажа после начала сессии](https://github.com/Nastoyika/SceneMind/issues/7) | MVP | [Спецификация](stories/US-1.7.md) |
| US-1.8 | [Независимые истории с одним персонажем](https://github.com/Nastoyika/SceneMind/issues/8) | Release 1 | [Спецификация](stories/US-1.8.md) |
| US-2.1 | [Текстовый ролевой чат с ИИ-персонажем](https://github.com/Nastoyika/SceneMind/issues/9) | MVP | [Спецификация](stories/US-2.1.md) |
| US-2.2 | [Хронологическая история сообщений](https://github.com/Nastoyika/SceneMind/issues/10) | MVP | [Спецификация](stories/US-2.2.md) |
| US-2.3 | [Продолжение сохранённого диалога](https://github.com/Nastoyika/SceneMind/issues/11) | MVP | [Спецификация](stories/US-2.3.md) |
| US-2.4 | [Режимы переписки и личной сцены](https://github.com/Nastoyika/SceneMind/issues/12) | Release 1 | [Спецификация](stories/US-2.4.md) |
| US-2.5 | [Текстовая имитация телефонного разговора](https://github.com/Nastoyika/SceneMind/issues/13) | Release 2 | [Спецификация](stories/US-2.5.md) |
| US-2.6 | [Перегенерация ответа персонажа](https://github.com/Nastoyika/SceneMind/issues/14) | Release 1 | [Спецификация](stories/US-2.6.md) |
| US-2.7 | [Редактирование последней пользовательской реплики](https://github.com/Nastoyika/SceneMind/issues/15) | Release 1 | [Спецификация](stories/US-2.7.md) |
| US-2.8 | [Состояния генерации и безопасный повтор](https://github.com/Nastoyika/SceneMind/issues/16) | MVP | [Спецификация](stories/US-2.8.md) |
| US-3.1 | [Ручное добавление важных событий](https://github.com/Nastoyika/SceneMind/issues/17) | MVP | [Спецификация](stories/US-3.1.md) |
| US-3.2 | [Редактирование и удаление событий памяти](https://github.com/Nastoyika/SceneMind/issues/18) | MVP | [Спецификация](stories/US-3.2.md) |
| US-3.3 | [Сводка установленных фактов](https://github.com/Nastoyika/SceneMind/issues/19) | Release 1 | [Спецификация](stories/US-3.3.md) |
| US-3.4 | [Время и порядок событий](https://github.com/Nastoyika/SceneMind/issues/20) | Release 1 | [Спецификация](stories/US-3.4.md) |
| US-3.5 | [Текущие местоположения участников сцены](https://github.com/Nastoyika/SceneMind/issues/21) | Release 1 | [Спецификация](stories/US-3.5.md) |
| US-3.6 | [Знания персонажей о конкретном факте](https://github.com/Nastoyika/SceneMind/issues/22) | Release 2 | [Спецификация](stories/US-3.6.md) |
| US-3.7 | [Факты мира и личные воспоминания](https://github.com/Nastoyika/SceneMind/issues/23) | Release 2 | [Спецификация](stories/US-3.7.md) |
| US-3.8 | [Сохранённые факты в контексте генерации](https://github.com/Nastoyika/SceneMind/issues/24) | MVP | [Спецификация](stories/US-3.8.md) |
| US-4.1 | [Отдельные показатели отношений](https://github.com/Nastoyika/SceneMind/issues/25) | MVP | [Спецификация](stories/US-4.1.md) |
| US-4.2 | [Диапазон и цветные градиенты шкал](https://github.com/Nastoyika/SceneMind/issues/26) | MVP | [Спецификация](stories/US-4.2.md) |
| US-4.3 | [Разные цветовые акценты шкал](https://github.com/Nastoyika/SceneMind/issues/27) | MVP | [Спецификация](stories/US-4.3.md) |
| US-4.4 | [Правила влияния событий на отношения](https://github.com/Nastoyika/SceneMind/issues/28) | Release 1 | [Спецификация](stories/US-4.4.md) |
| US-4.5 | [Причина последнего изменения шкалы](https://github.com/Nastoyika/SceneMind/issues/29) | Release 1 | [Спецификация](stories/US-4.5.md) |
| US-4.6 | [Текстовый статус отношений](https://github.com/Nastoyika/SceneMind/issues/30) | Release 2 | [Спецификация](stories/US-4.6.md) |
| US-4.7 | [Ручная коррекция значений отношений](https://github.com/Nastoyika/SceneMind/issues/31) | MVP | [Спецификация](stories/US-4.7.md) |
| US-5.1 | [Ограничение действий ИИ от имени пользователя](https://github.com/Nastoyika/SceneMind/issues/32) | MVP | [Спецификация](stories/US-5.1.md) |
| US-5.2 | [Базовые предупреждения о противоречиях](https://github.com/Nastoyika/SceneMind/issues/33) | MVP | [Спецификация](stories/US-5.2.md) |
| US-5.3 | [Объяснение предупреждения о конфликте](https://github.com/Nastoyika/SceneMind/issues/34) | Release 1 | [Спецификация](stories/US-5.3.md) |
| US-5.4 | [Учёт доступных персонажу знаний](https://github.com/Nastoyika/SceneMind/issues/35) | Release 2 | [Спецификация](stories/US-5.4.md) |
| US-5.5 | [Проверка времени и местоположения](https://github.com/Nastoyika/SceneMind/issues/36) | Release 2 | [Спецификация](stories/US-5.5.md) |
| US-5.6 | [Снижение повторов в ответах](https://github.com/Nastoyika/SceneMind/issues/37) | Release 2 | [Спецификация](stories/US-5.6.md) |
| US-5.7 | [Принятие и отклонение предупреждений](https://github.com/Nastoyika/SceneMind/issues/38) | Release 1 | [Спецификация](stories/US-5.7.md) |
| US-5.8 | [Повторная генерация после исправления конфликта](https://github.com/Nastoyika/SceneMind/issues/39) | Release 2 | [Спецификация](stories/US-5.8.md) |
| US-6.1 | [Режим SFW по умолчанию](https://github.com/Nastoyika/SceneMind/issues/40) | MVP | [Спецификация](stories/US-6.1.md) |
| US-6.2 | [Резерв: условия доступа к контенту для взрослых](https://github.com/Nastoyika/SceneMind/issues/41) | Резерв / отдельно | [Спецификация](stories/US-6.2.md) |
| US-6.3 | [Раздельное хранение персонажей и историй](https://github.com/Nastoyika/SceneMind/issues/42) | MVP | [Спецификация](stories/US-6.3.md) |
| US-6.4 | [Удаление истории и связанных данных](https://github.com/Nastoyika/SceneMind/issues/43) | MVP | [Спецификация](stories/US-6.4.md) |
| US-6.5 | [Пояснение ограничений автоматической проверки](https://github.com/Nastoyika/SceneMind/issues/44) | MVP | [Спецификация](stories/US-6.5.md) |
| US-6.6 | [Обратная связь об ошибках и ответах](https://github.com/Nastoyika/SceneMind/issues/45) | Release 1 | [Спецификация](stories/US-6.6.md) |
| US-7.1 | [Регистрация, вход и выход](https://github.com/Nastoyika/SceneMind/issues/46) | MVP | [Спецификация](stories/US-7.1.md) |
| US-7.2 | [Личный профиль аккаунта](https://github.com/Nastoyika/SceneMind/issues/47) | MVP | [Спецификация](stories/US-7.2.md) |
| US-7.3 | [Мои персонажи и безопасное удаление карточки](https://github.com/Nastoyika/SceneMind/issues/48) | MVP | [Спецификация](stories/US-7.3.md) |
| US-7.4 | [Разграничение доступа к личным данным](https://github.com/Nastoyika/SceneMind/issues/49) | MVP | [Спецификация](stories/US-7.4.md) |
| US-7.5 | [Названия сохранённых историй](https://github.com/Nastoyika/SceneMind/issues/50) | MVP | [Спецификация](stories/US-7.5.md) |


## Уточнение системы отношений

[Авторские настройки, права, снимок сессии и границы релизов](relationships.md). Исходный набор из 45 историй сохранён как базовая редакция; актуальный набор содержит 50 историй.

