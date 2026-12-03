# Контекст, мотивація та план завершення

Оновлено 2026-12-03. Цей файл дає новому чату достатньо контексту для продовження.
Спершу прочитати AGENTS.md та README.md. Працювати з фактичним кодом і git status;
цей документ не замінює перевірку API, версій та обладнання.

## Мета користувача

Побудувати власну розширювану інтеграцію Home Assistant universal_modbus,
почавши з інвертора MUST PV1800 Pro, надалі додавши тепловий насос
Cooper&Hunter HYPERPOWER CH-HP15UIMPZM-H. У користувача один USB–RS485 RTU адаптер.
Бажання — використовувати різні Modbus-пристрої без додаткових апаратних вузлів,
які збільшують кількість точок відмови. Спільна шина допустима тільки після
підтвердження однакових serial параметрів, різних slave ID та електричної сумісності.

Чинна HACS Must Inverter перестала працювати після оновлення HA за повідомленням
користувача. Причину не встановлено. Мотивація власної інтеграції — контроль над
транспортом і профілями пристроїв; це не доказ, що чинну інтеграцію неможливо виправити.

## Домовленості й дозволи

Дозволено створювати/редагувати локальний репозиторій, документацію та локальні тести.
Користувач явно попросив перенести основну роботу до:
/home/alex/projects/dixi/ha-universal-modbus

Початковий репозиторій створено у каталозі outputs попереднього чату; при перенесенні
зберігається .git та історія. Старий каталог — початкова копія, не паралельна робоча гілка.
GitHub поки не потрібен; remote і публікація не створюються.
Живий HA, чинна конфігурація, USB-порт та обладнання не змінювались і не опитувались.
Записи в регістри, зміна slave ID, сканування та керування пристроями не дозволені
поточним обсягом. Будь-яке встановлення на живий HA потребує окремого запиту.

## Реалізовано

Перший коміт d0cc41a — Initial read-only MUST PV1800 Pro integration scaffold.
- custom_components/universal_modbus: manifest, Config Flow, transport,
  DataUpdateCoordinator, sensor platform, diagnostics, en/uk translations.
- Профіль MUST: FC03, одна група 25205–25215 включно (11 слів), 11 сенсорів:
  battery/inverter/grid/bus voltage; control/inverter/grid/load current;
  inverter/grid/load power. int16, V/A ×0.1, W ×1.
- Інтервал за замовчуванням 30 с, форма дозволяє 10–3600 с.
- Serial RTU, типові значення форми 19200 8N1, unit 4 — НЕ фактичні виміряні
  налаштування обладнання користувача.
- Config Flow виконує read-only перевірку тимчасовим unit, відсікає дубль port+unit,
  обробляє timeout і конфлікт параметрів shared connection.
- Координатор повертає цілісний snapshot; помилка опитування → unavailable через HA base.
- Diagnostics повертає лише профіль/інтервал/результат/лічильники, без serial path.
- README з ручним встановленням і відкатом, .gitignore, MIT LICENSE/NOTICE,
  hacs.json і pyproject.toml. GitHub/HACS validation поки НЕ пройдено.

## Архітектурні рішення та мотивація

Транспорт отримуємо через homeassistant.components.modbus.async_get_unit;
цей callback викликається БЕЗ await. Для flow — async_get_temporary_unit як async context.
HA володіє connection та release на unload. Окремого pymodbus client немає.
Рівні параметри endpoint дозволяють sharing та серіалізацію запитів між споживачами API.
Незалежний старий Must Inverter або YAML hub не стає частиною пулу автоматично.
Перед апаратним тестом порт має бути звільнений від інших власників за окремим рішенням.

Карту тримаємо окремо від HA: прості функції decode/read_snapshot тестуються без HA.
Поки лише один профіль, без YAML parser чи універсального редактора — спершу довести
повний вертикальний сценарій на MUST, потім узагальнювати під другий перевірений пристрій.
Малий суміжний telemetry блок обраний замість читання всіх регістрів upstream.
Upstream описує випадки зупинки інвертора при великих читаннях контрольних діапазонів;
не читати 20016–20100 / 10009–10100, не сканувати і не об'єднувати групи через них.
Навіть read-only не означає, що довільне читання безпечне для кожної прошивки.

Ідентичність зараз port path + unit ID. Використовувати стабільний /dev/serial/by-id.
Аліаси одного порту можуть породити різні endpoint. Зміна шляху змінить unique ID;
апаратний serial number поки не читається. Історія та entity_id старої інтеграції
не мігрують автоматично; не обіцяти їх збереження без окремого плану.

## Джерела та рівень довіри

Докладно: docs/research.md.
- Shared API перевірено в коді HA тега 2026.10.0 і dev.
- Приклад Config Flow sofar у 2026.10 використовує probatio; поточний flow теж probatio.
- MUST upstream: https://github.com/mukaschultze/ha-must-inverter
  commit ae92a28350bb625e3733f98878657468be1d2c8c, MIT Samuel Schultze.
  Джерела карти: mapper.py convert_partArr6 і const.py. Upstream тестував
  PV18-3024 VPM/PV1800, це не гарантія саме Pro та його firmware.
