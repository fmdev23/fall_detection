import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from python_app.fall_fusion import FusionResult
from python_app.main import EventLogger


class EventTests(unittest.TestCase):
    def test_only_important_changes_and_append(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "results" / "events.csv"
            logger = EventLogger(path)
            logger.record("UPRIGHT", "NORMAL", "NORMAL")
            for _ in range(100):
                self.assertFalse(logger.record("UPRIGHT", "NORMAL", "NORMAL"))
            logger.record("LYING", "NORMAL", "SUSPICIOUS")
            logger.record("LYING", "IMPACT", "SUSPICIOUS")
            logger.record("LYING", "NORMAL", "FALL_DETECTED")
            logger.record("UNKNOWN", "SENSOR_DISCONNECTED", "FALL_DETECTED")
            EventLogger(path).record("UPRIGHT", "NORMAL", "NORMAL")
            with path.open(encoding="utf-8") as source:
                rows = list(csv.DictReader(source))
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[2]["final_status"], "FALL_DETECTED")
            self.assertTrue(all(row["timestamp"].endswith("+00:00") for row in rows))

    def test_new_video_log_adds_alert_source_and_clip_clock(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "events.csv"
            logger = EventLogger(path, source="video", video_name="demo.mp4")
            logger.record("UNKNOWN", "IMPACT", "SUSPICIOUS", alert_kind="EARLY_WARNING",
                          alert_source="imu")
            logger.record("LYING", "NORMAL", "FALL_DETECTED", alert_kind="FALL",
                          video_seconds=41.125, alert_source="fusion",
                          fusion=FusionResult("FALL_DETECTED", lying_seconds=1.5, impact_age=1.4,
                                              track_id=3, seconds_since_lying=1.6))
            with path.open(encoding="utf-8", newline="") as stream:
                imu, fall = csv.DictReader(stream)
            self.assertEqual((imu["alert_source"], imu["video_seconds"]), ("imu", ""))
            self.assertEqual((fall["source"], fall["video_name"], fall["video_seconds"], fall["alert_source"]),
                             ("video", "demo.mp4", "41.125", "fusion"))
            self.assertEqual((fall["track_id"], fall["impact_age_seconds"], fall["observed_lying_seconds"],
                              fall["seconds_since_lying"]), ("3", "1.400", "1.500", "1.600"))
            self.assertEqual(imu["track_id"], "")

    def test_append_preserves_legacy_header(self):
        with TemporaryDirectory() as folder:
            base_fields = "timestamp,posture,sensor_status,final_status"
            for index, header in enumerate((base_fields, base_fields + ",reason,alert_kind")):
                path = Path(folder) / f"legacy_{index}.csv"
                path.write_text(header + "\n", encoding="utf-8")
                logger = EventLogger(path, source="video", video_name="sample.avi")
                logger.record("UPRIGHT", "VIDEO_ONLY", "NORMAL", video_seconds=2.5)
                with path.open(encoding="utf-8", newline="") as stream:
                    reader = csv.DictReader(stream)
                    row, = reader
                self.assertEqual(reader.fieldnames, header.split(","))
                self.assertEqual(row["final_status"], "NORMAL")


if __name__ == "__main__":
    unittest.main()
