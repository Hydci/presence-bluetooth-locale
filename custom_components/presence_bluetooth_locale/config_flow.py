"""Set up one beacon per entry."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback

from . import DOMAIN
from .presence import DEFAULT, normalize


def fields(options):
    return {
        vol.Required("timeout", default=options.get("timeout", DEFAULT)):
            vol.All(vol.Coerce(int), vol.Range(min=15, max=3600)),
        vol.Required("guard", default=options.get("guard", True)): bool,
    }


class BeaconFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return BeaconOptions()

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            name = user_input["name"].strip()
            if not name:
                errors["name"] = "invalid_name"
            try:
                address = normalize(user_input["address"])
            except ValueError:
                errors["address"] = "invalid_mac"
            if not errors:
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=name,
                    data={"address": address},
                    options={key: user_input[key] for key in ("timeout", "guard")},
                )
        schema = vol.Schema({
            vol.Required("name"): str,
            vol.Required("address"): str,
            **fields({}),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)


class BeaconOptions(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init", data_schema=vol.Schema(fields(self.config_entry.options))
        )
