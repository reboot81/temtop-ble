# Status

Development preview, not production-ready.

- [x] Source layout, manifest, config flow, polling, seven sensor descriptions, redacted diagnostics and Swedish/English translations.
- [x] Offline synthetic decoder tests (checksum, GUID, signed temperature, 16-bit AQI, battery).
- [x] Async fake-client tests (read, failure fallback, timeout, cancellation).
- [x] Initial physical M10+ setup on Home Assistant 2026.12.4 with local UB500; all seven original sensors reported by user.
- [x] Offline display mode decoder and diagnostic entity (v0.1.1).
- [ ] Verify display state against all physical screen modes; capture vendor app write command if supported.
- [ ] Verify unload/options flow and sustained polling.
- [ ] Verify on a physical M10+; compare all values and snapshot response with display.
- [ ] Verify persistent BlueZ and local adapter, range, intermittent failures and proxy.
- [ ] Confirm TVOC units, battery bars and stable BLE identity.
- [ ] Add HA integration tests, validate HACS packaging and release.
