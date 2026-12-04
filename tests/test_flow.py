"""Flow and transport tests: real probatio/Modbus params, HA boundary doubles."""
import asyncio
import importlib.util
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from types import ModuleType

import pytest


@pytest.fixture
def flow_module(monkeypatch):
    pytest.importorskip('probatio')
    pytest.importorskip('modbus_connection')
    root=Path(__file__).parents[1]/'custom_components/universal_modbus'
    def module(name,**attrs):
        m=ModuleType(name); m.__dict__.update(attrs); monkeypatch.setitem(sys.modules,name,m); return m
    class HAError(Exception): pass
    class Abort(Exception): pass
    class Flow:
        def __init_subclass__(cls,**kwargs): pass
        async def async_set_unique_id(self,value): self.unique=value
        def _abort_if_unique_id_configured(self):
            if self.unique in self.existing: raise Abort()
        def async_create_entry(self,**kwargs): return {'type':'create_entry',**kwargs}
        def async_show_form(self,**kwargs): return {'type':'form',**kwargs}
    module('homeassistant');module('homeassistant.components')
    module('homeassistant.config_entries',ConfigFlow=Flow)
    module('homeassistant.exceptions',HomeAssistantError=HAError)
    calls=[]; status={'mode':'ok'}
    class Unit:
        def set_message_spacing(self, seconds):
            calls.append(('spacing', seconds))
        async def read_holding_registers(self,a,c):
            calls.append((a,c))
            if status['mode']=='timeout': raise TimeoutError()
            return [500]*c
    @asynccontextmanager
    async def temporary(hass,params,unit_id):
        if status['mode']=='conflict': raise HAError()
        calls.append(('acquire',params,unit_id))
        try: yield Unit()
        finally: calls.append('release')
    module('homeassistant.components.modbus',async_get_temporary_unit=temporary)
    package=module('flow_boundary');package.__path__=[str(root)]
    spec=importlib.util.spec_from_file_location('flow_boundary.config_flow',root/'config_flow.py')
    m=importlib.util.module_from_spec(spec);monkeypatch.setitem(sys.modules,spec.name,m);spec.loader.exec_module(m)
    flow=m.UniversalModbusConfigFlow();flow.hass=None;flow.existing=set()
    yield m,flow,calls,status,Abort
    for name in list(sys.modules):
        if name.startswith('flow_boundary.'): monkeypatch.delitem(sys.modules,name,raising=False)

DATA={'device':'/dev/serial/by-id/test','profile':'must_pv1800_pro','unit_id':4,
      'baudrate':19200,'bytesize':8,'parity':'N','stopbits':1,'scan_interval':30}

def test_success_validates_and_releases(flow_module):
    m,flow,calls,_,_=flow_module
    result=asyncio.run(flow.async_step_user(DATA))
    assert result['type']=='create_entry'
    assert calls[-1]=='release'
    assert (25205,11) in calls
    assert (25273,2) in calls
    assert (15217,2) in calls
    assert (25245,6) in calls
    assert ('spacing', 3.0) in calls
    assert calls[0][1].baudrate==19200
    assert calls[0][1].device==DATA['device']
    assert flow.unique==DATA['device']+':4'

@pytest.mark.parametrize('mode,error',[('timeout','cannot_connect'),('conflict','connection_conflict')])
def test_error_does_not_create_entry(flow_module,mode,error):
    _,flow,calls,status,_=flow_module;status['mode']=mode
    result=asyncio.run(flow.async_step_user(DATA))
    assert result['type']=='form'
    assert result['errors']=={'base':error}
    if mode=='timeout': assert calls[-1]=='release'

def test_duplicate_does_not_touch_bus(flow_module):
    _,flow,calls,_,Abort=flow_module
    flow.existing={DATA['device']+':4'}
    with pytest.raises(Abort): asyncio.run(flow.async_step_user(DATA))
    assert calls==[]

@pytest.mark.parametrize('field,value',[('unit_id',0),('unit_id',248),('scan_interval',1),('profile','hyperpower'),('parity','X')])
def test_invalid_input_schema(flow_module,field,value):
    m,*_=flow_module
    with pytest.raises(Exception): m.SCHEMA({**DATA,field:value})
