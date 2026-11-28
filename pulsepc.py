"""PulsePC: read-only system telemetry and optional session logging."""
import argparse
import csv
import json
import time
from telemetry import Telemetry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--interval', type=float, default=1.0)
    parser.add_argument('--samples', type=int, default=0)
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--csv', help='New CSV file; never overwrites')
    args = parser.parse_args()
    if not 0.25 <= args.interval <= 60:
        parser.error('--interval must be between 0.25 and 60 seconds')
    if args.samples < 0:
        parser.error('--samples must be nonnegative')
    telemetry = Telemetry()
    output = None
    try:
        if args.csv:
            output = open(args.csv, 'x', newline='', encoding='utf-8')
            writer = csv.DictWriter(output, fieldnames=['timestamp', 'cpu_percent', 'cpu_name', 'cpu_temperature_c', 'cpu_power_w', 'ram_percent', 'ram_used_gb', 'ram_total_gb', 'gpus', 'sensor_status'])
            writer.writeheader()
        count = 0
        while args.samples == 0 or count < args.samples:
            time.sleep(args.interval)
            data = telemetry.sample()
            if args.json:
                print(json.dumps(data), flush=True)
            else:
                gpu = ' | '.join(f"{g['name']}: {g['usage_percent']}% {g['temperature_c']}C VRAM {g['vram_used_mb']}MiB" for g in data['gpus']) or 'GPU: unavailable'
                print(f"CPU {data['cpu_percent']:5.1f}% | RAM {data['ram_used_gb']}/{data['ram_total_gb']}GiB | {gpu}", flush=True)
            if output:
                writer.writerow({**data, 'gpus': json.dumps(data['gpus'])})
                output.flush()
            count += 1
    except KeyboardInterrupt:
        pass
    finally:
        if output:
            output.close()
        telemetry.close()


if __name__ == '__main__':
    main()
