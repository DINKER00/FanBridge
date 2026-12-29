# FanBridge 0.1.0 — initial hardware prototype

FanBridge is a Linux USB-serial fan controller prototype for a Seeed Studio XIAO RP2350 and a SATA-powered Ocypus PWM hub. **The minimum supported operating system is Ubuntu Server 20.04 LTS (Focal Fossa) or newer.** FanBridge requires Python 3.8 or newer, `python3-serial`, and `systemd`; older Ubuntu releases are not supported by the package's declared Python dependency. This repository contains the Ubuntu-side Python application. The Arduino sketch is kept in `firmware/` for convenient access in the source repository, but it is maintained and flashed separately from the Ubuntu package.

## Hardware

The planned hardware consists of:

- [Ocypus Delta EH10 PWM fan hub](https://www.amazon.com/Ocypus-Delta-EH10-Controller-Protection/dp/B0DS22F6BD/)
- [Seeed Studio XIAO RP2350 (pre-soldered)](https://www.amazon.com/Pre-Soldered-Microcontroller-MicroPython-CircuitPython-Interfaces/dp/B0DRNX2J6F/)
- [Female Dupont jumper wires (40-piece pack)](https://www.amazon.com/Chanzon-Female-Ribbon-Jumper-Dupont/dp/B09FP1WF8Q/)
- [USB-C data cable](https://www.amazon.com/Cable-3FT-LDLrui-Android-MacBook-Nintendo/dp/B08NXJKNNL/)

The EH10's main three-pin PWM IN connection is used for the control signals. Its separate ARGB connection is not used. Three individual female Dupont leads connect ground, PWM and tachometer; the hub receives its power through SATA. The +12 V pin is not connected to the XIAO.

| EH10 PWM IN signal | XIAO RP2350 |
| --- | --- |
| Ground | GND |
| PWM | GPIO26 / D0 |
| Tachometer | GPIO27 / D1 |

## One-command installation

To install FanBridge on Ubuntu Server, run this single command:

```bash
curl -fsSL https://raw.githubusercontent.com/DINKER00/FanBridge/main/install.sh | sudo bash
```

The installer builds and installs FanBridge as a Debian package, installs any missing runtime dependencies after asking permission, and preserves an existing `/etc/fanbridge/config.json`. If the signed FanBridge APT repository has already been published, the installer also registers it automatically. After that, FanBridge appears in normal APT update checks and is upgraded with:

```bash
sudo apt update
sudo apt upgrade
```

If the APT repository has not been published yet when you first install FanBridge, the package still installs, but automatic APT updates are not registered. Rerun the same installer command once the repository is live.

## Publishing the APT repository

The repository includes a GitHub Actions workflow at `.github/workflows/release-apt.yml`. It builds the `.deb`, signs the APT metadata, and publishes the repository to GitHub Pages when a `vX.Y.Z` tag is pushed. The tag must match `src/fanbridge/__init__.py`.

One-time GitHub setup:

1. Create a dedicated GPG signing key on a trusted computer and keep its private material out of Git. A passphrase-protected key is supported by the release workflow.
2. Get the key fingerprint and add the full fingerprint (without display spaces) as the repository Actions secret `APT_SIGNING_KEY_ID`.
3. Add the complete ASCII-armored output of `gpg --armor --export-secret-keys FINGERPRINT`, including both `BEGIN PGP PRIVATE KEY BLOCK` and `END PGP PRIVATE KEY BLOCK` lines, as `APT_SIGNING_PRIVATE_KEY`.
4. Add the key's passphrase as `APT_SIGNING_PASSPHRASE`. Do not share this value or commit it to the repository.
5. In the repository's **Settings → Pages**, select **GitHub Actions** as the build and deployment source.
6. Push a matching release tag, for example `v0.1.0` when the source version is `0.1.0`, or manually run the workflow from the Actions tab.

The workflow publishes the signed repository at `https://dinker00.github.io/FanBridge/`. The installer trusts the downloaded key only as the APT repository's signing key and APT verifies the signed repository metadata before accepting packages. Do not replace or commit the private signing key.

To build a package locally, run `packaging/build-deb.sh`. The resulting `fanbridge_VERSION_all.deb` is a normal Debian package and can also be installed directly with `sudo apt install ./fanbridge_VERSION_all.deb`. Once the signed repository is registered on a machine, FanBridge can be installed on that machine or another configured machine with the ordinary command `sudo apt install fanbridge`.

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
- `lm-sensors` RPM integration through the `sensors` command is not implemented. FanBridge reports RPM through its own CLI; exposing serial RPM as a Linux hwmon device requires a real kernel hwmon bridge/driver.
- The APT publishing workflow is included but is not live until the GitHub Pages setting and signing-key Actions secrets are configured and a matching version tag is published.

## Configuration

`/etc/fanbridge/config.json` is created from `config/default.json` only if no configuration already exists. The daemon runs as root via systemd to access serial and hwmon interfaces. Profiles adjust ramp start temperatures: Quiet +7°C, Balanced 0°C, Cool -7°C. PWM minimum defaults to 25%; full-speed is 100%.
