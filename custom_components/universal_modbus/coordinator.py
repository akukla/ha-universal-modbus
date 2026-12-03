"""Poll one device atomically; failed polls make every sensor unavailable."""
from datetime import timedelta
import logging
from modbus_connection import ModbusError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .profiles.must import read_snapshot

class UniversalCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, unit):
        super().__init__(hass, logging.getLogger(__name__), name="Universal Modbus",
                         config_entry=entry, update_interval=timedelta(seconds=entry.data["scan_interval"]))
        self.unit = unit
        self.successful_polls = 0
        self.failed_polls = 0

    async def _async_update_data(self):
        try:
            data = await read_snapshot(self.unit)
        except (ModbusError, OSError, TimeoutError, ValueError) as err:
            self.failed_polls += 1
            raise UpdateFailed("MUST telemetry read failed") from err
        self.successful_polls += 1
        return data
