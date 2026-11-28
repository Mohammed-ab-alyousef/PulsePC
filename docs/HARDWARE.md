# Hardware providers and mini mode

The new local implementation uses `telemetry.py` to separate sensor collection from the CLI and UI. CPU/RAM utilization comes from psutil. NVML is preferred for NVIDIA. An optional, long-running C# helper integrates LibreHardwareMonitor for AMD/Intel GPUs and CPU sensors. A worker thread exchanges JSON over private stdin/stdout pipes; stale readings are discarded after four seconds. The UI does not wait for the helper. No network telemetry endpoint is opened.

## Build the optional bridge on Windows

1. Download `LibreHardwareMonitor.zip` from the official [v0.9.6 release](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/tag/v0.9.6).
2. Verify SHA-256: `086d9f1b5a99e643edc2cfaaac16051685b551e4c5ac0b32a57c58c0e529c001`.
3. Extract the archive into `bridge/vendor`, preserving the DLLs and config files.
4. Run `bridge/build.cmd`. It uses the Windows .NET Framework C# compiler and copies the upstream binding redirects. No .NET SDK is needed on the validated machine.
5. Reopen PulsePC. If the helper or library is missing, CPU/RAM and NVML monitoring still work.

Upstream binaries are local dependencies and are excluded from Git. LibreHardwareMonitor is a separate project licensed under MPL 2.0 with additional third-party notices; consult the upstream source and licenses before distributing its binaries. PulsePC does not redistribute them in the source repository or change upstream code.

## Coverage and limits

- Actual hardware tested: Intel Core Ultra 7 265KF and NVIDIA RTX 5070.
- The helper successfully enumerated those devices; NVML remains the NVIDIA display source to avoid duplicates.
- AMD and Intel GPU sensor mappings are based on upstream v0.9.6 source and synthetic unit tests, not validation on physical AMD/Intel GPUs.
- CPU temperature was initially unavailable in standard-user runs. The user subsequently confirmed a real temperature after installing PawnIO 2.1 and running PulsePC as administrator on the Core Ultra 7 265KF. Without the required access, the sensor displays N/A. PulsePC does not install privileged drivers, elevate automatically or weaken Windows protections. CPU package power of zero is treated as unavailable when temperature is also unavailable.
- GPU selection is locked during recording so one summary does not mix two cards. Session output records the selected GPU; the CLI enumerates all detected GPUs.
- Integrated shared memory is not mislabeled as dedicated VRAM. Unsupported sensor values stay N/A.

## Transparent overlay

Click **Show overlay** or press **Ctrl+Shift+P**. The full dashboard is hidden, and a borderless, color-key-transparent always-on-top window displays only CPU utilization/temperature, RAM, GPU utilization/temperature, VRAM and power. The mouse passes through the HUD. Start recording from the full view before hiding it; an REC marker is shown while recording.

Press **Ctrl+Shift+P** again to return to the full view. Choose a corner in the full dashboard before opening the HUD. The hotkey is registered on a dedicated Windows message thread and released on normal shutdown. If registration fails, the app keeps the full view accessible and does not enter the click-through HUD.

This is a standard Windows layered window intended for borderless/windowed games, not an injected overlay. It is not guaranteed to appear over exclusive-fullscreen games. FPS is not currently measured or displayed.

## CPU temperature

The dashboard now has a separate CPU TEMPERATURE card; the overlay's CPU row includes temperature. The local standard-user test returned no temperature for the Core Ultra 7 265KF. LibreHardwareMonitor v0.9.6 uses PawnIO for low-level CPU sensor access; no PawnIO installation was found in its registry installation location. Installing that system driver requires administrator approval and must be followed by actual sensor validation. The official installer was extracted from the verified upstream archive, and its Authenticode signature was valid. The user installed PawnIO 2.1 and verified CPU temperature after launching PulsePC as administrator. PulsePC does not install the driver or elevate automatically; N/A remains visible when sensor access is unavailable.

## Local verification

Unit tests cover missing/zero sensors, AMD/Intel normalization, rejecting nonfinite values, stale helper data and CPU-only fallback. Timed UI checks previously exercised mini mode and recording while hidden. The transparent text-only overlay was visually observed in a normal desktop run, and Ctrl+Shift+P removed it. Automated Win32 hotkey checks inside the restricted test session return access denied, so hardware/UI claims are limited to the observed desktop checks. Gameplay overhead after enabling the additional helper and mini mode still requires a user comparison.
