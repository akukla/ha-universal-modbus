# ha-universal-modbus

Локальний експериментальний read-only компонент Home Assistant для MUST PV1800 Pro.
17 сенсорів, FC03, чотири короткі запити за цикл (інтервал 30 с):
25205–25215 (11 слів), 25273–25274 (2 слова), 15217–15218 (2 слова),
25245–25250 (6 слів). Проміжні адреси не читаються.
Між запитами — щонайменше 3 с через per-unit pacing shared API HA.
Батарейні значення — прямі signed W/A; струм має крок 1 А за upstream картою.
Чотири прямі накопичувальні лічильники kWh (сонце, заряд/розряд батареї,
імпорт мережі) мають device_class energy / state_class total_increasing для Energy.
Карта походить із PV1800-сімейства ha-must-inverter. Сумісність конкретної
прошивки та правильність показників потрібно перевіряти на обладнанні.
Автовиявлення моделі немає. Не призначений для PH1100 чи PV19.

## Стан

Є Config Flow, shared Modbus transport HA, DataUpdateCoordinator, сенсори,
діагностика без шляху порту, обробка невдалого читання та локальні тести.
Жодних записів, сканування, TCP, climate або профілю теплового насоса у MVP немає.
Мінімальна ціль — HA Core 2026.10 з async_get_unit / async_get_temporary_unit.
Локальні runtime тести пройдено на HA 2026.10.0 і 2026.12.0.
Компонент експериментальний; тести з підміною транспорту не гарантують
апаратної сумісності кожної прошивки.

## Локальне встановлення (лише після окремого рішення користувача)

1. Зберегти резервну копію HA та записати версії Core, Must Inverter, параметри порту й помилки журналу.
2. Перевірити точну модель/прошивку та карту PV1800 Pro. Типові 19200 8N1, slave 4 — лише початкові значення форми.
3. Перед тестом звільнити порт від чинного Must Inverter / YAML Modbus / інших клієнтів.
   Shared API не координує їхні незалежні з'єднання. Тут чинна конфігурація не змінювалась.
4. Скопіювати ТІЛЬКИ custom_components/universal_modbus до каталогу конфігурації HA:
   <config>/custom_components/universal_modbus. Не копіювати весь репозиторій у custom_components.
5. Перезапустити HA; Settings → Devices & services → Add integration → Universal Modbus.
6. Указати стабільний /dev/serial/by-id/… шлях, реальні параметри лінії й slave ID.
   Config Flow перевіряє всі чотири групи read-only запитами. Далі зіставити показники з дисплеєм.
7. Для відкату видалити цей config entry та компонент, перезапустити HA й повернути попередній спосіб доступу.

Профіль не переносить старі entity_id чи статистику автоматично. Видалення старих сутностей потребує окремого рішення щодо історії
та резервної копії для відкату. Зміна шляху порту змінює ідентифікатор пристрою.
Невдале опитування робить усі сенсори unavailable; старе значення не видається за свіже.

## Одна RS485-шина

Один адаптер можливий за однакових baud/parity/data/stop/framing параметрів,
різних slave ID та сумісного електричного RS485 інтерфейсу обох пристроїв.
Кожен споживач має використовувати той самий shared API й однаковий стабільний шлях порту.
Шлях-аліас може створити друге з'єднання. Зміна unit_id у HA не змінює адресу в обладнанні.
Фізичну топологію, термінацію та ізоляцію слід звірити з посібниками виробників.

## Розробка

Повний локальний набір перевіряється на HA Core 2026.10.0 та 2026.12.0 / Python 3.14.8.
Python 3.15.2 придатний для bootstrap, але встановлення цільового HA на ньому
тут зупинилось на збірці orjson (потрібен Rust 1.95, доступний 1.91.1).
Перезбирати Python для цього не потрібно.

```sh
/opt/python/3.15.2/bin/python3.15 -m venv .venv
PIP_CONFIG_FILE=/dev/null PIP_EXTRA_INDEX_URL= .venv/bin/python -m pip install --index-url https://pypi.org/simple uv==0.12.23
UV_PYTHON_INSTALL_DIR="$PWD/.python" .venv/bin/uv python install 3.14.8 --no-bin
.venv/bin/uv venv --python .python/cpython-3.14.8-linux-x86_64-gnu/bin/python3.14 .venv-ha
.venv/bin/uv --no-config pip install --python .venv-ha/bin/python --index-url https://pypi.org/simple -r requirements-ha-test.lock.txt
.venv-ha/bin/python -m pytest -q -rs
.venv-ha/bin/python -m compileall -q custom_components tests
```

Команди Python installation вище — для Linux x86_64. Можна використати вже
встановлений Python 3.14.2+ замість uv. `requirements-ha-test.txt` задає прямі
версії; `requirements-ha-test.lock.txt` фіксує повний перевірений набір.
Для фактичної версії 2026.12.0 використано окрему `.venv-ha-current/`
та `requirements-ha-current-test.lock.txt` (прямі версії в
`requirements-ha-current-test.txt`); створення аналогічне, зі зміною назви venv і lock.
CI перевіряє обидві версії HA та hassfest.
Звичайні тести без HA: `python -m pytest --ignore=tests/ha -q -rs`;
без probatio/modbus-connection частина з них буде skipped.
`tests/ha` навмисно не пропускається за відсутності HA: повний запуск має
завершитись помилкою, щоб не створювати хибного враження runtime перевірки.

Тести HA використовують тимчасовий config directory і підмінений Modbus backend;
реальні flow manager, config entry lifecycle, coordinator та реєстри залишаються.
Вони не відкривають RS485 і не перевіряють блокування/серіалізацію справжнього backend.
У Codex sandbox тут зависає навіть asyncio executor; runtime тести виконувались
поза sandbox. Деталі та результат hassfest: docs/validation.md.

## Майбутні GitHub / HACS

Структура custom_components, manifest з версією, MIT license та hacs.json підготовлені.
Користувач надав [репозиторій](https://github.com/akukla/ha-universal-modbus):
його URL та issue_tracker додано до manifest, codeowner — @akukla.
Офіційний локальний hassfest HA 2026.10.0 пройдено. Додано CI для двох версій HA та hassfest. HACS validation і формальний
release process ще не завершені; наявність hacs.json не означає включення до HACS.
Дослідження та ліцензійне походження: [docs/research.md](docs/research.md).
План теплового насоса: [docs/hyperpower.md](docs/hyperpower.md).

## Відновлення Energy після міграції

Потужність W не замінює накопичену енергію kWh. Якщо Energy залишилась прив'язана
до видалених сутностей, спершу збережіть preferences і статистику, звірте ті самі
фізичні лічильники та їхній масштаб. За підтвердженого збігу можна повернути
новим сутностям попередні entity IDs через реєстр HA й продовжити наявні статистики.
Це окрема контрольована міграція, не автоматична поведінка компонента.
Не скидайте лічильники та не очищайте recorder для виправлення прив'язок.
Дані за час відсутності опитування не дають точного розподілу енергії по годинах.
