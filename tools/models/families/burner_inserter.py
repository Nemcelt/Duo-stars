"""Burner inserter (1x1, no tiers): the inserter model (inserter.py) in
blackened iron and bronze, driven by a small firebox with a chimney."""

from families.inserter import family

FAMILY = family("burner", "burner-inserter", tiers=[1])
