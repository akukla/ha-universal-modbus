# Перевірка станом на 2026-12-03

## HA API

Перевірено вихідний код тега 2026.10.0:
https://raw.githubusercontent.com/home-assistant/core/2026.10.0/homeassistant/components/modbus/connection.py
та dev: https://github.com/home-assistant/core/blob/dev/homeassistant/components/modbus/connection.py

async_get_unit(hass, entry, params, unit_id) — синхронний callback попри async у назві.
Повертає ModbusUnit, сам реєструє release на unload. Не треба await чи самостійно close.
async_get_temporary_unit — async context manager для flow. Параметри рівні → shared connection;
конфлікт параметрів для одного endpoint → HomeAssistantError. Backend серіалізує запити.
Unit.read_holding_registers(address,count) повертає list[int], не pymodbus response.
YAML hub та сторонні клієнти не входять автоматично в цей пул.
https://contributors.home-assistant.io/core/internals/modbus/

modbus-connection досліджено commit 104b2e8340e507cc0767e95b34ff3398f838ef55.
https://github.com/home-assistant-libs/modbus-connection
Бібліотеку не vendored; runtime-залежність забезпечує HA modbus.

## MUST: код, ліцензія, сумісність

https://github.com/mukaschultze/ha-must-inverter
Досліджено master commit ae92a28350bb625e3733f98878657468be1d2c8c.
MIT, Samuel Schultze; повідомлення збережено у LICENSE та NOTICE.
Карта: mapper.py convert_partArr6, const.py Sensor; адреси 25205–25215,
int16, voltage/current ×0.1, power ×1. Адреси передаються прямо, без віднімання 1.
Це джерело відкритого коду з reverse engineering, не підтвердження виробника для Pro.
Upstream заявляє тестування PV18-3024 VPM/PV1800, а не кожної модифікації PV1800 Pro.

Upstream читає 25201–25279 одним FC03; наш MVP звужує це до 11 суміжних telemetry слів.
Групи не об'єднуємо через прогалини. У вихідному коді є попередження, що великі читання
контрольних діапазонів 20016–20100 / 10009–10100 спричиняли зупинку інвертора.
Ці діапазони, контрольні регістри й сканування виключені навіть для читання.

Manifest upstream: pymodbus>=3.10.0, aiofiles>=24.1.0; власний клієнт і власний lock,
read_holding_registers(..., device_id=...). Shared API не використовується.
https://github.com/mukaschultze/ha-must-inverter/releases — v0.2.3 має виправлення
breaking changes pymodbus 3.10. Це реальний можливий клас проблеми, але причина
поломки користувача НЕ встановлена. Потрібні фактичні Core/HACS/pymodbus версії та traceback.
Інші гіпотези: зайнятий порт, шлях/права USB, параметри лінії, прошивка, фізична шина.
Не слід вважати відсутність shared API самостійною причиною відмови після оновлення.

## Доступ до встановленого HA

У робочій папці немає конфігурації HA; команда ha та Python пакет homeassistant
на початку роботи відсутні. Облікові дані й живий HA не опитувались.
Тестовий пакет, якщо встановлений, не є версією HA користувача.

## Повторна локальна перевірка API — 2026-12-03

Встановлено реальний HA Core 2026.10.0 з PyPI у .venv-ha на Python 3.14.8.
Manifest modbus цього пакета фіксує pymodbus 3.13.1,
modbus-connection[tmodbus] 4.12.3 та tmodbus 0.6.2.
Callback async_get_unit та async context manager async_get_temporary_unit
повторно звірено з кодом тега; їхні реальні pool/release виконані в runtime тестах.
Backend transport підмінено, тому це не доказ серіалізації фізичних запитів.
Джерело API: https://github.com/home-assistant/core/blob/2026.10.0/homeassistant/components/modbus/connection.py
Результати та межі перевірок: docs/validation.md.

## Діагностика встановленого Must Inverter — 2026-12-03

Фактичний API HA: Core 2026.12.0; прочитаний manifest Must Inverter: 0.2.5.
Журнал HA: `Device registry field serial_number must be a string, got int`.
Встановлений `__init__.py` передає `self.data["InverterSerialNumber"]` у
DeviceInfo `serial_number` без приведення до str. Користувач повідомив, що до
сьогоднішнього оновлення це працювало. Встановлено конкретний блокер реєстрації
пристрою/сутностей; попередня гіпотеза pymodbus/shared API цим не підтверджена.
Після заміни наш bounded FC03 успішно отримав 11 значень на тому самому адаптері.
Software 2.16.81 / hardware 1.1.1 узято зі старого device registry; це не нове
читання ідентифікаційних регістрів і не офіційне підтвердження карти Pro.
