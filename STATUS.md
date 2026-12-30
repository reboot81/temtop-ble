# Status

Development preview, not production-ready.

- [x] Source layout, manifest, config flow, polling, seven sensor descriptions, redacted diagnostics and Swedish/English translations.
- [x] Offline synthetic decoder tests (checksum, GUID, signed temperature, 16-bit AQI, battery).
- [x] Async fake-client tests (read, failure fallback, timeout, cancellation).
- [ ] Run with Home Assistant 2026.12 and verify setup/unload/options flow.
- [ ] Verify on a physical M10+; compare all values and snapshot response with display.
- [ ] Verify persistent BlueZ and local adapter, range, intermittent failures and proxy.
- [ ] Confirm TVOC units, battery bars and stable BLE identity.
- [ ] Add HA integration tests, validate HACS packaging and release.
