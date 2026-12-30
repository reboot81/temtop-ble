"""One managed BLE snapshot per polling interval."""

from datetime import timedelta
import logging

from bleak import BleakClient
from bleak_retry_connector import establish_connection
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_GUID, CONF_INTERVAL, CONF_MODEL, DEFAULT_INTERVAL, DOMAIN
from .protocol.m10_plus import Reading
from .protocol.models import MODELS
from .protocol.transport import read_snapshot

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

    async def _async_update_data(self) -> Reading:
        device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if device is None:
            raise UpdateFailed("No connectable Bluetooth adapter can reach the monitor")
        try:
            client = await establish_connection(
                BleakClient, device, self.model.name, max_attempts=3, timeout=30
            )
            return await read_snapshot(client, self.guid, self.model.parse)
        except Exception as err:
            # Avoid leaking device identifiers from backend exceptions into normal logs.
            raise UpdateFailed(f"Bluetooth snapshot failed ({type(err).__name__})") from None
