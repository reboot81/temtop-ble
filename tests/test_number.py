"""Offline number entity tests using minimal Home Assistant API doubles."""

import importlib.util
from datetime import timedelta
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch

PACKAGE = Path(__file__).resolve().parents[1] / "custom_components" / "temtop_ble"


class FakeNumberEntity:
    def async_write_ha_state(self):
        self.state_written = True


class FakeHomeAssistantError(Exception):
    pass


def load_number():
    package = types.ModuleType("temtop_ble")
    package.__path__ = [str(PACKAGE)]
    modules = {
        "temtop_ble": package,
        "homeassistant.components.number": types.SimpleNamespace(
            NumberEntity=FakeNumberEntity, NumberMode=types.SimpleNamespace(BOX="box")
        ),
        "homeassistant.const": types.SimpleNamespace(UnitOfTime=types.SimpleNamespace(MINUTES="min")),
        "homeassistant.exceptions": types.SimpleNamespace(HomeAssistantError=FakeHomeAssistantError),
        "homeassistant.helpers.device_registry": types.SimpleNamespace(
            CONNECTION_BLUETOOTH="bluetooth", DeviceInfo=dict, format_mac=lambda address: address
        ),
    }
    spec = importlib.util.spec_from_file_location("temtop_ble.number", PACKAGE / "number.py")
    with patch.dict(sys.modules, modules):
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


class PollingNumberTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.module = load_number()
        self.entry = Mock()
        self.entry.options = {"interval": 12, "unrelated": True}
        self.entry.pref_disable_polling = False
        self.coordinator = self.entry.runtime_data
        self.coordinator.address = "02:00:00:00:00:01"
        self.coordinator.model.name = "M10+"
        self.coordinator.data.firmware = 26
        self.coordinator.data.firmware_version = "2.6"
        self.coordinator.update_interval = timedelta(minutes=12)
        self.coordinator.async_request_refresh = AsyncMock()
        self.entry.async_create_background_task.side_effect = lambda hass, coro, **kwargs: coro.close()
        self.entity = self.module.TemtopPollingIntervalNumber(self.entry)
        self.entity.hass = Mock()
        self.entity.hass.config_entries.async_update_entry.side_effect = self.update_entry

    def update_entry(self, entry, *, options):
        entry.options = options

    async def test_saved_settings_and_default(self):
        self.assertEqual(self.entity.native_value, 12)
        self.entry.options = {}
        self.assertEqual(self.entity.native_value, 5)
        self.assertEqual(self.entity._attr_native_min_value, 1)
        self.assertEqual(self.entity._attr_native_max_value, 60)
        self.assertEqual(self.entity._attr_native_step, 1)

    async def test_update_persists_and_reschedules(self):
        await self.entity.async_set_native_value(7.0)
        self.assertEqual(self.entry.options, {"interval": 7, "unrelated": True})
        self.assertEqual(self.entity.native_value, 7)
        self.assertEqual(self.coordinator.update_interval, timedelta(minutes=7))
        self.assertTrue(self.entity.state_written)
        self.entry.async_create_background_task.assert_called_once()
        self.coordinator.async_request_refresh.assert_called_once()

    async def test_invalid_values(self):
        for value in (0, 61, 2.5, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(FakeHomeAssistantError):
                await self.entity.async_set_native_value(value)
        self.entity.hass.config_entries.async_update_entry.assert_not_called()
        self.entry.async_create_background_task.assert_not_called()

    async def test_unchanged_value(self):
        await self.entity.async_set_native_value(12)
        self.entity.hass.config_entries.async_update_entry.assert_not_called()
        self.entry.async_create_background_task.assert_not_called()

    async def test_disabled_polling(self):
        self.entry.pref_disable_polling = True
        await self.entity.async_set_native_value(60)
        self.assertEqual(self.entity.native_value, 60)
        self.assertEqual(self.coordinator.update_interval, timedelta(minutes=60))
        self.entry.async_create_background_task.assert_not_called()

    async def test_setup_adds_control(self):
        add_entities = Mock()
        await self.module.async_setup_entry(self.entity.hass, self.entry, add_entities)
        self.assertIsInstance(add_entities.call_args.args[0][0], self.module.TemtopPollingIntervalNumber)
