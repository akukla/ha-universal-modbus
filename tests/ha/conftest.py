"""Real HA runtime, temporary config, mocked wire boundary only.

Imports are mandatory: this suite must fail rather than silently skip without HA.
No serial client is instantiated and no live configuration is loaded.
"""

import asyncio
from types import MappingProxyType
from unittest.mock import AsyncMock, Mock

import pytest
from homeassistant import config_entries, loader
from homeassistant.components.modbus import connection
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry, entity_registry, frame

DATA = {
    "device": "/dev/serial/by-id/universal-modbus-test",
    "profile": "must_pv1800_pro",
    "unit_id": 4,
    "baudrate": 19200,
    "bytesize": 8,
    "parity": "N",
    "stopbits": 1,
    "scan_interval": 30,
}


@pytest.fixture
async def hass(tmp_path):
    hass = HomeAssistant(str(tmp_path))
    hass.config.skip_pip = True
    frame.async_setup(hass)
    loader.async_setup(hass)
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    await asyncio.wait_for(hass.config_entries.async_initialize(), 5)
    device_registry.async_setup(hass)
    await asyncio.wait_for(device_registry.async_load(hass), 5)
    await asyncio.wait_for(entity_registry.async_load(hass), 5)
    yield hass
    for entry in hass.config_entries.async_entries():
        if entry.state is config_entries.ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_stop(force=True)
    await hass.async_block_till_done()


@pytest.fixture
def wire(monkeypatch):
    """Replace backend construction; retain HA's actual shared pool/release."""

    class Connections(list):
        error = None

    connections = Connections()

    class Wire:
        def __init__(self, params):
            self.params = params
            self.units = {}
            self.close = AsyncMock()
            self.connected = True
            connections.append(self)

        def for_unit(self, unit_id):
            if unit_id not in self.units:
                unit = self.units[unit_id] = AsyncMock()
                unit.set_message_spacing = Mock()
                unit.read_holding_registers.side_effect = connections.error or (
                    lambda address, count: [500] * count
                )
            return self.units[unit_id]

    monkeypatch.setattr(connection, "ModbusConnection", Wire)
    return connections


def make_entry(**changes):
    data = {**DATA, **changes}
    return config_entries.ConfigEntry(
        domain="universal_modbus",
        title="MUST test",
        version=1,
        minor_version=1,
        source=config_entries.SOURCE_USER,
        data=data,
        options={},
        unique_id=f"{data['device']}:{data['unit_id']}",
        discovery_keys=MappingProxyType({}),
        subentries_data=None,
    )
