"""Discovery and user configuration using Home Assistant's Bluetooth manager."""

import voluptuous as vol
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak, async_discovered_service_info
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import callback
from homeassistant.helpers.device_registry import format_mac

from .const import CONF_GUID, CONF_INTERVAL, CONF_MODEL, DEFAULT_INTERVAL, DOMAIN, MAX_INTERVAL, MIN_INTERVAL
from .protocol.models import model_for_name


class TemtopConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._selected: BluetoothServiceInfoBleak | None = None
        self._candidates: dict[str, BluetoothServiceInfoBleak] = {}

    async def async_step_bluetooth(self, discovery_info: BluetoothServiceInfoBleak) -> ConfigFlowResult:
        if not discovery_info.connectable or not model_for_name(discovery_info.name):
            return self.async_abort(reason="not_supported")
        self._selected = discovery_info
        await self.async_set_unique_id(format_mac(discovery_info.address))
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": "Temtop M10+"}
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(self, user_input=None) -> ConfigFlowResult:
        if user_input is not None:
            return self._create_entry()
        self._set_confirm_only()
        return self.async_show_form(step_id="bluetooth_confirm", description_placeholders={"name": "Temtop M10+"})

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        if user_input is not None:
            self._selected = self._candidates[user_input[CONF_ADDRESS]]
            await self.async_set_unique_id(format_mac(self._selected.address))
            self._abort_if_unique_id_configured()
            return self._create_entry()
        known = self._async_current_ids()
        self._candidates = {
            format_mac(info.address): info
            for info in async_discovered_service_info(self.hass, connectable=True)
            if model_for_name(info.name) and format_mac(info.address) not in known
        }
        if not self._candidates:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In({
                address: f"Temtop M10+ ({address[-5:]})" for address in self._candidates
            })}),
        )

    def _create_entry(self) -> ConfigFlowResult:
        assert self._selected is not None
        model = model_for_name(self._selected.name)
        assert model is not None
        return self.async_create_entry(
            title=f"Temtop {model.name}",
            data={
                CONF_ADDRESS: self._selected.address,
                CONF_MODEL: model.name,
                CONF_GUID: model.guid(self._selected.name).hex(),
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return TemtopOptionsFlow()


class TemtopOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input=None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required(CONF_INTERVAL, default=self.config_entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)):
                    vol.All(vol.Coerce(int), vol.Range(min=MIN_INTERVAL, max=MAX_INTERVAL))
            }),
        )
