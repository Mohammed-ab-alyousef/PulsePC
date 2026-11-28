# Validation record

## Environment

- Windows desktop; Python 3.15.2, Tk 9.0.
- NVIDIA GeForce RTX 5070; NVML driver version reported as 621.40.
- psutil 7.2.2; nvidia-ml-py 13.615.71.

## Automated and live checks

The local checks cover recording averages/maxima, zero readings, unavailable GPU readings, CSV/JSON output, empty sessions and repeated finalization. Dashboard smoke checks exercise timed updates on the real GPU and clean window closure. Manual automation also exercised start/stop recording, summary display, saving on normal close and CPU/RAM monitoring without the NVIDIA library. The console-free launcher completed a timed smoke run successfully.

Run from the project root:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe dashboard.py --smoke-test
```

The dashboard smoke check opens a window and requires an interactive desktop. Unit tests use temporary directories and do not require an NVIDIA GPU.

## User gameplay checks — 28 November 2026

The user tested the terminal monitor for roughly 3–4 minutes while a game, ChatGPT and Brave playing music were open. They reported stable frame rates and no noticeable increase after closing the monitor. The user subsequently tested the dashboard and session recording, confirmed successful session saving and reported no noticeable frame-rate difference.

These are qualitative observations from one machine, not a controlled performance benchmark. No frame-time capture, CPU-overhead profile, extended soak test or anti-cheat certification has been completed. PulsePC does not currently measure FPS.

## Next reproducible performance check

Use the same repeatable game scene and settings, alternate PulsePC closed/open/recording, and repeat runs. Record FPS and frame times using the game's own metrics or a separate benchmark source, and record PulsePC's own CPU and memory use. Report run duration, background apps and variability alongside averages. Do not label the app as having zero overhead based on the current manual checks.

## 0.2.0 source-preview checks

Twelve recording/provider unit tests pass, including a regression for failed JSON-summary saves. CPU temperature was confirmed by the user after PawnIO 2.1 installation and administrator launch. The transparent text-only overlay was observed on the normal desktop; the global shortcut removed it. The user reported stable Call of Duty gameplay at 2K and roughly 200–230 FPS while multitasking, including recording/overlay use, with no noticeable FPS effect. Average total-system CPU utilization reported by the user was about 51%; this is not PulsePC process usage.

A separate six-sample non-elevated sampler experiment reported 0.3% process CPU and 1.3% helper CPU on psutil’s one-core scale on a 20-logical-CPU machine (approximately 0.08% of system capacity combined). It excluded UI/elevated CPU-sensor/gameplay conditions and is not representative proof of full-application overhead. Fresh-machine installation and physical AMD/Intel GPU validation remain pending.
