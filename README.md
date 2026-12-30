# Temtop BLE

Experimental native Home Assistant custom integration for the Temtop M10+ air quality monitor. No MQTT, vendor cloud or separate container. Uses Home Assistant's Bluetooth manager for discovery and active GATT connections.

**Status: 0.3.3 development preview.** Version 0.1.0 was reported working on a physical M10+ with Home Assistant 2026.12.4 and a local TP-Link UB500; all seven initial entities appeared. Version 0.2.0 adds experimental display control, based on a real M10+ iOS Bluetooth trace. All five command values are documented; the user reports that display writes work, but confirmation can time out. Version 0.2.1 reads the configured display mode from the parameter reply during every poll rather than trusting the measurement page. Version 0.2.2 increases the display control session timeout from 20 to 60 seconds and the optional settings readback during polling from 5 to 30 seconds. Version 0.2.3 moves the polling interval from integration options to a number control on the device page. Version 0.3.0 adds experimental Celsius/Fahrenheit, 12/24-hour clock and EPA NAAQS 2012/2024 controls. Version 0.3.1 adds an audible alerts switch. Version 0.3.2 retries unanswered read-only parameter requests in settings control sessions and reports the timeout stage. Version 0.3.3 displays firmware 26 as 2.6, matching the vendor app; the user confirmed the audible alerts and Celsius/Fahrenheit controls work with 0.3.2. Bluetooth Proxy compatibility is a design goal, not a verified feature.

## Installation

Requires Home Assistant 2026.12 or newer (initial target, not a verified compatibility range), working Bluetooth, and a powered-on M10+. Close the Temtop mobile app; the device accepts one connection at a time.

- In HACS, add this repository URL as a custom repository, category Integration, download Temtop BLE, and restart Home Assistant. Alternatively copy `custom_components/temtop_ble` into the corresponding Home Assistant config directory and restart.
- Navigate to Settings > Devices & services. Accept the discovered monitor or add Temtop BLE manually.
- On the monitor device page, use the Polling interval number control (1–60 minutes, default 5). Existing settings are preserved. Changes apply without reloading the integration.

## Entities

PM2.5 (µg/m³), temperature (°C), humidity (%), AQI (device-reported index), CO₂ (ppm), TVOC (raw; concentration unit not yet confirmed), battery (estimated from 0–4 bars). Display mode is exposed as both a diagnostic enum and a select control (PM2.5, AQI, CO₂, TVOC, automatic); values outside the documented range are unknown. The configured display mode is read via a separate device-parameter request on every poll and after every control operation. Missing or invalid settings replies leave the display mode unknown without discarding valid measurements. Control is not optimistic. Close the phone app before using the control. Three additional select controls configure the monitor temperature display unit, clock format and AQI standard; a switch turns audible alerts on or off. Each change reads current settings, modifies only the target byte, writes the complete device settings block and verifies the returned block; unknown or missing settings replies are not guessed. The HA temperature sensor continues to report native Celsius, independent of the monitor display setting. Firmware is shown in device information. Values are recorded by Home Assistant's Recorder.

## Using the controls

The integration opens a new BLE connection for each polling session or device control operation and closes it when finished. The Bluetooth icon on the monitor may turn on and off as a result. Operations are serialized and settings are read back before being reported as confirmed. A settings change has taken around 30 seconds in testing on a local Bluetooth adapter; this is not a guaranteed response time. Connection setup and waiting for parameter replies contribute to the perceived delay. The exact timing breakdown has not been measured.

On the reported Home Assistant device page, a selection can appear to take effect only after the control loses focus. If changing multiple settings:

1. Change one setting and click elsewhere to leave the control.
2. Navigate back from the device page, then reopen the integration and its device page.
3. Confirm the previous change has completed before making the next one.

This is a user-tested workflow for the observed interface behavior, not an additional BLE protocol requirement. Avoid sending several changes in quick succession, and keep the Temtop mobile app closed while using the integration.

## Limitations

Only M10+ is supported. A shared GATT service does not imply matching model payloads. Frames must be 47 bytes and match the actual device GUID and checksum. The read-only snapshot opcode is attempted first, with unsolicited notifications as fallback. There is no history import, pairing, charging detection, calibration or support for writes beyond the documented display and settings controls. Calibration is deferred to a future version. Settings writes have synthetic transport tests; Celsius/Fahrenheit and audible alerts have been verified by the user on a physical M10+, while clock format and AQI standard still need physical Home Assistant verification. Negative temperature and lower battery levels are covered by synthetic tests, not verified device captures. On failed polling the measurement and display entities become unavailable; the local polling interval control remains available while the integration is loaded. Bluetooth proxies must support active connections.

## Development

```sh
python -m unittest discover -s tests -v
python -m compileall -q custom_components
```

See [ARCHITECTURE.md](ARCHITECTURE.md), [DECISIONS.md](DECISIONS.md), [STATUS.md](STATUS.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Independent project, not affiliated with Temtop or Elitech.
