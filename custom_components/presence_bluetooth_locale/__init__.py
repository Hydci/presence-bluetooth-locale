"""Local presence for Bluetooth LE beacons."""
from homeassistant.const import Platform

DOMAIN = "presence_bluetooth_locale"
PLATFORMS = [Platform.DEVICE_TRACKER]


async def async_setup_entry(hass, entry):
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
