"""Coordinator boundary tests with explicit HA test doubles, not HA runtime tests."""
import asyncio
import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest


@pytest.fixture
def modules(monkeypatch):
    root = Path(__file__).parents[1]/'custom_components/universal_modbus'
    def module(name, **attrs):
        m=ModuleType(name); m.__dict__.update(attrs); monkeypatch.setitem(sys.modules,name,m); return m
    class Base:
        def __init__(self,*args,**kwargs): self.settings=kwargs
    class UpdateFailed(Exception): pass
    class ModbusError(Exception): pass
    module('homeassistant'); module('homeassistant.helpers')
    module('homeassistant.helpers.update_coordinator',DataUpdateCoordinator=Base,UpdateFailed=UpdateFailed)
    module('modbus_connection', ModbusError=ModbusError)
    package=module('boundary'); package.__path__=[str(root)]
    def load(name):
        spec=importlib.util.spec_from_file_location('boundary.'+name,root/(name+'.py'))
        m=importlib.util.module_from_spec(spec); monkeypatch.setitem(sys.modules,spec.name,m);spec.loader.exec_module(m);return m
    coordinator=load('coordinator')
    yield coordinator,load,UpdateFailed
    for name in list(sys.modules):
        if name.startswith('boundary.'): monkeypatch.delitem(sys.modules,name,raising=False)

def test_failure_recovery_and_atomic_snapshot(modules):
    coordinator,_,UpdateFailed=modules
    class Unit:
        fail=False
        async def read_holding_registers(self,a,c):
            if self.fail: raise TimeoutError()
            return [500]*c
    unit=Unit(); entry=SimpleNamespace(data={'scan_interval':30})
    c=coordinator.UniversalCoordinator(None,entry,unit)
    first=asyncio.run(c._async_update_data())
    assert first['battery_voltage']==50
    unit.fail=True
    with pytest.raises(UpdateFailed): asyncio.run(c._async_update_data())
    unit.fail=False
    assert asyncio.run(c._async_update_data())==first
    assert (c.successful_polls,c.failed_polls)==(2,1)
    assert c.settings['update_interval'].total_seconds()==30

def test_diagnostics_omit_connection_and_errors(modules):
    _,load,_=modules
    diagnostics=load('diagnostics')
    entry=SimpleNamespace(data={'profile':'must_pv1800_pro','scan_interval':30,'device':'SECRET','unit_id':4},
        runtime_data=SimpleNamespace(last_update_success=False,successful_polls=2,failed_polls=1,data={}))
    result=asyncio.run(diagnostics.async_get_config_entry_diagnostics(None,entry))
    assert 'SECRET' not in str(result)
    assert 'unit_id' not in result
    assert result['failed_polls']==1


def test_diagnostics_during_setup_retry_without_runtime_data(modules):
    _, load, _ = modules
    diagnostics = load('diagnostics')
    entry = SimpleNamespace(data={'profile': 'must_pv1800_pro', 'scan_interval': 30})
    result = asyncio.run(diagnostics.async_get_config_entry_diagnostics(None, entry))
    assert result['last_update_success'] is False
    assert result['sensor_count'] == 0
    assert result['successful_polls'] == result['failed_polls'] == 0
