"""Native Home Assistant integration for Temtop BLE monitors."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import TemtopCoordinator

PLATFORMS = [Platform.SENSOR, Platform.SELECT, Platform.NUMBER, Platform.SWITCH]
type TemtopConfigEntry = ConfigEntry[TemtopCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: TemtopConfigEntry) -> bool:
    coordinator = TemtopCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TemtopConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
