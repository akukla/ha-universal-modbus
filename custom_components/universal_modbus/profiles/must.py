"""PV1800-family telemetry; upstream provenance in docs/research.md."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Register:
    key: str
    address: int
    scale: float
    unit: str
    device_class: str

REGISTERS = (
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
START = 25205
COUNT = 11

def decode(words):
    if len(words) != COUNT or any(type(w) is not int or not 0 <= w <= 65535 for w in words):
        raise ValueError("Invalid Modbus register response")
    return {r.key: round((words[r.address-START] if words[r.address-START] < 32768
                         else words[r.address-START]-65536)*r.scale, 3)
            for r in REGISTERS}

async def read_snapshot(unit):
    # FC03, one bounded contiguous telemetry read. No gap merging or scanning.
    return decode(await unit.read_holding_registers(START, COUNT))
