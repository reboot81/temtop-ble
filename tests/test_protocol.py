"""Offline byte-level and async transport tests."""

import asyncio
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

PACKAGE = Path(__file__).resolve().parents[1] / "custom_components" / "temtop_ble"
package = types.ModuleType("temtop_ble")
package.__path__ = [str(PACKAGE)]
sys.modules["temtop_ble"] = package

from temtop_ble.protocol.framing import (  # noqa: E402
    ProtocolError, checksum, guid_from_name, request_current, request_params, request_display_mode,
)
from temtop_ble.protocol.m10_plus import decode, decode_params  # noqa: E402
from temtop_ble.protocol.models import model_for_name  # noqa: E402
from temtop_ble.protocol.transport import read_snapshot, set_display_mode, set_setting  # noqa: E402

GUID = guid_from_name("M10+_12345678901234567890")


def sample(*, opcode=0xE1, temperature=245, humidity=65, aqi=312, bars=4, display_page=3):
    # Synthetic test vector based on the documented M10+ layout.
    from struct import pack_into
    frame = bytearray(47)
    frame[:4] = bytes((0xD5, 0xC8, 0x2B, opcode))
    frame[4:14] = GUID
    pack_into(">HhHHHH", frame, 22, 51, temperature, humidity, aqi, 610, 29)
    frame[34] = bars
    frame[35] = 1
    frame[42] = display_page
    frame[44:46] = b"\x00\x1a"
    frame[-1] = checksum(frame[2:-1])
    return bytes(frame)


class DecoderTests(unittest.TestCase):
    def test_reading(self):
        r = decode(sample(), GUID)
        self.assertEqual((r.pm25, r.temperature, r.humidity, r.aqi, r.co2, r.tvoc_raw, r.battery, r.firmware),
                         (5.1, 24.5, 65, 312, 610, 29, 100, 26))

    def test_firmware_version(self):
        reading = decode(sample(), GUID)
        self.assertEqual(reading.firmware, 26)
        self.assertEqual(reading.firmware_version, "2.6")
        from dataclasses import replace
        self.assertEqual(replace(reading, firmware=30).firmware_version, "3.0")
        self.assertEqual(replace(reading, firmware=9).firmware_version, "0.9")

    def test_signed_temperature(self):
        self.assertEqual(decode(sample(temperature=-42), GUID).temperature, -4.2)

    def test_battery(self):
        for bars in range(5):
            self.assertEqual(decode(sample(bars=bars), GUID).battery, bars * 25)
        self.assertIsNone(decode(sample(bars=255), GUID).battery)

    def test_display_page_modes(self):
        for page, mode in enumerate(("pm25", "aqi", "co2", "tvoc", "auto"), 1):
            with self.subTest(page=page):
                self.assertEqual(decode(sample(display_page=page), GUID).display_mode, mode)

    def test_unknown_display_page(self):
        for page in (0, 6, 255):
            with self.subTest(page=page):
                reading = decode(sample(display_page=page), GUID)
                self.assertIsNone(reading.display_mode)
                self.assertIsNone(reading.settings)
                self.assertEqual(reading.co2, 610)

    def test_display_page_snapshot(self):
        self.assertEqual(decode(sample(opcode=0x80, display_page=4), GUID).display_mode, "tvoc")

    def test_snapshot(self):
        self.assertEqual(decode(sample(opcode=0x80), GUID).co2, 610)

    def test_unrelated_opcode(self):
        self.assertIsNone(decode(sample(opcode=0x84), GUID))

    def test_checksum(self):
        frame = bytearray(sample())
        frame[22] ^= 1
        with self.assertRaises(ProtocolError):
            decode(bytes(frame), GUID)

    def test_wrong_device(self):
        with self.assertRaises(ProtocolError):
            decode(sample(), bytes(10))

    def test_bad_header(self):
        frame = bytearray(sample())
        frame[0] = 0
        with self.assertRaises(ProtocolError):
            decode(bytes(frame), GUID)

    def test_short(self):
        with self.assertRaises(ProtocolError):
            decode(sample()[:20], GUID)

    def test_humidity(self):
        with self.assertRaises(ProtocolError):
            decode(sample(humidity=101), GUID)

    def test_guid_decimal(self):
        self.assertEqual(GUID, bytes((12, 34, 56, 78, 90, 12, 34, 56, 78, 90)))
        for name in ("C1+_12345678901234567890", "M10+_123", "M10+_abcdefghijabcdefghij"):
            self.assertIsNone(model_for_name(name))
        self.assertIsNotNone(model_for_name("M10+_12345678901234567890"))

    def test_display_request_vectors(self):
        # Synthetic GUID; the opcode, length and one-byte payload match the captured writes.
        for value in range(1, 6):
            with self.subTest(value=value):
                frame = request_display_mode(GUID, value)
                expected = bytes((0x5A, 0xA5, 0x0C, 0x8B)) + GUID + bytes((value,))
                self.assertEqual(frame, expected + bytes((checksum(expected[2:]),)))

    def test_display_request_rejects_unknown_mode(self):
        for value in (0, 6, 255):
            with self.assertRaises(ProtocolError):
                request_display_mode(GUID, value)

    def test_request_params(self):
        frame = request_params(GUID)
        self.assertEqual(frame[:4].hex(), "5aa50c84")
        self.assertEqual(frame[14], 1)
        self.assertEqual(frame[-1], checksum(frame[2:-1]))

    def test_request(self):
        frame = request_current(GUID)
        self.assertEqual(frame[:4].hex(), "5aa50c80")
        self.assertEqual(frame[4:14], GUID)
        self.assertEqual(frame[14], 1)
        self.assertEqual(frame[-1], checksum(frame[2:-1]))


