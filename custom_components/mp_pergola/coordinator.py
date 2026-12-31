"""DataUpdateCoordinator for the MP-Pergola controller."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PergolaAuthError, PergolaClient, PergolaConnectionError
from .const import DOMAIN, EP_TYPE_SHADE, RADIO_433, RADIO_868, RADIO_BAND

_LOGGER = logging.getLogger(__name__)

type MpPergolaConfigEntry = ConfigEntry[MpPergolaCoordinator]


@dataclass(slots=True)
class PergolaData:
    """Parsed snapshot of a single ``/api/state`` poll."""

    dev: dict[str, Any] = field(default_factory=dict)
    wifi: dict[str, Any] = field(default_factory=dict)
    radios: dict[str, Any] = field(default_factory=dict)
    diag: dict[str, Any] = field(default_factory=dict)
    endpoints: list[dict[str, Any]] = field(default_factory=list)
    endpoints_by_uid: dict[int, dict[str, Any]] = field(default_factory=dict)

    @classmethod
    def from_state(cls, state: dict[str, Any]) -> "PergolaData":
        """Build from the raw state dict returned by the controller."""
        endpoints = state.get("endpoints") or []
        by_uid = {int(e["uid"]): e for e in endpoints if "uid" in e}
        return cls(
            dev=state.get("dev") or {},
            wifi=state.get("wifi") or {},
            radios=state.get("radios") or {},
            diag=state.get("diag") or {},
            endpoints=endpoints,
            endpoints_by_uid=by_uid,
        )

    def radio_detected(self, radio: str) -> bool:
        """Return whether the controller's radio (``r433`` / ``r868``) answers.

        A controller that does not report the field is taken as fine.
        """
        info = self.radios.get(radio)
        if not isinstance(info, dict) or "detected" not in info:
            return True
        return bool(info["detected"])

    def endpoint_radio_ok(self, endpoint: dict[str, Any]) -> bool:
        """Return whether the radio this endpoint is driven by answers."""
        return self.radio_detected(radio_for(endpoint.get("type", "")))

    def radio_in_use(self, radio: str) -> bool:
        """Return whether any endpoint is driven by this radio."""
        return any(radio_for(e.get("type", "")) == radio for e in self.endpoints)


def radio_for(ep_type: str) -> str:
    """Return the radio key for an endpoint type (shade -> 433, roof / led -> 868)."""
    return RADIO_433 if ep_type == EP_TYPE_SHADE else RADIO_868


class MpPergolaCoordinator(DataUpdateCoordinator[PergolaData]):
    """Polls the controller's local ``/api/state`` endpoint."""

    config_entry: MpPergolaConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: MpPergolaConfigEntry,
        client: PergolaClient,
        scan_interval: int,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client
        # Registry id of the controller (hub) device; set in async_setup_entry.
        self.hub_device_id: str | None = None

    async def _async_update_data(self) -> PergolaData:
        """Fetch the latest controller state."""
        try:
            state = await self.client.async_get_state()
        except PergolaAuthError as err:
            # Surfaces as the reauth flow in the UI.
            raise ConfigEntryAuthFailed(str(err)) from err
        except PergolaConnectionError as err:
            raise UpdateFailed(str(err)) from err
        data = PergolaData.from_state(state)
        self._sync_radio_issues(data)
        return data

    def _sync_radio_issues(self, data: PergolaData) -> None:
        """Raise / clear a Repairs issue per radio that has devices but does not answer.

        Commands for those devices are not transmitted. Before controller
        firmware 0.5.62 that happened without any error, so this is the place
        the owner is told.
        """
        for radio in (RADIO_433, RADIO_868):
            issue_id = f"radio_{RADIO_BAND[radio]}_{self.config_entry.entry_id}"
            if data.radio_in_use(radio) and not data.radio_detected(radio):
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    issue_id,
                    is_fixable=False,
                    is_persistent=False,
                    severity=ir.IssueSeverity.ERROR,
                    translation_key=f"radio_{RADIO_BAND[radio]}_not_detected",
                    translation_placeholders={
                        "name": data.dev.get("name") or "MP-Pergola",
                        "fw": data.dev.get("fw") or "?",
                    },
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    # -- convenience accessors --------------------------------------------

    @property
    def controller_id(self) -> str:
        """Return a stable id for the controller device.

        The controller does not expose a serial/MAC in ``/api/state``, so we
        derive the id from its (user-settable) name. The config flow pins this
        as the config entry ``unique_id`` at setup time so later name edits do
        not spawn a duplicate device.
        """
        name = (self.data.dev.get("name") if self.data else "") or ""
        slug = "".join(c if c.isalnum() else "_" for c in name.lower()).strip("_")
        return slug or self.client.host.replace(".", "_")

    def endpoint(self, uid: int) -> dict[str, Any] | None:
        """Return the endpoint dict for ``uid`` from the latest poll."""
        if self.data is None:
            return None
        return self.data.endpoints_by_uid.get(uid)
