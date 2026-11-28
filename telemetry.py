"""Hardware providers and a nonblocking, optional LibreHardwareMonitor bridge."""
import json
import math
from pathlib import Path
import subprocess
import threading
import time
from datetime import datetime, timezone

import psutil
try:
    import pynvml as nv
except ImportError:
    nv = None


def sensor(device, kind, names):
    """Prefer documented sensor names, never confuse memory/engine load with core load."""
    for name in names:
        for item in device.get("sensors", []):
            value = item.get("value")
            if item.get("type") == kind and item.get("name", "").casefold() == name.casefold():
                if isinstance(value, (int, float)) and math.isfinite(value):
                    return value
    return None


def normalize(devices):
    gpus, cpus = [], []
    for device in devices:
        kind = device.get("type", "")
        if kind == "Cpu":
            cpus.append({"id": device["id"], "name": device["name"],
                         "temperature_c": sensor(device, "Temperature", ["CPU Package", "Core (Tctl/Tdie)", "Core (Tdie)", "CPU (Tctl/Tdie)", "Core Average"]),
                         "power_w": sensor(device, "Power", ["CPU Package", "Package", "CPU Cores"] )})
            # LHM can expose zero package power when low-level access is unavailable.
            if cpus[-1]["power_w"] == 0 and cpus[-1]["temperature_c"] is None:
                cpus[-1]["power_w"] = None
        elif kind in ("GpuNvidia", "GpuAmd", "GpuIntel"):
            gpus.append({"id": "lhm:" + device["id"], "name": device["name"],
                         "vendor": {"GpuNvidia": "NVIDIA", "GpuAmd": "AMD", "GpuIntel": "Intel"}[kind], "source": "LibreHardwareMonitor",
                         "usage_percent": sensor(device, "Load", ["GPU Core", "GPU Global", "D3D 3D"]),
                         "temperature_c": sensor(device, "Temperature", ["GPU Core"]),
                         "vram_used_mb": sensor(device, "SmallData", ["GPU Memory Used", "D3D Dedicated Memory Used"]),
                         "vram_total_mb": sensor(device, "SmallData", ["GPU Memory Total", "D3D Dedicated Memory Total"]),
                         "power_w": sensor(device, "Power", ["GPU Package", "GPU Power", "GPU Total", "GPU Core"])})
    return cpus, gpus


class SensorBridge:
    def __init__(self, executable=None):
        self.path = Path(executable) if executable else Path(__file__).parent / "bridge" / "vendor" / "SensorBridge.exe"
        self.process = None
        self.latest = None
        self.updated = 0
        self.status = "Extra sensors not installed"
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.thread = None
        if self.path.exists():
            self.status = "Extra sensors starting"
            self.thread = threading.Thread(target=self.run, daemon=True)
            self.thread.start()

    def run(self):
        try:
            self.process = subprocess.Popen([str(self.path.resolve())], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                            text=True, encoding="utf-8-sig", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            while not self.stop.is_set():
                self.process.stdin.write("sample\n")
                self.process.stdin.flush()
                line = self.process.stdout.readline()
                if not line:
                    self.status = "Extra sensors unavailable"
                    break
                payload = json.loads(line)
                if "error" in payload:
                    self.status = "Extra sensors unavailable"
                else:
                    with self.lock:
                        self.latest = normalize(payload.get("devices", []))
                        self.updated = time.monotonic()
                    self.status = "Extra sensors active"
                if self.stop.wait(1):
                    break
        except (OSError, ValueError, KeyError, TypeError):
            self.status = "Extra sensors unavailable"
        finally:
            if self.process is not None:
                try:
                    if self.process.poll() is None:
                        self.process.stdin.write("quit\n")
                        self.process.stdin.flush()
                        self.process.wait(timeout=2)
                except (OSError, ValueError, subprocess.TimeoutExpired):
                    self.process.kill()
                    self.process.wait()
                for pipe in (self.process.stdin, self.process.stdout):
                    if pipe:
                        pipe.close()

    def snapshot(self):
        with self.lock:
            if self.latest is not None and time.monotonic() - self.updated <= 4:
                return self.latest
        return [], []

    def close(self):
        self.stop.set()
        if self.thread:
            self.thread.join(timeout=1)
            if self.thread.is_alive() and self.process is not None:
                try:
                    self.process.kill()
                except OSError:
                    pass
                self.thread.join(timeout=2)


class Telemetry:
    def __init__(self, bridge=True):
        self.handles = []
        self.initialized = False
        if nv is not None:
            try:
                nv.nvmlInit()
                self.initialized = True
                self.handles = [nv.nvmlDeviceGetHandleByIndex(i) for i in range(nv.nvmlDeviceGetCount())]
            except nv.NVMLError:
                pass
        self.bridge = SensorBridge() if bridge else None
        psutil.cpu_percent()

    @staticmethod
    def gpu_read(handle, operation):
        try:
            return operation(handle)
        except nv.NVMLError:
            return None

    def sample(self):
        memory = psutil.virtual_memory()
        gpus = []
        for index, handle in enumerate(self.handles):
            read = lambda fn: self.gpu_read(handle, fn)
            usage, vram = read(nv.nvmlDeviceGetUtilizationRates), read(nv.nvmlDeviceGetMemoryInfo)
            name, uid = read(nv.nvmlDeviceGetName), read(nv.nvmlDeviceGetUUID)
            if isinstance(name, bytes): name = name.decode(errors="replace")
            if isinstance(uid, bytes): uid = uid.decode(errors="replace")
            gpus.append({"id": "nvml:" + (uid or str(index)), "name": name, "vendor": "NVIDIA", "source": "NVML",
                         "usage_percent": usage.gpu if usage else None,
                         "temperature_c": read(lambda h: nv.nvmlDeviceGetTemperature(h, nv.NVML_TEMPERATURE_GPU)),
                         "vram_used_mb": round(vram.used / 1048576, 1) if vram else None,
                         "vram_total_mb": round(vram.total / 1048576, 1) if vram else None,
                         "power_w": read(lambda h: nv.nvmlDeviceGetPowerUsage(h) / 1000)})
        cpus, extra_gpus = self.bridge.snapshot() if self.bridge else ([], [])
        # NVML owns NVIDIA when available; avoid reporting each NVIDIA card twice.
        has_nvml = bool(gpus)
        gpus.extend(gpu for gpu in extra_gpus if not (has_nvml and gpu["vendor"] == "NVIDIA"))
        cpu = cpus[0] if cpus else {}
        return {"timestamp": datetime.now(timezone.utc).isoformat(), "cpu_percent": psutil.cpu_percent(),
                "cpu_name": cpu.get("name"), "cpu_temperature_c": cpu.get("temperature_c"), "cpu_power_w": cpu.get("power_w"),
                "ram_percent": memory.percent, "ram_used_gb": round(memory.used / 1073741824, 2), "ram_total_gb": round(memory.total / 1073741824, 2),
                "gpus": gpus, "sensor_status": self.bridge.status if self.bridge else "Extra sensors disabled"}

    def close(self):
        if self.bridge:
            self.bridge.close()
        if self.initialized:
            nv.nvmlShutdown()
            self.initialized = False
