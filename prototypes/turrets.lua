-- New turret: plasma turret (long range, area damage).
-- Only tier 1 is defined here; the tier generator makes tiers 2 to 6.

local graphics = require("lib.graphics")

-- Graphics: a 3D model (tools/models/make.py). The projectile keeps a tint.
local plasma_tint = {r = 0.85, g = 0.45, b = 1.00, a = 1}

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

graphics.model_turret(plasma, "plasma-turret")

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

data:extend({
  plasma, ball,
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
    type = "technology",
    name = "duo-stars-plasma-turret",
    icons = table.deepcopy(plasma.icons),
    effects = {{type = "unlock-recipe", recipe = plasma.name}},
    prerequisites = {"laser-turret", "space-science-pack", "duo-stars-titanium-refining"},
    unit = {count = 500, time = 30, ingredients = {
      {"automation-science-pack", 1}, {"logistic-science-pack", 1}, {"military-science-pack", 1},
      {"chemical-science-pack", 1}, {"space-science-pack", 1},
    }},
  },
})
