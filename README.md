# Temtop BLE

Experimental native Home Assistant custom integration for the Temtop M10+ air quality monitor. No MQTT, vendor cloud or separate container. Uses Home Assistant's Bluetooth manager for discovery and active GATT connections.

**Status: 0.1.0 development preview.** The protocol has offline tests; this integration has not yet been validated against a running Home Assistant installation or physical monitor. Bluetooth Proxy compatibility is a design goal, not a verified feature.

## Installation

Requires Home Assistant 2026.12 or newer (initial target, not a verified compatibility range), working Bluetooth, and a powered-on M10+. Close the Temtop mobile app; the device accepts one connection at a time.

- In HACS, add this repository URL as a custom repository, category Integration, download Temtop BLE, and restart Home Assistant. Alternatively copy `custom_components/temtop_ble` into the corresponding Home Assistant config directory and restart.
- Navigate to Settings > Devices & services. Accept the discovered monitor or add Temtop BLE manually.
- Configure the polling interval in the integration options (1–60 minutes; default 5).

## Entities

PM2.5 (µg/m³), temperature (°C), humidity (%), AQI (device-reported index), CO₂ (ppm), TVOC (raw; concentration unit not yet confirmed), battery (estimated from 0–4 bars). Firmware is shown in device information. Values are recorded by Home Assistant's Recorder.

## Limitations

Only M10+ is supported. A shared GATT service does not imply matching model payloads. Frames must be 47 bytes and match the actual device GUID and checksum. The read-only snapshot opcode is attempted first, with unsolicited notifications as fallback. There is no history import, pairing, charging detection or device settings write support. Negative temperature and lower battery levels are covered by synthetic tests, not verified device captures. On failed polling the entities become unavailable. Bluetooth proxies must support active connections.

## Development

```sh
python -m unittest discover -s tests -v
python -m compileall -q custom_components
```

See [ARCHITECTURE.md](ARCHITECTURE.md), [DECISIONS.md](DECISIONS.md), [STATUS.md](STATUS.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Independent project, not affiliated with Temtop or Elitech.