class FakeClient:
    is_connected = True
    def __init__(self, push=True, write_fails=False):
        self.push = push
        self.write_fails = write_fails
        self.stopped = False
        self.closed = False

    async def start_notify(self, uuid, callback):
        self.callback = callback

    async def write_gatt_char(self, uuid, data, response):
        if self.push:
            self.callback(None, bytearray(b"bad"))
            if data[3] == 0x84:
                body = bytearray(12)
                body[8] = 3
                self.callback(None, bytearray(control_reply(0x84, bytes(body))))
            else:
                self.callback(None, bytearray(sample()))
        if self.write_fails:
            raise OSError("Write unsupported")

    async def stop_notify(self, uuid):
        self.stopped = True

    async def disconnect(self):
        self.closed = True


class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_success_and_cleanup(self):
        client = FakeClient()
        result = await read_snapshot(client, GUID, decode)
        self.assertEqual(result.co2, 610)
        self.assertTrue(client.stopped and client.closed)

    async def test_write_failure_allows_push(self):
        client = FakeClient(write_fails=True)
        self.assertEqual((await read_snapshot(client, GUID, decode)).co2, 610)
        self.assertTrue(client.closed)

    async def test_timeout_cleanup(self):
        client = FakeClient(push=False)
        with self.assertRaises(TimeoutError):
            await read_snapshot(client, GUID, decode, timeout=0.01)
        self.assertTrue(client.stopped and client.closed)

    async def test_cancel_cleanup(self):
        client = FakeClient(push=False)
        task = asyncio.create_task(read_snapshot(client, GUID, decode))
        await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(client.closed)


def control_reply(opcode, body, guid=GUID):
    # The captured ACK is 16 bytes; params replies are 27 bytes.
    header = bytes((0xD5, 0xC8, len(body) + 11, opcode))
    frame = header + guid + body
    return frame + bytes((checksum(frame[2:]),))


class ControlClient(FakeClient):
    def __init__(self, *, ack=1, mode=None, no_ack=False, no_params=False,
                 wrong_guid=False, bad_checksum=False, fail_write=False):
        super().__init__()
        self.ack = ack
        self.mode = mode
        self.no_ack = no_ack
        self.no_params = no_params
        self.wrong_guid = wrong_guid
        self.bad_checksum = bad_checksum
        self.fail_write = fail_write
        self.writes = []

    async def write_gatt_char(self, uuid, data, response):
        self.writes.append((uuid, data, response))
        if self.fail_write:
            raise OSError("Write failed")
        if data[3] == 0x8B:
            self.requested = data[14]
            # An unrelated notification must not count as acknowledgement.
            self.callback(None, bytearray(sample(display_page=1)))
            if not self.no_ack:
                self.emit(control_reply(0x8B, bytes((self.ack,))))
        elif data[3] == 0x84 and not self.no_params:
            body = bytearray(12)
            body[8] = self.requested if self.mode is None else self.mode
            self.emit(control_reply(0x84, bytes(body)))

    def emit(self, packet):
        if self.wrong_guid:
            packet = control_reply(packet[3], packet[14:-1], bytes(10))
        if self.bad_checksum:
            packet = packet[:-1] + bytes((packet[-1] ^ 1,))
        self.callback(None, bytearray(packet))


