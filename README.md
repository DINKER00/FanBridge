# FanBridge

FanBridge is a Linux PWM fan-control system for computers whose motherboards do not provide usable PWM fan control. It is intended for desktop PCs and home servers that use 4-pin PWM fans but lack a compatible motherboard PWM output, or for systems where fan control is handled through an external PWM hub instead of the motherboard.

FanBridge runs on Ubuntu Server and uses a USB-connected microcontroller to generate the PWM signal for a compatible fan hub. This lets the host adjust fan speed based on system temperature without depending on motherboard PWM-control hardware or the Linux `fancontrol` utility. The system also supports a manual PWM setting when a fixed fan speed is preferred.

**Ubuntu Server 20.04 LTS or newer is required.** FanBridge requires compatible, separately prepared microcontroller firmware and the supported controller hardware described below.

## What FanBridge does

- Reads CPU temperature, NVIDIA GPU temperature, or both.
- Automatically adjusts the commanded fan PWM level as temperatures change.
- Runs in the background as a system service.
- Provides commands to check controller status, temperatures, and reported fan speed.
- Supports manual PWM control and a command to return to automatic temperature-based control.

FanBridge offers three cooling profiles:

- **Quiet** — delays the fan-speed ramp as temperatures rise.
- **Balanced** — uses the standard temperature response.
- **Cool** — begins increasing fan speed at lower temperatures.

## Requirements

- Ubuntu Server 20.04 LTS or newer.
- A compatible USB-connected microcontroller running FanBridge firmware.
- A compatible PWM fan hub and correctly connected PWM/tachometer signals.
- `curl` for the installer. The installer checks for required system packages and asks before installing any that are missing.
- For CPU temperature monitoring, a supported CPU temperature sensor exposed through Linux `hwmon` (the `coretemp` driver is used where applicable).
- For GPU temperature monitoring, an NVIDIA GPU with working `nvidia-smi`.

The current hardware prototype uses a Seeed Studio XIAO RP2350 and an Ocypus Delta EH10 PWM hub.

## Install

Run this command on the Ubuntu Server:

```bash
curl -fsSL https://raw.githubusercontent.com/DINKER00/FanBridge/main/install.sh | sudo bash
```

The installer downloads and installs FanBridge. If required dependencies are missing, it displays the packages and asks whether you want to install them. Answer `Y` to continue or `N` to cancel.

## Initial setup

After installation, run:

```bash
sudo fanbridge setup
```

The setup command interactively asks for:

1. **Temperature source** — `cpu`, `gpu`, or `balanced` (both CPU and GPU). `balanced` is the suggested default; press Enter to select it.
2. **Connected fan count** — enter the number of fans connected to the hub.
3. **Minimum and maximum RPM** — enter the reference values; they do not currently calibrate or limit the PWM output.
4. **Cooling profile** — enter `quiet`, `balanced`, or `cool`.

No suggested values are displayed for fan count, RPM references, or cooling profile. Setup checks that it can communicate with the controller and read the selected temperature source before saving the configuration. GPU and balanced modes require a working NVIDIA `nvidia-smi`; balanced mode requires both CPU and GPU temperature readings.

The configuration is stored at `/etc/fanbridge/config.json`.

## Start and manage the service

Start FanBridge:

```bash
sudo systemctl start fanbridge.service
```

Enable it to start automatically at boot:

```bash
sudo systemctl enable fanbridge.service
```

Check the service:

```bash
sudo systemctl status fanbridge.service
```

## FanBridge commands

```bash
sudo fanbridge status       # Controller, temperature, and RPM status
sudo fanbridge temperature  # Read the configured temperature source
sudo fanbridge speed        # Show commanded PWM and reported RPM
sudo fanbridge set 50       # Set a fixed 50% PWM output (within configured limits)
sudo fanbridge set auto     # Return to automatic temperature-based control
sudo fanbridge config       # Display the current configuration
sudo fanbridge restart      # Restart the service
sudo fanbridge stop         # Stop the service
fanbridge version           # Display the installed version
```

The `set` command accepts an integer PWM percentage within the configured `pwm_min` and `pwm_max` limits. Manual mode remains active across FanBridge service restarts and takes priority over temperature-based control until `sudo fanbridge set auto` is run. The manual override is stored under `/run`, so it resets to automatic mode after a system reboot. A manual PWM setting is a duty-cycle command, not a guaranteed fan RPM; actual speed depends on the connected fans and hub. Avoid settings that prevent adequate cooling for the system.

RPM is reported only when a recent tachometer reading is available from the controller. FanBridge does not currently expose the controller's RPM data as a standard Linux `hwmon` sensor. The configured fan count and RPM range are currently informational metadata; they do not provide per-fan control or closed-loop RPM regulation.


## Uninstall

To remove FanBridge, its configuration, and the APT repository entry/key installed by the installer, run:

```bash
sudo apt purge fanbridge && sudo apt autoremove
```

## Hardware setup (current prototype)

FanBridge currently documents one hardware configuration. The four parts used for the controller connection are:

