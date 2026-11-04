-- Enemy aggression, data side: less pollution (or spores) is needed to send
-- each attacker, so waves are bigger and more frequent. Demolishers get
-- tougher, worms reach less far in the easier levels. The control side (scripts/enemies.lua) handles evolution,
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

-- Fulgora: more frequent lightning storms. Strikes damage anything not
-- protected by a lightning rod, so rods and collectors become a real defense.
local fulgora = data.raw.planet.fulgora
if level.storm ~= 1 and fulgora and fulgora.lightning_properties then
  local lightning = fulgora.lightning_properties
  lightning.lightnings_per_chunk_per_tick = lightning.lightnings_per_chunk_per_tick * level.storm
end

if level.health ~= 1 then
  for _, demolisher in pairs(data.raw["segmented-unit"] or {}) do
    if demolisher.max_health then demolisher.max_health = demolisher.max_health * level.health end
  end
end

-- Worms (titan worm included) reach less far in the easier levels, so tier 4
-- and 5 turrets can answer an expansion that settles next to the base.
if level.worm_range ~= 1 then
  for _, worm in pairs(data.raw.turret) do
    if string.find(worm.name, "worm") and worm.attack_parameters and worm.attack_parameters.range then
      local range = worm.attack_parameters.range
      worm.attack_parameters.range = range * level.worm_range
      if worm.prepare_range then worm.prepare_range = worm.prepare_range - range * (1 - level.worm_range) end
    end
  end
end
