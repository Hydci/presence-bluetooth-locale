import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "presence_bluetooth_locale"))
from presence import Presence, normalize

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

    def test_address(self):
        for value in ["aabbccddeeff", MAC.lower(), MAC.replace(":", "-")]:
            self.assertEqual(normalize(value), MAC)
        with self.assertRaises(ValueError):
            normalize("gg:11:22:33:44:55")

    def test_old_cache(self):
        self.assertIsNone(self.tick(105, frame(99)))

    def test_timeout_and_return(self):
        for t in range(105, 165, 5):
            self.assertTrue(self.tick(t, frame(105), other(t)))
        self.assertFalse(self.tick(165, frame(105), other(165)))
        self.assertTrue(self.tick(170, frame(169)))

    def test_identical_repeated_frames(self):
        for t in range(105, 300, 5):
            self.assertTrue(self.tick(t, frame(t)))
        self.assertEqual(self.p.seen, 295)

    def test_restart_home(self):
        self.p.home = True
        for t in range(105, 160, 5):
            self.assertTrue(self.tick(t, other(t)))
        self.assertFalse(self.tick(160, other(160)))

    def test_restart_away(self):
        self.p.home = False
        self.assertFalse(self.tick(105, frame(99)))
        self.assertTrue(self.tick(110, frame(109)))

    def test_radio_off(self):
        self.tick(105, frame(104))
        for t in range(110, 200, 5):
            self.assertTrue(self.tick(t, count=0))
        for t in range(200, 260, 5):
            self.assertTrue(self.tick(t, other(t)))
        self.assertFalse(self.tick(260, other(260)))

    def test_quiet(self):
        self.tick(105, frame(105))
        for t in range(110, 200, 5):
            self.assertTrue(self.tick(t, frame(105)))
        self.assertEqual(self.p.status, "reception_a_confirmer")
        self.assertFalse(self.tick(200, other(199)))

    def test_different_scanner(self):
        self.tick(105, frame(105))
        for t in range(110, 200, 5):
            self.assertTrue(self.tick(t, other(t, "proxy")))

    def test_guard_off(self):
        self.tick(105, frame(105))
        for t in range(110, 170, 5):
            self.tick(t, guard=False)
        self.assertFalse(self.p.home)

    def test_delay_change(self):
        self.tick(105, frame(105))
        self.tick(115, other(115))
        self.assertFalse(self.tick(120, other(120), delay=15))

    def test_suspended(self):
        self.tick(105, frame(105))
        self.assertTrue(self.tick(300, other(300)))
        self.assertEqual(self.p.status, "observation")

    def test_no_scanner_no_guard(self):
        self.p.home = True
        for t in range(105, 205, 5):
            self.assertTrue(self.tick(t, count=0, guard=False))

    def test_two_beacons_default_timing(self):
        from presence import DEFAULT, INTERVAL
        self.assertEqual((INTERVAL, DEFAULT), (5, 60))
        second = Presence(other(100).address, 100)
        for t in range(105, 171, INTERVAL):
            frames = [frame(105 if t < 170 else 169), other(t)]
            for tag in (self.p, second):
                tag.update(t, DEFAULT, 1, frames)
            self.assertTrue(second.home)
            self.assertEqual(self.p.home, t != 165)
