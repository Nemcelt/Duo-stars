-- Binary turret: the mission reward that cannot be crafted (at most 4 in a
-- game, see scripts/missions/rewards.lua). Two star cores orbit above a
-- hexagonal 3x3 base; each shot fires a blue electric beam, an orange nova
-- that bursts on enemies, and a chain of arcs. Roughly ten tier 6 laser
-- turrets in one. Art from tools/make-graphics.py.

local graphics = require("lib.graphics")

local NAME = "duo-stars-binary-turret"
local RANGE = 74
local CORE_HEIGHT = 1.75 -- tiles above the ground centre, where the cores orbit
local ART = "entity/binary-turret/"

local function layer(file, width, height, extra)
  local result = {filename = graphics.path(ART .. file), width = width, height = height, scale = 0.5, priority = "high"}
  for key, value in pairs(extra or {}) do result[key] = value end
  return result
end

-- Base canvas 640 x 512: the ground centre sits at (256, 300).
local BASE_SHIFT = {0.5, -0.34375}

local function cores(file, speed)
  local frames = {frame_count = 16, line_length = 4, direction_count = 1, shift = {0, -CORE_HEIGHT}, animation_speed = speed}
  local glow = table.deepcopy(frames)
  glow.draw_as_glow = true
  glow.blend_mode = "additive"
  return {layers = {layer(file .. ".png", 384, 384, frames), layer(file .. "-glow.png", 384, 384, glow)}}
end

local function resistances(percent, decrease)
  local list = {}
  for _, kind in pairs({"physical", "impact", "explosion", "fire", "acid", "poison", "laser", "electric"}) do
    table.insert(list, {type = kind, percent = percent, decrease = decrease})
  end
  return list
end

-- Blue core: an electric beam (laser and electric damage).
local beam = table.deepcopy(data.raw.beam["electric-beam"])
beam.name = "duo-stars-binary-beam"
beam.damage_interval = 20
beam.action = {
  type = "direct",
  action_delivery = {
    type = "instant",
    target_effects = {
      {type = "damage", damage = {amount = 250, type = "laser"}},
      {type = "damage", damage = {amount = 100, type = "electric"}},
    },
  },
}

-- Orange core: a slow nova that bursts on enemies only (explosion, fire, physical).
local nova = table.deepcopy(data.raw.projectile["duo-stars-plasma-ball"])
nova.name = "duo-stars-binary-nova"
nova.acceleration = 0.02
nova.animation.tint = {r = 1, g = 0.55, b = 0.15}
nova.animation.scale = 2
nova.action = {
  type = "area",
  radius = 5,
  force = "enemy",
  action_delivery = {
    type = "instant",
    target_effects = {
      {type = "damage", damage = {amount = 500, type = "explosion"}},
      {type = "damage", damage = {amount = 200, type = "fire"}},
      {type = "damage", damage = {amount = 200, type = "physical"}},
    },
  },
}
nova.final_action = {
  type = "direct",
  action_delivery = {type = "instant", target_effects = {{type = "create-entity", entity_name = "big-explosion"}}},
}

local chain = data.raw["chain-active-trigger"]["chain-tesla-turret-chain"] and {
  type = "direct",
  action_delivery = {
    type = "instant",
    target_effects = {{type = "nested-result", action = {type = "direct", action_delivery = {type = "chain", chain = "chain-tesla-turret-chain"}}}},
  },
} or nil

local turret = {
  type = "electric-turret",
  name = NAME,
  icon = graphics.path("icons/" .. NAME .. ".png"),
  icon_size = 64,
  flags = {"placeable-player", "player-creation"},
  minable = {mining_time = 1, result = NAME},
  max_health = 15000,
  resistances = resistances(80, 10),
  corpse = "laser-turret-remnants",
  dying_explosion = "massive-explosion",
  collision_box = {{-1.4, -1.4}, {1.4, 1.4}},
  selection_box = {{-1.5, -1.5}, {1.5, 1.5}},
  drawing_box_vertical_extension = 2.5,
  rotation_speed = 0.02,
  preparing_speed = 0.08,
  folding_speed = 0.08,
  folded_speed = 0.15,
  prepared_speed = 0.3,
  attacking_speed = 0.8,
  call_for_help_radius = 64,
  glow_light_intensity = 1,
  energy_source = {
    type = "electric",
    usage_priority = "primary-input",
    buffer_capacity = "16MJ",
    input_flow_limit = "16MW",
    drain = "200kW",
  },
  graphics_set = {
    base_visualisation = {
      animation = {
        layers = {
          layer("binary-base.png", 640, 512, {shift = BASE_SHIFT}),
          layer("binary-base-shadow.png", 640, 512, {shift = BASE_SHIFT, draw_as_shadow = true}),
          layer("binary-base-glow.png", 640, 512, {shift = BASE_SHIFT, draw_as_glow = true, blend_mode = "additive"}),
          layer("binary-light.png", 512, 512, {scale = 1.25, draw_as_light = true}),
        },
      },
    },
  },
  folded_animation = cores("binary-cores-dim", 0.15),
  preparing_animation = cores("binary-cores", 0.3),
  prepared_animation = cores("binary-cores", 0.3),
  attacking_animation = cores("binary-cores", 0.8),
  folding_animation = cores("binary-cores", 0.3),
  attack_parameters = {
    type = "beam",
    ammo_category = "laser",
    cooldown = 60,
    range = RANGE,
    range_mode = "center-to-bounding-box",
    source_offset = {0, -CORE_HEIGHT},
    ammo_type = {
      energy_consumption = "8MJ",
      action = {
        {type = "direct", action_delivery = {type = "beam", beam = beam.name, max_length = RANGE + 6, duration = 60,
          source_offset = {0, -CORE_HEIGHT}}},
        {type = "direct", action_delivery = {type = "projectile", projectile = nova.name, starting_speed = 0.5}},
        chain,
      },
    },
  },
}

data:extend({
  beam,
  nova,
  turret,
  {
    type = "item",
    name = NAME,
    icon = graphics.path("icons/" .. NAME .. ".png"),
    icon_size = 64,
    subgroup = "turret",
    order = "z[duo-stars-binary-turret]",
    place_result = NAME,
    stack_size = 1,
  },
  {type = "sprite", name = "duo-stars-reward-binary", filename = graphics.path("gui/reward-binary.png"), size = 128, flags = {"gui-icon"}},
})
