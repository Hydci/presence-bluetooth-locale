import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "presence_bluetooth_locale"))
from presence import Presence, normalize, DEFAULT, INTERVAL

MAC = "AA:BB:CC:DD:EE:FF"


def frame(t, address=MAC, source="intel"):
    return SimpleNamespace(time=t, address=address, rssi=-61, source=source)


def other(t, source="intel"):
    return frame(t, "00:00:00:00:00:01", source)


class TestPresence(unittest.TestCase):
    def setUp(self):
        self.p = Presence(MAC, 100)
        self.p.update(100, 60, 1, [])

    def tick(self, t, *frames, count=1, guard=True, delay=60):
        self.p.update(t, delay, count, frames, guard)
        return self.p.home

    def confirm(self):
        self.assertIsNone(self.tick(105, frame(105)))
        self.assertTrue(self.tick(110, frame(110)))

    def test_address(self):
        for value in ["aabbccddeeff", MAC.lower(), MAC.replace(":", "-")]:
            self.assertEqual(normalize(value), MAC)
        with self.assertRaises(ValueError):
            normalize("gg:11:22:33:44:55")

    def test_old_cache(self):
        self.assertIsNone(self.tick(105, frame(99)))
        self.assertIsNone(self.p.candidate)

    def test_single_false_return_never_becomes_home(self):
        self.p.home = False
        self.assertFalse(self.tick(105, frame(105), other(105)))
        self.assertEqual(self.p.status, "confirmation_presence")
        for t in range(110, 251, 5):
            self.assertFalse(self.tick(t, frame(105), other(t), delay=120))
        self.assertIsNone(self.p.seen)
        self.assertEqual(self.p.status, "absent")

    def test_distinct_frames_confirm_arrival(self):
        self.p.home = False
        self.assertFalse(self.tick(105, frame(104)))
        self.assertFalse(self.tick(110, frame(104)))
        self.assertTrue(self.tick(115, frame(114)))
        self.assertEqual(self.p.seen, 114)

    def test_two_receivers_same_frame_not_two_signals(self):
        self.p.home = False
        self.assertFalse(self.tick(105, frame(105), frame(105, source="proxy")))
        self.assertFalse(self.tick(110, frame(105, source="proxy")))
        self.assertTrue(self.tick(115, frame(115, source="proxy")))

    def test_too_close_timestamps_not_confirmation(self):
        self.p.home = False
        self.assertFalse(self.tick(105, frame(104)))
        self.assertFalse(self.tick(110, frame(106)))
        self.assertTrue(self.tick(115, frame(114)))

    def test_expired_candidate_requires_new_pair(self):
        self.p.home = False
        self.tick(105, frame(105))
        for t in range(110, 136, 5):
            self.assertFalse(self.tick(t, other(t)))
        self.assertFalse(self.tick(140, frame(140)))
        self.assertTrue(self.tick(145, frame(145)))

    def test_stale_new_cache_frame_not_counted(self):
        self.p.home = False
        self.tick(105, other(105))
        self.tick(110, other(110))
        self.tick(115, other(115))
        self.assertFalse(self.tick(120, frame(104), other(120)))
        self.assertIsNone(self.p.candidate)

    def test_timeout_and_return(self):
        self.confirm()
        for t in range(115, 170, 5):
            self.assertTrue(self.tick(t, frame(110), other(t)))
        self.assertFalse(self.tick(170, frame(110), other(170)))
        self.assertFalse(self.tick(175, frame(174)))
        self.assertTrue(self.tick(180, frame(179)))

    def test_identical_repeated_frames(self):
        self.confirm()
        for t in range(115, 300, 5):
            self.assertTrue(self.tick(t, frame(t)))
        self.assertEqual(self.p.seen, 295)

    def test_restart_home(self):
        self.p.home = True
        for t in range(105, 160, 5):
            self.assertTrue(self.tick(t, other(t)))
        self.assertFalse(self.tick(160, other(160)))

    def test_restart_away_after_false_signal(self):
        self.p.home = False
        self.tick(105, frame(105))
        restarted = Presence(MAC, 120, home=self.p.home)
        restarted.update(125, 120, 1, [frame(105), other(125)])
        self.assertFalse(restarted.home)
        restarted.update(130, 120, 1, [frame(129)])
        self.assertFalse(restarted.home)
        restarted.update(135, 120, 1, [frame(134)])
        self.assertTrue(restarted.home)

    def test_radio_off(self):
        self.confirm()
        for t in range(115, 200, 5):
            self.assertTrue(self.tick(t, count=0))
        for t in range(200, 260, 5):
            self.assertTrue(self.tick(t, other(t)))
        self.assertFalse(self.tick(260, other(260)))

    def test_radio_off_resets_candidate(self):
        self.p.home = False
        self.tick(105, frame(105))
        self.tick(110, count=0)
        self.assertFalse(self.tick(115, frame(115)))
        self.assertTrue(self.tick(120, frame(120)))

    def test_quiet(self):
        self.confirm()
        for t in range(115, 200, 5):
            self.assertTrue(self.tick(t, frame(110)))
        self.assertEqual(self.p.status, "reception_a_confirmer")
        self.assertFalse(self.tick(200, other(199)))

    def test_different_scanner(self):
        self.confirm()
        for t in range(115, 200, 5):
            self.assertTrue(self.tick(t, other(t, "proxy")))

    def test_guard_off(self):
        self.confirm()
        for t in range(115, 175, 5):
            self.tick(t, guard=False)
        self.assertFalse(self.p.home)

    def test_delay_change(self):
        self.confirm()
        self.tick(115, other(115))
        self.tick(120, other(120))
        self.assertFalse(self.tick(125, other(125), delay=15))

    def test_suspended(self):
        self.confirm()
        self.assertTrue(self.tick(300, other(300)))
        self.assertEqual(self.p.status, "observation")

    def test_suspended_resets_candidate(self):
        self.p.home = False
        self.tick(105, frame(105))
        self.assertFalse(self.tick(130, frame(130)))
        self.assertTrue(self.tick(135, frame(135)))

    def test_no_scanner_no_guard(self):
        self.p.home = True
        for t in range(105, 205, 5):
            self.assertTrue(self.tick(t, count=0, guard=False))

    def test_two_beacons_default_timing(self):
        self.assertEqual((INTERVAL, DEFAULT), (5, 60))
        second = Presence(other(100).address, 100)
        for t in range(105, 181, INTERVAL):
            frames = [frame(105 if t == 105 else 110 if t < 175 else t), other(t)]
            for tag in (self.p, second):
                tag.update(t, DEFAULT, 1, frames)
            if t == 105:
                self.assertIsNone(second.home)
                self.assertIsNone(self.p.home)
            else:
                self.assertTrue(second.home)
                self.assertEqual(self.p.home, not 170 <= t < 180)
