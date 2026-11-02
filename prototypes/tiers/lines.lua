-- Building lines with 6 tiers. Vanilla buildings become the first tiers of
-- their line (`chain`); the generator creates the missing tiers by copying the
-- last vanilla tier and applying `stats`.

local config = require("prototypes.tiers.config")
local energy = require("lib.energy")

local m = config.multiplier

local function scale_energy_usage(proto, base, tier, factor)
  if base.energy_usage then
    proto.energy_usage = energy.scale(base.energy_usage, factor or (1 + (m[tier] - 1) * 0.8))
  end
end

local function scale_health(proto, base, tier)
  if base.max_health then proto.max_health = math.floor(base.max_health * m[tier]) end
end

local belt_speed = {0.03125, 0.0625, 0.09375, 0.125, 0.15625, 0.1875}

-- Science tier used for each building tier of the Space Age lines: their
-- buildings only exist once the planets are reached.
local function space_age_science(tier)
  return ({1, 4, 4, 5, 5, 6})[tier]
end

local lines = {
  ---------------------------------------------------------------- production
  {
    id = "assembling-machine", group = "production", size = "medium", type = "assembling-machine",
    chain = {"assembling-machine-1", "assembling-machine-2", "assembling-machine-3"},
    stats = function(proto, base, tier)
      proto.crafting_speed = ({0.5, 0.75, 1.25, 1.75, 2.25, 3})[tier]
      scale_energy_usage(proto, base, tier)
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "electric-furnace", group = "production", size = "medium", type = "furnace", min_science = 3,
    chain = {"electric-furnace"},
    stats = function(proto, base, tier)
      proto.crafting_speed = base.crafting_speed * m[tier]
      scale_energy_usage(proto, base, tier)
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "electric-mining-drill", group = "production", size = "medium", type = "mining-drill",
    chain = {"electric-mining-drill"},
    stats = function(proto, base, tier)
      proto.mining_speed = base.mining_speed * m[tier]
      scale_energy_usage(proto, base, tier)
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "pump", group = "production", size = "small", type = "pump",
    chain = {"pump"},
    stats = function(proto, base, tier)
      proto.pumping_speed = base.pumping_speed * m[tier]
      scale_energy_usage(proto, base, tier)
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "lab", group = "production", size = "medium", type = "lab",
    chain = {"lab"},
    stats = function(proto, base, tier)
      proto.researching_speed = (base.researching_speed or 1) * m[tier]
      scale_energy_usage(proto, base, tier)
      scale_health(proto, base, tier)
    end,
  },

  ---------------------------------------------------------------- logistics
  {
    id = "transport-belt", group = "logistics", size = "small", type = "transport-belt",
    chain = {"transport-belt", "fast-transport-belt", "express-transport-belt", "turbo-transport-belt"},
    stats = function(proto, base, tier)
      proto.speed = belt_speed[tier]
      proto.related_underground_belt = "duo-stars-underground-belt-" .. tier
    end,
  },
  {
    id = "underground-belt", group = "logistics", size = "small", type = "underground-belt",
    chain = {"underground-belt", "fast-underground-belt", "express-underground-belt", "turbo-underground-belt"},
    stats = function(proto, base, tier)
      proto.speed = belt_speed[tier]
      proto.max_distance = 3 + 2 * tier
    end,
  },
  {
    id = "splitter", group = "logistics", size = "small", type = "splitter",
    chain = {"splitter", "fast-splitter", "express-splitter", "turbo-splitter"},
    stats = function(proto, base, tier)
      proto.speed = belt_speed[tier]
    end,
  },
  {
    -- Entirely new line, built from the hidden vanilla 1x1 loader.
    id = "loader", group = "logistics", size = "small", type = "loader-1x1",
    chain = {}, source = "loader-1x1", new_from_tier = 1,
    stats = function(proto, base, tier)
      proto.speed = belt_speed[tier]
      proto.hidden = false
      proto.flags = {"placeable-neutral", "player-creation"}
      proto.subgroup = nil
      proto.max_health = 170
      proto.container_distance = 1
      proto.fast_replaceable_group = "duo-stars-loader"
      -- The vanilla loader sheet is drawn for a 1x2 loader: halve it to fit 1x1.
      for _, direction in pairs({"direction_in", "direction_out"}) do
        proto.structure[direction].sheet.scale = 0.5
      end
    end,
    -- Loader N is made from the matching belt tier.
    extra_ingredients = function(tier)
      local belts = {"transport-belt", "fast-transport-belt", "express-transport-belt", "turbo-transport-belt",
        "duo-stars-transport-belt-5", "duo-stars-transport-belt-6"}
      return {{belts[tier], 5}, {"iron-gear-wheel", 5}}
    end,
  },

  ---------------------------------------------------------------- inserters
  {
    id = "inserter", group = "inserters", size = "small", type = "inserter",
    chain = {"inserter", "fast-inserter"},
    stats = function(proto, base, tier)
      proto.rotation_speed = ({0.014, 0.04, 0.06, 0.08, 0.1, 0.125})[tier]
      proto.extension_speed = ({0.03, 0.07, 0.1, 0.13, 0.16, 0.2})[tier]
    end,
  },
  {
    id = "bulk-inserter", group = "inserters", size = "small", type = "inserter", science_tier = function(tier) return ({1, 1, 5, 5, 5, 6})[tier] end,
    chain = {"bulk-inserter", "stack-inserter"},
    stats = function(proto, base, tier)
      proto.rotation_speed = ({0.04, 0.04, 0.06, 0.08, 0.1, 0.125})[tier]
      proto.extension_speed = ({0.07, 0.07, 0.1, 0.13, 0.16, 0.2})[tier]
      proto.stack_size_bonus = (base.stack_size_bonus or 0) + 2 * (tier - 2)
    end,
  },

  ---------------------------------------------------------------- electricity
  {
    id = "medium-electric-pole", group = "electricity", size = "small", type = "electric-pole",
    chain = {"medium-electric-pole"},
    stats = function(proto, base, tier)
      proto.maximum_wire_distance = math.min(64, base.maximum_wire_distance + 2 * (tier - 1))
      proto.supply_area_distance = math.min(64, base.supply_area_distance + 0.5 * (tier - 1))
    end,
  },
  {
    id = "big-electric-pole", group = "electricity", size = "small", type = "electric-pole",
    chain = {"big-electric-pole"},
    stats = function(proto, base, tier)
      proto.maximum_wire_distance = math.min(64, base.maximum_wire_distance + 6 * (tier - 1))
    end,
  },
  {
    id = "substation", group = "electricity", size = "medium", type = "electric-pole", min_science = 3,
    chain = {"substation"},
    stats = function(proto, base, tier)
      proto.maximum_wire_distance = math.min(64, base.maximum_wire_distance + 4 * (tier - 1))
      proto.supply_area_distance = math.min(64, base.supply_area_distance + 2 * (tier - 1))
    end,
  },

  ---------------------------------------------------------------- defense
  {
    id = "gun-turret", group = "defense", size = "medium", type = "ammo-turret",
    chain = {"gun-turret"},
    stats = function(proto, base, tier)
      proto.attack_parameters.cooldown = base.attack_parameters.cooldown / m[tier]
      proto.attack_parameters.range = base.attack_parameters.range + 2 * (tier - 1)
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "laser-turret", group = "defense", size = "medium", type = "electric-turret", min_science = 3,
    chain = {"laser-turret"},
    stats = function(proto, base, tier)
      local attack = proto.attack_parameters
      attack.range = base.attack_parameters.range + 2 * (tier - 1)
      attack.damage_modifier = (base.attack_parameters.damage_modifier or 1) * m[tier]
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "tesla-turret", group = "tesla-turret", size = "medium", type = "electric-turret",
    chain = {"tesla-turret"}, science_tier = space_age_science,
    stats = function(proto, base, tier)
      local attack = proto.attack_parameters
      attack.range = base.attack_parameters.range + 2 * (tier - 1)
      attack.damage_modifier = (base.attack_parameters.damage_modifier or 1) * m[tier]
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "stone-wall", group = "defense", size = "small", type = "wall",
    chain = {"stone-wall"},
    stats = function(proto, base, tier) scale_health(proto, base, tier) end,
  },
  {
    id = "radar", group = "defense", size = "medium", type = "radar",
    chain = {"radar"},
    stats = function(proto, base, tier)
      proto.max_distance_of_sector_revealed = base.max_distance_of_sector_revealed + 3 * (tier - 1)
      proto.max_distance_of_nearby_sector_revealed = base.max_distance_of_nearby_sector_revealed + (tier - 1)
      scale_health(proto, base, tier)
    end,
  },

  ---------------------------------------------------------------- energy
  {
    id = "solar-panel", group = "energy", size = "medium", type = "solar-panel",
    chain = {"solar-panel"},
    stats = function(proto, base, tier) proto.production = energy.scale(base.production, m[tier]) end,
  },
  {
    id = "accumulator", group = "energy", size = "medium", type = "accumulator",
    chain = {"accumulator"},
    stats = function(proto, base, tier)
      local source = proto.energy_source
      source.buffer_capacity = energy.scale(base.energy_source.buffer_capacity, m[tier])
      source.input_flow_limit = energy.scale(base.energy_source.input_flow_limit, m[tier])
      source.output_flow_limit = energy.scale(base.energy_source.output_flow_limit, m[tier])
    end,
  },
  {
    id = "boiler", group = "energy", size = "medium", type = "boiler",
    chain = {"boiler"},
    stats = function(proto, base, tier) proto.energy_consumption = energy.scale(base.energy_consumption, m[tier]) end,
  },
  {
    id = "steam-engine", group = "energy", size = "medium", type = "generator",
    chain = {"steam-engine"},
    stats = function(proto, base, tier) proto.fluid_usage_per_tick = base.fluid_usage_per_tick * m[tier] end,
  },
  {
    id = "nuclear-reactor", group = "energy", size = "large", type = "reactor", min_science = 3,
    chain = {"nuclear-reactor"},
    stats = function(proto, base, tier) proto.consumption = energy.scale(base.consumption, m[tier]) end,
  },

  ---------------------------------------------------------------- robots
  {
    id = "roboport", group = "robots", size = "large", type = "roboport", min_science = 3,
    chain = {"roboport"},
    stats = function(proto, base, tier)
      proto.logistics_radius = base.logistics_radius + 5 * (tier - 1)
      proto.construction_radius = base.construction_radius + 10 * (tier - 1)
      proto.charging_energy = energy.scale(base.charging_energy, m[tier])
    end,
  },
  {
    id = "construction-robot", group = "robots", size = "small", type = "construction-robot", min_science = 3,
    chain = {"construction-robot"},
    stats = function(proto, base, tier)
      proto.speed = base.speed * m[tier]
      proto.max_energy = energy.scale(base.max_energy, m[tier])
    end,
  },
  {
    id = "logistic-robot", group = "robots", size = "small", type = "logistic-robot", min_science = 3,
    chain = {"logistic-robot"},
    stats = function(proto, base, tier)
      proto.speed = base.speed * m[tier]
      proto.max_payload_size = (base.max_payload_size or 1) + (tier - 1)
      proto.max_energy = energy.scale(base.max_energy, m[tier])
    end,
  },

  ---------------------------------------------------------------- space age
  {
    id = "foundry", group = "foundry", size = "large", type = "assembling-machine",
    chain = {"foundry"}, science_tier = space_age_science,
    stats = function(proto, base, tier)
      proto.crafting_speed = base.crafting_speed * m[tier]
      scale_energy_usage(proto, base, tier)
    end,
  },
  {
    id = "electromagnetic-plant", group = "electromagnetic-plant", size = "large", type = "assembling-machine",
    chain = {"electromagnetic-plant"}, science_tier = space_age_science,
    stats = function(proto, base, tier)
      proto.crafting_speed = base.crafting_speed * m[tier]
      scale_energy_usage(proto, base, tier)
    end,
  },
  {
    id = "biochamber", group = "biochamber", size = "large", type = "assembling-machine",
    chain = {"biochamber"}, science_tier = space_age_science,
    stats = function(proto, base, tier)
      proto.crafting_speed = base.crafting_speed * m[tier]
    end,
  },
  {
    id = "cryogenic-plant", group = "cryogenic-plant", size = "large", type = "assembling-machine",
    chain = {"cryogenic-plant"}, science_tier = space_age_science,
    stats = function(proto, base, tier)
      proto.crafting_speed = base.crafting_speed * m[tier]
      scale_energy_usage(proto, base, tier)
    end,
  },
}

return lines
