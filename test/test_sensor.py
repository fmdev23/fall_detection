"""Run: python -m unittest discover -s test -v"""
from contextlib import redirect_stdout
from io import StringIO
import math
import unittest
from unittest.mock import MagicMock, patch

from python_app import sensor_reader
from python_app.sensor_analyzer import analyze_sensor
from python_app.sensor_reader import SensorSnapshot, SensorStream, parse_sensor_line


class SensorTests(unittest.TestCase):
    def test_normal_and_each_impact_source(self):
        self.assertEqual(analyze_sensor((0, 0, 1, 0, 0, 0)).status, "NORMAL")
        self.assertEqual(analyze_sensor((0, 0, 2.1, 0, 0, 0)).status, "IMPACT")
        self.assertEqual(analyze_sensor((0, 0, 1, 151, 0, 0)).status, "IMPACT")
        self.assertEqual(analyze_sensor((0, 0, 2, 150, 0, 0)).status, "NORMAL")

    def test_norms_and_configurable_threshold(self):
        result = analyze_sensor((3, 4, 0, 0, 5, 12), 6, 14)
        self.assertEqual((result.accel_total, result.gyro_total), (5, 13))
        self.assertEqual(result.status, "NORMAL")

    def test_packets(self):
        self.assertEqual(parse_sensor_line(b'SENSOR,0,0,1,0,0,0\r\n'),
                         (0, 0, 1, 0, 0, 0))
        for line in ("boot", "SENSOR,1,2", "SENSOR,x,0,1,0,0,0",
                     "SENSOR,nan,0,1,0,0,0", "SENSOR,inf,0,1,0,0,0"):
            with self.subTest(line=line):
                self.assertIsNone(parse_sensor_line(line))

    def test_reject_invalid_values_and_thresholds(self):
        for values in ((1, 2), (math.nan, 0, 1, 0, 0, 0)):
            with self.assertRaises(ValueError):
                analyze_sensor(values)
        for threshold in (0, -1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                analyze_sensor((0,) * 6, threshold)

    def test_only_fresh_normal_to_impact_creates_an_edge(self):
        high = b"SENSOR,0,0,1,200,0,0\n"
        normal = b"SENSOR,0,0,1,0,0,0\n"
        port = MagicMock()
        port.__enter__.return_value.read_until.side_effect = [high, normal, high, high, normal, high]
        samples = []

        def collect(sample):
            samples.append(sample)
            if len(samples) == 7:
                stream._stop.set()

        stream = SensorStream(on_sample=collect)
        times = [0, .1, .2, .3, .4, .5, 1.4]
        with (patch.object(sensor_reader.serial, "serial_for_url", return_value=port),
              patch.object(sensor_reader.time, "monotonic", side_effect=times)):
            stream._run()
        self.assertEqual([sample.impact_at for sample in samples], [None, None, .3, .3, .3, None, None])
        self.assertEqual(samples[-2].status, "SENSOR_DISCONNECTED")
        self.assertEqual(samples[-1].status, "IMPACT")

    def test_snapshot_rejects_past_deadline_and_future_samples(self):
        stream = SensorStream()
        stream._publish(SensorSnapshot("NORMAL", 1, 0, timestamp=10))
        self.assertEqual(stream.snapshot(10.5).status, "NORMAL")
        self.assertEqual(stream.snapshot(10.76).status, "SENSOR_DISCONNECTED")
        self.assertEqual(stream.snapshot(9.99).status, "SENSOR_DISCONNECTED")

    def test_reader_cli_success_requires_a_valid_packet(self):
        for packet, code in ((b"SENSOR,0,0,1,0,0,0\n", 0), (b"boot text\n", 1)):
            with self.subTest(packet=packet):
                port = MagicMock()
                port.__enter__.return_value.read_until.return_value = packet
                with (patch.object(sensor_reader.serial, "serial_for_url", return_value=port),
                      patch.object(sensor_reader.time, "monotonic", side_effect=[0, .1, .2, 1]),
                      patch("sys.argv", ["sensor_reader", "--duration", ".5"]),
                      redirect_stdout(StringIO()) as output):
                    self.assertEqual(sensor_reader.main(), code)
                self.assertEqual("Da nhan goi SENSOR hop le." in output.getvalue(), code == 0)


if __name__ == "__main__":
    unittest.main()
