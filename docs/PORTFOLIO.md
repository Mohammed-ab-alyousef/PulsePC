# Portfolio description

## GitHub repository description

Windows desktop hardware monitor with live CPU/RAM/NVIDIA GPU telemetry, session recording and statistical summaries. Built with Python, Tkinter, psutil and NVML.

## English CV entry

**PulsePC — Desktop Hardware Monitor | Python, Tkinter, psutil, NVIDIA NVML**

- Built a Windows desktop monitor for CPU/RAM and GPU telemetry, CPU temperature with optional sensor setup, a transparent overlay and session summaries.
- Implemented streamed CSV session recording and JSON summaries with per-metric averages and maxima, using bounded-memory aggregation.
- Added a console-free launcher, unavailable-sensor handling and automated recording tests; manually validated live monitoring and recording during gaming.

## وصف عربي

**PulsePC — برنامج مراقبة أداء الكمبيوتر**

طوّرت برنامجًا بواجهة مكتبية لمراقبة استخدام المعالج والذاكرة وبيانات كرت NVIDIA، مع تسجيل الجلسات وحساب متوسط وأعلى القراءات. استخدمت Python وTkinter وpsutil وNVML، وأضفت اختبارات لحساب الإحصاءات وحفظ الملفات. جُرّب البرنامج أثناء اللعب، ولم يُلاحظ تأثير على الفريمات في التجربة الأولية.

## How to explain the project in an interview

1. Motivation: monitor a gaming/streaming PC through a simple standalone application.
2. Data collection: psutil reads CPU/RAM; NVIDIA NVML reads supported GPU sensors. Tkinter schedules a refresh every second.
3. Separation: `pulsepc.py` owns telemetry and the CLI, `dashboard.py` owns the UI, `recording.py` writes sessions and aggregates statistics, and `launch.pyw` handles console-free startup.
4. Reliability: missing readings are shown as unavailable and excluded from averages; zero is a real reading; normal closure finalizes an active session.
5. Tradeoff: CSV is flushed every sample for recoverability, at the cost of small regular disk writes. A sudden process kill may leave CSV without a summary.
6. Evidence: automated statistics/file tests plus live desktop and user gameplay checks. Performance observations remain qualitative.
7. Current limits: AMD/Intel GPU integration still needs physical hardware testing; no FPS/frame-time measurement or OBS integration. CPU temperature on the tested PC requires PawnIO and administrator launch.

## Roadmap

- Add controlled measurements of process CPU, memory and gameplay frame times.
- Improve error diagnostics and recover interrupted sessions.
- Add session history and optional charts.
- Explore OBS integration and packaging as a standalone Windows application.

The roadmap describes future work, not existing features.
