"""The MP-Pergola integration."""

from __future__ import annotations

import logging

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import PergolaClient
from .const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MANUFACTURER,
    MODEL,
)
from .coordinator import MpPergolaConfigEntry, MpPergolaCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.COVER,
    Platform.LIGHT,
    Platform.BUTTON,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: MpPergolaConfigEntry) -> bool:
    """Set up MP-Pergola from a config entry."""
    session = async_get_clientsession(hass)
    client = PergolaClient(
        session,
        entry.data[CONF_HOST],
        entry.data[CONF_PASSWORD],
    )

    scan_interval = entry.options.get(
        CONF_SCAN_INTERVAL,
        entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
    )

    coordinator = MpPergolaCoordinator(hass, entry, client, scan_interval)
    await coordinator.async_config_entry_first_refresh()

    # Register the controller (hub) device first: every shade / roof / light is
    # its own device linked to it by the hub's registry id.
    hub = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.unique_id or coordinator.controller_id)},
        name=coordinator.data.dev.get("name") or "MP-Pergola",
        manufacturer=MANUFACTURER,
        model=MODEL,
        configuration_url=client.base_url,
    )
    coordinator.hub_device_id = hub.id

    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MpPergolaConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(hass: HomeAssistant, entry: MpPergolaConfigEntry) -> None:
    """Reload the entry when its options (e.g. poll interval) change."""
    await hass.config_entries.async_reload(entry.entry_id)
