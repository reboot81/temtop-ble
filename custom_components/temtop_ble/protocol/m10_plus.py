"""M10+ measurement layout. All multibyte values are big-endian."""

from __future__ import annotations

from dataclasses import dataclass
from struct import unpack_from

from .framing import CURRENT, PARAMS, PUSH, ProtocolError, validate_frame


DISPLAY_MODES = {1: "pm25", 2: "aqi", 3: "co2", 4: "tvoc", 5: "auto"}


@dataclass(frozen=True, slots=True)
class Reading:
    pm25: float
    temperature: float
    humidity: int
    aqi: int
    co2: int
    tvoc_raw: int
    battery_bars: int | None
    firmware: int
    display_mode: str | None = None

    @property
    def battery(self) -> int | None:
        return None if self.battery_bars is None else self.battery_bars * 25


def decode(frame: bytes, guid: bytes) -> Reading | None:
    command = validate_frame(frame, guid)
    if command not in (CURRENT, PUSH):
        return None
    if len(frame) != 47:
        raise ProtocolError("Unsupported M10+ measurement length")
    pm25, temperature, humidity, aqi, co2, tvoc = unpack_from(">HhHHHH", frame, 22)
    if humidity > 100:
        raise ProtocolError("Invalid M10+ humidity")
    bars = frame[34]
    return Reading(pm25 / 10, temperature / 10, humidity, aqi, co2, tvoc,
                   bars if bars <= 4 else None, unpack_from(">H", frame, 44)[0],
                   DISPLAY_MODES.get(frame[42]))

def decode_display_params(frame: bytes, guid: bytes) -> str | None:
    """Decode the configured display page from the parameter reply."""
    if validate_frame(frame, guid) != PARAMS or len(frame) != 27 or frame[2] != 0x17:
        raise ProtocolError("Unexpected M10+ params reply")
    return DISPLAY_MODES.get(frame[22])
