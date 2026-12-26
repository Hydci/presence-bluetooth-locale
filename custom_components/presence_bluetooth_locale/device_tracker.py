"""Read the shared HA Bluetooth cache, without opening a second scanner."""
from datetime import timedelta
from time import monotonic

from homeassistant.components import bluetooth
from homeassistant.components.device_tracker.const import SourceType
try:
    from homeassistant.components.device_tracker import BaseScannerEntity
except ImportError:
    from homeassistant.components.device_tracker.config_entry import ScannerEntity as BaseScannerEntity
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from . import DOMAIN
from .presence import DEFAULT, INTERVAL, Presence


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([LocalBeacon(entry)])


class LocalBeacon(BaseScannerEntity, RestoreEntity):
    _attr_should_poll = False
    _attr_entity_registry_enabled_default = True
    _attr_has_entity_name = True
    _attr_name = None
    _attr_icon = "mdi:key-chain"

    def __init__(self, entry):
        self.entry = entry
        self.tag = Presence(entry.data["address"], monotonic())
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title
        )
        self.last_seen = None
        self._published = None
        self._written_at = 0

    @property
    def unique_id(self):
        return self.entry.entry_id

    @property
    def source_type(self):
        return SourceType.BLUETOOTH_LE

    @property
    def is_connected(self):
        return self.tag.home

    @property
    def extra_state_attributes(self):
        return {
            "suivi": self.tag.status,
            "derniere_detection": self.last_seen,
            "signal_dbm": self.tag.rssi,
            "recepteur": self.tag.source,
            "delai_secondes": self.entry.options.get("timeout", DEFAULT),
            "protection_radio": self.entry.options.get("guard", True),
        }

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        old = await self.async_get_last_state()
        if old is not None:
            self.tag.home = {"home": True, "not_home": False}.get(old.state)
            self.last_seen = old.attributes.get("derniere_detection")
            self.tag.source = old.attributes.get("recepteur")
        self._sample()
        self.async_on_remove(async_track_time_interval(
            self.hass, self._tick, timedelta(seconds=INTERVAL)
        ))

    @callback
    def _sample(self):
        if self.hass.is_stopping:
            return monotonic()
        count = bluetooth.async_scanner_count(self.hass, connectable=False)
        frames = bluetooth.async_discovered_service_info(self.hass, connectable=False) if count else ()
        now = monotonic()
        old_seen = self.tag.seen
        self.tag.update(now, self.entry.options.get("timeout", DEFAULT), count,
                        frames, self.entry.options.get("guard", True))
        if old_seen != self.tag.seen:
            stamp = dt_util.utcnow() - timedelta(seconds=now - self.tag.seen)
            self.last_seen = stamp.isoformat(timespec="seconds")
        return now

    @callback
    def _tick(self, _time):
        # Never publish a new detection while HA is shutting down.
        if self.hass.is_stopping:
            return
        now = self._sample()
        state = (self.tag.home, self.tag.status, self.tag.source,
                 self.entry.options.get("timeout"), self.entry.options.get("guard"))
        # Limit recorder churn from signal strength and timestamps.
        if state != self._published or (
            self.tag.status == "detecte" and now - self._written_at >= 60
        ):
            self._published = state
            self._written_at = now
            self.async_write_ha_state()
