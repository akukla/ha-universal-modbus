"""Diagnostics intentionally omit serial paths, identifiers and raw errors."""
async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = entry.runtime_data
    return {"profile": entry.data["profile"], "scan_interval": entry.data["scan_interval"],
            "last_update_success": coordinator.last_update_success,
            "successful_polls": coordinator.successful_polls,
            "failed_polls": coordinator.failed_polls,
            "sensor_count": len(coordinator.data or {})}
