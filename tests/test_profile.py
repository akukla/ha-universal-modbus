import asyncio
import importlib.util
from pathlib import Path
import sys
import pytest

path = Path(__file__).parents[1]/"custom_components/universal_modbus/profiles/must.py"
spec = importlib.util.spec_from_file_location("must_profile", path)
must = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = must
spec.loader.exec_module(must)

def test_scaling_signed_and_addresses():
    result = must.decode([512,2301,2299,4000,65526,10,20,30,65535,1000,800])
    assert result["battery_voltage"] == 51.2
    assert result["control_current"] == -1
    assert result["inverter_power"] == -1
    assert result["load_power"] == 800

@pytest.mark.parametrize("words", [[], [0]*10, [0]*12, [-1]*11, [65536]*11, [True]*11])
def test_bad_response(words):
    with pytest.raises(ValueError): must.decode(words)

def test_one_group_no_writes():
    class Unit:
        calls = []
        async def read_holding_registers(self, address, count):
            self.calls.append((address,count))
            return [0]*count
    unit = Unit()
    assert len(asyncio.run(must.read_snapshot(unit))) == 11
    assert unit.calls == [(25205,11)]

def test_read_failure_propagates():
    class Unit:
        async def read_holding_registers(self, address, count): raise TimeoutError()
    with pytest.raises(TimeoutError): asyncio.run(must.read_snapshot(Unit()))

def test_no_write_calls_in_integration():
    import ast
    root=path.parents[1]
    for source in root.rglob("*.py"):
        for node in ast.walk(ast.parse(source.read_text())):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
                assert not node.func.attr.startswith("write_")
