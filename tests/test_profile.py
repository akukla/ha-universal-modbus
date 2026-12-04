import asyncio
import importlib.util
import sys
from pathlib import Path

import pytest

path = Path(__file__).parents[1] / "custom_components/universal_modbus/profiles/must.py"
spec = importlib.util.spec_from_file_location("must_profile", path)
must = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = must
spec.loader.exec_module(must)


def test_scaling_signed_and_addresses():
    result = must.decode([512, 2301, 2299, 4000, 65526, 10, 20, 30, 65535, 1000, 800])
    assert result["battery_voltage"] == 51.2
    assert result["control_current"] == -1
    assert result["inverter_power"] == -1
    assert result["load_power"] == 800


@pytest.mark.parametrize(
    "words", [[], [0] * 10, [0] * 12, [-1] * 11, [65536] * 11, [True] * 11]
)
def test_bad_response(words):
    with pytest.raises(ValueError):
        must.decode(words)


def test_four_bounded_groups_no_writes():
    class Unit:
        def __init__(self):
            self.calls = []

        async def read_holding_registers(self, address, count):
            self.calls.append((address, count))
            return [0] * count

    unit = Unit()
    assert len(asyncio.run(must.read_snapshot(unit))) == 17
    assert unit.calls == [(25205, 11), (25273, 2), (15217, 2), (25245, 6)]


def test_read_failure_propagates():
    class Unit:
        async def read_holding_registers(self, address, count):
            raise TimeoutError()

    with pytest.raises(TimeoutError):
        asyncio.run(must.read_snapshot(Unit()))


def test_no_write_calls_in_integration():
    import ast

    root = path.parents[1]
    for source in root.rglob("*.py"):
        for node in ast.walk(ast.parse(source.read_text())):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                assert not node.func.attr.startswith("write_")


@pytest.mark.parametrize(
    "words,power,current",
    [
        ([500, 9], 500, 9),
        ([65036, 65527], -500, -9),
        ([0, 0], 0, 0),
        ([32768, 32767], -32768, 32767),
    ],
)
def test_battery_signed_watts_and_whole_amps(words, power, current):
    assert must.decode_battery(words) == {
        "battery_power": power,
        "battery_current": current,
    }


@pytest.mark.parametrize("words", [[], [0], [0, 0, 0], [-1, 0], [65536, 0], [True, 0]])
def test_invalid_battery_response(words):
    with pytest.raises(ValueError):
        must.decode_battery(words)


def test_second_group_failure_does_not_return_partial_snapshot():
    class Unit:
        async def read_holding_registers(self, address, count):
            if address == 25273:
                raise TimeoutError()
            return [500] * count

    with pytest.raises(TimeoutError):
        asyncio.run(must.read_snapshot(Unit()))


@pytest.mark.parametrize(
    "words, expected",
    [
        ([0, 0], 0.0),
        ([1, 2345], 1234.5),
        ([32768, 65535], 32774553.5),
        ([65535, 65535], 65541553.5),
    ],
)
def test_energy_counter_unsigned_and_upstream_high_low_scale(words, expected):
    assert must.decode_energy(words, must.PV_ENERGY_REGISTERS) == {
        "pv_energy_total": expected
    }


def test_adjacent_energy_counter_addresses_and_rollover():
    assert [r.address for r in must.INVERTER_ENERGY_REGISTERS] == [25245, 25247, 25249]
    assert must.decode_energy(
        [1, 9999, 3, 0, 4, 1], must.INVERTER_ENERGY_REGISTERS
    ) == {
        "battery_charge_energy_total": 1999.9,
        "battery_discharge_energy_total": 3000.0,
        "grid_import_energy_total": 4000.1,
    }
    before = must.decode_energy([1, 9999], must.PV_ENERGY_REGISTERS)["pv_energy_total"]
    after = must.decode_energy([2, 0], must.PV_ENERGY_REGISTERS)["pv_energy_total"]
    assert after - before == pytest.approx(0.1)


@pytest.mark.parametrize("words", [[], [1], [0, 0, 0], [-1, 0], [0, 65536], [False, 0]])
def test_invalid_energy_counter_response(words):
    with pytest.raises(ValueError):
        must.decode_energy(words, must.PV_ENERGY_REGISTERS)


def test_final_energy_group_failure_does_not_return_partial_snapshot():
    class Unit:
        async def read_holding_registers(self, address, count):
            if address == 25245:
                raise TimeoutError()
            return [0] * count

    with pytest.raises(TimeoutError):
        asyncio.run(must.read_snapshot(Unit()))
