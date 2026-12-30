"""Sensor entities backed by the common snapshot coordinator."""

from dataclasses import dataclass
from typing import Callable

from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass,
)
from homeassistant.const import CONCENTRATION_MICROGRAMS_PER_CUBIC_METER, CONCENTRATION_PARTS_PER_MILLION, PERCENTAGE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo, format_mac
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import TemtopConfigEntry
from .coordinator import TemtopCoordinator
from .protocol.m10_plus import DISPLAY_MODES, Reading


@dataclass(frozen=True, kw_only=True)
class Description(SensorEntityDescription):
    value: Callable[[Reading], int | float | str | None]


MEASUREMENT = SensorStateClass.MEASUREMENT
DESCRIPTIONS = (
    Description(key="pm25", device_class=SensorDeviceClass.PM25, native_unit_of_measurement=CONCENTRATION_MICROGRAMS_PER_CUBIC_METER, state_class=MEASUREMENT, value=lambda r: r.pm25),
    Description(key="temperature", device_class=SensorDeviceClass.TEMPERATURE, native_unit_of_measurement=UnitOfTemperature.CELSIUS, state_class=MEASUREMENT, value=lambda r: r.temperature),
    Description(key="humidity", device_class=SensorDeviceClass.HUMIDITY, native_unit_of_measurement=PERCENTAGE, state_class=MEASUREMENT, value=lambda r: r.humidity),
    Description(key="aqi", device_class=SensorDeviceClass.AQI, state_class=MEASUREMENT, value=lambda r: r.aqi),
    Description(key="co2", device_class=SensorDeviceClass.CO2, native_unit_of_measurement=CONCENTRATION_PARTS_PER_MILLION, state_class=MEASUREMENT, value=lambda r: r.co2),
    Description(key="tvoc", translation_key="tvoc", state_class=MEASUREMENT, value=lambda r: r.tvoc_raw),
    Description(key="display_mode", translation_key="display_mode", device_class=SensorDeviceClass.ENUM, options=list(DISPLAY_MODES.values()), entity_category=EntityCategory.DIAGNOSTIC, value=lambda r: r.display_mode),
    Description(key="battery", device_class=SensorDeviceClass.BATTERY, native_unit_of_measurement=PERCENTAGE, state_class=MEASUREMENT, entity_category=EntityCategory.DIAGNOSTIC, value=lambda r: r.battery),
)


async def async_setup_entry(hass: HomeAssistant, entry: TemtopConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities(TemtopSensor(entry.runtime_data, description) for description in DESCRIPTIONS)


class TemtopSensor(CoordinatorEntity[TemtopCoordinator], SensorEntity):
    _attr_has_entity_name = True
    entity_description: Description

    def __init__(self, coordinator: TemtopCoordinator, description: Description) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{format_mac(coordinator.address)}_{description.key}"
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, format_mac(coordinator.address))},
            manufacturer="Temtop", model=coordinator.model.name,
            name=f"Temtop {coordinator.model.name}",
            sw_version=coordinator.data.firmware_version,
        )

    @property
    def native_value(self) -> int | float | str | None:
        return self.entity_description.value(self.coordinator.data)
