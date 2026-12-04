# Фактична перевірка — 2026-12-03

## Середовище й відтворюваність

- HA Core 2026.10.0, Python 3.14.8, pytest 9.2.0, pytest-asyncio 1.5.0.
- Реальні probatio 0.13.0, modbus-connection 4.12.3, tmodbus 0.6.2,
  pymodbus 3.13.1; версії Modbus узяті з manifest HA тега 2026.10.0.
- Python 3.14.8 встановлено через uv 0.12.23 у `.python/`, середовище — `.venv-ha/`.
  `.venv/` на користувацькому `/opt/python/3.15.2/bin/python3.15` слугує bootstrap для uv.
- Прямі версії — `requirements-ha-test.txt`, повний snapshot —
  `requirements-ha-test.lock.txt`. `.venv-ha` повторно створено з lock-файла,
  після чого повний набір тестів пройшов знову. uv pip check: 114 сумісних пакетів.
- Команди створення середовища наведено в README. Lock не містить hashes;
  це фіксація перевірених версій для Linux x86_64, не гарантія всіх платформ.

Python 3.15.2 працює, але встановлення HA 2026.10.0 на ньому не завершилось:
для orjson 3.11.9 немає використаного готового cp315 wheel; збірка вимагала
Rust 1.95, доступний Rust 1.91.1. Python не перезбирали, вимоги HA не обходили.
Первинний індекс pip і додатковий NVIDIA index мали DNS-помилки;
встановлення вдалося з явним `https://pypi.org/simple` без додаткового індексу.

## Тести

```sh
.venv-ha/bin/python -m pytest -q -rs --tb=short
.venv-ha/bin/python -m compileall -q custom_components tests
UV_CACHE_DIR=/tmp/ha-universal-modbus-uv .venv/bin/uv pip check --python .venv-ha/bin/python
```

Результат: **31 passed, 0 skipped**, 1 DeprecationWarning у коді HA
`http/server.py` (успадкування від aiohttp web.Application).
compileall, розбір усіх JSON та git diff --check успішні.

21 попередній тест: int16/scale/адреси, некоректні відповіді, один bounded FC03,
timeout propagation, відсутність write calls; coordinator recovery/лічильники,
diagnostics redaction, flow success/errors/duplicate/schema/release.
У цих тестах HA framework замінено явними doubles.

10 нових runtime тестів (`tests/ha`) використовують справжні HA framework класи:

- Flow manager: форма, success, duplicate без додаткового читання; timeout/OSError/
  ValueError з release тимчасового hold; конфлікт параметрів і flow на вже зайнятій
  shared connection для іншого unit.
- Setup через config entry manager і справжню sensor platform: 11 сенсорів,
  значення, entity registry, unavailable усіх сенсорів після невдалого refresh,
  recovery та reload зі збереженням entity IDs.
- Невдалий перший refresh → SETUP_RETRY, закриття невикористаного з'єднання;
  справжній retry callback на HA startup event → успішне завантаження.
- Два entries з unit 4 і 5 ділять один shared backend, створюють 22 сенсори;
  unload першого зберігає connection, останнього — закриває її один раз.
- Конфлікт baudrate другого entry → SETUP_ERROR, перший продовжує читання.
- Diagnostics із реальним coordinator не містить serial path/unique ID.

Межа mock: у runtime тестах підмінено конструктор
`homeassistant.components.modbus.connection.ModbusConnection`; unit-відповіді —
AsyncMock. Реальний shared pool, тимчасові holds і on-unload release виконуються.
Порт не відкривається; фізичний RTU, serial reconnect і lock/серіалізація справжнього
modbus-connection/tmodbus не перевіряються. HA працює з тимчасовою конфігурацією,
`skip_pip=True` забороняє автоматичне встановлення залежностей під час тестів.
HTTP server не запускається, живий HA не використовується.

У Codex sandbox навіть простий asyncio run_in_executor зависав, а multiprocessing
hassfest не міг bind службовий Unix socket. Фінальні runtime тести й hassfest
виконано поза sandbox; підміни цих механізмів для отримання зелених тестів немає.
Без HA `tests/ha` завершується помилкою імпорту, не skipped.

## Hassfest та manifest

Офіційний runner з архіву тега HA 2026.10.0 розпаковано в
`/tmp/ha-universal-modbus-core` (тимчасовий інструмент, не частина репозиторію).

```sh
cd /tmp/ha-universal-modbus-core
PATH=/home/alex/projects/dixi/ha-universal-modbus/.venv-ha/bin:$PATH \
  /home/alex/projects/dixi/ha-universal-modbus/.venv-ha/bin/python -m script.hassfest \
  --integration-path /home/alex/projects/dixi/ha-universal-modbus/custom_components/universal_modbus \
  --core-path /tmp/ha-universal-modbus-core
```

Перший завершений запуск: одна помилка — відсутній documentation URL.
Після надання користувачем реального репозиторію `akukla/ha-universal-modbus`
додано documentation, issue_tracker та codeowner @akukla, manifest відсортовано.
Повторний повний запуск для custom integration: **exit 0, Integrations: 1,
Invalid integrations: 0**, жодні plugins не пропущені. Прапорець `--requirements`
для розширеної перевірки всіх залежностей HA не використовувався.

Код і CI опубліковано в akukla/ha-universal-modbus (main).
Формальних релізів ще немає.
Мінімальна ціль 2026.10.0 у hacs.json відповідає перевіреному runtime і shared API.

## Публічні CI результати