class SnapshotParamsClient(FakeClient):
    def __init__(self, *, page=3, reply="valid"):
        super().__init__()
        self.page = page
        self.reply = reply
        self.writes = []

    async def write_gatt_char(self, uuid, data, response):
        self.writes.append(data[3])
        if data[3] == 0x80:
            self.callback(None, bytearray(sample(display_page=5)))
        elif data[3] == 0x84:
            if self.reply == "missing":
                return
            body = bytearray(12)
            body[8] = self.page
            guid = bytes(10) if self.reply == "wrong_guid" else GUID
            packet = control_reply(0x84, bytes(body), guid)
            if self.reply == "bad_checksum":
                packet = packet[:-1] + bytes((packet[-1] ^ 1,))
            elif self.reply == "short":
                packet = control_reply(0x84, b"\x01")
            self.callback(None, bytearray(packet))


class SnapshotDisplayTests(unittest.IsolatedAsyncioTestCase):
    async def test_default_params_timeout(self):
        client = SnapshotParamsClient()
        with patch("temtop_ble.protocol.transport.asyncio.timeout", wraps=asyncio.timeout) as timeout:
            await read_snapshot(client, GUID, decode)
        self.assertIn(unittest.mock.call(30), timeout.call_args_list)

    async def test_params_override_measurement_display(self):
        for page, mode in enumerate(("pm25", "aqi", "co2", "tvoc", "auto"), 1):
            with self.subTest(page=page):
                client = SnapshotParamsClient(page=page)
                reading = await read_snapshot(client, GUID, decode)
                self.assertEqual(reading.display_mode, mode)
                self.assertEqual(reading.co2, 610)
                self.assertEqual(client.writes, [0x80, 0x84])
                self.assertTrue(client.closed)

    async def test_missing_or_invalid_params_preserve_measurements_not_mode(self):
        for reply in ("missing", "wrong_guid", "bad_checksum", "short"):
            with self.subTest(reply=reply):
                client = SnapshotParamsClient(reply=reply)
                reading = await read_snapshot(client, GUID, decode, params_timeout=0.01)
                self.assertIsNone(reading.display_mode)
                self.assertEqual(reading.co2, 610)
                self.assertTrue(client.closed)

    async def test_unknown_params_mode(self):
        client = SnapshotParamsClient(page=255)
        self.assertIsNone((await read_snapshot(client, GUID, decode)).display_mode)


def settings_reply(block, page=4):
    # Synthetic settings values including opaque bytes that must survive a write.
    return control_reply(0x84, bytes((4,)) + block[:7] + bytes((page,)) + block[7:] + b"\x00\x1a")


class SettingsClient(FakeClient):
    def __init__(self, *, block=bytes((1, 17, 18, 1, 1, 19, 20, 2)), failure=None):
        super().__init__()
        self.block = block
        self.failure = failure
        self.writes = []
        self.reads = 0

    async def write_gatt_char(self, uuid, data, response):
        self.writes.append(data)
        if data[3] == 0x84:
            self.reads += 1
            if self.failure == "all_reads_missing" or (self.failure == "missing_initial" and self.reads == 1):
                return
            packet = settings_reply(self.block, page=2 if self.failure == "display_changed" and self.reads == 2 else 4)
            if self.failure == "invalid_initial" and self.reads == 1:
                packet = packet[:-1] + bytes((packet[-1] ^ 1,))
            if self.failure == "missing_readback" and self.reads == 2:
                return
            self.callback(None, bytearray(packet))
        elif data[3] == 0x82:
            if self.failure != "ignored":
                self.block = data[14:-1]
            if self.failure == "other_changed":
                self.block = self.block[:1] + b"\x7f" + self.block[2:]
            if self.failure != "missing_ack":
                self.callback(None, bytearray(control_reply(0x82, bytes((0 if self.failure == "rejected" else 1,)))))
        elif data[3] == 0x80:
            self.callback(None, bytearray(sample()))


