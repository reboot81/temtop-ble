# Architecture

Home Assistant Bluetooth manager resolves a current connectable BLEDevice per poll. A single DataUpdateCoordinator per config entry performs a GATT session using bleak-retry-connector and publishes a complete measurement snapshot to all seven sensors. There is no private scanner or adapter selection. The configured advertisement GUID is encoded as decimal byte pairs. The device's BLE address is used for discovery and registry identity, assuming it is stable (to be tested).

The transport subscribes to notifications, tries the read-only 0x80 request, and accepts a valid 0x80 or 0xE1 measurement. It waits at most 65 seconds for the session and disconnects in a finally block. The connect helper has bounded attempts. The parser rejects unsupported frame sizes, header/checksum/GUID errors and humidity above 100. Invalid battery bars become unknown.

The model registry separates shared framing and transport from the M10+ decoder. Add a model only after capturing and validating its advertisement, frame format, sensor semantics and scaling. Extend entity descriptions per model before supporting another model.

Diagnostics expose only model, firmware, update interval and successful-update status. Neither device identity nor raw frames are included.

The M10+ display page in byte 42 maps to a diagnostic enum; unknown values are reported as unknown rather than rejecting otherwise valid measurements. Future display writes must use the same managed BLE session path as polling and verify the resulting reported state.
