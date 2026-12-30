"""M10+ measurement layout. All multibyte values are big-endian."""

from __future__ import annotations

from dataclasses import dataclass
from struct import unpack_from

from .framing import CURRENT, PARAMS, PUSH, ProtocolError, validate_frame


DISPLAY_MODES = {1: "pm25", 2: "aqi", 3: "co2", 4: "tvoc", 5: "auto"}
SETTING_FIELDS = {
    "temperature_unit": (0, {1: "celsius", 2: "fahrenheit"}),
    "aqi_standard": (3, {0: "epa_2012", 1: "epa_2024"}),
    "audible_alerts": (4, {0: "off", 1: "on"}),
    "clock_format": (7, {1: "12h", 2: "24h"}),
}


@dataclass(frozen=True, slots=True)
class Settings:
    block: bytes

    def option(self, key: str) -> str | None:
        index, options = SETTING_FIELDS[key]
        return options.get(self.block[index])

    def with_option(self, key: str, option: str) -> bytes:
        if key not in SETTING_FIELDS:
            raise ProtocolError("Unsupported setting")
        index, options = SETTING_FIELDS[key]
        value = next((code for code, name in options.items() if name == option), None)
        if value is None:
            raise ProtocolError("Unsupported setting value")
        return self.block[:index] + bytes((value,)) + self.block[index + 1:]


@dataclass(frozen=True, slots=True)
class Params:
    settings: Settings
    display_code: int

    @property
    def display_mode(self) -> str | None:
        return DISPLAY_MODES.get(self.display_code)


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
    settings: Settings | None = None

    @property
    def firmware_version(self) -> str:
        # The M10+ app labels raw firmware 26 (0x001A) as version 2.6.
        return f"{self.firmware // 10}.{self.firmware % 10}"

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

def decode_params(frame: bytes, guid: bytes) -> Params:
    """Extract the eight writable bytes, excluding battery, display and firmware."""
    if validate_frame(frame, guid) != PARAMS or len(frame) != 27 or frame[2] != 0x17:
        raise ProtocolError("Unexpected M10+ params reply")
    return Params(Settings(frame[15:22] + frame[23:24]), frame[22])


def decode_display_params(frame: bytes, guid: bytes) -> str | None:
    return decode_params(frame, guid).display_mode
