"""Problem sensors for the MP-Pergola controller's two radios.

The controller drives the shades through its 433 MHz radio and the roof and its
light through its 868 MHz radio. A radio that does not answer cannot transmit:
every command for its devices goes nowhere. These sensors make that visible
(``on`` = problem), next to the devices turning unavailable and a Repairs issue.
"""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import RADIO_433, RADIO_868
from .coordinator import MpPergolaConfigEntry, MpPergolaCoordinator
from .entity import MpPergolaEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class MpPergolaRadioDescription(BinarySensorEntityDescription):
    """Describes a radio problem sensor."""

    radio: str


RADIOS: tuple[MpPergolaRadioDescription, ...] = (
    MpPergolaRadioDescription(
        key="radio_433_problem",
        translation_key="radio_433_problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        radio=RADIO_433,
    ),
    MpPergolaRadioDescription(
        key="radio_868_problem",
        translation_key="radio_868_problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        radio=RADIO_868,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MpPergolaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up one problem sensor per radio."""
    coordinator = entry.runtime_data
    async_add_entities(MpPergolaRadioProblem(coordinator, d) for d in RADIOS)


class MpPergolaRadioProblem(MpPergolaEntity, BinarySensorEntity):
    """``on`` while a radio of the controller does not answer."""

    entity_description: MpPergolaRadioDescription

    def __init__(
        self,
        coordinator: MpPergolaCoordinator,
        description: MpPergolaRadioDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{self._controller_id}_{description.key}"

    @property
    def is_on(self) -> bool:
        """Return True when the radio does not answer."""
        return not self.coordinator.data.radio_detected(self.entity_description.radio)
