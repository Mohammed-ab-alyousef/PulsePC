# Changelog

## 1.1.0 — Overlay Studio

- Customizable metrics, colors, layout, position, font, opacity and sampling interval.
- Saved preferences, thermal colors, optional Windows startup and desktop shortcut.


## 0.2.0 — Source preview — 2026-11-28

### Added

- Transparent, borderless, click-through text overlay for borderless/windowed games.
- Global Ctrl+Shift+P shortcut to switch between the overlay and the full dashboard; selectable screen corners.
- Dedicated CPU temperature card, temperature in the overlay, and CPU temperature/power fields in session output.
- Optional LibreHardwareMonitor C# bridge for CPU sensors and AMD/Intel GPU telemetry, with asynchronous sampling and stale-value expiry.
- GPU selection, stable provider IDs and selected-GPU session recording. GPU selection is locked while recording.
- Sensor normalization tests and documentation of hardware setup and limitations.
- Visible application version.

### Changed

- Moved hardware acquisition into `telemetry.py`; CLI and dashboard share the same providers.
- Prefer NVML for NVIDIA and avoid duplicate NVIDIA entries from the optional provider.
- Leave unavailable measurements as N/A, exclude shared iGPU memory from dedicated VRAM, and reject nonfinite sensor readings.
- Fix summary finalization so a failed JSON save cannot be cached as a successful result.

### Validation and known limits

- Twelve local recording/provider tests pass; the dashboard smoke check completed multiple live updates.
- User validated CPU temperature after installing PawnIO 2.1 and running PulsePC as administrator on Intel Core Ultra 7 265KF / RTX 5070.
- User reported no noticeable FPS change during Call of Duty at 2K / roughly 200–230 FPS with ChatGPT and browser music open. This is qualitative validation, not a zero-overhead claim.
- Physical AMD/Intel GPU testing, clean-machine installation testing and extended performance measurements remain pending.
- Source preview: Python is required. Optional sensor binaries and PawnIO are obtained separately from their official projects. No standalone installer or automatic driver installation is included.
- The overlay is not injected into games and does not support exclusive fullscreen reliably. FPS/frame times are not measured.
