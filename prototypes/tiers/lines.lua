-- Building lines with 6 tiers. Vanilla buildings become the first tiers of
-- their line (`chain`); the generator creates the missing tiers by copying the
-- last vanilla tier and applying `stats`.
-- `trade` names the trade part its tiers 2 to 6 take, with the frame or the
-- board (config.trade_parts, prototypes/trade-parts.lua); lines without one take
-- both, or the one `generic` names. `materials` replaces all three (walls,
-- belts, loaders).

local config = require("prototypes.tiers.config")
local energy = require("lib.energy")
local graphics = require("lib.graphics")
local stats = require("prototypes.tiers.stats")

local m = config.multiplier

local scale_energy_usage = stats.scale_energy_usage
local scale_health = stats.scale_health

-- Belt speed in tiles per tick: 15, 30, 60, 90, 120 and 150 items per second
-- (one belt carries 480 times its speed in items per second).
local belt_speed = {15 / 480, 30 / 480, 60 / 480, 90 / 480, 120 / 480, 150 / 480}

-- Science tier used for each building tier of the Space Age lines: their
-- buildings only exist once the planets are reached.
local function space_age_science(tier)
  return ({1, 4, 4, 5, 5, 6})[tier]
end

-- Ratio between tier N and the line's last vanilla tier, for lines whose
-- vanilla tiers already grow fast (equipment).
local function from_last(line_length, tier)
  return m[tier] / m[line_length]
end

-- Reach and powered area of an electric pole (config.poles).
local function pole(id)
  return function(proto, base, tier)
    proto.maximum_wire_distance = config.poles[id].wire[tier]
    proto.supply_area_distance = config.poles[id].area[tier] / 2
  end
end

-- Health and resistances of a wall or a gate (config.wall).
local function wall_stats(proto, base, tier)
  proto.max_health = config.wall.health[tier]
  for _, resistance in pairs(proto.resistances) do
    local own = config.wall.resistances[tier][resistance.type]
    if own then resistance.decrease, resistance.percent = own[1], own[2] end
  end
end

-- Belt of each tier, which loaders run on.
local loader_belts = {"transport-belt", "fast-transport-belt", "express-transport-belt", "turbo-transport-belt",
  "duo-stars-transport-belt-5", "duo-stars-transport-belt-6"}

-- Science tier of each building tier for buildings that come with a planet
-- of act IV (artillery, recycler): tier 5 science has its packs.
local function inner_planet_science(tier)
  return ({1, 5, 5, 5, 5, 6})[tier]
end

-- Battery of a robot, and what it spends to fly (config.robots).
local function robot_energy(proto, base, tier)
  proto.max_energy = energy.scale(base.max_energy, config.robots.battery[tier])
  proto.energy_per_move = energy.scale(base.energy_per_move, config.robots.usage[tier])
  proto.energy_per_tick = energy.scale(base.energy_per_tick, config.robots.usage[tier])
end

-- Accumulator: fixed storage and flow per tier, the vanilla one included.
local function accumulator(proto, tier)
  local source = proto.energy_source
  source.buffer_capacity = config.accumulator.capacity[tier]
  source.input_flow_limit = config.accumulator.flow[tier]
  source.output_flow_limit = config.accumulator.flow[tier]
end

-- Generic crafting machine: speed, power and health.
local function crafting(proto, base, tier)
  proto.crafting_speed = base.crafting_speed * m[tier]
  scale_energy_usage(proto, base, tier)
  scale_health(proto, base, tier)
end

