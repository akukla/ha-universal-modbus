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

Метадані репозиторію перевірено read-only GitHub connector: public, owner akukla,
default branch main, size 0. Це ще не опублікована документація компонента.
Remote у локальному Git не додавали; код/релізи/CI не надсилали.
Мінімальна ціль 2026.10.0 у hacs.json відповідає перевіреному runtime і shared API.

## Залишилось

Підготовлено постійні локальні файли доступу `.local/ha-api-token` і `.local/ha-url`:
права файлів 600, каталогу 700; `git check-ignore` підтвердив виключення обох із Git.
На етапі створення їхній вміст не читали. Згодом користувач заповнив файли;
API-авторизацію підтверджено й виконано дозволену міграцію (див. нижче).

- HACS validation та формальні релізи ще не виконувались. CI додано під час публікації.
- HA, версію старого компонента, конкретну помилку і RTU settings з’ясовано через API.
  Для карти потрібні зіставлення з дисплеєм і перевірка знаків у різних режимах.
- Карта Pro не підтверджена для конкретної прошивки; потрібне джерело протоколу
  або контрольований read-only тест за окремим запитом.
- Живі setup та реальне опитування виконано (див. нижче); unplug/reconnect
  і спільна RS485 шина не перевірені. Для HYPERPOWER перевіреної карти немає.

## Фактичний HA Core 2026.12.0 та дозволена міграція

API підтвердив 2026.12.0, встановлений Must Inverter 0.2.5. Користувач явно
дозволив публікацію/встановлення та видалення старих MUST entities/devices.
За його словами, до сьогоднішнього оновлення інтеграція працювала.
Фактичний журнал показав відмову HA device registry: serial_number — int замість str.
Підтверджено це присвоєння у встановленому source upstream. Це блокер створення
сутностей; shared Modbus API не є встановленою причиною поломки.

На Python 3.14.8 створено `.venv-ha-current` із HA 2026.12.0,
modbus-connection[tmodbus] 4.12.8, tmodbus 1.1.0, pymodbus 3.13.1.
Повний набір: **31 passed, 0 skipped**, 1 той самий aiohttp DeprecationWarning.
Прямі залежності та повний lock — `requirements-ha-current-test*.txt`.

Свіжий backup 2026.12.0 завершився без failed agents/addons, включає HA і БД.
Збережено локальні чутливі snapshots у `.local/` без публікації.
File editor: 13 файлів встановлено і звірено; configuration check valid до й після
видалення. Штатний delete одного MUST entry прибрав 124 entities та 1 device;
перевірено 0 залишків. Старий source архівовано в migration_backups поза
custom_components. Не очищали recorder/statistics і не змінювали інші YAML hubs.
Після restart штатний flow успішно перевірив 11 регістрів і створив entry loaded;
11 нових сенсорів доступні. Перші значення та межі — docs/CONTEXT.md.
Ніяких Modbus write-викликів не додано й не виконано нашим компонентом.

Реальне опитування: до reload лічильник successful_polls збільшився 2 → 3,
failed_polls = 0; після штатного reload — 1 → 2, failed_polls = 0.
У всіх чотирьох samples 11 sensors, 0 unavailable/unknown. Reload повернув
require_restart=false. Нових записів universal_modbus у system_log немає.
Реєстр сутностей після reload збережено; фізичне відключення адаптера не робили.