class SettingsTests(unittest.IsolatedAsyncioTestCase):
    async def test_settings_readback(self):
        client = SettingsClient()
        result = await read_snapshot(client, GUID, decode)
        self.assertEqual(result.display_mode, "tvoc")
        self.assertEqual(result.settings.option("temperature_unit"), "celsius")
        self.assertEqual(result.settings.option("clock_format"), "24h")
        self.assertEqual(result.settings.option("aqi_standard"), "epa_2024")
        self.assertEqual(result.settings.block, client.block)

    async def test_all_settings_preserve_remaining_bytes(self):
        for key, option, index, code in (
            ("temperature_unit", "fahrenheit", 0, 2),
            ("clock_format", "12h", 7, 1),
            ("aqi_standard", "epa_2012", 3, 0),
        ):
            with self.subTest(key=key):
                client = SettingsClient()
                original = client.block
                result = await set_setting(client, GUID, key, option)
                self.assertEqual([frame[3] for frame in client.writes], [0x84, 0x82, 0x84])
                request = client.writes[1]
                self.assertEqual(request[:4], bytes.fromhex("5aa51382"))
                self.assertEqual(len(request), 23)
                expected = original[:index] + bytes((code,)) + original[index + 1:]
                self.assertEqual(request[14:-1], expected)
                self.assertEqual(request[-1], checksum(request[2:-1]))
                self.assertEqual(result.settings.block, expected)
                self.assertEqual(result.settings.option(key), option)
                self.assertTrue(client.closed)

    async def test_reverse_settings(self):
        for key, option, index, code in (
            ("temperature_unit", "celsius", 0, 1),
            ("clock_format", "24h", 7, 2),
            ("aqi_standard", "epa_2024", 3, 1),
        ):
            client = SettingsClient(block=bytes((2, 17, 18, 0, 1, 19, 20, 1)))
            result = await set_setting(client, GUID, key, option)
            self.assertEqual(result.settings.block[index], code)
            self.assertEqual(result.settings.option(key), option)

    async def test_audible_alerts_round_trip(self):
        client = SettingsClient()
        original = client.block
        self.assertEqual(decode_params(settings_reply(original), GUID).settings.option("audible_alerts"), "on")
        for value, code in (("off", 0), ("on", 1)):
            result = await set_setting(client, GUID, "audible_alerts", value)
            self.assertEqual(result.settings.option("audible_alerts"), value)
            self.assertEqual(result.settings.block, original[:4] + bytes((code,)) + original[5:])
        self.assertEqual(client.block, original)

    def test_unknown_alert_value(self):
        block = bytes((1, 0, 0, 1, 255, 0, 0, 2))
        self.assertIsNone(decode_params(settings_reply(block), GUID).settings.option("audible_alerts"))

    async def test_retry_initial_read_and_write_once(self):
        client = SettingsClient(failure="missing_initial")
        with patch("temtop_ble.protocol.transport.PARAMS_READ_TIMEOUTS", (0.01, 0.02, 0.03), create=True):
            result = await set_setting(client, GUID, "temperature_unit", "fahrenheit", timeout=0.25)
        self.assertEqual(result.settings.option("temperature_unit"), "fahrenheit")
        self.assertEqual([frame[3] for frame in client.writes], [0x84, 0x84, 0x82, 0x84])

    async def test_retry_readback_without_repeating_write(self):
        client = SettingsClient(failure="missing_readback")
        with patch("temtop_ble.protocol.transport.PARAMS_READ_TIMEOUTS", (0.01, 0.02, 0.03), create=True):
            result = await set_setting(client, GUID, "temperature_unit", "fahrenheit", timeout=0.25)
        self.assertEqual(result.settings.option("temperature_unit"), "fahrenheit")
        self.assertEqual([frame[3] for frame in client.writes], [0x84, 0x82, 0x84, 0x84])

    async def test_exhausted_initial_read_does_not_write(self):
        client = SettingsClient(failure="all_reads_missing")
        with patch("temtop_ble.protocol.transport.PARAMS_READ_TIMEOUTS", (0.01, 0.02, 0.03), create=True):
            with self.assertRaisesRegex(TimeoutError, "initial parameter read"):
                await set_setting(client, GUID, "temperature_unit", "fahrenheit", timeout=0.25)
        self.assertEqual([frame[3] for frame in client.writes], [0x84, 0x84, 0x84])

    async def test_ack_timeout_identifies_stage_and_does_not_repeat_write(self):
        client = SettingsClient(failure="missing_ack")
        with self.assertRaisesRegex(TimeoutError, "settings write or acknowledgement"):
            await set_setting(client, GUID, "temperature_unit", "fahrenheit", timeout=0.01)
        self.assertEqual([frame[3] for frame in client.writes], [0x84, 0x82])

    async def test_invalid_or_missing_initial_read_prevents_write(self):
        for failure in ("missing_initial", "invalid_initial"):
            client = SettingsClient(failure=failure)
            with self.assertRaises(TimeoutError):
                await set_setting(client, GUID, "temperature_unit", "fahrenheit", timeout=0.01)
            self.assertEqual([frame[3] for frame in client.writes], [0x84])
            self.assertTrue(client.closed)

    async def test_invalid_option_and_noop(self):
        client = SettingsClient()
        with self.assertRaises(ProtocolError):
            await set_setting(client, GUID, "temperature_unit", "invalid")
        self.assertFalse(client.writes)
        client = SettingsClient()
        await set_setting(client, GUID, "temperature_unit", "celsius")
        self.assertEqual([frame[3] for frame in client.writes], [0x84])

    async def test_rejected_unverified_or_collateral_change(self):
        for failure in ("ignored", "other_changed", "display_changed", "rejected", "missing_ack", "missing_readback"):
            with self.subTest(failure=failure):
                client = SettingsClient(failure=failure)
                with self.assertRaises((ProtocolError, TimeoutError)):
                    await set_setting(client, GUID, "temperature_unit", "fahrenheit", timeout=0.01)
                self.assertEqual(sum(frame[3] == 0x82 for frame in client.writes), 1)
                self.assertTrue(client.closed)

    def test_unknown_settings_values(self):
        params = decode_params(settings_reply(bytes(7) + b"\xff"), GUID)
        self.assertIsNone(params.settings.option("temperature_unit"))
        self.assertIsNone(params.settings.option("clock_format"))


