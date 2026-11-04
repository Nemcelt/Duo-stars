-- Stat helpers shared by the building lines (prototypes/tiers/lines.lua) and
-- the named stat rules that planet add-ons pick for their own lines
-- (`stats = "crafting"` in DuoStars.register_world, lib/worlds.lua).

local config = require("prototypes.tiers.config")
local energy = require("lib.energy")

local m = config.multiplier

local stats = {}

function stats.scale_energy_usage(proto, base, tier, factor)
  if base.energy_usage then
    proto.energy_usage = energy.scale(base.energy_usage, factor or (1 + (m[tier] - 1) * 0.8))
  end
end

function stats.scale_health(proto, base, tier)
  if base.max_health then proto.max_health = math.floor(base.max_health * m[tier]) end
end

-- Named rules for add-on lines. Each generated tier is a copy of the line's
-- last existing building (`source`), scaled by the ratio between the tier and
-- that building's tier: a chain of two buildings goes on from the second one.
-- `chain_length` is the number of buildings the add-on made itself.
local function ratio(tier, chain_length)
  return m[tier] / m[chain_length]
end

local function scale_common(proto, source, r)
  if source.energy_usage then proto.energy_usage = energy.scale(source.energy_usage, 1 + (r - 1) * 0.8) end
  if source.max_health then proto.max_health = math.floor(source.max_health * r) end
end

stats.rules = {
  -- assembling machines and furnaces: crafting speed
  crafting = function(proto, source, tier, chain_length)
    local r = ratio(tier, chain_length)
    proto.crafting_speed = (source.crafting_speed or 1) * r
    scale_common(proto, source, r)
  end,
  -- mining drills: mining speed
  mining = function(proto, source, tier, chain_length)
    local r = ratio(tier, chain_length)
    proto.mining_speed = (source.mining_speed or 1) * r
    scale_common(proto, source, r)
  end,
  -- labs: research speed
  research = function(proto, source, tier, chain_length)
    local r = ratio(tier, chain_length)
    proto.researching_speed = (source.researching_speed or 1) * r
    scale_common(proto, source, r)
  end,
  -- anything else: health only
  health = function(proto, source, tier, chain_length)
    if source.max_health then proto.max_health = math.floor(source.max_health * ratio(tier, chain_length)) end
  end,
}

-- Rule used when an add-on line names none.
stats.default_rule = {
  ["assembling-machine"] = "crafting",
  furnace = "crafting",
  ["mining-drill"] = "mining",
  lab = "research",
}

return stats
