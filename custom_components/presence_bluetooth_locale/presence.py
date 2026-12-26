"""State machine. All observation times use the same monotonic clock as HA BLE."""
from dataclasses import dataclass
import re

INTERVAL = 5
DEFAULT = 60
CONFIRM_WINDOW = 30
FRESH_WINDOW = 3 * INTERVAL


def normalize(value):
    raw = value.strip().upper().replace("-", ":")
    if re.fullmatch(r"[0-9A-F]{12}", raw):
        raw = ":".join(raw[i:i+2] for i in range(0, 12, 2))
    if not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", raw):
        raise ValueError("Invalid address")
    return raw


@dataclass
class Presence:
    address: str
    started: float
    home: bool | None = None
    source: str | None = None
    seen: float | None = None
    rssi: int | None = None
    status: str = "initialisation"
    since: float | None = None
    previous: float | None = None
    candidate: float | None = None
    last_frame: float | None = None

    def update(self, now, timeout, scanners, frames, guard=True):
        if self.previous is not None and now - self.previous > 3 * INTERVAL:
            self.since = None
            self.candidate = None
        self.previous = now
        if not scanners:
            self.since = None
            self.candidate = None
            self.status = "bluetooth_indisponible"
            return
        if self.since is None:
            self.since = now

        # HA's cache may return the same advertisement on every poll.
        # Count only its newest timestamp, and only once across polls.
        activity = {}
        newest = None
        for frame in frames:
            stamp = frame.time
            if not self.started < stamp <= now:
                continue
            if frame.address.upper() == self.address:
                if newest is None or stamp > newest.time:
                    newest = frame
            activity[frame.source] = max(activity.get(frame.source, 0), stamp)

        window = min(timeout, CONFIRM_WINDOW)
        if self.candidate is not None and now - self.candidate >= window:
            self.candidate = None
        if newest is not None and (self.last_frame is None or newest.time > self.last_frame):
            stamp = newest.time
            self.last_frame = stamp
            if now - stamp < min(timeout, FRESH_WINDOW):
                if self.home is True:
                    # Confirmed presence: keep refreshing the absence timer.
                    self.seen, self.source, self.rssi = stamp, newest.source, newest.rssi
                elif self.candidate is None:
                    self.candidate = stamp
                elif stamp - self.candidate >= INTERVAL:
                    # A second, independently received advertisement confirms arrival.
                    self.home = True
                    self.seen, self.source, self.rssi = stamp, newest.source, newest.rssi
                    self.candidate = None

        latest = (max(activity.values(), default=0) if self.source is None
                  else activity.get(self.source, 0))
        if self.home is True and self.seen is not None and now - self.seen < timeout:
            self.status = "detecte"
        elif self.candidate is not None:
            self.status = "confirmation_presence"
        elif now - self.since < timeout:
            self.status = "observation"
        elif guard and (not latest or now - latest >= min(timeout, 30)):
            self.status = "reception_a_confirmer"
        else:
            self.home = False
            self.status = "absent"
