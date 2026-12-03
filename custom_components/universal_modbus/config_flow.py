"""Configure one RTU device; validate using a temporary shared unit."""

import probatio as vol
from homeassistant.components.modbus import async_get_temporary_unit
from homeassistant.config_entries import ConfigFlow
from homeassistant.exceptions import HomeAssistantError
from modbus_connection import ModbusError

from .const import DOMAIN, MESSAGE_SPACING, PROFILE
from .profiles.must import read_snapshot
from .transport import connection_params, device_identity

SCHEMA = vol.Schema(
    {
        vol.Required("profile", default=PROFILE): vol.In([PROFILE]),
        vol.Required("device"): vol.All(str, vol.Length(min=1)),
        vol.Required("unit_id", default=4): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=247)
        ),
        vol.Required("baudrate", default=19200): vol.In(
            [1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200]
        ),
        vol.Required("bytesize", default=8): vol.In([7, 8]),
        vol.Required("parity", default="N"): vol.In(["N", "E", "O"]),
        vol.Required("stopbits", default=1): vol.In([1, 2]),
        vol.Required("scan_interval", default=30): vol.All(
            vol.Coerce(int), vol.Range(min=10, max=3600)
        ),
    }
)


class UniversalModbusConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            data = SCHEMA(user_input)
            data["device"] = data["device"].strip()
            if not data["device"]:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(device_identity(data))
                self._abort_if_unique_id_configured()
                try:
                    async with async_get_temporary_unit(
                        self.hass, connection_params(data), data["unit_id"]
                    ) as unit:
                        unit.set_message_spacing(MESSAGE_SPACING)
                        await read_snapshot(unit)
                except HomeAssistantError:
                    errors["base"] = "connection_conflict"
                except (ModbusError, OSError, TimeoutError, ValueError):
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(
                        title=f"MUST PV1800 Pro ({data['unit_id']})", data=data
                    )
        return self.async_show_form(step_id="user", data_schema=SCHEMA, errors=errors)
