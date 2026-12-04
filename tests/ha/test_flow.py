"""Config flow through HA's real flow manager and shared temporary holds."""

from unittest.mock import call

import pytest
from homeassistant.components.modbus.connection import DATA_MODBUS_CONNECTIONS
from homeassistant.config_entries import SOURCE_USER

from .conftest import DATA, make_entry


async def test_flow_success_and_duplicate_without_read(hass, wire):
    form = await hass.config_entries.flow.async_init(
        "universal_modbus", context={"source": SOURCE_USER}
    )
    assert form["type"] == "form"
    result = await hass.config_entries.flow.async_configure(form["flow_id"], DATA)
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert result["result"].unique_id == DATA["device"] + ":4"
    wire[0].units[4].read_holding_registers.assert_has_awaits(
        [call(25205, 11), call(25273, 2), call(15217, 2), call(25245, 6)]
    )
    wire[0].units[4].set_message_spacing.assert_called_once_with(3.0)
    wire[0].close.assert_awaited_once()
    # The entry acquires a new connection after the temporary hold has released.
    assert len(wire) == 2
    before = wire[1].units[4].read_holding_registers.await_count
    duplicate = await hass.config_entries.flow.async_init(
        "universal_modbus", context={"source": SOURCE_USER}, data=DATA
    )
    assert duplicate["type"] == "abort"
    assert duplicate["reason"] == "already_configured"
    assert wire[1].units[4].read_holding_registers.await_count == before


@pytest.mark.parametrize("error", [TimeoutError, OSError, ValueError])
async def test_flow_read_failure_releases_temporary_hold(hass, wire, error):
    wire.error = error
    result = await hass.config_entries.flow.async_init(
        "universal_modbus", context={"source": SOURCE_USER}, data=DATA
    )
    assert result["type"] == "form"
    assert result["errors"] == {"base": "cannot_connect"}
    assert not hass.config_entries.async_entries("universal_modbus")
    assert not hass.data[DATA_MODBUS_CONNECTIONS]
    wire[0].close.assert_awaited_once()


async def test_flow_shares_existing_hold_and_conflict(hass, wire):
    entry = make_entry()
    await hass.config_entries.async_add(entry)
    result = await hass.config_entries.flow.async_init(
        "universal_modbus",
        context={"source": SOURCE_USER},
        data={**DATA, "unit_id": 5, "baudrate": 9600},
    )
    assert result["errors"] == {"base": "connection_conflict"}
    assert len(wire) == 1
    wire[0].close.assert_not_awaited()
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**DATA, "unit_id": 5}
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert len(wire) == 1
    wire[0].close.assert_not_awaited()
    assert set(wire[0].units) == {4, 5}