GitHub Actions Validate run #1 для source commit dfda3f3:
обидві matrix jobs (HA 2026.10.0 / 2026.12.0) та hassfest — success.
https://github.com/akukla/ha-universal-modbus/actions/runs/47080827252

Додаткове локальне середовище `.venv-ha-current`:
Python 3.14.8, HA 2026.12.0, modbus-connection[tmodbus] 4.12.8,
tmodbus 1.1.0, pymodbus 3.13.1. Повний запуск: 31 passed, 0 skipped,
1 aiohttp DeprecationWarning. Версії у requirements-ha-current-test*.txt.

## Межі й приватні результати

HACS validation і формальні релізи не виконувались. Наявність hacs.json
не означає включення до каталогу HACS. Для HYPERPOWER перевіреної карти немає.
Апаратні показники потрібно зіставляти з дисплеєм та перевіряти знаки в різних
режимах; лабораторні mocks цього не доводять.

Деталі конкретного живого HA, резервних копій, конфігурації та міграції
зберігаються лише у виключеній з Git `.local/`. Не включати цей каталог
до публікаційних архівів. Авторизаційні дані не виводити в журнали чи чат.

## Перевірка панелі

Окрема панель створена штатним Lovelace WebSocket API за запитом користувача.
Read-back конфігурації збігся із збереженим варіантом; перевірено покриття
всіх 11 сенсорів Universal Modbus та доступність їхніх станів. Метадані
наявних панелей не змінились. Використано стандартні картки HA, без custom resources.
Візуальний рендер у браузері не перевірявся; тести Python повторно не запускались,
бо код інтеграції не змінено. Приватна конфігурація/звіт — тільки в `.local/`.

Опцію відображення напруги батареї display_precision=1 збережено через
entity registry API й підтверджено повторним читанням. Код і polling не змінено.

## Версія 0.1.1 — батарейна телеметрія

44 passed, 0 skipped на кожній із HA 2026.10.0 і 2026.12.0; 1 відомий aiohttp
DeprecationWarning у кожному запуску. Hassfest: 1 integration, 0 invalid;
compileall успішний. Додано прямі signed power/current із окремої групи 25273–25274.
Тести перевіряють обидва короткі запити, відсутність читань через прогалину,
масштаб W/A ×1, int16 межі/знак, відмову некоректних відповідей та атомарність:
помилка батарейної групи не публікує частковий snapshot; recovery повертає всі сенсори.
Setup/flow перевіряються на виклик set_message_spacing(1.0).
Diagnostics за відсутнього runtime_data (setup retry) повертає безпечні порожні
лічильники замість HTTP 500. Backend залишається mock у локальних runtime тестах.
Числові результати живої установки та транспортні журнали — тільки в `.local/`.

CI Validate run #2 для 0.1.1: обидва HA test jobs і hassfest — success.
https://github.com/akukla/ha-universal-modbus/actions/runs/47089543236
Фінальний приватний звіт встановлення — `.local/battery-upgrade-report.json`.

## 0.1.2 — консервативніша пауза

Пауза між запитами збільшена до 3 с через ModbusUnit.set_message_spacing;
адреси, counts і 30-секундний інтервал не розширювались. На кожній із версій
HA 2026.10/2026.12: 44 passed, 0 skipped, 1 відомий aiohttp warning.
Попередня коротка перевірка 0.1.1 не підтверджує довготривалу стабільність.
Окреме триваліше спостереження живих циклів зберігається приватно у
`.local/availability-observation-v012.json`; не змішувати його з результатами mocks.

CI Validate run #3 для 0.1.2: обидві HA matrix jobs та hassfest — success.
https://github.com/akukla/ha-universal-modbus/actions/runs/47090633210
Довше спостереження завершено; детальний результат і межі — у локальному
`.local/availability-observation-v012.json`. Шаблон картки додатково відрендерено
через HA API; перевірено стани сенсорів, візуальний браузерний рендер не перевірявся.

## 0.1.3 — Energy

57 passed, 0 skipped на кожній із HA 2026.10/2026.12; по одному відомому aiohttp
warning. Перевірено high/low unsigned kWh, великі слова понад int16, 0.1 kWh
rollover, неправильні відповіді, фінальну групу failure без часткового snapshot,
точні чотири FC03 запити без проміжних адрес. Runtime тести перевіряють чотири
Energy сутності з kWh/total_increasing та збереження перейменованого ID після reload.
Це не mock-тест перенесення SQL статистик: їхня безперервність перевіряється
окремо на фактичному HA API, приватний звіт — `.local/energy-final-verification.json`.

Перед міграцією збережено preferences, metadata та історичні рядки, створено backup.
Штатна Energy validation після відновлення entity IDs не має помилок; preferences
залишилися незмінними, перевірені старі рядки теж. Накопичену енергію з періоду
без опитування не можна достовірно розкласти по годинах без окремого джерела даних.
compileall, JSON parsing і ruff для зміненого коду успішні. Локальний тимчасовий
checkout hassfest із попереднього дня видалено середовищем; перевірка нового
manifest виконується офіційним CI job, не видавати старий запуск за новий.

CI Validate run #4 завершено успішно: обидва HA test jobs і офіційний hassfest.
https://github.com/akukla/ha-universal-modbus/actions/runs/47322377962
Нові statistics відновилися для всіх чотирьох лічильників; перевірено, що кожна
нова сума дорівнює попередній сумі плюс різниця cumulative станів.
Після reload entity IDs залишились тими самими; detailed observation приватна.
Preferences Energy та перевірені історичні рядки залишені без змін; recorder
purge/clear/update-statistics не викликались. Нові суми вручну не встановлювались.
