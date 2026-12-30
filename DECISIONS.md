# Decisions

- Native HACS integration, not MQTT or a standalone daemon.
- Use HA-managed discovery and BLEDevice resolution; no independent scanner.
- Start with M10+ only, advertise no support for C1+ or S1+.
- Five minute polling default, configurable from 1 to 60 minutes.
- Report battery as an estimated percentage from bars, not an exact charge.
- TVOC raw until the unit is confirmed. No history or settings writes in MVP.
- Keep checksum, GUID and length validation strict. No lenient production mode.
- Apache-2.0 for original code; credit the protocol research, with preserved notices for any reused material.
- Target HA 2026.12 initially. Confirm actual dependencies and runtime compatibility before advertising support.

- Display mode readback uses byte 42 of the validated 47-byte frame, per upstream protocol research. Do not send a guessed settings write; capture and validate the actual command before implementing a SelectEntity.
