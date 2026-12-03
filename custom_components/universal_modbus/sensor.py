"""Read-only measurement entities."""
from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN
from .profiles.must import REGISTERS

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(UniversalSensor(entry, r) for r in REGISTERS)

class UniversalSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, entry, register):
        super().__init__(entry.runtime_data)
        self.register = register
        self._attr_unique_id = f"{entry.unique_id}_{register.key}"
        self._attr_name = register.key.replace("_", " ").capitalize()
        self._attr_native_unit_of_measurement = register.unit
        self._attr_device_class = register.device_class
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.unique_id)},
            name=entry.title, manufacturer="MUST", model="PV1800 Pro (provisional map)")

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get(self.register.key)
