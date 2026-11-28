import csv
import json
import tempfile
import unittest
from unittest.mock import patch

from recording import Recording


def reading(cpu=0, gpu=None):
    return {"timestamp": "2026-11-28T00:00:00+00:00", "cpu_percent": cpu,
            "ram_percent": 50, "ram_used_gb": 16, "gpus": [gpu] if gpu is not None else []}


class RecordingTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.recorder = Recording(self.directory.name)
        self.addCleanup(self.recorder.file.close)

    def test_zero_readings_count_in_average_and_csv_matches_summary(self):
        self.recorder.add(reading(0))
        self.recorder.add(reading(80))
        result = self.recorder.finish()
        self.assertEqual(result["metrics"]["cpu_percent"], {"average": 40, "max": 80, "samples": 2, "unit": "%"})
        with self.recorder.csv_path.open(newline="", encoding="utf-8") as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(len(rows), result["samples"])
        self.assertEqual([float(row["cpu_percent"]) for row in rows], [0, 80])
        self.assertEqual(json.loads(self.recorder.summary_path.read_text()), result)

    def test_missing_gpu_values_are_excluded_instead_of_counted_as_zero(self):
        self.recorder.add(reading(gpu={"name": "Test GPU", "usage_percent": None}))
        self.recorder.add(reading(gpu={"name": "Test GPU", "usage_percent": 60, "vram_used_mb": 2048, "power_w": 0}))
        result = self.recorder.finish()
        self.assertEqual(result["metrics"]["gpu_percent"]["average"], 60)
        self.assertEqual(result["metrics"]["gpu_percent"]["samples"], 1)
        self.assertEqual(result["metrics"]["vram_used_gib"]["average"], 2)
        self.assertEqual(result["metrics"]["gpu_power_w"]["average"], 0)
        self.assertNotIn("gpu_temperature_c", result["metrics"])

    def test_cpu_only_session_keeps_gpu_fields_blank(self):
        self.recorder.add(reading(20))
        result = self.recorder.finish()
        self.assertNotIn("gpu_percent", result["metrics"])
        with self.recorder.csv_path.open(newline="", encoding="utf-8") as source:
            row = next(csv.DictReader(source))
        self.assertEqual(row["gpu_percent"], "")

    def test_empty_session_has_no_fabricated_averages(self):
        result = self.recorder.finish()
        self.assertEqual(result["samples"], 0)
        self.assertEqual(result["metrics"], {})

    def test_finish_is_idempotent_after_success(self):
        self.recorder.add(reading())
        result = self.recorder.finish()
        saved = self.recorder.summary_path.read_bytes()
        self.assertEqual(self.recorder.finish(), result)
        self.assertEqual(self.recorder.summary_path.read_bytes(), saved)

    def test_failed_summary_save_is_not_reported_as_success(self):
        self.recorder.add(reading(10))
        with patch('pathlib.Path.open', side_effect=OSError('write blocked')):
            with self.assertRaises(OSError):
                self.recorder.finish()
        self.assertIsNone(self.recorder.result)
        self.assertEqual(self.recorder.finish()['samples'], 1)


if __name__ == "__main__":
    unittest.main()
