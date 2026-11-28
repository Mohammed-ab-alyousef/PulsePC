"""PulsePC desktop dashboard. Run with --smoke-test for a short UI check."""
import sys
import os
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

from pulsepc import nv, psutil, sample
from recording import Recording, METRICS


class Dashboard:
    def __init__(self, root):
        self.root = root
        self.handles = []
        self.initialized = False
        self.timer = None
        self.updates = 0
        self.last_data = None
        self.gpu_warning = ""
        self.cards = {}
        self.recording = None
        self.last_summary = None
        self.sessions_dir = Path(__file__).resolve().parent / "sessions"
        root.title("PulsePC")
        root.geometry("800x680")
        root.minsize(760, 650)
        root.configure(bg="#101722")
        root.protocol("WM_DELETE_WINDOW", self.close)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Pulse.Horizontal.TProgressbar", troughcolor="#263345", background="#52d8b4", borderwidth=0)
        header = tk.Frame(root, bg="#101722")
        header.pack(fill="x", padx=26, pady=(22, 14))
        tk.Label(header, text="PulsePC", font=("Segoe UI", 27, "bold"), bg="#101722", fg="#f1f5fb").pack(anchor="w")
        tk.Label(header, text="LIVE SYSTEM MONITOR", font=("Segoe UI", 10), bg="#101722", fg="#52d8b4").pack(anchor="w")
        grid = tk.Frame(root, bg="#101722")
        grid.pack(fill="both", expand=True, padx=20)
        for column in range(2):
            grid.columnconfigure(column, weight=1, uniform="card")
        for row in range(3):
            grid.rowconfigure(row, weight=1)
        for index, title in enumerate(["CPU USAGE", "RAM USAGE", "GPU USAGE", "GPU TEMPERATURE", "VRAM", "GPU POWER"]):
            card = tk.Frame(grid, bg="#1b2737", padx=18, pady=12)
            card.grid(row=index // 2, column=index % 2, sticky="nsew", padx=6, pady=6)
            tk.Label(card, text=title, font=("Segoe UI", 10, "bold"), bg="#1b2737", fg="#a8bad0").pack(anchor="w")
            value = tk.Label(card, text="—", font=("Segoe UI", 26, "bold"), bg="#1b2737", fg="#f1f5fb")
            value.pack(anchor="w")
            detail = tk.Label(card, text="Waiting for first reading", font=("Segoe UI", 9), bg="#1b2737", fg="#a8bad0")
            detail.pack(anchor="w")
            bar = ttk.Progressbar(card, style="Pulse.Horizontal.TProgressbar", maximum=100)
            if title in ("CPU USAGE", "RAM USAGE", "GPU USAGE", "VRAM"):
                bar.pack(fill="x", pady=(8, 0))
            self.cards[title] = (value, detail, bar)
        controls = tk.Frame(root, bg="#101722")
        controls.pack(fill="x", padx=26, pady=(10, 0))
        self.record_button = tk.Button(controls, text="Start recording", command=self.toggle_recording, bg="#52d8b4", fg="#101722", relief="flat", padx=16, pady=8, font=("Segoe UI", 10, "bold"))
        self.record_button.pack(side="left")
        self.summary_button = tk.Button(controls, text="Last summary", command=self.show_summary, state="disabled", padx=12, pady=8)
        self.summary_button.pack(side="left", padx=10)
        tk.Button(controls, text="Open sessions", command=self.open_sessions, padx=12, pady=8).pack(side="right")
        self.record_status = tk.Label(root, text="Recording off", bg="#101722", fg="#a8bad0", font=("Segoe UI", 9))
        self.record_status.pack(anchor="w", padx=26, pady=(6, 0))
        footer = tk.Frame(root, bg="#101722")
        footer.pack(fill="x", padx=26, pady=14)
        self.status = tk.Label(footer, text="Starting…", bg="#101722", fg="#a8bad0", font=("Segoe UI", 9))
        self.status.pack(side="left")
        self.topmost = tk.BooleanVar(value=False)
        tk.Checkbutton(footer, text="Always on top", variable=self.topmost, command=lambda: root.attributes("-topmost", self.topmost.get()), bg="#101722", fg="#a8bad0", selectcolor="#263345", activebackground="#101722", activeforeground="#ffffff").pack(side="right")
        if nv is not None:
            try:
                nv.nvmlInit()
                self.initialized = True
                self.handles = [nv.nvmlDeviceGetHandleByIndex(i) for i in range(nv.nvmlDeviceGetCount())]
            except nv.NVMLError:
                self.gpu_warning = "GPU unavailable · "
        else:
            self.gpu_warning = "GPU library missing · "
        psutil.cpu_percent()
        self.timer = root.after(1000, self.refresh)

    def set_card(self, name, value, detail="", percent=0):
        label, subtitle, bar = self.cards[name]
        label.configure(text=value)
        subtitle.configure(text=detail)
        bar.configure(value=percent)

    @staticmethod
    def display(value, unit):
        return f"{value:g}{unit}" if value is not None else "N/A"

    def refresh(self):
        try:
            data = sample(self.handles)
            self.last_data = data
            self.updates += 1
            self.set_card("CPU USAGE", f"{data['cpu_percent']:.1f}%", "Total processor usage", data['cpu_percent'])
            self.set_card("RAM USAGE", f"{data['ram_percent']:.1f}%", f"{data['ram_used_gb']:.2f} / {data['ram_total_gb']:.2f} GiB", data['ram_percent'])
            if data['gpus']:
                gpu = data['gpus'][0]
                self.set_card("GPU USAGE", self.display(gpu['usage_percent'], "%"), gpu['name'] or "NVIDIA GPU", gpu['usage_percent'] or 0)
                self.set_card("GPU TEMPERATURE", self.display(gpu['temperature_c'], " °C"), "Graphics card sensor")
                used, total = gpu['vram_used_mb'], gpu['vram_total_mb']
                self.set_card("VRAM", f"{used / 1024:.2f} GiB" if used is not None else "N/A", f"of {total / 1024:.2f} GiB" if total else "Capacity unavailable", 100 * used / total if used is not None and total else 0)
                self.set_card("GPU POWER", f"{gpu['power_w']:.1f} W" if gpu['power_w'] is not None else "N/A", "Current board power")
            else:
                for title in ("GPU USAGE", "GPU TEMPERATURE", "VRAM", "GPU POWER"):
                    self.set_card(title, "N/A", "GPU sensor unavailable")
            self.status.configure(text=f"{self.gpu_warning}Live · 1 second updates · Sample {self.updates}")
            if self.recording is not None:
                try:
                    self.recording.add(data)
                    self.record_status.configure(text=f"RECORDING - {self.recording.count} samples", fg="#52d8b4")
                except OSError as error:
                    self.stop_recording(show=False)
                    messagebox.showerror("Recording stopped", f"Could not write readings: {error}", parent=self.root)
        except Exception as error:
            self.status.configure(text=f"Reading failed ({type(error).__name__}) · retrying in 1 second")
        self.timer = self.root.after(1000, self.refresh)

    def toggle_recording(self):
        if self.recording is not None:
            self.stop_recording()
            return
        try:
            self.recording = Recording(self.sessions_dir)
        except OSError as error:
            messagebox.showerror("Could not start recording", str(error), parent=self.root)
            return
        self.record_button.configure(text="Stop & save", bg="#f59a86")
        self.record_status.configure(text="RECORDING - waiting for first sample", fg="#52d8b4")

    def stop_recording(self, show=True):
        recording, self.recording = self.recording, None
        if recording is None:
            return
        self.record_button.configure(text="Start recording", bg="#52d8b4")
        try:
            result = recording.finish()
        except OSError as error:
            self.record_status.configure(text="Save failed - check the sessions folder", fg="#f59a86")
            messagebox.showerror("Could not save summary", f"{error}\nReadings may remain in {recording.csv_path}", parent=self.root)
            return
        self.last_summary = (result, recording.summary_path)
        self.summary_button.configure(state="normal")
        self.record_status.configure(text=f"Saved {result['samples']} samples - {recording.csv_path.name}", fg="#a8bad0")
        if show:
            self.show_summary()

    def open_sessions(self):
        try:
            self.sessions_dir.mkdir(parents=True, exist_ok=True)
            os.startfile(self.sessions_dir)
        except OSError as error:
            messagebox.showerror("Could not open sessions", str(error), parent=self.root)

    def show_summary(self):
        if self.last_summary is None:
            return
        result, path = self.last_summary
        window = tk.Toplevel(self.root)
        window.title("PulsePC - Session summary")
        window.geometry("640x420")
        window.configure(bg="#101722")
        tk.Label(window, text="Session saved", bg="#101722", fg="#52d8b4", font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=22, pady=(18, 6))
        tk.Label(window, text=f"{result['duration_seconds']} seconds | {result['samples']} samples | sampled averages", bg="#101722", fg="#a8bad0").pack(anchor="w", padx=22)
        table = ttk.Treeview(window, columns=("metric", "average", "max"), show="headings", height=7)
        for column, label in (("metric", "Metric"), ("average", "Average"), ("max", "Maximum")):
            table.heading(column, text=label)
            table.column(column, width=185, anchor="w")
        for key, (label, unit) in METRICS.items():
            metric = result["metrics"].get(key)
            table.insert("", "end", values=(label, f"{metric['average']:.2f} {unit}" if metric else "N/A", f"{metric['max']:.2f} {unit}" if metric else "N/A"))
        table.pack(fill="x", padx=22, pady=14)
        tk.Label(window, text="CSV readings + JSON summary saved in the sessions folder.\nMissing sensor values are excluded from averages.", justify="left", bg="#101722", fg="#a8bad0").pack(anchor="w", padx=22)
        tk.Button(window, text="Open sessions", command=self.open_sessions).pack(anchor="e", padx=22, pady=12)

    def close(self):
        if self.recording is not None:
            self.stop_recording(show=False)
        if self.timer:
            self.root.after_cancel(self.timer)
        if self.initialized:
            try:
                nv.nvmlShutdown()
            except nv.NVMLError:
                pass
        self.root.destroy()


def main():
    root = tk.Tk()
    app = Dashboard(root)
    smoke = "--smoke-test" in sys.argv
    if smoke:
        root.after(3600, app.close)
    root.mainloop()
    if smoke:
        assert app.updates >= 2, "Dashboard did not update"
        assert app.last_data is not None
        print(f"PASS: {app.updates} UI updates; GPU count: {len(app.last_data['gpus'])}")


if __name__ == "__main__":
    main()
