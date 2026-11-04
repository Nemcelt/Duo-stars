-- New turrets: plasma turret (long range, area damage) and repair turret
-- (repairs nearby buildings with repair packs, see scripts/repair-turret.lua).
-- Only tier 1 is defined here; the tier generator makes tiers 2 to 6.

local graphics = require("lib.graphics")

-- Graphics: the plasma turret is a 3D model (tools/models/make.py), the repair
-- turret a lattice tower from tools/make-graphics.py. The projectile and beam
-- keep a tint.
local plasma_tint = {r = 0.85, g = 0.45, b = 1.00, a = 1}
local repair_tint = {r = 0.55, g = 1.00, b = 0.60, a = 1}

---------------------------------------------------------------- plasma turret

local plasma = table.deepcopy(data.raw["electric-turret"]["laser-turret"])
plasma.name = "duo-stars-plasma-turret-1"
plasma.icon = nil
plasma.icons = graphics.icon("duo-stars-plasma-turret")
plasma.minable.result = plasma.name
plasma.fast_replaceable_group = "duo-stars-plasma-turret"
plasma.next_upgrade = nil
plasma.max_health = 1500
plasma.energy_source.buffer_capacity = "4MJ"
plasma.energy_source.input_flow_limit = "6MW"
plasma.attack_parameters = {
  type = "projectile",
  ammo_category = "duo-stars-plasma",
  cooldown = 60,
  range = 32,
  min_range = 6,
  projectile_creation_distance = 1.4,
  damage_modifier = 1,
  ammo_type = {
    energy_consumption = "2MJ",
    action = {
      type = "direct",
      action_delivery = {type = "projectile", projectile = "duo-stars-plasma-ball", starting_speed = 0.6},
    },
  },
}
-- Aim from the barrel, not from the ground.
plasma.attack_parameters.projectile_center = {0, -0.85}

-- Sprites rendered from the 3D model (tools/models/render.py, TURRET: frame
-- sizes and shifts). Each sheet has a shadow and an additive glow (the plasma
-- core); the head has 64 directions, the raising 8 frames in 4 directions.
local turret_dir = graphics.path("entity/plasma-turret/plasma-turret-")
local frames = {
  base = {width = 160, height = 176, shift = {0, -0.3}},
  base_shadow = {width = 224, height = 160, shift = {0.45, 0.1}},
  head = {width = 176, height = 224, shift = {0, -0.75}},
  head_shadow = {width = 288, height = 224, shift = {0.8, 0.1}},
}

-- Colour, shadow and glow layers of one sheet ("base", "head" or "raising").
local function turret_layers(sheet, extra)
  local frame = sheet == "base" and "base" or "head"
  local layers = {}
  for _, kind in ipairs({"", "-shadow", "-glow"}) do
    local size = frames[frame .. (kind == "-shadow" and "_shadow" or "")]
    local layer = {
      filename = turret_dir .. sheet .. kind .. ".png",
      width = size.width, height = size.height, shift = size.shift, scale = 0.5,
      draw_as_shadow = kind == "-shadow" or nil,
      draw_as_glow = kind == "-glow" or nil,
      blend_mode = kind == "-glow" and "additive" or nil,
    }
    for key, value in pairs(extra or {}) do layer[key] = value end
    table.insert(layers, layer)
  end
  return {layers = layers}
end

local function raising(extra)
  local layers = {direction_count = 4, frame_count = 8, line_length = 8}
  for key, value in pairs(extra or {}) do layers[key] = value end
  return turret_layers("raising", layers)
end

plasma.graphics_set = {base_visualisation = {animation = turret_layers("base")}}
plasma.folded_animation = raising({frame_count = 1, line_length = 1})
plasma.preparing_animation = raising()
plasma.folding_animation = raising({run_mode = "backward"})
plasma.prepared_animation = turret_layers("head", {direction_count = 64, line_length = 8})
plasma.attacking_animation = nil
-- The core glows in every animation: no separate energy glow.
plasma.energy_glow_animation = nil
plasma.glow_light_intensity = nil

local ball = table.deepcopy(data.raw.projectile.laser)
ball.name = "duo-stars-plasma-ball"
ball.action = {
  type = "area",
  radius = 3,
  action_delivery = {
    type = "instant",
    target_effects = {
      {type = "damage", damage = {amount = 60, type = "laser"}},
      {type = "damage", damage = {amount = 30, type = "explosion"}},
    },
  },
}
ball.final_action = {
  type = "direct",
  action_delivery = {type = "instant", target_effects = {{type = "create-entity", entity_name = "explosion"}}},
}
graphics.tint_sprites(ball, plasma_tint)

---------------------------------------------------------------- repair turret
-- A small roboport drawn as a lattice tower: its single material slot holds
-- repair packs, and it extends the construction area like a roboport.

