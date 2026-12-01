import unittest
from python_app.fall_fusion import FallFusion


class FusionTests(unittest.TestCase):
    def test_single_source_never_confirms(self):
        for posture, sensor in (("UPRIGHT", "IMPACT"), ("LYING", "NORMAL"),
                                ("LYING", "VIDEO_ONLY"), ("LYING", "SENSOR_DISCONNECTED"),
                                ("LYING", "IMPACT")):
            fusion = FallFusion()
            for step in range(20):
                result = fusion.update(posture, sensor, step * .5)
                self.assertEqual(result.status, "SUSPICIOUS")
                self.assertFalse(result.alert)

    def test_fall_latches_once_and_recovers(self):
        fusion = FallFusion()
        self.assertEqual(fusion.update("UPRIGHT", "NORMAL", 0).status, "NORMAL")
        self.assertEqual(fusion.update("UPRIGHT", "IMPACT", .5, impact_at=.5).status, "SUSPICIOUS")
        alerts = []
        for step in range(2, 12):
            alerts.append(fusion.update("LYING", "NORMAL", step * .5, impact_at=.5).alert)
        self.assertEqual(sum(alerts), 1)
        self.assertEqual(fusion.status, "FALL_DETECTED")
        self.assertEqual(fusion.update("UNKNOWN", "SENSOR_DISCONNECTED", 6).status,
                         "FALL_DETECTED")
        for step in range(13, 18):
            fusion.update("UPRIGHT", "NORMAL", step * .5)
        self.assertEqual(fusion.status, "NORMAL")

    def test_expired_impact_and_long_existing_lying(self):
        fusion = FallFusion()
        for step in range(12):
            fusion.update("UPRIGHT", "IMPACT" if step == 0 else "NORMAL", step * .5, impact_at=0)
        for step in range(12, 20):
            self.assertNotEqual(fusion.update("LYING", "NORMAL", step * .5, impact_at=0).status,
                                "FALL_DETECTED")
        fusion = FallFusion()
        for step in range(20):
            status = "IMPACT" if step == 12 else "NORMAL"
            self.assertNotEqual(fusion.update("LYING", status, step * .5,
                                              impact_at=6 if step >= 12 else None).status,
                                "FALL_DETECTED")

    def test_disconnect_occlusion_and_frame_gap_cancel_hold(self):
        for bad_posture, bad_sensor, timestamp in (
                ("UNKNOWN", "NORMAL", 1), ("LYING", "SENSOR_DISCONNECTED", 1),
                ("LYING", "NORMAL", 1.5)):
            fusion = FallFusion()
            fusion.update("UPRIGHT", "NORMAL", 0)
            fusion.update("UPRIGHT", "NORMAL", .2)
            fusion.update("LYING", "IMPACT", .4, impact_at=.3)
            fusion.update("LYING", "NORMAL", .8, impact_at=.3)
            result = fusion.update(bad_posture, bad_sensor, timestamp, impact_at=.3)
            self.assertNotEqual(result.status, "FALL_DETECTED")
            self.assertFalse(fusion.update("LYING", "NORMAL", timestamp + .5, impact_at=.3).alert)
            if bad_posture == "LYING" and bad_sensor == "NORMAL":
                self.assertEqual(result.lying_seconds, 0)

    def test_short_impact_between_frames_is_preserved(self):
        fusion = FallFusion()
        fusion.update("UPRIGHT", "NORMAL", 0)
        fusion.update("UPRIGHT", "NORMAL", .2)
        fusion.update("LYING", "NORMAL", .5, impact_at=.25)
        results = [fusion.update("LYING", "NORMAL", t, impact_at=.25)
                   for t in (1, 1.5, 2, 2.5)]
        self.assertEqual(sum(r.alert for r in results), 1)

    def test_held_high_does_not_refresh_an_expired_impact(self):
        fusion = FallFusion()
        for step in range(40):
            fusion.update("UPRIGHT", "IMPACT", step * .5, impact_at=0)
        events = [fusion.update("LYING", "IMPACT", 20 + step * .25, impact_at=0)
                  for step in range(12)]
        self.assertFalse(any(r.alert for r in events))

    def test_brief_missing_keypoint_pauses_instead_of_erasing_progress(self):
        fusion = FallFusion()
        fusion.update("UPRIGHT", "NORMAL", 0)
        fusion.update("UPRIGHT", "NORMAL", .2)
        events = []
        for step in range(35):
            posture = "UNKNOWN" if step in (4, 9, 14, 19) else "LYING"
            result = fusion.update(posture, "IMPACT", .4 + step * .1, impact_at=.3)
            self.assertFalse(result.alert and posture == "UNKNOWN")
            events.append(result)
        self.assertEqual(sum(r.alert for r in events), 1)

    def test_long_occlusion_and_disconnect_never_confirm(self):
        fusion = FallFusion()
        fusion.update("UPRIGHT", "NORMAL", 0)
        fusion.update("UPRIGHT", "NORMAL", .2)
        fusion.update("LYING", "IMPACT", .4, impact_at=.3)
        fusion.update("LYING", "NORMAL", .6, impact_at=.3)
        for i in range(1, 10):
            self.assertFalse(fusion.update("UNKNOWN", "NORMAL", .6+i*.2, impact_at=.3).alert)
        self.assertEqual(fusion.lying_seconds, 0)
        for i in range(30):
            self.assertFalse(fusion.update("LYING", "SENSOR_DISCONNECTED", 3+i*.2).alert)

    def test_prolonged_lying_warns_once_without_claiming_fall(self):
        fusion = FallFusion()
        events = [fusion.update("LYING", "NORMAL", i*.5) for i in range(30)]
        self.assertEqual(sum(r.warning for r in events), 1)
        self.assertFalse(any(r.alert for r in events))
        self.assertEqual(events[-1].status, "SUSPICIOUS")

    def test_confirmed_impact_cannot_be_reused_after_recovery(self):
        for next_impact, expected in ((None, [1.7]), (4.2, [1.7, 5.5])):
            with self.subTest(next_impact=next_impact):
                fusion = FallFusion()
                alerts = []
                for index in range(60):
                    now = index / 10
                    posture = "UPRIGHT" if index < 4 or 20 <= index <= 41 else "LYING"
                    edge = next_impact if next_impact is not None and now >= next_impact else .3 if index >= 3 else None
                    if fusion.update(posture, "NORMAL", now, impact_at=edge).alert:
                        alerts.append(now)
                self.assertEqual(alerts, expected)

    def test_existing_lying_and_one_upright_glitch_cannot_match_impact(self):
        fusion = FallFusion()
        results = []
        for step in range(31):
            posture = "UPRIGHT" if step == 3 else "LYING"
            results.append(fusion.update(posture, "NORMAL", step/10, impact_at=.5 if step >= 5 else None))
        self.assertFalse(any(result.alert for result in results))
        self.assertTrue(any(result.warning for result in results))

    def test_matched_edge_expiring_during_lying_hold_cannot_confirm(self):
        fusion = FallFusion(impact_window=1.5)
        results = []
        for step in range(31):
            posture = "UPRIGHT" if step < 5 else "LYING"
            results.append(fusion.update(posture, "NORMAL", step/10, impact_at=.2 if step >= 2 else None))
        self.assertFalse(any(result.alert for result in results))
        self.assertTrue(any(result.warning for result in results))

    def test_newer_pulse_does_not_refresh_the_matched_edge(self):
        fusion = FallFusion(impact_window=1.5)
        results = []
        for step in range(31):
            posture = "UPRIGHT" if step < 6 else "LYING"
            # The second pulse is too late to belong to the original transition.
            edge = None if step < 2 else .2 if step < 17 else 1.7
            results.append(fusion.update(posture, "NORMAL", step/10, impact_at=edge))
        self.assertFalse(any(result.alert for result in results))

    def test_unpaired_lying_glimpse_does_not_hide_a_later_observed_transition(self):
        fusion = FallFusion()
        alerts = []
        for step in range(35):
            posture = ("UPRIGHT" if step < 6 else "LYING" if step == 7 or step >= 16
                       else "UNKNOWN")
            if fusion.update(posture, "NORMAL", step/10, impact_at=1.8 if step >= 18 else None).alert:
                alerts.append(step)
        self.assertEqual(alerts, [31])

    def test_standing_rearms_lying_check_with_sensor_disconnected(self):
        fusion = FallFusion()
        warnings = []
        for index in range(70):
            posture = "UPRIGHT" if 20 <= index < 45 else "LYING"
            if fusion.update(posture, "SENSOR_DISCONNECTED", index / 10).warning:
                warnings.append(index)
        self.assertEqual(warnings, [13, 58])


if __name__ == "__main__":
    unittest.main()
