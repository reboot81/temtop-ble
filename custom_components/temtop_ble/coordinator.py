"""One managed BLE snapshot per polling interval."""

import asyncio
from dataclasses import replace
from datetime import timedelta
import logging

from bleak import BleakClient
from bleak_retry_connector import establish_connection
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_GUID, CONF_INTERVAL, CONF_MODEL, DEFAULT_INTERVAL, DOMAIN
from .protocol.m10_plus import DISPLAY_MODES, SETTING_FIELDS, Reading
from .protocol.models import MODELS
from .protocol.transport import ControlTimeout, read_snapshot, set_display_mode, set_setting

_LOGGER = logging.getLogger(__name__)


class TemtopCoordinator(DataUpdateCoordinator[Reading]):
    """Resolve the current adapter at each poll; never start a second scanner."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN,
            update_interval=timedelta(minutes=entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)),
            always_update=False,
        )
        self.address = entry.data[CONF_ADDRESS]
        self.guid = bytes.fromhex(entry.data[CONF_GUID])
        self.model = MODELS[entry.data[CONF_MODEL]]
        self._session_lock = asyncio.Lock()

    async def _connect(self):
        device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if device is None:
            raise UpdateFailed("No connectable Bluetooth adapter can reach the monitor")
        return await establish_connection(
            BleakClient, device, self.model.name, max_attempts=3, timeout=30
        )

    async def _async_update_data(self) -> Reading:
        async with self._session_lock:
            try:
                client = await self._connect()
                return await read_snapshot(client, self.guid, self.model.parse)
            except Exception as err:
                # Avoid leaking device identifiers from backend exceptions into normal logs.
                raise UpdateFailed(f"Bluetooth snapshot failed ({type(err).__name__})") from None

    async def async_set_display_mode(self, option: str) -> None:
        if self.model.name != "M10+" or option not in DISPLAY_MODES.values():
            raise HomeAssistantError("Unsupported display mode")
        async with self._session_lock:
            try:
                client = await self._connect()
                confirmed = await set_display_mode(client, self.guid, option)
            except Exception as err:
                raise HomeAssistantError(
                    f"Display mode could not be verified ({type(err).__name__})"
                ) from None
            # Preserve polling cadence and availability; only the display field is fresh.
            self.data = replace(self.data, display_mode=confirmed)
            self.async_update_listeners()


    async def async_set_setting(self, key: str, option: str) -> None:
        if (self.model.name != "M10+" or key not in SETTING_FIELDS
                or option not in SETTING_FIELDS[key][1].values()):
            raise HomeAssistantError("Unsupported setting")
        async with self._session_lock:
            try:
                client = await self._connect()
                confirmed = await set_setting(client, self.guid, key, option)
            except ControlTimeout as err:
                raise HomeAssistantError(f"Setting could not be verified: {err}") from None
            except Exception as err:
                raise HomeAssistantError(
                    f"Setting could not be verified ({type(err).__name__})"
                ) from None
            self.data = replace(
                self.data, settings=confirmed.settings, display_mode=confirmed.display_mode
            )
            self.async_update_listeners()
