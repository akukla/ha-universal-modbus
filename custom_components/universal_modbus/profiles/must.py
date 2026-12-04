"""PV1800-family telemetry; upstream provenance in docs/research.md."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Register:
    key: str
    address: int
    scale: float
    unit: str
    device_class: str


TELEMETRY_REGISTERS = (
    Register("battery_voltage", 25205, 0.1, "V", "voltage"),
    Register("inverter_voltage", 25206, 0.1, "V", "voltage"),
    Register("grid_voltage", 25207, 0.1, "V", "voltage"),
    Register("bus_voltage", 25208, 0.1, "V", "voltage"),
    Register("control_current", 25209, 0.1, "A", "current"),
    Register("inverter_current", 25210, 0.1, "A", "current"),
    Register("grid_current", 25211, 0.1, "A", "current"),
    Register("load_current", 25212, 0.1, "A", "current"),
    Register("inverter_power", 25213, 1, "W", "power"),
    Register("grid_power", 25214, 1, "W", "power"),
    Register("load_power", 25215, 1, "W", "power"),
)
BATTERY_REGISTERS = (
    Register("battery_power", 25273, 1, "W", "power"),
    Register("battery_current", 25274, 1, "A", "current"),
)
PV_ENERGY_REGISTERS = (Register("pv_energy_total", 15217, 0.1, "kWh", "energy"),)
INVERTER_ENERGY_REGISTERS = (
    Register("battery_charge_energy_total", 25245, 0.1, "kWh", "energy"),
    Register("battery_discharge_energy_total", 25247, 0.1, "kWh", "energy"),
    Register("grid_import_energy_total", 25249, 0.1, "kWh", "energy"),
)
ENERGY_REGISTERS = PV_ENERGY_REGISTERS + INVERTER_ENERGY_REGISTERS
REGISTERS = TELEMETRY_REGISTERS + BATTERY_REGISTERS + ENERGY_REGISTERS
START = 25205
COUNT = 11
BATTERY_START = 25273
BATTERY_COUNT = 2


def _validate_words(words, count):
    if len(words) != count or any(
        type(word) is not int or not 0 <= word <= 65535 for word in words
    ):
        raise ValueError("Invalid Modbus register response")


def _decode_group(words, registers):
    _validate_words(words, len(registers))
    return {
        register.key: round(
            (word if word < 32768 else word - 65536) * register.scale, 3
        )
        for register, word in zip(registers, words, strict=True)
    }


def decode(words):
    return _decode_group(words, TELEMETRY_REGISTERS)


def decode_battery(words):
    # Same signed W/A values as upstream BattPower/BattCurrent; no AC estimate.
    return _decode_group(words, BATTERY_REGISTERS)


def decode_energy(words, registers):
    """Decode upstream's uint16 high(1000 kWh)/low(0.1 kWh) counters."""
    _validate_words(words, len(registers) * 2)
    return {
        register.key: (words[index * 2] * 10000 + words[index * 2 + 1]) / 10
        for index, register in enumerate(registers)
    }


async def read_snapshot(unit):
    # Four bounded FC03 reads. Never merge across unrequested address gaps.
    telemetry = decode(await unit.read_holding_registers(START, COUNT))
    battery = decode_battery(
        await unit.read_holding_registers(BATTERY_START, BATTERY_COUNT)
    )
    pv_energy = decode_energy(
        await unit.read_holding_registers(15217, 2), PV_ENERGY_REGISTERS
    )
    inverter_energy = decode_energy(
        await unit.read_holding_registers(25245, 6), INVERTER_ENERGY_REGISTERS
    )
    # Do not publish a partial snapshot if any group fails.
    return telemetry | battery | pv_energy | inverter_energy
