# Status

Development preview, not production-ready.

- [x] Source layout, manifest, config flow, polling, seven sensor descriptions, redacted diagnostics and Swedish/English translations.
- [x] Offline synthetic decoder tests (checksum, GUID, signed temperature, 16-bit AQI, battery).
- [x] Async fake-client tests (read, failure fallback, timeout, cancellation).
- [x] Initial physical M10+ setup on Home Assistant 2026.12.4 with local UB500; all seven original sensors reported by user.
- [x] Offline display mode decoder and diagnostic entity (v0.1.1).
- [x] User capture of original iOS app writes for all five display modes (0x8B), ACK and 0x84 request.
- [x] Implement M10+ select control with validated ACK and parameter readback; offline transport tests.
- [x] Correct display-state polling in v0.2.1; synthetic tests cover conflicting measurement/parameter values and absent, corrupt or unknown settings replies.
- [x] User reports physical display changes work, but control verification can exceed the old timeout.
- [x] Increase control and optional parameter readback timeouts in v0.2.2; exercise both default timeout budgets offline.
- [ ] Verify v0.2.2 confirmation and readback on physical M10+ in Home Assistant.
- [x] Move polling interval to a device-page number control in v0.2.3; offline tests with simulated HA APIs verify persistence, bounds, unchanged value, disabled polling and setup.
- [ ] Verify device-page placement, restart persistence, unload and sustained polling on Home Assistant.
- [ ] Verify on a physical M10+; compare all values and snapshot response with display.
- [ ] Verify persistent BlueZ and local adapter, range, intermittent failures and proxy.
- [ ] Confirm TVOC units, battery bars and stable BLE identity.
- [ ] Add HA integration tests, validate HACS packaging and release.

- [x] Parse full user capture offline, map the 0x82 settings block and implement the three select controls with strict read-modify-write verification (v0.3.0).
- [ ] Verify AQI standard control and temperature reading on physical M10+; ensure AQI standard changes only AQI calculation and all other settings remain intact.

- [x] Add audible alerts switch from full capture (v0.3.1); synthetic round-trip tests preserve unrelated bytes.
- [ ] Verify audible alerts switch and all other settings on the physical monitor.
- [ ] TODO (deferred): calibration. Document the vendor procedure and prerequisites, capture the complete BLE exchange and verify which sensors and stored values are affected before implementing a deliberately invoked control. Do not send unknown calibration commands.

- [x] Analyze Linux HCI capture: MTU 247; initial params request sent without a reply in the captured eight seconds; no settings write observed.
- [x] Add bounded read-only retries and timeout stage diagnostics in v0.3.2; offline tests cover transient and persistent read failures and a missing ACK without repeating writes.
- [ ] Verify v0.3.2 settings control on physical M10+; capture the full operation until completion or error if it still fails.

- [x] User confirms audible alerts and Celsius/Fahrenheit controls work in v0.3.2 on physical hardware.
- [x] Display raw firmware 26 as 2.6 to match the vendor app (v0.3.3).
- [ ] Verify device registry display and firmware encoding on additional versions.
- [x] Document user-observed focus-loss behavior, Bluetooth icon toggling, ~30-second operation latency and the navigate-back/reopen workflow. User accepts current behavior.
- [ ] Optional future investigation: measure the contribution of connection establishment, lock wait and BLE request timing if latency becomes a concern.
- [ ] TODO (deferred): OTA upgrade; no BLE transfer captured when app reported current firmware as latest.

- [x] Add phone-disconnection and setup-latency guidance to the discovery and manual setup dialogs in English and Swedish (v0.3.4).

- [x] User reports successful operation after Home Assistant restart (31-second initialization), with English and Swedish verified. Add actual device-page screenshots to README.

- [x] User confirms clock format control works on physical M10+.
- [x] Rename translated TVOC entity to TVOC without an unverified concentration unit; stable unique ID and device-reported value are unchanged (v0.3.5).
