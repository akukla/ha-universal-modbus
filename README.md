# ha-universal-modbus

Локальний експериментальний read-only компонент Home Assistant для MUST PV1800 Pro.
11 сенсорів, FC03, один запит 25205–25215 за цикл (типово 30 с).
Карта походить із PV1800-сімейства ha-must-inverter; на конкретній прошивці Pro ще не перевірена.
Автовиявлення моделі немає. Не призначений для PH1100 чи PV19.

## Стан

Є Config Flow, shared Modbus transport HA, DataUpdateCoordinator, сенсори,
діагностика без шляху порту, обробка невдалого читання та локальні тести.
Жодних записів, сканування, TCP, climate або профілю теплового насоса у MVP немає.
Мінімальна ціль — HA Core 2026.10 з async_get_unit / async_get_temporary_unit.
Фактична версія HA користувача невідома; доступу до живого HA немає.

## Локальне встановлення (лише після окремого рішення користувача)

1. Зберегти резервну копію HA та записати версії Core, Must Inverter, параметри порту й помилки журналу.
2. Перевірити точну модель/прошивку та карту PV1800 Pro. Типові 19200 8N1, slave 4 — лише початкові значення форми.
3. Перед тестом звільнити порт від чинного Must Inverter / YAML Modbus / інших клієнтів.
   Shared API не координує їхні незалежні з'єднання. Тут чинна конфігурація не змінювалась.
4. Скопіювати ТІЛЬКИ custom_components/universal_modbus до каталогу конфігурації HA:
   <config>/custom_components/universal_modbus. Не копіювати весь репозиторій у custom_components.
5. Перезапустити HA; Settings → Devices & services → Add integration → Universal Modbus.
6. Указати стабільний /dev/serial/by-id/… шлях, реальні параметри лінії й slave ID.
   Config Flow виконує один read-only запит перевірки. Далі зіставити показники з дисплеєм.
7. Для відкату видалити цей config entry та компонент, перезапустити HA й повернути попередній спосіб доступу.

Профіль не переносить старі entity_id чи статистику автоматично. Старі сутності не видаляти
для міграції історії без окремого плану. Зміна шляху порту змінює ідентифікатор пристрою.
Невдале опитування робить усі сенсори unavailable; старе значення не видається за свіже.

## Одна RS485-шина

Один адаптер можливий за однакових baud/parity/data/stop/framing параметрів,
різних slave ID та сумісного електричного RS485 інтерфейсу обох пристроїв.
Кожен споживач має використовувати той самий shared API й однаковий стабільний шлях порту.
Шлях-аліас може створити друге з'єднання. Зміна unit_id у HA не змінює адресу в обладнанні.
Фізичну топологію, термінацію та ізоляцію слід звірити з посібниками виробників.

## Розробка

```sh
python3 -m venv .venv
.venv/bin/pip install pytest pytest-asyncio probatio modbus-connection
.venv/bin/python -m pytest -q
.venv/bin/python -m compileall -q custom_components
```

Повні інтеграційні тести потребують сумісної версії Home Assistant.
Див. docs/validation.md для фактично виконаних перевірок.

## Майбутні GitHub / HACS

Структура custom_components, manifest з версією, MIT license та hacs.json підготовлені.
GitHub remote, релізи й публікація не створювались. Перед HACS додати реальні documentation,
issue_tracker, codeowners, перевірки hassfest/HACS ;
не підставляти вигаданий URL або GitHub username. Публікаційна валідація ще не пройдена.

Дослідження та ліцензійне походження: [docs/research.md](docs/research.md).
План теплового насоса: [docs/hyperpower.md](docs/hyperpower.md).
