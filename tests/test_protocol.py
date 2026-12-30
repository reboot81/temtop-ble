"""Offline byte-level and async transport tests."""

import asyncio
from pathlib import Path
import sys
import types
import unittest

PACKAGE = Path(__file__).resolve().parents[1] / "custom_components" / "temtop_ble"
package = types.ModuleType("temtop_ble")
package.__path__ = [str(PACKAGE)]
sys.modules["temtop_ble"] = package

from temtop_ble.protocol.framing import (  # noqa: E402
    ProtocolError, checksum, guid_from_name, request_current,
)
from temtop_ble.protocol.m10_plus import decode  # noqa: E402
from temtop_ble.protocol.models import model_for_name  # noqa: E402
from temtop_ble.protocol.transport import read_snapshot  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
