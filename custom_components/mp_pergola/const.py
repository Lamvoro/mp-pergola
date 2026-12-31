"""Constants for the MP-Pergola integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "mp_pergola"

# Manufacturer / default device metadata shown in the HA device registry.
MANUFACTURER: Final = "MP-Pergola"
MODEL: Final = "ESP32-S3 Pergola Controller"

# Config entry keys.
CONF_HOST: Final = "host"
CONF_PASSWORD: Final = "password"
CONF_SCAN_INTERVAL: Final = "scan_interval"

# Defaults.
DEFAULT_PASSWORD: Final = "pergola-admin"
DEFAULT_SCAN_INTERVAL: Final = 5  # seconds
MIN_SCAN_INTERVAL: Final = 2
MAX_SCAN_INTERVAL: Final = 120
DEFAULT_TIMEOUT: Final = 10  # seconds for a single HTTP request

# Endpoint types as reported by GET /api/state -> endpoints[].type
EP_TYPE_SHADE: Final = "shade"
EP_TYPE_ROOF: Final = "roof"
EP_TYPE_LED: Final = "led"

# The controller has one radio per band: shades on 433 MHz, roof + light on 868 MHz.
# GET /api/state -> radios.{r433,r868}.detected says whether each one answers.
RADIO_433: Final = "r433"
RADIO_868: Final = "r868"
RADIO_BAND: Final = {RADIO_433: "433", RADIO_868: "868"}

# Reason codes of a refused command (firmware 0.5.62+) that have their own message.
REFUSAL_REASONS: Final = (
    "radio_433_not_detected",
    "radio_868_not_detected",
    "selftest_failed",
)

# Controller actions sent to GET /cmd?u=<uid>&a=<action>
ACTION_UP: Final = "up"
ACTION_DOWN: Final = "down"
ACTION_STOP: Final = "stop"
ACTION_POS: Final = "pos"
ACTION_ON: Final = "on"
ACTION_OFF: Final = "off"
ACTION_DIMUP: Final = "dimup"
ACTION_DIMDOWN: Final = "dimdown"
ACTION_PAIR: Final = "pair"

# zeroconf service type advertised by the controller (MDNS.addService("pergola","tcp",80)).
ZEROCONF_TYPE: Final = "_pergola._tcp.local."

# Entity service exposed for the motor "learn" frame.
SERVICE_PAIR: Final = "pair"

MIN_UPDATE_INTERVAL: Final = timedelta(seconds=MIN_SCAN_INTERVAL)
