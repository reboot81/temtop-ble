"""Verified device controls for the Temtop M10+."""

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo, format_mac
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import TemtopConfigEntry
from .coordinator import TemtopCoordinator
from .protocol.m10_plus import DISPLAY_MODES, SETTING_FIELDS


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TemtopConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    if coordinator.model.name == "M10+":
        async_add_entities([
            TemtopDisplaySelect(coordinator),
            *(TemtopSettingSelect(coordinator, key) for key in SETTING_FIELDS if key != "audible_alerts"),
        ])


class TemtopSelect(CoordinatorEntity[TemtopCoordinator], SelectEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: TemtopCoordinator, key: str, options: list[str]) -> None:
        super().__init__(coordinator)
        address = format_mac(coordinator.address)
        self._attr_unique_id = f"{address}_{key}_select"
        self._attr_translation_key = key
        self._attr_options = options
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, address)},
            manufacturer="Temtop",
            model=coordinator.model.name,
            name=f"Temtop {coordinator.model.name}",
            sw_version=coordinator.data.firmware_version,
        )


class TemtopDisplaySelect(TemtopSelect):
    def __init__(self, coordinator: TemtopCoordinator) -> None:
        super().__init__(coordinator, "display_mode", list(DISPLAY_MODES.values()))

    @property
    def current_option(self) -> str | None:
        return self.coordinator.data.display_mode

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_display_mode(option)


class TemtopSettingSelect(TemtopSelect):
    def __init__(self, coordinator: TemtopCoordinator, key: str) -> None:
        self._key = key
        super().__init__(coordinator, key, list(SETTING_FIELDS[key][1].values()))

    @property
    def current_option(self) -> str | None:
        settings = self.coordinator.data.settings
        return settings.option(self._key) if settings is not None else None

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_setting(self._key, option)
