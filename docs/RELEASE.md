# PulsePC 0.2.0 — Source preview

This release publishes the current Python/C# source, not a standalone Windows executable. It is suitable for testers who can install Python dependencies and optionally prepare the hardware bridge.

## Fresh installation checklist

1. Extract the downloaded source into a writable folder.
2. Install Python with Tkinter and run `setup.cmd`.
3. Open `dashboard.cmd` and verify CPU/RAM and supported NVIDIA readings.
4. For CPU temperature or AMD/Intel GPU telemetry, follow [HARDWARE.md](HARDWARE.md) to obtain the official LibreHardwareMonitor 0.9.6 Windows archive and build the helper.
5. Install the official signed PawnIO edition if low-level CPU sensors are needed. Windows requests administrator approval. Do not choose the unrestricted/unsigned edition or disable Windows security features.
6. On the validated PC, CPU temperature required running PulsePC as administrator after installing PawnIO 2.1. Use the normal Windows shortcut **Run as administrator** action when that access is needed. PulsePC does not elevate or install drivers automatically.
7. Select the GPU and overlay corner, then click **Show overlay**. Press **Ctrl+Shift+P** to return. Use windowed or borderless gameplay.
8. Record a short session, save it and confirm CSV/JSON files appear in the `sessions` folder.

## Before a general desktop-app launch

- Build and validate a distributable EXE/installer with versioned dependencies and a clear, optional administrator/sensor setup flow.
- Test installation on a clean Windows machine; Python, development tools and a preinstalled sensor library must not be silently assumed for a standalone release.
- Test real AMD and Intel GPUs, integrated/discrete GPU selection and missing sensors; publish a compatibility matrix.
- Compare app CPU/RAM usage and game frame times across repeated runs with the app closed, dashboard open, overlay active and recording active.
- Choose a license for PulsePC and review required notices/source obligations before bundling third-party components.
- Add install/uninstall/update instructions and test recording failures and long sessions.

No broad GPU compatibility, anti-cheat certification, zero-overhead performance claim or standalone installer is implied by this source preview.
