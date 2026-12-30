# Architecture

Home Assistant Bluetooth manager resolves a current connectable BLEDevice per poll. A single DataUpdateCoordinator per config entry performs a GATT session using bleak-retry-connector and publishes a complete measurement snapshot to all seven sensors. There is no private scanner or adapter selection. The configured advertisement GUID is encoded as decimal byte pairs. The device's BLE address is used for discovery and registry identity, assuming it is stable (to be tested).

The transport subscribes to notifications, tries the read-only 0x80 request, and accepts a valid 0x80 or 0xE1 measurement. It waits at most 65 seconds for measurements, then up to 30 additional seconds for the optional M10+ settings response, and disconnects in a finally block. The connect helper has bounded attempts. The parser rejects unsupported frame sizes, header/checksum/GUID errors and humidity above 100. Invalid battery bars become unknown.

The model registry separates shared framing and transport from the M10+ decoder. Add a model only after capturing and validating its advertisement, frame format, sensor semantics and scaling. Extend entity descriptions per model before supporting another model.

Diagnostics expose only model, firmware, update interval and successful-update status. Neither device identity nor raw frames are included.

The measurement decoder still recognizes the M10+ display page in byte 42, but this value is no longer authoritative for the configured display mode. Every snapshot requests 0x84 after receiving measurements, and publishes only a validated settings reply (byte 22). Missing, invalid, or unknown settings replies leave the display mode unknown; valid measurements remain available. The read-only sensor and select share this state.

## Display control

The M10+ select entity uses a single managed GATT session with a 60-second timeout for subscription, write ACK and parameter readback combined (excluding connection setup and cleanup). A per-device lock serializes it against polling and other display changes. Subscribe to notifications, write opcode 0x8B (one-byte page code 1–5, without ATT response), validate the 16-byte ACK with body 0x01, then request parameters using 0x84. Only accept the requested page if the 27-byte params reply (byte 22) confirms it. Both replies must match the device GUID and checksum; no raw identifiers are logged. The read-only display sensor and select share the confirmed state. Only the display field is updated; existing sensor readings and polling schedule are preserved. No command is automatically resent after a write failure or timeout.

## Polling interval control

The device page exposes a local NumberEntity (1–60 whole minutes). It has no entity category so it appears under Controls, and no BLE dependency once the entry is loaded. It reads and writes the same config entry options key, preserving existing values and unrelated options. The old options flow and reload listener are removed. A change persists via async_update_entry, sets the coordinator update interval and requests a debounced refresh in a config-entry-owned background task to reset the old deadline. If polling is disabled, only the saved interval changes. No reload or additional BLE connection path is needed.


## M10+ settings block

A complete settings capture confirms that the 27-byte 0x84 parameter reply contains battery at absolute byte 14, the writable block in bytes 15–21 and 23 (zero-based, inclusive), configured display at byte 22 and firmware at bytes 24–25. The 23-byte 0x82 write contains the eight writable bytes in that order. Within the writable block, byte 0 is temperature unit (1 Celsius, 2 Fahrenheit), byte 3 is EPA AQI standard (0 2012, 1 2024), byte 4 is audible alerts (0 off, 1 on), and byte 7 is clock format (1 12-hour, 2 24-hour). Other bytes are opaque and must be copied unchanged from a fresh validated reply, not populated with constants. The clock and AQI mappings follow the user's stated capture sequence; the temperature unit mapping follows the earlier capture.

All three settings selects and the audible alerts switch use the same per-device coordinator lock and a 90-second combined subscription and exchange deadline, excluding connection setup and cleanup. Read 0x84 first, skip the write if the target already matches, otherwise send 0x82 with the updated block, verify the 16-byte ACK, then request 0x84 again. Only publish confirmed state if all eight bytes match and the display page is unchanged. No retries of uncertain writes. Polls use the same decoder, returning unknown settings when replies are missing or invalid while preserving measurements.

Settings control tolerates unanswered read-only parameter requests: up to three requests, waiting 5, 10 and 15 seconds respectively, within the existing 90-second overall budget. This applies to both initial reads and verification reads, not writes. Timeout errors identify subscription, initial parameter read, write/ACK or readback. An eight-second Linux HCI capture showed a negotiated 247-byte MTU, initial 0x84 write with no response in the captured interval, and no 0x82 write. The retry policy addresses this observed stall but hardware verification is pending.

Firmware is retained as a raw integer, with a decimal-tenths version string used by all device entities. Raw 26 is shown as 2.6, matching the M10+ app. This formatting is inferred from the confirmed firmware example and should be checked on later firmware versions.

## Connection lifecycle and UI behavior

Each operation opens and closes its own managed connection under the per-device lock. The user observed the physical Bluetooth icon toggle and an audible-alert change take approximately 30 seconds. The contribution of connection establishment, lock wait and response timing has not been measured separately. The user prefers the current connect-on-demand behavior over a persistent connection. The reported device-page workflow is to select a value, leave the control, navigate back, reopen the device and wait for confirmation before making another change. No custom frontend behavior or continuous BLE session is introduced.
