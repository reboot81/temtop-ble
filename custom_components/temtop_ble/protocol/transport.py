"""One bounded GATT session. The caller supplies a managed BLE client."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from .framing import (
    DISPLAY_MODE, NOTIFY_UUID, PARAMS, WRITE_UUID, ProtocolError, request_current,
    request_display_mode, request_params, validate_frame,
)
from .m10_plus import DISPLAY_MODES, Reading, decode_display_params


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
    params: asyncio.Future[str | None] | None = None

    def notify(_characteristic: Any, raw: bytearray) -> None:
        frame = bytes(raw)
        if params is not None and not params.done():
            try:
                mode = decode_display_params(frame, guid)
            except ProtocolError:
                pass
            else:
                params.set_result(mode)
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
        mode = None
        params = loop.create_future()
        try:
            async with asyncio.timeout(params_timeout):
                await client.write_gatt_char(WRITE_UUID, request_params(guid), response=False)
                mode = await params
        except Exception:
            pass
        return replace(reading, display_mode=mode)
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


async def set_display_mode(
    client: Any,
    guid: bytes,
    option: str,
    *,
    timeout: float = 60,
) -> str:
    """Set an M10+ display page and verify the actual params readback."""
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
        page = next((value for value, name in DISPLAY_MODES.items() if name == option), None)
        if page is None:
            raise ProtocolError("Unsupported display mode")
        async with asyncio.timeout(timeout):
            await client.start_notify(NOTIFY_UUID, notify)
            ack = await exchange(DISPLAY_MODE, request_display_mode(guid, page))
            # The ACK's body is 1 for every accepted page, not an echo of the page.
            if len(ack) != 16 or ack[2] != 0x0C or ack[14] != 1:
                raise ProtocolError("Display change was not acknowledged")
            params = await exchange(PARAMS, request_params(guid))
            if decode_display_params(params, guid) != option:
                raise ProtocolError("Display readback did not match the requested mode")
            return option
    finally:
        if pending is not None and not pending.done():
            pending.cancel()
        await _close(client)
