# Changelog

## 0.1.3

- Add manual PWM control with `fanbridge set <percentage>`.
- Add `fanbridge set auto` to return to temperature-based automatic control.
- Keep manual mode active across daemon restarts; runtime override resets on system reboot.
- Update the README to explain FanBridge's target use case and manual control commands.

## 0.1.2

- Fix the systemd daemon module entry point so the controller service stays running.
- Recommend Balanced as the default temperature source in setup and package defaults.
- Remove suggested values from fan count, RPM reference, and cooling profile setup prompts.


## 0.1.1

- Fixed the source installer so it can build from GitHub ZIP downloads without executable file-mode metadata.
- Corrected controller shutdown behavior so read-only CLI commands do not send a fan STOP command.
- Re-arm the firmware watchdog after recovering from a temperature/sensor safety fault.
- Restart the service after serial transport failures so it can reconnect to the controller.
- Removed an inactive placeholder udev rule that did not match a defined USB VID/PID.
- Ensure package purge removes the APT source entry and archive key installed by the official installer.
- Clarified that fan-count and RPM setup values are informational metadata in this prototype.

## 0.1.0

- Initial FanBridge package and XIAO RP2350 firmware release.
