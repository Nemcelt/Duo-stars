-- Enemy aggression, data side: less pollution (or spores) is needed to send
-- each attacker, so waves are bigger and more frequent. Demolishers get
-- tougher. The control side (scripts/enemies.lua) handles evolution,
-- expansion and group size.

local level = require("lib.aggression").get()

if level.join ~= 1 then
  for _, unit_type in pairs({"unit", "spider-unit"}) do
    for _, unit in pairs(data.raw[unit_type] or {}) do
      for pollutant, amount in pairs(unit.absorptions_to_join_attack or {}) do
        unit.absorptions_to_join_attack[pollutant] = amount * level.join
      end
    end
  end
end

if level.health ~= 1 then
  for _, demolisher in pairs(data.raw["segmented-unit"] or {}) do
    if demolisher.max_health then demolisher.max_health = demolisher.max_health * level.health end
  end
end
