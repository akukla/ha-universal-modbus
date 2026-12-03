"""Read-only Universal Modbus integration."""

from homeassistant.components.modbus import async_get_unit
from homeassistant.const import Platform
from homeassistant.exceptions import ConfigEntryError, HomeAssistantError

from .const import MESSAGE_SPACING
from .coordinator import UniversalCoordinator
from .transport import connection_params


async def async_setup_entry(hass, entry):
    try:
        unit = async_get_unit(
            hass, entry, connection_params(entry.data), entry.data["unit_id"]
        )
    except HomeAssistantError as err:
        raise ConfigEntryError("Shared Modbus connection settings conflict") from err
    unit.set_message_spacing(MESSAGE_SPACING)
    coordinator = UniversalCoordinator(hass, entry, unit)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])
