import unittest
from unittest.mock import patch
import time

from telemetry import normalize, sensor, SensorBridge, Telemetry


def device(kind, sensors):
    return {'id': '/test/0', 'name': 'Synthetic GPU', 'type': kind,
            'sensors': [{'name': n, 'type': t, 'value': v} for n, t, v in sensors]}


class TelemetryTests(unittest.TestCase):
    def test_amd_mapping_keeps_zero_load_and_correct_units(self):
        cpus, gpus = normalize([device('GpuAmd', [('GPU Core', 'Load', 0), ('GPU Memory Used', 'SmallData', 2048), ('GPU Package', 'Power', 150)])])
        self.assertEqual(gpus[0]['vendor'], 'AMD')
        self.assertEqual(gpus[0]['usage_percent'], 0)
        self.assertEqual(gpus[0]['vram_used_mb'], 2048)
        self.assertIsNone(gpus[0]['temperature_c'])

    def test_intel_igpu_does_not_label_shared_memory_as_vram(self):
        _, gpus = normalize([device('GpuIntel', [('D3D 3D', 'Load', 12), ('D3D Shared Memory Used', 'SmallData', 300)])])
        self.assertEqual(gpus[0]['usage_percent'], 12)
        self.assertIsNone(gpus[0]['vram_used_mb'])

    def test_cpu_missing_low_level_sensors_are_not_zero_power(self):
        cpus, _ = normalize([device('Cpu', [('CPU Package', 'Temperature', None), ('CPU Package', 'Power', 0)])])
        self.assertIsNone(cpus[0]['temperature_c'])
        self.assertIsNone(cpus[0]['power_w'])

    def test_nan_and_memory_controller_load_are_not_core_readings(self):
        item = device('GpuAmd', [('GPU Core', 'Load', float('nan')), ('GPU Memory Controller', 'Load', 99)])
        self.assertIsNone(sensor(item, 'Load', ['GPU Core']))

    def test_stale_snapshot_is_not_reported_as_live(self):
        bridge = SensorBridge('nonexistent-test-bridge.exe')
        bridge.latest = ([], [{'id': 'old'}])
        bridge.updated = time.monotonic() - 10
        self.assertEqual(bridge.snapshot(), ([], []))
        bridge.close()

    def test_cpu_ram_work_without_gpu_backends(self):
        with patch('telemetry.nv', None):
            monitor = Telemetry(bridge=False)
            try:
                data = monitor.sample()
                self.assertIn('cpu_percent', data)
                self.assertEqual(data['gpus'], [])
            finally:
                monitor.close()


if __name__ == '__main__':
    unittest.main()