- modbus-connection: https://github.com/home-assistant-libs/modbus-connection
  commit 104b2e8340e507cc0767e95b34ff3398f838ef55.
- Upstream release v0.2.3 виправляв pymodbus 3.10 breaking changes. Це гіпотеза
  для діагностики, не встановлена причина відмови користувача.
- Для HYPERPOWER точна карта відсутня. Див. docs/hyperpower.md.

## Що реально перевірено

21 тест пройшов, 0 skipped, Python 3.13.12 / pytest 9.0.2:
декодування, неправильні відповіді, bounded group, timeout propagation,
відсутність write calls, coordinator recovery, diagnostics redaction,
flow success/errors/duplicate/validation/release.
Flow використовував реальні probatio 0.13.0 та ModbusSerialParams з upstream source.
HA framework замінений явними doubles — це НЕ перевірка runtime HA.
compileall і JSON parsing успішні. Деталі: docs/validation.md.

Повний HA 2026.10.0 встановити не вдалося: Requires-Python >=3.14.2,
доступний Python 3.13.12. Не обходити це через ignore-requires-python.
Для повного тесту потрібен Python 3.14.2+ або dev container.
Фактичні версії HA Core та HACS-інтеграції користувача невідомі.

Тести початково запускались з батьківської папки попереднього чату:
PYTHONPATH=work/test-deps:work/research/modbus-connection/src python3 -m pytest -q outputs/ha-universal-modbus/tests
Ці research/dependency папки не входять до нового репозиторію. У новому checkout
створити власне ізольоване середовище й встановити test dependencies з pyproject.
Без probatio/modbus-connection flow tests пропускаються; завжди повідомляти skipped.

## План із критеріями завершення

### 1. Відтворюване середовище та перевірка коду

Створити Python 3.14.2+ середовище / контейнер для HA 2026.10 або фактичної версії
користувача; зафіксувати сумісні test dependencies і команду повного запуску.
Перевірити актуальні API та manifest, не покладатися лише на попередні нотатки.
Додати повні HA тести flow/setup/first-refresh failure/unload/retry/entity registry,
sensor unavailable/recovery та diagnostics. Перевірити shared connection lifecycle,
два різні unit, конфлікти serial параметрів і звільнення останнього споживача.
Критерій: runtime HA tests без пропусків; hassfest; ясний minimum Core version.

### 2. Діагностика чинної поломки й перевірка Pro

Потрібно отримати від користувача Core version, версію встановленої Must Inverter,
traceback, повне позначення/firmware PV1800 Pro, відомі налаштування RTU.
Це можна збирати до будь-якого втручання. Не просити секрети або повний secrets.yaml.
Знайти точний протокол Pro / зіставити документовані адреси, signedness і scale.
Критерій: гіпотези розділені, карта підтверджена джерелом або контрольованим тестом,
чинна поломка не приписана shared API без доказів.

### 3. Контрольований MUST read-only тест — тільки за окремим запитом

Резервна копія, план звільнення порту/відкату; не видаляти старі сутності та статистику.
Спершу один запит telemetry, зіставити значення з дисплеєм. Потім стабільне опитування,
відключення/повернення адаптера, перезапуск HA, unload/reload, відсутність другого клієнта.
Критерій: підтверджені значення й знаки, немає записів/побічних ефектів,
коректне unavailable/recovery; результати записані з firmware/версіями.

### 4. HYPERPOWER без вигаданих регістрів

Отримати protocol саме CH-HP15UIMPZM-H, controller/firmware, BMS pinout,
RTU settings і можливість різних slave ID. Не використовувати карту ECOPOWER без -H.
Якщо є спільний режим із MUST, додати read-only profile з page/source attribution,
fixtures, sentinel handling та консервативними polling groups. Спершу окремий тест,
потім спільна шина. Якщо параметри несумісні — чесно повідомити обмеження одного адаптера.
Критерій: документований і апаратно перевірений другий профіль, без climate/writes.

### 5. Підготовка до публікації — коли попросить користувач

Додати реальні repository URLs/codeowners, HACS/hassfest CI, version/release process,
уточнити підтримані firmware, локальну інсталяцію/відкат і міграцію історії.
Перевірити ліцензії та відсутність секретів. Потім за запитом створити GitHub remote
і опублікувати. До цього етапу жодної автоматичної публікації.

## Найближча дія для нового чату

Перевір git status/log і прочитай docs; потім організуй сумісне середовище HA
та повні інтеграційні тести. Паралельно потрібні версія HA й traceback від користувача,
але їх відсутність не заважає локальним виправленням та тестам.
Не починай з підключення до живого HA або широкого читання регістрів.