local repair = table.deepcopy(data.raw.roboport.roboport)
repair.name = "duo-stars-repair-turret-1"
repair.icon = nil
repair.icons = graphics.icon("duo-stars-repair-turret")
repair.minable.result = repair.name
repair.fast_replaceable_group = "duo-stars-repair-turret"
repair.next_upgrade = nil
repair.max_health = 400
repair.collision_box = {{-0.9, -0.9}, {0.9, 0.9}}
repair.selection_box = {{-1, -1}, {1, 1}}
repair.robot_slots_count = 0
repair.material_slots_count = 1
repair.logistics_radius = 2
-- Links to other turrets and roboports up to 50 tiles away, 25 more per tier.
repair.logistics_connection_distance = 50
repair.construction_radius = 20
repair.charging_offsets = {}
repair.charging_station_count = 0
repair.surface_conditions = nil
repair.drawing_box_vertical_extension = 2.5

-- Shifts put the tower's ground centre on the entity (64 px per tile at
-- scale 0.5, canvases from make-graphics.py).
local tower_dir = graphics.path("entity/repair-turret/")
local empty = {filename = tower_dir .. "empty.png", size = 1, frame_count = 1}
repair.base = {layers = {
  {filename = tower_dir .. "repair-tower.png", width = 192, height = 352, shift = {0.1875, -1.625}, scale = 0.5},
  {filename = tower_dir .. "repair-tower-shadow.png", width = 448, height = 224, shift = {2, -0.25}, scale = 0.5,
    draw_as_shadow = true},
}}
repair.base_patch = empty
repair.base_animation = {
  filename = tower_dir .. "repair-tower-glow.png", width = 48, height = 48, frame_count = 8, animation_speed = 0.25,
  shift = {0, -3.36}, scale = 0.5, draw_as_glow = true, blend_mode = "additive",
}
repair.door_animation_up = empty
repair.door_animation_down = empty
repair.frozen_patch = nil
repair.corpse = "medium-remnants"  -- not the roboport wreck
repair.water_reflection = nil

local beam = table.deepcopy(data.raw.beam["laser-beam"])
beam.name = "duo-stars-repair-beam"
beam.action = nil
graphics.tint_sprites(beam, repair_tint)

data:extend({
  plasma, ball, repair, beam,
  {
    type = "ammo-category",
    name = "duo-stars-plasma",
    icons = table.deepcopy(plasma.icons),
    bonus_gui_order = "z[duo-stars-plasma]",
  },
  {
    type = "item", name = plasma.name, icons = table.deepcopy(plasma.icons),
    subgroup = "turret", order = "b[turret]-d[duo-stars-plasma]", place_result = plasma.name, stack_size = 50,
  },
  {
    type = "item", name = repair.name, icons = table.deepcopy(repair.icons),
    subgroup = "logistic-network", order = "c[signal]-z[duo-stars-repair]", place_result = repair.name, stack_size = 20,
  },
  {
    type = "recipe", name = plasma.name, enabled = false, energy_required = 20,
    ingredients = {
      {type = "item", name = "laser-turret", amount = 1},
      {type = "item", name = "processing-unit", amount = 10},
      {type = "item", name = "duo-stars-titanium-plate", amount = 10},
      {type = "item", name = "low-density-structure", amount = 10},
    },
    results = {{type = "item", name = plasma.name, amount = 1}},
  },
  {
    type = "recipe", name = repair.name, enabled = false, energy_required = 10,
    ingredients = {
      {type = "item", name = "steel-plate", amount = 10},
      {type = "item", name = "advanced-circuit", amount = 10},
      {type = "item", name = "repair-pack", amount = 10},
      {type = "item", name = "duo-stars-solder", amount = 10},
    },
    results = {{type = "item", name = repair.name, amount = 1}},
  },
  {
    type = "technology",
    name = "duo-stars-plasma-turret",
    icons = table.deepcopy(plasma.icons),
    effects = {{type = "unlock-recipe", recipe = plasma.name}},
    prerequisites = {"laser-turret", "space-science-pack", "duo-stars-lumen-discovery"},
    unit = {count = 500, time = 30, ingredients = {
      {"automation-science-pack", 1}, {"logistic-science-pack", 1}, {"military-science-pack", 1},
      {"chemical-science-pack", 1}, {"space-science-pack", 1},
    }},
  },
  {
    type = "technology",
    name = "duo-stars-repair-turret",
    icons = table.deepcopy(repair.icons),
    effects = {{type = "unlock-recipe", recipe = repair.name}},
    prerequisites = {"construction-robotics", "duo-stars-solder"},
    unit = {count = 200, time = 30, ingredients = {
      {"automation-science-pack", 1}, {"logistic-science-pack", 1}, {"chemical-science-pack", 1},
    }},
  },
})
