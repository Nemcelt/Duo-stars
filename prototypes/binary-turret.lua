-- Binary turret: the mission reward that cannot be crafted (at most 4 in a
-- game, see scripts/missions/rewards.lua). A binary star tamed in a gyroscope
-- over an obsidian drum and a crown of claws; each shot fires a blue twisting beam, an orange
-- nova that bursts on enemies, and a chain of arcs. Roughly ten tier 6 laser
-- turrets in one. Art rendered by tools/models (binary.py and binary_art.py).

local graphics = require("lib.graphics")

local NAME = "duo-stars-binary-turret"
local RANGE = 74
local CORE_HEIGHT = 1.72 -- tiles above the ground centre, where the cores orbit
local ART = "entity/binary-turret/binary-"

local function layer(file, width, height, extra)
  local result = {filename = graphics.path(ART .. file .. ".png"), width = width, height = height, scale = 0.5,
    priority = "high"}
  for key, value in pairs(extra or {}) do result[key] = value end
  return result
end

local function glow(extra)
  extra.draw_as_glow = true
  extra.blend_mode = "additive"
  return extra
end

-- The gyroscope and its stars, one sheet per state (frame sizes and shifts as
-- FRAMES in tools/models/binary.py): the cage, its glow (bloom, coronas) and
-- the stars' light on the ground. idle: 64 frames, wake: 12, attack: 32.
local function cage(state, frame_count)
  local line = frame_count % 8 == 0 and 8 or 6
  local frames = {frame_count = frame_count, line_length = line, shift = {0, -CORE_HEIGHT}}
  local glowing = glow(table.deepcopy(frames))
  local light = {frame_count = frame_count, line_length = line, scale = 4, draw_as_light = true}
  return {layers = {
    layer(state, 224, 224, frames),
    layer(state .. "-glow", 224, 224, glowing),
    layer(state .. "-light", 64, 64, light),
  }}
end

local function resistances(percent, decrease)
  local list = {}
  for _, kind in pairs({"physical", "impact", "explosion", "fire", "acid", "poison", "laser", "electric"}) do
    table.insert(list, {type = kind, percent = percent, decrease = decrease})
  end
  return list
end

-- Blue core: a beam (laser and electric damage). Its look: a white-hot core in
-- a blue sheath, two plasma strands twisting round it, sparks running along.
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
local function beam_part(file, width, height)
  return layer("beam-" .. file, width, height, glow({frame_count = 16, line_length = 8, flags = {"trilinear-filtering"}}))
end
beam.graphics_set.beam = {
  start = beam_part("start", 128, 128),
  ending = beam_part("ending", 128, 128),
  head = beam_part("head", 64, 96),
  tail = beam_part("tail", 64, 96),
  body = {beam_part("body-1", 64, 96), beam_part("body-2", 64, 96), beam_part("body-3", 64, 96)},
}
for _, part in pairs(beam.graphics_set.ground or {}) do part.tint = {0.1, 0.3, 0.9} end

-- Orange core: a slow nova that bursts on enemies only (explosion, fire, physical).
local nova = table.deepcopy(data.raw.projectile["duo-stars-plasma-ball"])
nova.name = "duo-stars-binary-nova"
nova.acceleration = 0.02
nova.rotatable = false
nova.animation = layer("nova", 128, 128, glow({frame_count = 16, line_length = 8, animation_speed = 0.5}))
nova.shadow = nil
nova.light = {intensity = 0.9, size = 14, color = {r = 1, g = 0.5, b = 0.15}}
nova.smoke = {{name = "duo-stars-binary-nova-trail", deviation = {0.15, 0.15}, frequency = 1, position = {0, 0},
  starting_frame_deviation = 8}}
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
  action_delivery = {type = "instant", target_effects = {{type = "create-entity", entity_name = "duo-stars-binary-nova-burst"}}},
}

-- Embers left behind the nova.
local trail = {
  type = "trivial-smoke",
  name = "duo-stars-binary-nova-trail",
  animation = layer("nova-trail", 32, 32, glow({frame_count = 8, line_length = 8, animation_speed = 0.4})),
  color = {r = 1, g = 1, b = 1, a = 1},
  duration = 30,
  fade_away_duration = 20,
  start_scale = 1,
  end_scale = 0.25,
  affected_by_wind = false,
  movement_slow_down_factor = 0,
}

-- The nova bursting: a fireball and a shock ring out to the 5 tiles it hits.
local big = data.raw.explosion["big-explosion"]
local burst = {
  type = "explosion",
  name = "duo-stars-binary-nova-burst",
  flags = {"not-on-map"},
  hidden = true,
  height = 0,
  animations = {{layers = {
    layer("burst-fire", 160, 160, {frame_count = 32, line_length = 8, scale = 1, animation_speed = 0.5, draw_as_glow = true}),
    layer("burst", 192, 192, glow({frame_count = 32, line_length = 8, scale = 2, animation_speed = 0.5})),
  }}},
  light = {intensity = 1, size = 24, color = {r = 1, g = 0.55, b = 0.2}},
  sound = big and table.deepcopy(big.sound) or nil,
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
  -- 5 times this against most damage (resistances below); 15000 held the
  -- Colossus alone from start to end (owner's request, 2026-12-30)
  max_health = 3000,
  resistances = resistances(80, 10),
  corpse = "laser-turret-remnants",
  dying_explosion = "massive-explosion",
  collision_box = {{-1.4, -1.4}, {1.4, 1.4}},
  selection_box = {{-1.5, -1.5}, {1.5, 1.5}},
  drawing_box_vertical_extension = 2.5,
  rotation_speed = 0.02,
  preparing_speed = 0.08,
  folding_speed = 0.08,
  -- 1 / speed = ticks per loop: one orbit in 4 s at rest, in about 1.5 s
  -- with a target in range, in about 1 s while firing.
  folded_speed = 1 / 240,
  prepared_speed = 1 / 96,
  attacking_speed = 1 / 64,
  call_for_help_radius = 64,
  energy_source = {
    type = "electric",
    usage_priority = "primary-input",
    buffer_capacity = "16MJ",
    input_flow_limit = "16MW",
    drain = "200kW",
  },
  graphics_set = {
    base_visualisation = {
      {animation = {layers = {
        layer("base", 224, 320, {shift = {0, -0.85}}),
        layer("base-shadow", 448, 320, {shift = {1.8, 0.3}, draw_as_shadow = true}),
      }}},
      -- the light lines go out without power
      {animation = layer("base-glow", 224, 320, glow({shift = {0, -0.85}})), draw_when_no_energy = false},
    },
  },
  folded_animation = cage("idle", 64),
  preparing_animation = cage("wake", 12),
  prepared_animation = cage("attack", 32),
  attacking_animation = cage("attack", 32),
  folding_animation = (function()
    local folding = cage("wake", 12)
    for _, l in pairs(folding.layers) do l.run_mode = "backward" end
    return folding
  end)(),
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
  trail,
  burst,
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
