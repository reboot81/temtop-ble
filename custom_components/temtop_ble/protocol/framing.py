"""Temtop vendor GATT framing and validation."""

from __future__ import annotations

SERVICE_UUID = "00010203-0405-0607-0809-0a0b0c0d1910"
NOTIFY_UUID = "00010203-0405-0607-0809-0a0b0c0d2b10"
WRITE_UUID = "00010203-0405-0607-0809-0a0b0c0d2b11"
CURRENT = 0x80
SETTINGS = 0x82
PARAMS = 0x84
DISPLAY_MODE = 0x8B
PUSH = 0xE1


class ProtocolError(ValueError):
    """Invalid or unsupported frame."""


def guid_from_name(name: str) -> bytes:
    """Encode the decimal pairs, not hexadecimal, in the advertised GUID."""
    prefix, sep, digits = name.partition("_")
    if prefix != "M10+" or not sep or len(digits) != 20 or not digits.isascii() or not digits.isdigit():
        raise ProtocolError("Invalid M10+ advertised name")
    return bytes(int(digits[i:i + 2]) for i in range(0, 20, 2))


def checksum(data: bytes) -> int:
    return sum(data) & 0xFF


def _request_payload(guid: bytes, command: int, payload: bytes) -> bytes:
    if len(guid) != 10 or any(value > 99 for value in guid):
        raise ProtocolError("Invalid device GUID")
    frame = bytes((0x5A, 0xA5, len(payload) + 11, command)) + guid + payload
    return frame + bytes((checksum(frame[2:]),))


def _request(guid: bytes, command: int, value: int) -> bytes:
    return _request_payload(guid, command, bytes((value,)))


def request_settings(guid: bytes, block: bytes) -> bytes:
    if len(block) != 8:
        raise ProtocolError("Invalid M10+ settings block length")
    return _request_payload(guid, SETTINGS, block)


def request_current(guid: bytes) -> bytes:
    return _request(guid, CURRENT, 1)


def request_params(guid: bytes) -> bytes:
    return _request(guid, PARAMS, 1)


def request_display_mode(guid: bytes, mode: int) -> bytes:
    if mode not in range(1, 6):
        raise ProtocolError("Unsupported display mode")
    return _request(guid, DISPLAY_MODE, mode)


def validate_frame(frame: bytes, guid: bytes) -> int:
    if len(frame) < 15 or frame[:2] != b"\xD5\xC8":
        raise ProtocolError("Invalid header or frame length")
    if checksum(frame[2:-1]) != frame[-1]:
        raise ProtocolError("Invalid checksum")
    if frame[4:14] != guid:
        raise ProtocolError("Frame belongs to a different device")
    return frame[3]
