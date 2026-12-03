"""Diagnostics intentionally omit serial paths, identifiers and raw errors."""


async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = getattr(entry, "runtime_data", None)
    return {
        "profile": entry.data["profile"],
        "scan_interval": entry.data["scan_interval"],
        "last_update_success": bool(coordinator and coordinator.last_update_success),
        "successful_polls": coordinator.successful_polls if coordinator else 0,
        "failed_polls": coordinator.failed_polls if coordinator else 0,
        "sensor_count": len(coordinator.data or {}) if coordinator else 0,
    }
