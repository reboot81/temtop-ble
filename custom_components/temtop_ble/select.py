"""Verified display control for the Temtop M10+."""

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo, format_mac
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import TemtopConfigEntry
from .coordinator import TemtopCoordinator
from .protocol.m10_plus import DISPLAY_MODES


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TemtopConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    if coordinator.model.name == "M10+":
        async_add_entities([TemtopDisplaySelect(coordinator)])


class TemtopDisplaySelect(CoordinatorEntity[TemtopCoordinator], SelectEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "display_mode"
    _attr_options = list(DISPLAY_MODES.values())

    def __init__(self, coordinator: TemtopCoordinator) -> None:
        super().__init__(coordinator)
        address = format_mac(coordinator.address)
        self._attr_unique_id = f"{address}_display_mode_select"
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, address)},
            manufacturer="Temtop",
            model=coordinator.model.name,
            name=f"Temtop {coordinator.model.name}",
            sw_version=str(coordinator.data.firmware),
        )

    @property
    def current_option(self) -> str | None:
        return self.coordinator.data.display_mode

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_display_mode(option)
