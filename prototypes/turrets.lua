-- New turrets: plasma turret (long range, area damage) and repair turret
-- (repairs nearby buildings with repair packs, see scripts/repair-turret.lua).
-- Only tier 1 is defined here; the tier generator makes tiers 2 to 6.

local graphics = require("lib.graphics")

local plasma_tint = {r = 0.85, g = 0.45, b = 1.00, a = 1}
local repair_tint = {r = 0.55, g = 1.00, b = 0.60, a = 1}

local function scale_sprites(t, factor)
  if type(t) ~= "table" then return end
  if t.filename or t.filenames or t.stripes then
    t.scale = (t.scale or 1) * factor
    if t.shift then t.shift = {t.shift[1] * factor, t.shift[2] * factor} end
  end
  for key, value in pairs(t) do
    if type(value) == "table" and key ~= "shift" then scale_sprites(value, factor) end
  end
end

---------------------------------------------------------------- plasma turret

local plasma = table.deepcopy(data.raw["electric-turret"]["laser-turret"])
plasma.name = "duo-stars-plasma-turret-1"
plasma.icon = nil
plasma.icons = {{icon = "__base__/graphics/icons/laser-turret.png", icon_size = 64, tint = plasma_tint}}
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
graphics.tint_sprites(plasma, plasma_tint)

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
-- A small roboport: its single material slot holds repair packs, and it
-- extends the construction area like a roboport.

local repair = table.deepcopy(data.raw.roboport.roboport)
repair.name = "duo-stars-repair-turret-1"
repair.icon = nil
repair.icons = {{icon = "__base__/graphics/icons/roboport.png", icon_size = 64, tint = repair_tint}}
repair.minable.result = repair.name
repair.fast_replaceable_group = "duo-stars-repair-turret"
repair.next_upgrade = nil
repair.max_health = 400
repair.collision_box = {{-0.9, -0.9}, {0.9, 0.9}}
repair.selection_box = {{-1, -1}, {1, 1}}
repair.robot_slots_count = 0
repair.material_slots_count = 1
repair.logistics_radius = 2
repair.construction_radius = 20
repair.charging_offsets = {}
repair.charging_station_count = 0
repair.surface_conditions = nil
scale_sprites(repair, 0.5)
graphics.tint_sprites(repair, repair_tint)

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
