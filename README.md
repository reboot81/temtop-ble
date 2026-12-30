# Temtop BLE

**Local air quality monitoring and control for Home Assistant.**

[![Tests](https://github.com/reboot81/temtop-ble/actions/workflows/test.yml/badge.svg)](https://github.com/reboot81/temtop-ble/actions/workflows/test.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.12%2B-18BCF2?logo=homeassistant&logoColor=white)](#installation)
[![Bluetooth LE](https://img.shields.io/badge/Bluetooth-LE-0875D1?logo=bluetooth&logoColor=white)](#features)
[![Languages](https://img.shields.io/badge/languages-EN%20%7C%20SV-64748B)](#languages)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Last commit](https://img.shields.io/github/last-commit/reboot81/temtop-ble)](https://github.com/reboot81/temtop-ble/commits/main/)

Monitor and control your **Temtop M10+** air quality meter directly from Home Assistant over Bluetooth Low Energy (BLE).

Fully local device communication. No MQTT, Temtop account, vendor cloud or separate container. Uses Home Assistant's built-in Bluetooth manager for discovery and connections.

**Status:** Development preview · [Changelog](CHANGELOG.md)

## Table of contents

- [Screenshots](#screenshots)
- [Features](#features)
- [Installation](#installation)
- [Setup](#setup)
- [Using the controls](#using-the-controls)
- [Languages](#languages)
- [Supported hardware](#supported-hardware)
- [Known limitations](#known-limitations)
- [Help wanted](#help-wanted)
- [Development](#development)
- [Acknowledgements](#acknowledgements)

## Screenshots

Actual Temtop M10+ device page in Home Assistant (version 0.3.4).

| Sensors and diagnostics | Controls |
| :---: | :---: |
| <img src="docs/images/sensors.webp" alt="Home Assistant air quality sensors and battery diagnostics" width="370"> | <img src="docs/images/controls.webp" alt="Home Assistant Temtop M10+ controls" width="370"> |

## Features

- Automatic Bluetooth discovery, with manual selection of discovered monitors.
- Air quality measurements, battery diagnostics and device firmware information.
- Device settings accessible directly from the Home Assistant device page.
- Verified settings readback, configurable polling and English/Swedish translations.

### Sensors

| Entity | Unit |
| --- | --- |
| PM2.5 | µg/m³ |
| Carbon dioxide (CO₂) | ppm |
| Temperature | °C |
| Humidity | % |
| Air quality index (AQI) | Device-reported index |
| TVOC | Device-reported value; unit to be confirmed |
| Battery | % (estimated from battery bars) |
| Display mode | Current setting (diagnostic) |

### Controls

| Entity | Options |
| --- | --- |
| Polling interval | 1–60 minutes; default 5 |
| Display mode | PM2.5, AQI, CO₂, TVOC, automatic |
| Temperature unit | Celsius / Fahrenheit |
| Clock format | 12 / 24 hours |
| AQI standard | EPA NAAQS 2012 / 2024 |
| Audible alerts | On / Off |

The temperature unit control changes the monitor's display, not the native Celsius measurement in Home Assistant. Control entities are usable in dashboards, scripts and automations.

## Installation

### Home Assistant Marketplace (recommended)

1. Open **Settings → Marketplace** and connect GitHub if prompted.
2. Select **Add from link** and enter `https://github.com/reboot81/temtop-ble`
3. Add it as an integration, if prompted for a type.
4. Open **Temtop BLE**, install it and restart Home Assistant.

See the [Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/#custom-repositories). This is a custom repository, not a built-in Home Assistant integration.

### Manual installation

Copy the [`custom_components/temtop_ble`](custom_components/temtop_ble) directory from this repository into your Home Assistant configuration directory:

```text
config/
└── custom_components/
    └── temtop_ble/
```

Restart Home Assistant.

## Setup

1. Ensure Home Assistant has a working Bluetooth adapter and the M10+ is powered on.
2. Close the Temtop mobile app.
3. Go to **Settings → Devices & services**.
4. Add the discovered monitor, or select **Add integration → Temtop BLE** and choose the device.
5. Wait for the first BLE snapshot to complete. Initial setup or startup may take a little while (31 seconds after a restart in the tested setup).
6. On the device page, adjust the polling interval if needed. No YAML configuration is required.

## Using the controls

The integration establishes a new BLE connection for every polling session or device control operation, then disconnects. The monitor's Bluetooth icon may turn on and off as a result.

Settings changes are performed one at a time and verified by reading them back. A change can take around 30 seconds in the tested setup, including connection establishment and reply handling. An unconfirmed write is not automatically repeated.

On the reported Home Assistant device page, changes may be submitted only when the control loses focus. When changing several settings:

1. Change one setting, then navigate back from the device page.
2. Reopen the device page in the integration.
3. Confirm the previous change has completed before making the next one.

This is an observed UI workaround, not a Bluetooth protocol requirement.

## Languages

English and Swedish are included and tested. Home Assistant supplies translations for standard sensor types; this integration translates its own controls and setup messages. Entity names are generated in the system language when the entities are created, while the interface follows the user profile. Changing the language does not necessarily rename existing entity IDs.

## Supported hardware

| Model | Firmware | Tested environment | Verified |
| --- | --- | --- | --- |
| Temtop M10+ | 2.6 | Home Assistant Container 2026.12.4, TP-Link UB500 | Discovery, sensors, display control, Celsius/Fahrenheit, clock format, audible alerts, English and Swedish UI, successful restart (31 s initialization) |

Other Temtop models are not yet supported. Bluetooth proxies must support active connections; proxy compatibility has not been verified.

## Known limitations

- Battery percentage is estimated from the monitor's battery bars.
- AQI standard is implemented but still awaits individual verification in Home Assistant.
- Measurement entities become unavailable on failed polling. The local polling interval control remains available while the integration is loaded.
- Close the mobile app when using the integration: the monitor accepts one BLE connection at a time.

Calibration, OTA firmware upgrades and historical data import are not implemented. See [STATUS.md](STATUS.md) for the development backlog.

## Help wanted

Contributions to protocol research and additional hardware support are welcome.

- **TVOC:** confirm the unit of the device-reported value using the monitor, vendor app or documentation.
- **M10+ BLE protocol:** help identify the remaining undocumented measurement and settings fields, with before-and-after observations where possible.
- **Other Temtop models:** M10, M10i, C1+, S1 and S1+ are potential candidates. Share verified GATT UUIDs, packet layouts and model-specific observations, or open a pull request with a tested decoder.
- **Bluetooth proxies:** report results with active ESPHome Bluetooth proxy connections, including hardware and Home Assistant versions.

Open a [GitHub issue](https://github.com/reboot81/temtop-ble/issues) or submit a pull request. Please include model, firmware and reproducible observations, and remove Bluetooth addresses, device identifiers and other private data before sharing captures.

## Development

```sh
python -m unittest discover -s tests -v
python -m compileall -q custom_components
```

- [Architecture](ARCHITECTURE.md)
- [Design decisions](DECISIONS.md)
- [Project status](STATUS.md)
- [Changelog](CHANGELOG.md)

Report bugs or request features through [GitHub Issues](https://github.com/reboot81/temtop-ble/issues).

## Acknowledgements

This integration builds on the reverse-engineering work of the Temtop community. Thanks to:

- **[innonate/temtop-m10-mqtt](https://github.com/innonate/temtop-m10-mqtt)** (MIT) — documented the M10+ BLE service and notification UUIDs, 47-byte measurement layout, sensor scaling and checksum. Its call for a native Home Assistant integration helped motivate this project.
- **[er0603/temtop-m10plus-cli](https://github.com/er0603/temtop-m10plus-cli)** (MIT) — expanded M10+ protocol knowledge with device identification, request framing, parameter readback, battery bars and display-mode decoding.
- **[JohnJocoo/hacs-temtop](https://github.com/JohnJocoo/hacs-temtop)** (Apache 2.0) — provided a useful reference for Home Assistant-managed BLE sessions and the related C1+ device protocol.

The implementation is independently written. Additional M10+ control commands were analyzed using captures from the Temtop mobile app. The controls verified in Home Assistant are listed under Supported hardware. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for licensing and protocol references.

Licensed under [Apache 2.0](LICENSE).
