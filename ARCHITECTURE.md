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
