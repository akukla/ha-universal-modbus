"""Poll one device atomically; failed polls make every sensor unavailable."""

import logging
from datetime import timedelta

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from modbus_connection import ModbusError

from .profiles.must import read_snapshot

_LOGGER = logging.getLogger(__name__)


class UniversalCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, unit):
        super().__init__(
            hass,
            _LOGGER,
            name="Universal Modbus",
            config_entry=entry,
            update_interval=timedelta(seconds=entry.data["scan_interval"]),
        )
        self.unit = unit
        self.successful_polls = 0
        self.failed_polls = 0

    async def _async_update_data(self):
        try:
            data = await read_snapshot(self.unit)
        except (ModbusError, OSError, TimeoutError, ValueError) as err:
            _LOGGER.debug("MUST telemetry read failed", exc_info=True)
            self.failed_polls += 1
            raise UpdateFailed("MUST telemetry read failed") from err
        self.successful_polls += 1
        return data
