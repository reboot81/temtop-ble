"""Local polling interval control."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import UnitOfTime
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo, format_mac

from .const import CONF_INTERVAL, DEFAULT_INTERVAL, MAX_INTERVAL, MIN_INTERVAL

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from . import TemtopConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TemtopConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([TemtopPollingIntervalNumber(entry)])


class TemtopPollingIntervalNumber(NumberEntity):
    """Adjust the integration's polling interval, independent of BLE availability."""

    _attr_has_entity_name = True
    _attr_translation_key = "polling_interval"
    _attr_should_poll = False
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = MIN_INTERVAL
    _attr_native_max_value = MAX_INTERVAL
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    def __init__(self, entry: TemtopConfigEntry) -> None:
        self._entry = entry
        self._coordinator = entry.runtime_data
        address = format_mac(self._coordinator.address)
        self._attr_unique_id = f"{address}_polling_interval"
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, address)},
            manufacturer="Temtop",
            model=self._coordinator.model.name,
            name=f"Temtop {self._coordinator.model.name}",
            sw_version=self._coordinator.data.firmware_version,
        )

    @property
    def native_value(self) -> int:
        return self._entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)

    async def async_set_native_value(self, value: float) -> None:
        if not MIN_INTERVAL <= value <= MAX_INTERVAL or int(value) != value:
            raise HomeAssistantError("Polling interval must be a whole number from 1 to 60 minutes")
        interval = int(value)
        if interval == self.native_value:
            return

        self.hass.config_entries.async_update_entry(
            self._entry, options={**self._entry.options, CONF_INTERVAL: interval}
        )
        self._coordinator.update_interval = timedelta(minutes=interval)
        self.async_write_ha_state()

        # A refresh resets the old scheduled deadline without reloading the integration.
        if not self._entry.pref_disable_polling:
            self._entry.async_create_background_task(
                self.hass, self._coordinator.async_request_refresh(),
                name="Temtop polling interval refresh",
            )
