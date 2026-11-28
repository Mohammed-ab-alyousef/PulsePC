"""PulsePC: read-only CPU, RAM and NVIDIA telemetry. No game injection."""
import argparse
import csv
import json
import time
from datetime import datetime, timezone

import psutil

try:
    import pynvml as nv
except ImportError:
    nv = None


def gpu_read(handle, operation):
    try:
        return operation(handle)
    except nv.NVMLError:
        return None


def sample(handles):
    memory = psutil.virtual_memory()
    gpus = []
    for handle in handles:
        usage = gpu_read(handle, nv.nvmlDeviceGetUtilizationRates)
        vram = gpu_read(handle, nv.nvmlDeviceGetMemoryInfo)
        name = gpu_read(handle, nv.nvmlDeviceGetName)
        if isinstance(name, bytes):
            name = name.decode(errors="replace")
        gpus.append({
            "name": name,
            "usage_percent": usage.gpu if usage else None,
            "temperature_c": gpu_read(handle, lambda h: nv.nvmlDeviceGetTemperature(h, nv.NVML_TEMPERATURE_GPU)),
            "vram_used_mb": round(vram.used / 1048576, 1) if vram else None,
            "vram_total_mb": round(vram.total / 1048576, 1) if vram else None,
            "power_w": gpu_read(handle, lambda h: nv.nvmlDeviceGetPowerUsage(h) / 1000),
        })
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "cpu_percent": psutil.cpu_percent(),
        "ram_percent": memory.percent,
        "ram_used_gb": round(memory.used / 1073741824, 2),
        "ram_total_gb": round(memory.total / 1073741824, 2),
        "gpus": gpus,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--samples", type=int, default=0, help="0 means run until Ctrl+C")
    parser.add_argument("--json", action="store_true", help="one JSON object per sample")
    parser.add_argument("--csv", help="new CSV output file (never overwrites)")
    args = parser.parse_args()
    if not 0.25 <= args.interval <= 60:
        parser.error("--interval must be between 0.25 and 60 seconds")
    if args.samples < 0:
        parser.error("--samples must be nonnegative")
    initialized = False
    handles = []
    output = None
    try:
        if nv is not None:
            try:
                nv.nvmlInit()
                initialized = True
                handles = [nv.nvmlDeviceGetHandleByIndex(i) for i in range(nv.nvmlDeviceGetCount())]
            except nv.NVMLError as error:
                import sys
                print(f"GPU monitoring unavailable: {error}", file=sys.stderr)
        if args.csv:
            output = open(args.csv, "x", newline="", encoding="utf-8")
            writer = csv.DictWriter(output, fieldnames=["timestamp", "cpu_percent", "ram_percent", "ram_used_gb", "ram_total_gb", "gpus"])
            writer.writeheader()
        psutil.cpu_percent()  # prime the counter; first measured sample follows the interval
        count = 0
        while args.samples == 0 or count < args.samples:
            time.sleep(args.interval)
            data = sample(handles)
            if args.json:
                print(json.dumps(data), flush=True)
            else:
                gpu = " | ".join(f"{g['name']}: {g['usage_percent']}% {g['temperature_c']}C VRAM {g['vram_used_mb']}MB" for g in data["gpus"]) or "GPU: unavailable"
                print(f"CPU {data['cpu_percent']:5.1f}% | RAM {data['ram_used_gb']}/{data['ram_total_gb']}GB ({data['ram_percent']}%) | {gpu}", flush=True)
            if output:
                writer.writerow({**data, "gpus": json.dumps(data["gpus"])})
                output.flush()
            count += 1
    except KeyboardInterrupt:
        pass
    finally:
        if output:
            output.close()
        if initialized:
            nv.nvmlShutdown()


if __name__ == "__main__":
    main()
