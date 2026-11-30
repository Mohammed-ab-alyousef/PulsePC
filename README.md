# PulsePC

**Version 1.1.0 — source preview for Windows.** Requires Python; optional CPU/AMD/Intel sensors require separate setup. See [installation and release checklist](docs/RELEASE.md) and [changes](CHANGELOG.md).

A Windows desktop hardware monitor for gaming and streaming sessions, built with Python, Tkinter, psutil and NVIDIA NVML.

PulsePC displays live system readings in one window and records optional sessions to CSV with JSON summaries. It reads hardware telemetry without injecting an overlay into games or depending on MSI Afterburner/RTSS.

## Overlay Studio

Choose horizontal or vertical layout, individual metric colors and visibility, font size, opacity, screen and position. Settings persist locally. Use Ctrl+Shift+P to reopen the dashboard. After setup, run Install-PulsePC.vbs to create the desktop shortcut. Optional sensor binaries are installed separately.

## Features

- Live CPU/RAM utilization, NVIDIA NVML telemetry and an optional LibreHardwareMonitor backend for AMD/Intel GPUs and CPU sensors.
- GPU temperature, VRAM consumption and board power when supported.
- A dashboard that refreshes once per second, GPU selection, and a transparent click-through text overlay with a global Ctrl+Shift+P toggle.
- Start/stop session recording, sampled averages and maxima, and automatic saving on normal closure.
- Console-free launching through `launch.pyw`.
- A separate CLI with JSON output, configurable intervals and CSV recording.
- CPU/RAM monitoring remains available when NVIDIA telemetry is unavailable.

## Requirements

Windows with Python and Tkinter. Validated locally with Python 3.15.2 / Tk 9.0 and an RTX 5070. NVIDIA GPU readings require an installed NVIDIA driver with NVML support. CPU and RAM readings do not require an NVIDIA GPU.

Dependencies are pinned to the versions used for local validation in `requirements.txt`. Compatibility with other Python versions and GPU vendors has not been established.

## Quick start

1. Download or clone the project into a writable folder.
2. Install Python, then run `setup.cmd` to create `.venv` and install dependencies. Internet access is required for dependency installation.
3. Run `dashboard.cmd` to open the dashboard. Once setup is complete, `launch.pyw` opens it without a console if `.pyw` files are associated with Python.

To launch without relying on file associations, create a Windows shortcut with these values, replacing `PROJECT_FOLDER` with the actual project directory:

| Field | Value |
| --- | --- |
| Target | `"PROJECT_FOLDER\.venv\Scripts\pythonw.exe" "PROJECT_FOLDER\launch.pyw"` |
| Start in | `PROJECT_FOLDER` |

If startup fails, run `dashboard.cmd` to see the error. A shortcut must be recreated if its project directory moves. Machine-specific `.lnk` files are excluded from Git.

Manual setup from the project folder (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe dashboard.py
```

## Record a session

1. Click **Start recording** before playing.
2. Click **Stop & save** to finalize the session and open its summary.
3. Use **Open sessions** to view CSV readings and the JSON summary in the local `sessions` folder.

Averages use available samples for each metric; missing values are excluded, while zero values are included. Memory is displayed in GiB (the CLI's historical `gb` and `mb` keys use binary units too). The dashboard and its recorder use the selected GPU; selection is locked during recording. CLI output includes all detected GPUs. **Last summary** retains the most recent result from the current app run.

Each CSV row is flushed to disk. Normal closure saves the active session; an abrupt process termination may leave a partial CSV without a JSON summary. Recordings stay on the local machine and are excluded from Git.

## CLI

Run `start.cmd` for continuous terminal readings, or use:

```powershell
.venv\Scripts\python.exe pulsepc.py --samples 5 --json
.venv\Scripts\python.exe pulsepc.py --interval 2 --csv session.csv
```

The CLI refuses to overwrite an existing CSV. Press Ctrl+C to stop.

## Project structure

| File or folder | Purpose |
| --- | --- |
| `pulsepc.py` | Terminal entry point |
| `telemetry.py` | psutil/NVML providers and background hardware bridge |
| `bridge/` | C# bridge source and local build instructions |
| `dashboard.py` | Tkinter dashboard and recording controls |
| `recording.py` | Streaming CSV output and bounded-memory statistics |
| `launch.pyw` | Console-free launcher with startup error dialog |
| `tests/` | Recording and statistics regression checks |
| `docs/VALIDATION.md` | Test evidence and performance limitations |
| `docs/PORTFOLIO.md` | CV wording, interview notes and roadmap |

## Validation

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe dashboard.py --smoke-test
```

The smoke check opens a window, verifies multiple timed updates and closes automatically. An interactive desktop is required.

During initial user gameplay checks, the CLI, dashboard and recording feature worked and the user reported no noticeable frame-rate difference. These observations came from one machine and are not a controlled overhead benchmark. See [the validation record](docs/VALIDATION.md) for details.

## Current limits

PulsePC does not measure FPS or frame times. It has no OBS integration, session-history browser or packaged standalone executable yet. The optional AMD/Intel GPU backend needs testing on physical hardware; CPU temperature requires supported low-level sensors. On the validated PC, PawnIO 2.1 and running PulsePC as administrator were required; normal-user runs showed N/A. Anti-cheat compatibility is not certified. See [the roadmap and portfolio notes](docs/PORTFOLIO.md).

## Contributing

Keep generated sessions, `.venv`, credentials and machine-specific shortcuts out of commits. Run the unit tests after changes to recording/statistics, and the dashboard smoke check after UI changes. Use synthetic test readings instead of committing personal session recordings.

## Expanded hardware support and transparent overlay

See [hardware integration and overlay controls](docs/HARDWARE.md) for optional library installation, build instructions, limitations and test status. The helper is installed on the development PC; source downloads require the separate official library and a bridge build. The overlay works without the optional sensor helper and targets borderless/windowed gameplay. CPU temperature has its own card; unavailable sensor values remain N/A.

The overlay uses **Ctrl+Shift+P** to return to full view. Start recording before enabling the overlay. The screen-corner selector controls its position.