-- Speed of the lines of config.fast_lines. `key` is the speed property. The
-- moving parts speed up less than the work, or they would only blur.
local function fast(line_id, key)
  local speeds = config.fast_lines[line_id]
  local natural, first_power  -- those of tier 1
  local function set_speed(proto, tier)
    local set = proto.graphics_set
    if set then
      -- (new tiers are copies of a vanilla one: start from tier 1's own value)
      natural = natural or set.animation_progress or (key == "mining_speed" and 1 or 0.5)
      set.animation_progress = natural * math.min(1, (2 / speeds[tier]) ^ 0.5)
    end
    proto[key] = speeds[tier]
  end
  return {
    -- the vanilla tiers follow the same curve (the base game's third assembler
    -- drew more than the tiers above it)
    chain_stats = function(proto, tier)
      set_speed(proto, tier)
      first_power = first_power or proto.energy_usage
      proto.energy_usage = energy.scale(first_power, config.fast_lines.power[tier])
    end,
    stats = function(proto, base, tier)
      set_speed(proto, tier)
      scale_energy_usage(proto, base, tier, config.fast_lines.power[tier])
      scale_health(proto, base, tier)
    end,
  }
end
local fast_assembler = fast("assembling-machine", "crafting_speed")
local fast_drill = fast("electric-mining-drill", "mining_speed")
local fast_recycler = fast("recycler", "crafting_speed")
local fast_furnace = fast("electric-furnace", "crafting_speed")

-- Artillery cannon of a tier, shared by the turret and the wagon: +6 % range,
-- +10 % fire rate and +15 % damage per tier.
local function artillery_gun(base_gun, tier)
  local name = "duo-stars-artillery-cannon-" .. tier
  if not data.raw.gun[name] then
    local gun = table.deepcopy(data.raw.gun[base_gun])
    gun.name = name
    gun.localised_name = data.raw.gun[base_gun].localised_name or {"item-name." .. base_gun}
    gun.hidden = true
    local attack = gun.attack_parameters
    attack.range = attack.range * (1 + 0.06 * (tier - 1))
    attack.cooldown = attack.cooldown / (1 + 0.1 * (tier - 1))
    attack.damage_modifier = (attack.damage_modifier or 1) * (1 + 0.15 * (tier - 1))
    data:extend({gun})
  end
  return name
end

local lines = {
  ---------------------------------------------------------------- production
  {
    id = "assembling-machine", group = "assembling-machine", trade = "mechanics", size = "medium", type = "assembling-machine",
    chain = {"assembling-machine-1", "assembling-machine-2", "assembling-machine-3"},
    stats = fast_assembler.stats, chain_stats = fast_assembler.chain_stats,
  },
  {
    id = "electric-furnace", group = "electric-furnace", trade = "heat", size = "medium", type = "furnace", min_science = 3,
    chain = {"electric-furnace"},
    chain_stats = fast_furnace.chain_stats,
    stats = function(proto, base, tier)
      fast_furnace.stats(proto, base, tier)
      proto.perceived_performance = {maximum = 7.5}  -- a faster bath would only blur
    end,
  },
  {
    id = "electric-mining-drill", group = "electric-mining-drill", trade = "mechanics", size = "medium", type = "mining-drill",
    chain = {"electric-mining-drill"},
    stats = fast_drill.stats, chain_stats = fast_drill.chain_stats,
  },
  {
    id = "alloy-furnace", group = "alloy-furnace", trade = "heat", size = "medium", type = "assembling-machine",
    chain = {"duo-stars-alloy-furnace"},
    stats = function(proto, base, tier)
      proto.crafting_speed = base.crafting_speed * m[tier]
      scale_energy_usage(proto, base, tier)
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "pump", group = "pump", trade = "fluids", size = "small", type = "pump",
    chain = {"pump"},
    stats = function(proto, base, tier)
      proto.pumping_speed = base.pumping_speed * m[tier]
      scale_energy_usage(proto, base, tier)
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "lab", group = "lab", size = "medium", type = "lab",
    chain = {"lab"},
    -- The lab comes with "Electronics", whose picture is a circuit board.
    technology_icon = "research-speed-1",
    stats = function(proto, base, tier)
      proto.researching_speed = (base.researching_speed or 1) * m[tier]
      scale_energy_usage(proto, base, tier)
      scale_health(proto, base, tier)
    end,
  },

  ---------------------------------------------------------------- logistics
  {
    id = "transport-belt", group = "logistics", materials = config.belt_materials["transport-belt"], size = "small", type = "transport-belt",
    chain = {"transport-belt", "fast-transport-belt", "express-transport-belt", "turbo-transport-belt"},
    -- Items per rocket for each tier (sets the item weight).
    rocket_capacity = {2000, 2000, 2000, 1000, 500, 250},
    chain_stats = function(proto, tier) proto.speed = belt_speed[tier] end,
    stats = function(proto, base, tier)
      proto.speed = belt_speed[tier]
      proto.related_underground_belt = "duo-stars-underground-belt-" .. tier
    end,
  },
  {
    id = "underground-belt", group = "logistics", materials = config.belt_materials["underground-belt"], size = "small", type = "underground-belt",
    chain = {"underground-belt", "fast-underground-belt", "express-underground-belt", "turbo-underground-belt"},
    rocket_capacity = {250, 250, 250, 100, 100, 100},
    -- Range 50 at tier 1, 5 more per tier: the vanilla tiers are changed too.
    chain_stats = function(proto, tier)
      proto.speed = belt_speed[tier]
      proto.max_distance = 45 + 5 * tier
    end,
    stats = function(proto, base, tier)
      proto.speed = belt_speed[tier]
      proto.max_distance = 45 + 5 * tier
    end,
  },
  {
    id = "splitter", group = "logistics", materials = config.belt_materials["splitter"], size = "small", type = "splitter",
    chain = {"splitter", "fast-splitter", "express-splitter", "turbo-splitter"},
    rocket_capacity = {100, 100, 100, 50, 50, 50},
    chain_stats = function(proto, tier) proto.speed = belt_speed[tier] end,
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
      -- The belt of the same tier runs under the hood.
      local belt = data.raw["transport-belt"][loader_belts[tier]]
      if belt then
        proto.belt_animation_set = table.deepcopy(belt.belt_animation_set)
        proto.animation_speed_coefficient = belt.animation_speed_coefficient
      end
      -- Hood rendered by tools/models (model_loader), already in its tier
      -- colours: 4 directions across, loading then unloading down.
      local function sheets(row)
        local function layer(suffix, extra)
          local sheet = {
            filename = graphics.path("entity/loader/loader-" .. tier .. suffix .. ".png"),
            priority = "extra-high", width = 128, height = 128, y = row * 128, scale = 0.5,
          }
          for key, value in pairs(extra or {}) do sheet[key] = value end
          return sheet
        end
        return {sheets = {
          layer(""),
          layer("-shadow", {draw_as_shadow = true}),
          layer("-glow", {draw_as_glow = true, blend_mode = "additive"}),
        }}
      end
      proto.structure = {direction_in = sheets(0), direction_out = sheets(1)}
      -- Red and green wires: condition, filters and transfers, as on inserters.
      -- The small box stands on the hood. Directions are those of the items
      -- (north, east, south, west), unloading then loading: the hood is
      -- behind them when unloading, ahead when loading.
      local north, east, south, west = {0.22, -0.3}, {0.24, 0.12}, {0.22, 0.2}, {-0.24, 0.12}
      local spots = {}
      for _, at in ipairs({south, west, north, east, north, east, south, west}) do
        table.insert(spots, {variation = 26, main_offset = at, shadow_offset = at, show_shadow = false})
      end
      proto.circuit_connector = circuit_connector_definitions.create_vector(universal_connector_template, spots)
      proto.circuit_wire_max_distance = default_circuit_wire_max_distance
    end,
    -- Own sprites in the tier colours: no tier paint on top.
    painted = true,
    icons = function(tier)
      return graphics.tier_badge(graphics.icon("duo-stars-loader-" .. tier), tier)
    end,
    -- Made like the belts of its tier (config.belt_materials), once they are
    -- researched.
    materials = config.belt_materials.loader,
    follows = function(tier) return loader_belts[tier] end,
  },

  ---------------------------------------------------------------- inserters
  {
    id = "inserter", group = "inserter", trade = "mechanics", size = "small", type = "inserter",
    chain = {"inserter", "fast-inserter"},
    stats = function(proto, base, tier)
      proto.rotation_speed = ({0.014, 0.04, 0.06, 0.08, 0.1, 0.125})[tier]
      proto.extension_speed = ({0.03, 0.07, 0.1, 0.13, 0.16, 0.2})[tier]
    end,
  },
  {
    -- Bulk inserters grab many items at once; stack inserters (below) also
    -- stack them on belts. Each kind has its own tiers.
    id = "bulk-inserter", group = "bulk-inserter", trade = "mechanics", size = "small", type = "inserter", min_science = 3,
    chain = {"bulk-inserter"},
    stats = function(proto, base, tier)
      proto.rotation_speed = ({0.04, 0.06, 0.08, 0.1, 0.125, 0.15})[tier]
      proto.extension_speed = ({0.1, 0.13, 0.16, 0.2, 0.24, 0.28})[tier]
      proto.stack_size_bonus = (base.stack_size_bonus or 0) + 2 * (tier - 1)
    end,
  },
  {
    id = "stack-inserter", group = "stack-inserter", trade = "mechanics", size = "small", type = "inserter",
    science_tier = space_age_science,
    chain = {"stack-inserter"},
    stats = function(proto, base, tier)
      proto.rotation_speed = ({0.04, 0.06, 0.08, 0.1, 0.125, 0.15})[tier]
      proto.extension_speed = ({0.1, 0.13, 0.16, 0.2, 0.24, 0.28})[tier]
      proto.stack_size_bonus = (base.stack_size_bonus or 0) + 2 * (tier - 1)
    end,
  },

  ---------------------------------------------------------------- electricity
  {
    id = "medium-electric-pole", group = "medium-electric-pole", trade = "electric", size = "small", type = "electric-pole",
    chain = {"medium-electric-pole"},
    stats = pole("medium-electric-pole"),
  },
  {
    id = "big-electric-pole", group = "big-electric-pole", trade = "electric", size = "small", type = "electric-pole",
    chain = {"big-electric-pole"},
    stats = pole("big-electric-pole"),
  },
  {
    -- Laid in a grid like poles: a single board.
    id = "substation", group = "substation", trade = "electric", size = "medium", type = "electric-pole",
    generic_amount = 1, min_science = 3,
    chain = {"substation"},
    stats = pole("substation"),
  },

  ---------------------------------------------------------------- defense
  {
    id = "gun-turret", group = "gun-turret", trade = "defense", size = "medium", type = "ammo-turret",
    chain = {"gun-turret"},
    stats = function(proto, base, tier)
      proto.attack_parameters.cooldown = base.attack_parameters.cooldown / m[tier]
      proto.attack_parameters.range = base.attack_parameters.range + 2 * (tier - 1)
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "laser-turret", group = "laser-turret", trade = "defense", size = "medium", type = "electric-turret", min_science = 3,
    chain = {"laser-turret"},
    stats = function(proto, base, tier)
      local attack = proto.attack_parameters
      attack.range = base.attack_parameters.range + 2 * (tier - 1)
      attack.damage_modifier = (base.attack_parameters.damage_modifier or 1) * m[tier]
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "tesla-turret", group = "tesla-turret", trade = "defense", size = "medium", type = "electric-turret",
    chain = {"tesla-turret"}, science_tier = space_age_science,
    stats = function(proto, base, tier)
      local attack = proto.attack_parameters
      attack.range = base.attack_parameters.range + 2 * (tier - 1)
      attack.damage_modifier = (base.attack_parameters.damage_modifier or 1) * m[tier]
      scale_health(proto, base, tier)
    end,
  },
  {
    -- Unlocked on Gleba; like the gun turret, each tier fires faster. The
    -- siege turret: +3 range per tier (51 at tier 6), past the behemoth and
    -- titan worms of every difficulty.
    id = "rocket-turret", group = "rocket-turret", trade = "defense", size = "medium", type = "ammo-turret",
    chain = {"rocket-turret"}, science_tier = space_age_science,
    stats = function(proto, base, tier)
      proto.attack_parameters.cooldown = base.attack_parameters.cooldown / m[tier]
      proto.attack_parameters.range = base.attack_parameters.range + 3 * (tier - 1)
      scale_health(proto, base, tier)
    end,
  },
  {
    -- Concrete recipes, health and resistances: config.wall.
    id = "stone-wall", group = "stone-wall", size = "small", type = "wall",
    chain = {"stone-wall"}, materials = config.wall.materials, stats = wall_stats,
  },
  {
    -- As strong as the wall of its tier, and unlocked with it.
    id = "gate", group = "stone-wall", size = "small", type = "gate",
    chain = {"gate"}, materials = config.wall.materials, stats = wall_stats,
  },
  {
    id = "radar", group = "radar", trade = "defense", size = "medium", type = "radar",
    chain = {"radar"},
    stats = function(proto, base, tier)
      proto.max_distance_of_sector_revealed = base.max_distance_of_sector_revealed + 3 * (tier - 1)
      proto.max_distance_of_nearby_sector_revealed = base.max_distance_of_nearby_sector_revealed + (tier - 1)
      scale_health(proto, base, tier)
    end,
  },

  ---------------------------------------------------------------- energy
  {
    id = "solar-panel", group = "green-power", trade = "electric", size = "medium", type = "solar-panel",
    chain = {"solar-panel"},
    stats = function(proto, base, tier) proto.production = energy.scale(base.production, m[tier]) end,
  },
  {
    id = "accumulator", group = "green-power", trade = "electric", size = "medium", type = "accumulator",
    chain = {"accumulator"},
    chain_stats = accumulator,
    stats = function(proto, base, tier) accumulator(proto, tier) end,
  },
  {
    id = "boiler", group = "steam-power", trade = "heat", size = "medium", type = "boiler",
    chain = {"boiler"},
    stats = function(proto, base, tier) proto.energy_consumption = energy.scale(base.energy_consumption, m[tier]) end,
  },
  {
    id = "steam-engine", group = "steam-power", trade = "electric", size = "medium", type = "generator",
    chain = {"steam-engine"},
    stats = function(proto, base, tier) proto.fluid_usage_per_tick = base.fluid_usage_per_tick * m[tier] end,
  },
  {
    id = "nuclear-reactor", group = "nuclear-power", trade = "heat", size = "large", type = "reactor", min_science = 3,
    chain = {"nuclear-reactor"},
    stats = function(proto, base, tier) proto.consumption = energy.scale(base.consumption, m[tier]) end,
  },
  {
    -- A stronger reactor needs exchangers, turbines and heat pipes that keep up.
    id = "heat-exchanger", group = "nuclear-power", trade = "heat", size = "medium", type = "boiler", min_science = 3,
    chain = {"heat-exchanger"},
    stats = function(proto, base, tier) proto.energy_consumption = energy.scale(base.energy_consumption, m[tier]) end,
  },
  {
    id = "steam-turbine", group = "nuclear-power", trade = "electric", size = "large", type = "generator", min_science = 3,
    chain = {"steam-turbine"},
    stats = function(proto, base, tier) proto.fluid_usage_per_tick = base.fluid_usage_per_tick * m[tier] end,
  },
  {
    id = "heat-pipe", group = "nuclear-power", trade = "heat", size = "small", type = "heat-pipe", min_science = 3,
    chain = {"heat-pipe"},
    stats = function(proto, base, tier)
      proto.heat_buffer.specific_heat = energy.scale(base.heat_buffer.specific_heat, m[tier])
      proto.heat_buffer.max_transfer = energy.scale(base.heat_buffer.max_transfer, m[tier])
    end,
  },

  ---------------------------------------------------------------- robots
  {
    id = "roboport", group = "roboport", size = "large", type = "roboport", min_science = 3,
    chain = {"roboport"},
    stats = function(proto, base, tier)
      proto.logistics_radius = base.logistics_radius + 5 * (tier - 1)
      proto.construction_radius = base.construction_radius + 10 * (tier - 1)
      proto.charging_energy = energy.scale(base.charging_energy, m[tier])
    end,
  },
  {
    id = "construction-robot", group = "construction-robot", generic = "frame", size = "small", type = "construction-robot", min_science = 3,
    chain = {"construction-robot"},
    stats = function(proto, base, tier)
      proto.speed = base.speed * m[tier]
      robot_energy(proto, base, tier)
    end,
  },
  {
    id = "logistic-robot", group = "logistic-robot", generic = "frame", size = "small", type = "logistic-robot", min_science = 3,
    chain = {"logistic-robot"},
    stats = function(proto, base, tier)
      proto.speed = base.speed * m[tier]
      proto.max_payload_size = (base.max_payload_size or 1) + (tier - 1)
      robot_energy(proto, base, tier)
    end,
  },

  ---------------------------------------------------------------- new turrets
  {
    id = "plasma-turret", group = "plasma-turret", trade = "defense", size = "medium", type = "electric-turret",
    chain = {"duo-stars-plasma-turret-1"}, min_science = 4,
    stats = function(proto, base, tier)
      local attack = proto.attack_parameters
      attack.range = base.attack_parameters.range + 2 * (tier - 1)
      attack.damage_modifier = m[tier]
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "lightning-rod", group = "lightning-rod", trade = "electric", size = "medium", type = "lightning-attractor",
    chain = {"lightning-rod", "lightning-collector"}, science_tier = function(tier) return ({1, 1, 4, 5, 5, 6})[tier] end,
    stats = function(proto, base, tier, source)
      proto.range_elongation = source.range_elongation + 5 * (tier - 2)
      proto.efficiency = math.min(0.9, source.efficiency + 0.1 * (tier - 2))
      proto.energy_source.buffer_capacity = energy.scale(source.energy_source.buffer_capacity, from_last(2, tier))
      proto.energy_source.output_flow_limit = energy.scale(source.energy_source.output_flow_limit, from_last(2, tier))
    end,
  },

  ---------------------------------------------------------------- equipment
  {
    id = "battery-equipment", group = "battery-equipment", size = "small", type = "battery-equipment", kind = "equipment", pictured = true,
    chain = {"battery-equipment", "battery-mk2-equipment", "battery-mk3-equipment"},
    stats = function(proto, base, tier, source)
      proto.energy_source.buffer_capacity = energy.scale(source.energy_source.buffer_capacity, from_last(3, tier))
    end,
  },
  {
    id = "energy-shield-equipment", group = "energy-shield-equipment", size = "small", type = "energy-shield-equipment", kind = "equipment", pictured = true,
    chain = {"energy-shield-equipment", "energy-shield-mk2-equipment"},
    stats = function(proto, base, tier, source)
      proto.max_shield_value = source.max_shield_value * from_last(2, tier)
    end,
  },
  {
    id = "exoskeleton-equipment", group = "exoskeleton-equipment", size = "small", type = "movement-bonus-equipment", kind = "equipment", pictured = true,
    chain = {"exoskeleton-equipment"},
    stats = function(proto, base, tier)
      proto.movement_bonus = base.movement_bonus * m[tier]
      proto.energy_consumption = energy.scale(base.energy_consumption, m[tier])
    end,
  },
  {
    id = "personal-laser-defense-equipment", group = "personal-laser-defense-equipment", size = "small", type = "active-defense-equipment", kind = "equipment", pictured = true,
    chain = {"personal-laser-defense-equipment"},
    stats = function(proto, base, tier)
      proto.attack_parameters.damage_modifier = (base.attack_parameters.damage_modifier or 1) * m[tier]
      proto.attack_parameters.range = base.attack_parameters.range + (tier - 1)
    end,
  },
  {
    id = "personal-roboport-equipment", group = "personal-roboport-equipment", size = "small", type = "roboport-equipment", kind = "equipment", pictured = true,
    chain = {"personal-roboport-equipment", "personal-roboport-mk2-equipment"},
    stats = function(proto, base, tier, source)
      proto.construction_radius = source.construction_radius + 5 * (tier - 2)
      proto.robot_limit = source.robot_limit + 5 * (tier - 2)
      proto.charging_energy = energy.scale(source.charging_energy, from_last(2, tier))
    end,
  },
  {
    id = "solar-panel-equipment", group = "solar-panel-equipment", size = "small", type = "solar-panel-equipment", kind = "equipment", pictured = true,
    chain = {"solar-panel-equipment"},
    stats = function(proto, base, tier) proto.power = energy.scale(base.power, m[tier]) end,
  },
  {
    id = "reactor-equipment", group = "reactor-equipment", size = "small", type = "generator-equipment", kind = "equipment", pictured = true,
    chain = {"fission-reactor-equipment", "fusion-reactor-equipment"},
    stats = function(proto, base, tier, source) proto.power = energy.scale(source.power, from_last(2, tier)) end,
  },
  -- Armor is no longer a tier line: each role has its own armor (prototypes/role-armor.lua).

  ---------------------------------------------------------------- oil and fluids
  {
    id = "pumpjack", group = "oil-processing", trade = "fluids", size = "medium", type = "mining-drill",
    chain = {"pumpjack"},
    stats = function(proto, base, tier)
      proto.mining_speed = base.mining_speed * m[tier]
      scale_energy_usage(proto, base, tier)
      scale_health(proto, base, tier)
    end,
  },
  {id = "oil-refinery", group = "oil-processing", trade = "fluids", size = "large", type = "assembling-machine",
    chain = {"oil-refinery"}, stats = crafting},
  {id = "chemical-plant", group = "oil-processing", trade = "fluids", size = "medium", type = "assembling-machine",
    chain = {"chemical-plant"}, stats = crafting},
  {
    id = "storage-tank", group = "fluid-handling", trade = "fluids", size = "medium", type = "storage-tank",
    chain = {"storage-tank"},
    stats = function(proto, base, tier)
      proto.fluid_box.volume = config.storage_tank[tier]
      scale_health(proto, base, tier)
    end,
  },
  {
    id = "offshore-pump", group = "fluid-handling", trade = "fluids", size = "small", type = "offshore-pump",
    chain = {"offshore-pump"},
    stats = function(proto, base, tier)
      proto.pumping_speed = base.pumping_speed * m[tier]
      scale_energy_usage(proto, base, tier)
      scale_health(proto, base, tier)
    end,
  },
  {id = "centrifuge", group = "centrifuge", trade = "mechanics", size = "medium", type = "assembling-machine", min_science = 3,
    chain = {"centrifuge"}, stats = crafting},
  {
    -- Modest on purpose: beacons multiply everything around them. Only +5 %
    -- distribution effectivity per tier (x1.25 at tier 6), same modules and area.
    id = "beacon", group = "beacon", trade = "electric", size = "medium", type = "beacon", min_science = 4,
    chain = {"beacon"},
    stats = function(proto, base, tier)
      proto.distribution_effectivity = base.distribution_effectivity * (1 + 0.05 * (tier - 1))
      scale_energy_usage(proto, base, tier)
      scale_health(proto, base, tier)
    end,
  },
  {id = "recycler", group = "recycler", trade = "mechanics", size = "medium", type = "furnace",
    chain = {"recycler"}, science_tier = inner_planet_science,
    stats = fast_recycler.stats, chain_stats = fast_recycler.chain_stats},

  ---------------------------------------------------------------- petrochemistry (prototypes/petrochemistry)
  {id = "gas-plant", group = "gas-processing", trade = "fluids", size = "large", type = "assembling-machine",
    chain = {"duo-stars-gas-plant"}, stats = crafting},
  {id = "chlor-alkali-cell", group = "gas-processing", trade = "fluids", size = "medium", type = "assembling-machine",
    chain = {"duo-stars-chlor-alkali-cell"}, stats = crafting},
  {id = "steam-cracker", group = "petrochemistry", trade = "fluids", size = "medium", type = "assembling-machine", min_science = 3,
    chain = {"duo-stars-steam-cracker"}, stats = crafting},
  {id = "air-separator", group = "petrochemistry", trade = "fluids", size = "medium", type = "assembling-machine", min_science = 3,
    chain = {"duo-stars-air-separator"}, stats = crafting},
  {id = "arc-furnace", group = "petrochemistry", trade = "heat", size = "medium", type = "assembling-machine", min_science = 3,
    chain = {"duo-stars-arc-furnace"}, stats = crafting},
  {id = "oxygen-converter", group = "petrochemistry", trade = "heat", size = "medium", type = "assembling-machine", min_science = 3,
    chain = {"duo-stars-oxygen-converter"}, stats = crafting},
  {id = "cooling-tower", group = "cooling-tower", trade = "fluids", size = "medium", type = "assembling-machine", min_science = 4,
    chain = {"duo-stars-cooling-tower"}, stats = crafting},

  ---------------------------------------------------------------- trains and artillery
  -- Rolling stock has a single tier (`tiers = 1`): the lines only give the
  -- vanilla trains their remodelled look. Locomotive speed comes from the
  -- Locomotive speed research (scripts/train-speed.lua), and every wagon shows
  -- what it carries (scripts/train-cargo.lua). Older saves map the removed
  -- tiers back to the vanilla trains (migrations/0.11.0.json).
  {id = "locomotive", group = "rail", size = "large", type = "locomotive", paint = "tint", tiers = 1,
    chain = {"locomotive"}},
  {id = "cargo-wagon", group = "rail", size = "medium", type = "cargo-wagon", paint = "tint", tiers = 1,
    chain = {"cargo-wagon"}},
  {id = "fluid-wagon", group = "rail", size = "medium", type = "fluid-wagon", paint = "tint", tiers = 1,
    chain = {"fluid-wagon"}},
  {id = "artillery-wagon", group = "artillery", size = "large", type = "artillery-wagon", paint = "tint", tiers = 1,
    chain = {"artillery-wagon"}},
  {
    id = "artillery-turret", group = "artillery", trade = "defense", size = "large", type = "artillery-turret",
    chain = {"artillery-turret"}, science_tier = inner_planet_science,
    stats = function(proto, base, tier)
      proto.gun = artillery_gun(base.gun, tier)
      scale_health(proto, base, tier)
    end,
  },

  ---------------------------------------------------------------- space age
  {
    id = "foundry", group = "foundry", trade = "heat", size = "large", type = "assembling-machine",
    chain = {"foundry"}, science_tier = space_age_science,
    stats = function(proto, base, tier)
      proto.crafting_speed = base.crafting_speed * m[tier]
      scale_energy_usage(proto, base, tier)
    end,
  },
  {
    id = "electromagnetic-plant", group = "electromagnetic-plant", trade = "electric", size = "large", type = "assembling-machine",
    chain = {"electromagnetic-plant"}, science_tier = space_age_science,
    stats = function(proto, base, tier)
      proto.crafting_speed = base.crafting_speed * m[tier]
      scale_energy_usage(proto, base, tier)
    end,
  },
  {
    id = "biochamber", group = "biochamber", trade = "fluids", size = "large", type = "assembling-machine",
    chain = {"biochamber"}, science_tier = space_age_science,
    stats = function(proto, base, tier)
      proto.crafting_speed = base.crafting_speed * m[tier]
    end,
  },
  {
    id = "cryogenic-plant", group = "cryogenic-plant", trade = "fluids", size = "large", type = "assembling-machine",
    chain = {"cryogenic-plant"}, science_tier = space_age_science,
    stats = function(proto, base, tier)
      proto.crafting_speed = base.crafting_speed * m[tier]
      scale_energy_usage(proto, base, tier)
    end,
  },
}

return lines
