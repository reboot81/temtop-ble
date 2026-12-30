"""One bounded GATT session. The caller supplies a managed BLE client."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from contextlib import asynccontextmanager
from dataclasses import replace
from typing import Any

from .framing import (
    DISPLAY_MODE, NOTIFY_UUID, PARAMS, SETTINGS, WRITE_UUID, ProtocolError, request_current,
    request_display_mode, request_params, request_settings, validate_frame,
)
from .m10_plus import DISPLAY_MODES, SETTING_FIELDS, Params, Reading, decode_params


PARAMS_READ_TIMEOUTS = (5, 10, 15)


class ControlTimeout(TimeoutError):
    """A control session timed out at a known, non-identifying stage."""


async def read_snapshot(
    client: Any,
    guid: bytes,
    decode: Callable[[bytes, bytes], Reading | None],
    *,
    timeout: float = 65,
    params_timeout: float = 30,
) -> Reading:
    loop = asyncio.get_running_loop()
    result: asyncio.Future[Reading] = loop.create_future()
    params: asyncio.Future[Params] | None = None

    def notify(_characteristic: Any, raw: bytearray) -> None:
        frame = bytes(raw)
        if params is not None and not params.done():
            try:
                settings = decode_params(frame, guid)
            except ProtocolError:
                pass
            else:
                params.set_result(settings)
        if result.done():
            return
        try:
            reading = decode(frame, guid)
        except ProtocolError:
            return
        if reading is not None:
            result.set_result(reading)

    try:
        # Retry via an unsolicited push if a snapshot request is unsupported.
        async with asyncio.timeout(timeout):
            await client.start_notify(NOTIFY_UUID, notify)
            try:
                if not result.done():
                    await client.write_gatt_char(WRITE_UUID, request_current(guid), response=False)
            except Exception:
                # A failed write does not prevent the monitor from pushing readings.
                pass
            reading = await result
        # The reported measurement page need not match the configured display mode.
        # Settings readback is optional; never discard valid sensor values on failure.
        settings = None
        params = loop.create_future()
        try:
            async with asyncio.timeout(params_timeout):
                await client.write_gatt_char(WRITE_UUID, request_params(guid), response=False)
                settings = await params
        except Exception:
            pass
        return replace(reading, display_mode=settings.display_mode if settings else None,
                       settings=settings.settings if settings else None)
    finally:
        if not result.done():
            result.cancel()
        if params is not None and not params.done():
            params.cancel()
        await _close(client)

async def _close(client: Any) -> None:
    try:
        async with asyncio.timeout(5):
            if client.is_connected:
                await client.stop_notify(NOTIFY_UUID)
    except Exception:
        pass
    finally:
        # Release the single connection even if notification cleanup fails.
        await client.disconnect()


@asynccontextmanager
async def _control_session(client: Any, guid: bytes, timeout: float):
    """Provide one request/reply exchange at a time under a shared deadline."""
    loop = asyncio.get_running_loop()
    pending: asyncio.Future[bytes] | None = None
    expected: int | None = None

    def notify(_characteristic: Any, raw: bytearray) -> None:
        if pending is None or pending.done():
            return
        frame = bytes(raw)
        try:
            command = validate_frame(frame, guid)
        except ProtocolError:
            return
        if command == expected:
            pending.set_result(frame)

    async def exchange(command: int, request: bytes) -> bytes:
        nonlocal pending, expected
        expected = command
        pending = loop.create_future()
        await client.write_gatt_char(WRITE_UUID, request, response=False)
        return await pending

    try:
        async with asyncio.timeout(timeout):
            await client.start_notify(NOTIFY_UUID, notify)
            yield exchange
    finally:
        if pending is not None and not pending.done():
            pending.cancel()
        await _close(client)


def _require_ack(ack: bytes) -> None:
    # The ACK's body is 1 for every accepted setting, not an echo of the value.
    if len(ack) != 16 or ack[2] != 0x0C or ack[14] != 1:
        raise ProtocolError("Change was not acknowledged")


async def set_display_mode(
    client: Any,
    guid: bytes,
    option: str,
    *,
    timeout: float = 60,
) -> str:
    """Set an M10+ display page and verify the actual params readback."""
    async with _control_session(client, guid, timeout) as exchange:
        page = next((value for value, name in DISPLAY_MODES.items() if name == option), None)
        if page is None:
            raise ProtocolError("Unsupported display mode")
        _require_ack(await exchange(DISPLAY_MODE, request_display_mode(guid, page)))
        params = decode_params(await exchange(PARAMS, request_params(guid)), guid)
        if params.display_mode != option:
            raise ProtocolError("Display readback did not match the requested mode")
        return option


async def _read_control_params(exchange, guid: bytes) -> Params:
    """Retry only the read-only request if a newly connected device is not ready."""
    for attempt_timeout in PARAMS_READ_TIMEOUTS:
        try:
            async with asyncio.timeout(attempt_timeout):
                return decode_params(await exchange(PARAMS, request_params(guid)), guid)
        except TimeoutError:
            continue
    raise TimeoutError("No parameter response")


async def set_setting(
    client: Any,
    guid: bytes,
    key: str,
    option: str,
    *,
    timeout: float = 90,
) -> Params:
    """Read, modify exactly one byte, write, and verify the entire settings block."""
    stage = "notification subscription"
    try:
        async with _control_session(client, guid, timeout) as exchange:
            if key not in SETTING_FIELDS or option not in SETTING_FIELDS[key][1].values():
                raise ProtocolError("Unsupported setting or value")
            stage = "initial parameter read"
            initial = await _read_control_params(exchange, guid)
            desired = initial.settings.with_option(key, option)
            if desired == initial.settings.block:
                return initial
            stage = "settings write or acknowledgement"
            _require_ack(await exchange(SETTINGS, request_settings(guid, desired)))
            stage = "settings readback"
            confirmed = await _read_control_params(exchange, guid)
            if confirmed.settings.block != desired or confirmed.display_code != initial.display_code:
                raise ProtocolError("Settings readback did not match the requested block")
            return confirmed
    except TimeoutError:
        raise ControlTimeout(f"Timeout during {stage}") from None
