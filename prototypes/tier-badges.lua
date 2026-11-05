-- Tier badges shown in Alt mode over buildings of tier 2 and above
-- (scripts/tier-badges.lua), made by tools/make-graphics.py (--only tiers).

local graphics = require("lib.graphics")

for tier = 2, 6 do
  data:extend({{
    type = "sprite",
    name = "duo-stars-tier-badge-" .. tier,
    filename = graphics.path("tiers/badge-" .. tier .. ".png"),
    size = 64,
    flags = {"icon"},
  }})
end