1. **PWM fan hub:** [Ocypus Delta EH10 PWM fan hub](https://www.amazon.com/Ocypus-Delta-EH10-Controller-Protection/dp/B0DS22F6BD/). It distributes power and the PWM control signal to the connected fans. Connect the hub's SATA power lead to an appropriate SATA power connector from the PC power supply.
2. **Microcontroller:** [Seeed Studio XIAO RP2350 (pre-soldered)](https://www.amazon.com/Pre-Soldered-Microcontroller-MicroPython-CircuitPython-Interfaces/dp/B0DRNX2J6F/). This receives commands from the Ubuntu server over USB and generates the fan PWM signal.
3. **Jumper wires:** [Female Dupont jumper wires](https://www.amazon.com/Chanzon-Female-Ribbon-Jumper-Dupont/dp/B09FP1WF8Q/) to connect the controller signal pins to the hub's motherboard-control lead or a suitable breakout.
4. **USB cable:** A USB-C data cable to connect the XIAO RP2350 to the Ubuntu server. A charge-only cable will not work.

Your fans must also be compatible with the hub and connected to its fan outputs. The hub must be powered by the PC power supply; the XIAO is powered through USB. Do not try to power the fans or the hub from the microcontroller.

### Signal connections

The firmware in this repository is written for these XIAO RP2350 pins:

| XIAO RP2350 pin | Hub signal | Purpose |
|---|---|---|
| D0 / GPIO26 | PWM control input | Carries the 25 kHz fan-speed control signal. |
| D1 / GPIO27 | Tachometer output | Reads the hub's fan-speed pulse signal. |
| GND | Signal ground | Provides a common signal reference. |
| — | +12 V supply | **Do not connect this to the XIAO.** |

Use the hub manufacturer's documentation to identify the PWM, tachometer, ground, and +12 V conductors on the exact EH10 cable/revision. Do not identify them by wire colour or connector position alone. The jumper wires connect only the required signal conductors; leave the +12 V conductor isolated and unconnected to the microcontroller. Do not connect the XIAO to the hub until the signal pinout and electrical levels have been verified for the exact hardware revision. If the pinout or signal compatibility is unclear, stop and confirm it with the hardware documentation rather than guessing.

### Assembly and first connection

1. Leave the PC and its power supply switched off while arranging the wiring.
2. Connect the fans to the EH10 fan outputs and connect the hub's SATA power lead to the PC power supply.
3. Identify the hub's PWM control, tachometer, and ground conductors from the EH10 documentation. Confirm that the signal levels are compatible with the XIAO RP2350's 3.3 V GPIO. Do not connect the +12 V conductor to the XIAO.
4. Connect XIAO D0 to the hub PWM control signal, XIAO D1 to the tachometer signal, and XIAO GND to signal ground using the jumper wires.
5. Recheck every connection before restoring power. Connect the XIAO to the Ubuntu server with the USB-C data cable.

The hub supplies fan power separately; the USB connection is for controller communication and microcontroller power. FanBridge sends PWM commands from the Ubuntu service to the XIAO over USB serial. The firmware generates the PWM signal and reports tachometer-derived RPM readings back to the server.

### Flash the microcontroller firmware

The firmware is separate from the Ubuntu package and must be uploaded to the XIAO RP2350 once before FanBridge can control the hub. The sketch is `firmware/FanBridge_XIAO_RP2350.ino`.

1. Install Arduino IDE and the Earle Philhower RP2040/RP2350 Arduino core.
2. Install the **Adafruit NeoPixel** library through Arduino IDE's Library Manager.
3. Open `firmware/FanBridge_XIAO_RP2350.ino`, select the Seeed Studio XIAO RP2350 board, and select its USB serial port.
4. Compile and upload the sketch to the XIAO.
5. Connect the XIAO to the Ubuntu server and confirm that it is detected before running `sudo fanbridge setup`.

The firmware uses 115200-baud USB serial communication, a 25 kHz PWM output on D0, and a tachometer input on D1. It also has a watchdog: if active communication is lost, it stops active control and requests 100% PWM. The actual fan response to that state depends on the hub and fan hardware.

After the hardware is connected and firmware is flashed, continue with the [Initial setup](#initial-setup) instructions above. Setup checks communication with the controller and the selected temperature source before saving the configuration.

## Current prototype limitations

FanBridge is an early hardware prototype. Compatibility with other microcontrollers, hubs, motherboard sensor layouts, and Ubuntu configurations is not guaranteed.

- The current firmware relies on the selected RP2350 Arduino core's `analogWriteFreq()` support for PWM generation.
- Verify the hub's tachometer behavior and the firmware's tachometer pulse assumption for your hardware.
- CPU temperature detection depends on a supported Linux `hwmon` sensor being available.
- GPU temperature detection requires a working NVIDIA `nvidia-smi` command.
- The configured fan count and RPM range are setup metadata; individual fan RPM telemetry is not provided.
- If a temperature read or controller operation fails, FanBridge reports a safety fault and requests the firmware's STOP state. The resulting electrical fail-safe behavior depends on the connected hub and firmware.
