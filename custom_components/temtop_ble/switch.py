"""Verified audible alerts switch for the Temtop M10+."""

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo, format_mac
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import TemtopConfigEntry
from .coordinator import TemtopCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TemtopConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    if coordinator.model.name == "M10+":
        async_add_entities([TemtopAudibleAlertsSwitch(coordinator)])


class TemtopAudibleAlertsSwitch(CoordinatorEntity[TemtopCoordinator], SwitchEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "audible_alerts"

    def __init__(self, coordinator: TemtopCoordinator) -> None:
        super().__init__(coordinator)
        address = format_mac(coordinator.address)
        self._attr_unique_id = f"{address}_audible_alerts_switch"
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, address)},
            manufacturer="Temtop",
            model=coordinator.model.name,
            name=f"Temtop {coordinator.model.name}",
            sw_version=coordinator.data.firmware_version,
        )

    @property
    def is_on(self) -> bool | None:
        settings = self.coordinator.data.settings
        option = settings.option("audible_alerts") if settings else None
        return None if option is None else option == "on"

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting("audible_alerts", "on")

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting("audible_alerts", "off")
