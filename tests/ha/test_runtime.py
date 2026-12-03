"""Exercise actual config entry, platform, coordinator and shared API lifecycle."""

from unittest.mock import call

from homeassistant.components.modbus.connection import DATA_MODBUS_CONNECTIONS
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er

from .conftest import make_entry


async def test_setup_recovery_reload_and_registry(hass, wire):
    entry = make_entry()
    await hass.config_entries.async_add(entry)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    states = hass.states.async_all("sensor")
    assert len(states) == 13
    battery = next(
        s
        for s in states
        if s.attributes.get("unit_of_measurement") == "V" and "battery" in s.entity_id
    )
    assert battery.state == "50.0"
    registry = er.async_get(hass)
    ids = {
        e.unique_id: e.entity_id
        for e in er.async_entries_for_config_entry(registry, entry.entry_id)
    }
    assert len(ids) == 13
    unit = wire[0].units[4]
    unit.set_message_spacing.assert_called_once_with(1.0)
    unit.read_holding_registers.assert_has_awaits([call(25205, 11), call(25273, 2)])
    unit.read_holding_registers.side_effect = TimeoutError
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert all(s.state == "unavailable" for s in hass.states.async_all("sensor"))
    unit.read_holding_registers.side_effect = lambda address, count: [500] * count
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(battery.entity_id).state == "50.0"
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    wire[0].close.assert_awaited_once()
    assert len(wire) == 2
    assert ids == {
        e.unique_id: e.entity_id
        for e in er.async_entries_for_config_entry(registry, entry.entry_id)
    }
    assert await hass.config_entries.async_unload(entry.entry_id)
    wire[1].close.assert_awaited_once()
    assert not hass.data[DATA_MODBUS_CONNECTIONS]


async def test_first_refresh_failure_releases_and_retry_succeeds(hass, wire):
    wire.error = TimeoutError
    entry = make_entry()
    await hass.config_entries.async_add(entry)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert not hass.states.async_all("sensor")
    assert not hass.data[DATA_MODBUS_CONNECTIONS]
    wire[0].close.assert_awaited_once()
    wire.error = None
    # Before startup HA retries on this event; exercise its registered callback.
    from homeassistant.const import EVENT_HOMEASSISTANT_STARTED

    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.state is ConfigEntryState.LOADED
    assert len(hass.states.async_all("sensor")) == 13
    assert len(wire) == 2


async def test_two_units_share_and_last_unload_closes(hass, wire):
    first, second = make_entry(), make_entry(unit_id=5)
    await hass.config_entries.async_add(first)
    await hass.config_entries.async_add(second)
    await hass.async_block_till_done()
    assert first.state is second.state is ConfigEntryState.LOADED
    assert len(wire) == 1
    assert set(wire[0].units) == {4, 5}
    assert len(hass.states.async_all("sensor")) == 26
    assert await hass.config_entries.async_unload(first.entry_id)
    wire[0].close.assert_not_awaited()
    assert len(hass.data[DATA_MODBUS_CONNECTIONS]) == 1
    assert await hass.config_entries.async_unload(second.entry_id)
    wire[0].close.assert_awaited_once()
    assert not hass.data[DATA_MODBUS_CONNECTIONS]


async def test_conflict_preserves_existing_connection(hass, wire):
    first, conflicting = make_entry(), make_entry(unit_id=5, baudrate=9600)
    await hass.config_entries.async_add(first)
    await hass.config_entries.async_add(conflicting)
    await hass.async_block_till_done()
    assert first.state is ConfigEntryState.LOADED
    assert conflicting.state is ConfigEntryState.SETUP_ERROR
    assert len(wire) == 1
    wire[0].close.assert_not_awaited()
    await first.runtime_data.async_refresh()
    assert first.runtime_data.last_update_success


async def test_diagnostics_redacts_identifiers(hass, wire):
    from custom_components.universal_modbus.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    entry = make_entry()
    await hass.config_entries.async_add(entry)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert entry.data["device"] not in str(result)
    assert entry.unique_id not in str(result)
    assert result["successful_polls"] == 1
    assert result["last_update_success"] is True


async def test_battery_group_failure_keeps_snapshot_unavailable_then_recovers(
    hass, wire
):
    entry = make_entry()
    await hass.config_entries.async_add(entry)
    previous = dict(entry.runtime_data.data)
    unit = wire[0].units[4]
    unit.set_message_spacing.assert_called_once_with(1.0)

    async def failed_battery_group(address, count):
        if address == 25273:
            raise TimeoutError()
        return [600] * count

    unit.read_holding_registers.side_effect = failed_battery_group
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert entry.runtime_data.data == previous
    assert not entry.runtime_data.last_update_success
    assert all(s.state == "unavailable" for s in hass.states.async_all("sensor"))
    unit.read_holding_registers.side_effect = lambda address, count: [600] * count
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert entry.runtime_data.last_update_success
    assert entry.runtime_data.data["battery_voltage"] == 60
    assert entry.runtime_data.data["battery_power"] == 600
    assert all(s.state != "unavailable" for s in hass.states.async_all("sensor"))
