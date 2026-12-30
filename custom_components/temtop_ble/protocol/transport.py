"""One bounded GATT session. The caller supplies a managed BLE client."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from .framing import NOTIFY_UUID, WRITE_UUID, ProtocolError, request_current
from .m10_plus import Reading


async def read_snapshot(
    client: Any,
    guid: bytes,
    decode: Callable[[bytes, bytes], Reading | None],
    *,
    timeout: float = 65,
) -> Reading:
    loop = asyncio.get_running_loop()
    result: asyncio.Future[Reading] = loop.create_future()

    def notify(_characteristic: Any, raw: bytearray) -> None:
        if result.done():
            return
        try:
            reading = decode(bytes(raw), guid)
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
            return await result
    finally:
        if not result.done():
            result.cancel()
        try:
            async with asyncio.timeout(5):
                if client.is_connected:
                    await client.stop_notify(NOTIFY_UUID)
        except Exception:
            pass
        finally:
            # Release the single connection even if notification cleanup fails.
            await client.disconnect()
