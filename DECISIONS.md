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

- Display writes: user-observed iOS traffic confirms opcode 0x8B, values 1–5, constant ACK body 1 and subsequent 0x84 read. Validate the params readback before publishing new state. Captures contain a private device GUID; do not commit them. Synthetic tests use an unrelated GUID. Retain the diagnostic sensor for existing dashboards; add a separate select entity.

- Display state correction (0.2.1): user reports automatic mode despite selecting another page. Poll 0x84 explicitly and use the same validated params decoder as display writes; never overwrite configured mode with the measurement page. Bound optional readback to five seconds and preserve valid measurements when it fails. Actual params offset still requires hardware verification.

- Timeout adjustment (0.2.2): physical display changes work but verification can time out. Increase the display write/ACK/readback session budget from 20 to 60 seconds and optional poll settings readback from 5 to 30 seconds. Leave connection and measurement timeouts, strict validation and no-resend policy unchanged.

- Polling interval control (0.2.3): move the existing integration option to a device-page number input, preserve the options key and defaults, use whole minutes, keep it writable even when readings are unavailable, and apply changes without reloading. Schedule a background refresh to reschedule the old polling deadline unless polling is disabled.

- Device settings controls (0.3.0): the full PacketLogger capture confirms the shared 0x82 eight-byte write and its projection from 0x84. Preserve undocumented fields using a fresh read-modify-write cycle; verify all eight bytes and unchanged display after ACK. Never commit the capture or device GUID. Use separate selects for display temperature unit, clock format and EPA AQI standard. Allow 90 seconds for the three exchanges; no automatic write retries. Native HA temperature data remains Celsius.

- Audible alerts (0.3.1): full capture confirms writable block byte 4, 0 off and 1 on. Expose a switch, using the existing read-modify-write transaction and strict readback. Calibration is explicitly deferred; no calibration command is implemented or guessed.

- Settings read retry (0.3.2): the Linux capture establishes MTU 247, so the 23-byte settings command fits. The first 0x84 request was unanswered during the capture and no 0x82 write occurred. Retry only read-only params requests (5/10/15 second budgets), preserve the 90-second session deadline, strict readback, and the single-write policy. Surface the stage of a timeout without identifiers.

- Firmware display (0.3.3): app reports 2.6 for raw value 26. Present integer firmware as major.minor tenths while retaining raw data in diagnostics. Confirm the encoding on another firmware version when available. User confirms Celsius/Fahrenheit and audible alerts now work on physical hardware. Delayed UI submission reported; diagnose HA action dispatch separately from BLE execution.

- Keep connect-on-demand and serialized operations: user accepts the observed ~30-second latency and prefers the documented device-page navigation workflow. Do not add a persistent BLE connection solely to reduce latency. Document focus-loss behavior as observed, not as a proven frontend implementation detail.
