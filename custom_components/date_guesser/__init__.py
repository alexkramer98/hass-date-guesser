"""Date Guesser: turns spoken Dutch such as "morgen om half 4" into a date and time."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .guesser import DAYS, MONTHS, guess

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SERVICE_GUESS = "guess"
GUESS_SCHEMA = vol.Schema({vol.Required("text"): cv.string})


def _describe(moment) -> str:
    """Dutch description for a spoken confirmation, e.g. "vrijdag 5 december om 15:00"."""
    return f"{DAYS[moment.weekday()]} {moment.day} {MONTHS[moment.month - 1]} om {moment:%H:%M}"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the action."""

    async def handle_guess(call: ServiceCall) -> ServiceResponse:
        text = call.data["text"]
        try:
            moment = guess(dt_util.now(), text)
        except ValueError as err:
            raise ServiceValidationError(f"Kan geen datum maken van '{text}': {err}") from err
        return {
            "datetime": moment.isoformat(),
            "date": moment.date().isoformat(),
            "time": moment.strftime("%H:%M"),
            "description": _describe(moment),
        }

    hass.services.async_register(
        DOMAIN, SERVICE_GUESS, handle_guess, schema=GUESS_SCHEMA, supports_response=SupportsResponse.ONLY
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Nothing to set up: the entry only exists so the integration can be added in the UI."""
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the entry."""
    return True
