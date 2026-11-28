"""Streaming session CSV and bounded-memory statistics."""
import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path

METRICS = {
    "cpu_percent": ("CPU usage", "%"),
    "cpu_temperature_c": ("CPU temperature", "C"),
    "cpu_power_w": ("CPU power", "W"),
    "ram_percent": ("RAM usage", "%"),
    "ram_used_gb": ("RAM used", "GiB"),
    "gpu_percent": ("GPU usage", "%"),
    "gpu_temperature_c": ("GPU temperature", "C"),
    "vram_used_gib": ("VRAM used", "GiB"),
    "gpu_power_w": ("GPU power", "W"),
}


class Recording:
    def __init__(self, directory):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        self.csv_path = directory / f"session-{stamp}.csv"
        self.summary_path = directory / f"session-{stamp}.json"
        self.file = self.csv_path.open("x", newline="", encoding="utf-8")
        self.writer = csv.DictWriter(self.file, fieldnames=["timestamp", "gpu_name", *METRICS])
        try:
            self.writer.writeheader()
            self.file.flush()
        except OSError:
            self.file.close()
            raise
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.started = time.monotonic()
        self.count = 0
        self.stats = {}
        self.result = None

    def add(self, data):
        gpu = data["gpus"][0] if data["gpus"] else {}
        vram = gpu.get("vram_used_mb")
        row = {
            "timestamp": data["timestamp"], "gpu_name": gpu.get("name"),
            "cpu_percent": data["cpu_percent"], "ram_percent": data["ram_percent"],
            "cpu_temperature_c": data.get("cpu_temperature_c"), "cpu_power_w": data.get("cpu_power_w"),
            "ram_used_gb": data["ram_used_gb"], "gpu_percent": gpu.get("usage_percent"),
            "gpu_temperature_c": gpu.get("temperature_c"),
            "vram_used_gib": vram / 1024 if vram is not None else None,
            "gpu_power_w": gpu.get("power_w"),
        }
        self.writer.writerow(row)
        self.file.flush()
        self.count += 1
        for key in METRICS:
            value = row[key]
            if value is None:
                continue
            stat = self.stats.setdefault(key, {"sum": 0, "count": 0, "max": value})
            stat["sum"] += value
            stat["count"] += 1
            stat["max"] = max(stat["max"], value)

    def finish(self):
        if self.result is not None:
            return self.result
        self.file.close()
        result = {
            "started_at": self.started_at,
            "ended_at": datetime.now(timezone.utc).isoformat(),
            "duration_seconds": round(time.monotonic() - self.started, 1),
            "samples": self.count,
            "metrics": {key: {"average": round(stat["sum"] / stat["count"], 3), "max": stat["max"], "samples": stat["count"], "unit": METRICS[key][1]} for key, stat in self.stats.items()},
            "csv_file": self.csv_path.name,
        }
        with self.summary_path.open("x", encoding="utf-8") as output:
            json.dump(result, output, indent=2)
        self.result = result
        return self.result
