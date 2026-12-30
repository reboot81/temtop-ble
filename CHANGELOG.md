# Changelog

## 0.3.5

- Rename the TVOC entity to TVOC; its concentration unit remains to be confirmed.
- Record physical verification of the clock format control.
- Add a Help wanted section for protocol research and additional models.

## 0.3.4

- Clarify first-time setup: disconnect the phone, close the Temtop app and allow a couple of minutes for the initial connection.

## 0.3.3

- Present firmware as a version string (raw 26 → 2.6).
- Record physical verification of Celsius/Fahrenheit and audible alerts.
- Document connection latency and the device-page navigation workflow.

## 0.3.2

- Retry unanswered read-only settings requests without repeating writes.
- Report which stage of a settings operation timed out.

## 0.3.1

- Add audible alerts switch.
- Defer calibration to the backlog.

## 0.3.0

- Add temperature unit, clock format and AQI standard controls.
- Preserve other settings with a fresh read-modify-write transaction and verified readback.

## 0.2.3

- Move polling interval from integration options to the device page.

## 0.2.2

- Increase display-control and settings-readback timeouts.

## 0.2.1

- Read the configured display mode from the parameter reply during polling.

## 0.2.0

- Add experimentally verified display-mode command and select control.

## 0.1.1

- Add display-mode diagnostic sensor.

## 0.1.0

- Initial native M10+ integration with discovery, polling and seven sensor entities.
- Initial physical test on Home Assistant 2026.12.4 with a TP-Link UB500.
