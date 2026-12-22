"""Cargo landing pad (8x8, no tiers): the cargo station of
space_platform_hub.py on a planet: concrete deck, white receiving dome,
dish, landing lights, a ventilation fan turning in the deck and a drone door on the
hangar roof."""

from families import space_platform_hub as hub


def build(m):
    hub.station(m, "pad")


FAMILY = {"key": "cargo-landing-pad", "build": build, "render": hub.station_render, "tiers": [1],
          "icon_view": (-20, 45)}
