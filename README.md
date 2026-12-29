# FanBridge 0.1.0 — initial hardware prototype

FanBridge is a Linux USB-serial fan controller prototype for a XIAO RP2350 and a SATA-powered PWM hub. This source ZIP contains the Ubuntu-side Python application and a separate Arduino sketch under `firmware/` for convenience; the sketch is intended to be maintained/flashed separately from the Linux package.

## Install

Extract the ZIP, enter `FanBridge/`, then run:

```bash
sudo ./install.sh
sudo fanbridge setup
sudo systemctl start fanbridge.service
```

The installer installs Python 3, pyserial and lm-sensors using APT. It does **not** configure a Linux hwmon driver for the serial RPM value. The current prototype reports measured RPM through `fanbridge speed`/`fanbridge status`; `sensors` integration is not implemented because that requires a real kernel hwmon bridge/driver, not an lm-sensors config entry.

## Firmware

Open `firmware/FanBridge_XIAO_RP2350.ino` in Arduino IDE with the Earle Philhower RP2040/RP2350 core and Adafruit NeoPixel library. Select the XIAO RP2350 board and flash. Verify board-core pin aliases and onboard RGB LED wiring against the exact board revision before flashing. The firmware uses D0/GPIO26 for PWM and D1/GPIO27 for tach.

## Protocol

115200 baud, newline-delimited commands: `FANBRIDGE? 1`, `INSTALLED`, `ACTIVE`, `SET_PWM 0..100`, `PING`, `STOP`. Firmware reports `FANBRIDGE_DEVICE ...` and `RPM <integer>`.

## Current limitations — read before use

- This is an initial source prototype, not a validated release. It has not been tested on the user's exact hub/board/Ubuntu image.
- PWM generation depends on the selected Arduino RP2350 core's `analogWriteFreq()` support. Confirm the output is 25 kHz with suitable test equipment before connecting the hub.
- The fan hub's tach output must be verified. Firmware assumes 2 tach pulses/revolution and a single tach signal. Change `PULSES_PER_REV` if the hub/fan specification differs.
- Firmware's `STOP` and watchdog state request 100% PWM, but the exact electrical fail-safe behavior depends on the hub input interface.
- The RGB LED code assumes an addressable WS2812 LED on GPIO22 with power enable GPIO23; verify against the board revision.
- `fanbridge speed` reads live tach data only while the service/controller is active. The CLI's short connection can report no recent RPM sample.
- CPU temperature is read from coretemp hwmon; GPU temperature requires working `nvidia-smi`.
- `balanced` requires both CPU and GPU sensors. Missing selected sensors cause a safety fault and a STOP command.
- No per-fan RPM telemetry is claimed. The configured fan count and RPM range are metadata only.
- The `install.sh` is a local source installer, not the final signed APT repository installer. GitHub Pages, package signing, Debian build metadata and automated upgrades are not configured in this prototype.

## Configuration

`/etc/fanbridge/config.json` is created from `config/default.json`. The daemon runs as root via systemd to access serial and hwmon interfaces. Profiles adjust ramp start temperatures: Quiet +7°C, Balanced 0°C, Cool -7°C. PWM minimum defaults to 25%; full-speed is 100%.
