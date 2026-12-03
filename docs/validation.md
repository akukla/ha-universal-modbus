# Фактична перевірка — 2026-12-03

## Виконано

- Python 3.13.12, pytest 9.0.2.
- 21 тест пройшов, 0 skipped: декодування int16/масштабів і адрес,
  пошкоджені/короткі/довгі відповіді, один bounded FC03, timeout propagation,
  відсутність write-викликів, coordinator failure/recovery/лічильники,
  відсутність ідентифікаторів у діагностиці, Config Flow success/timeout/conflict,
  release тимчасового unit, duplicate до звернення до шини, валідація параметрів.
- Flow: реальний probatio 0.13.0 і ModbusSerialParams із дослідженого вихідного коду.
- HA ConfigFlow, coordinator base та контекст підключення замінені явними тестовими
  doubles; це НЕ тести виконання Home Assistant і НЕ доказ міжінтеграційного sharing.
- compileall Python та розбір JSON.

Команда у створеному робочому середовищі (з батьківської папки):

```sh
PYTHONPATH=work/test-deps:work/research/modbus-connection/src python3 -m pytest -q outputs/ha-universal-modbus/tests
python3 -m compileall -q outputs/ha-universal-modbus/custom_components
```

У чистому клоні встановити test extras / залежності з README. Без probatio та
modbus-connection flow tests явно пропускаються — перевіряти кількість skipped.

## Не виконано

Повний runtime HA 2026.10.0: pip відхилив встановлення, оскільки потрібен
Python >=3.14.2, тут 3.13.12. Додатковий індекс залежностей також повертав DNS-помилки.
Не обходили Python requirement. Потрібне окреме середовище Python 3.14.2+ або HA dev container.
Не пройдені hassfest/HACS, реальне завантаження flow/сенсорів у HA, setup/unload/retry
з HA framework, апаратний RTU тест, unplug/reconnect, кілька unit на одній шині.

## Наступна контрольована перевірка

1. HA dev instance відповідної версії: додавання/помилки/дубль/видалення/reload,
   реєстр сутностей, unavailable та retry, diagnostics; hassfest і HACS.
2. Уточнити Core, версію встановленого Must Inverter, traceback, firmware PV1800 Pro.
3. Лише за окремим запитом користувача — звільнити порт і тестувати read-only
   на реальному MUST, зіставити напругу/струми/знаки потужності з дисплеєм.
4. Тепловий насос — тільки після отримання точної карти й перевірки сумісності лінії.