class DisplayControlTests(unittest.IsolatedAsyncioTestCase):
    async def test_default_control_timeout(self):
        client = ControlClient()
        with patch("temtop_ble.protocol.transport.asyncio.timeout", wraps=asyncio.timeout) as timeout:
            await set_display_mode(client, GUID, "co2")
        self.assertIn(unittest.mock.call(60), timeout.call_args_list)

    async def test_all_modes_confirmed(self):
        for number, option in enumerate(("pm25", "aqi", "co2", "tvoc", "auto"), 1):
            with self.subTest(option=option):
                client = ControlClient()
                self.assertEqual(await set_display_mode(client, GUID, option), option)
                self.assertEqual([data[3] for _, data, _ in client.writes], [0x8B, 0x84])
                self.assertEqual(client.writes[0][1][14], number)
                self.assertTrue(all(not response for _, _, response in client.writes))
                self.assertTrue(client.stopped and client.closed)

    async def test_wrong_readback(self):
        client = ControlClient(mode=1)
        with self.assertRaises(ProtocolError):
            await set_display_mode(client, GUID, "co2")
        self.assertTrue(client.closed)

    async def test_rejected_ack(self):
        client = ControlClient(ack=0)
        with self.assertRaises(ProtocolError):
            await set_display_mode(client, GUID, "auto")
        self.assertEqual(len(client.writes), 1)
        self.assertTrue(client.closed)

    async def test_no_ack_or_params(self):
        for kwargs in ({"no_ack": True}, {"no_params": True}, {"wrong_guid": True}, {"bad_checksum": True}):
            with self.subTest(kwargs=kwargs):
                client = ControlClient(**kwargs)
                with self.assertRaises(TimeoutError):
                    await set_display_mode(client, GUID, "co2", timeout=0.01)
                self.assertTrue(client.stopped and client.closed)

    async def test_write_failure(self):
        client = ControlClient(fail_write=True)
        with self.assertRaises(OSError):
            await set_display_mode(client, GUID, "co2")
        self.assertTrue(client.closed)

    async def test_invalid_option(self):
        client = ControlClient()
        with self.assertRaises(ProtocolError):
            await set_display_mode(client, GUID, "invalid")
        self.assertFalse(client.writes)
        self.assertTrue(client.closed)

    async def test_cancel_control(self):
        client = ControlClient(no_ack=True)
        task = asyncio.create_task(set_display_mode(client, GUID, "co2"))
        await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(client.closed)


if __name__ == "__main__":
    unittest.main()
