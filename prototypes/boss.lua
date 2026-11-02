-- The Colossus: the boss of the Boss missions (scripts/missions/types.lua).
-- Never spawned by nests. Rendered from the Beetle Golem model by
-- tools/creatures (obsidian plates split by glowing lava cracks); without
-- those sprites it falls back to a huge tinted behemoth.
-- Its health follows the aggression level; the mission adds quality on top.
-- The wake-up animation is played by the mission where the boss appears.

local graphics = require("lib.graphics")
local difficulty = require("lib.difficulty")

local NAME = "duo-stars-boss"
local MODEL = graphics.creature("beetle-golem")
if MODEL and not (MODEL.run and MODEL.attack and MODEL.die) then MODEL = nil end

local HEALTH = {low = 150000, medium = 200000, high = 250000, relentless = 400000}

local function resistances(list)
  local result = {}
  for kind, values in pairs(list) do
    table.insert(result, {type = kind, decrease = values[1], percent = values[2]})
  end
  return result
end

-- Every hit lands on its target and shakes the ground around it.
local function smash(damage, splash, radius)
  return {
    target_type = "entity",
    action = {
      {
        type = "direct",
        action_delivery = {type = "instant", target_effects = {{type = "damage", damage = {amount = damage, type = "physical"}}}},
      },
      {
        type = "area",
        radius = radius,
        force = "enemy",
        action_delivery = {type = "instant", target_effects = {{type = "damage", damage = {amount = splash, type = "physical"}}}},
      },
      {
        type = "direct",
        action_delivery = {type = "instant", target_effects = {{type = "create-entity", entity_name = "big-explosion"}}},
      },
    },
  }
end

local boss = table.deepcopy(data.raw.unit["behemoth-biter"])
boss.name = NAME
boss.icons = graphics.icon("duo-stars-titan-biter")
boss.icon = nil
boss.order = "b-z"
boss.factoriopedia_simulation = nil
boss.max_health = HEALTH[difficulty.get().aggression] or HEALTH.low
boss.healing_per_tick = 0
boss.resistances = resistances{
  physical = {20, 30}, explosion = {20, 30}, fire = {0, 30}, laser = {0, 30}, electric = {0, 30},
  acid = {0, 50}, poison = {0, 80}, impact = {0, 50},
}
boss.collision_box = {{-1, -1}, {1, 1}}
boss.selection_box = {{-2, -4}, {2, 0.5}}
boss.sticker_box = {{-1.5, -2.5}, {1.5, 0}}
boss.attack_parameters.range = 3
boss.attack_parameters.cooldown = 90
boss.attack_parameters.ammo_type = smash(900, 250, 4)
boss.movement_speed = 0.11
boss.distance_per_frame = 0.18
boss.vision_distance = 40
boss.absorptions_to_join_attack = nil
boss.buildable_entities = nil
boss.spawning_time_modifier = nil
boss.ai_settings = {destroy_when_commands_fail = false, allow_try_return_to_spawner = false, do_separation = true}
boss.min_pursue_time = 20 * 60
boss.max_pursue_distance = 30
boss.dying_explosion = "big-artillery-explosion"
boss.corpse = NAME .. "-corpse"
boss.water_reflection = nil
boss.alternative_attacking_frame_sequence = nil

local corpse = table.deepcopy(data.raw.corpse["behemoth-biter-corpse"])
corpse.name = NAME .. "-corpse"
corpse.icons = boss.icons
corpse.icon = nil

if MODEL then
  boss.run_animation = graphics.creature_animation(MODEL, "run")
  boss.attack_parameters.animation = graphics.creature_animation(MODEL, "attack")
  local dead = graphics.creature_animation(MODEL, "die")
  for i = #dead.layers, 1, -1 do
    if dead.layers[i].draw_as_glow then table.remove(dead.layers, i) end
  end
  corpse.animation = dead
  corpse.decay_animation = nil
  corpse.use_decay_layer = false
  corpse.dying_speed = 0.02
else
  local SCALE, BODY, ACCENT = 3.2, {0.08, 0.05, 0.07, 1}, {1.0, 0.3, 0.02, 0.8}
  boss.run_animation = biterrunanimation(SCALE, BODY, ACCENT)
  boss.attack_parameters.animation = biterattackanimation(SCALE, BODY, ACCENT)
  add_biter_die_animation(SCALE, BODY, ACCENT, corpse)
end

-- Rage, under a third of its health: faster.
local rage = {
  type = "sticker",
  name = NAME .. "-rage",
  hidden = true,
  flags = {"not-on-map"},
  duration_in_ticks = 60 * 60 * 30,
  target_movement_modifier = 1.6,
}

data:extend{boss, corpse, rage}

-- Wake-up, played where it appears (rendered facing south only).
if MODEL and MODEL.wake then
  local layers = graphics.creature_animation(MODEL, "wake").layers
  for _, layer in pairs(layers) do
    layer.filename = layer.filenames[1]
    layer.filenames, layer.lines_per_file, layer.direction_count = nil, nil, nil
    layer.animation_speed = 0.25
  end
  data:extend{{type = "animation", name = NAME .. "-wake", layers = layers}}
end
