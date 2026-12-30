"""Diagnostics without device address, GUID or raw frames."""

from homeassistant.core import HomeAssistant

from . import TemtopConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: TemtopConfigEntry) -> dict:
    coordinator = entry.runtime_data
    return {
        "model": coordinator.model.name,
        "firmware": coordinator.data.firmware,
        "firmware_version": coordinator.data.firmware_version,
        "update_interval_seconds": coordinator.update_interval.total_seconds(),
        "last_update_success": coordinator.last_update_success,
    }
