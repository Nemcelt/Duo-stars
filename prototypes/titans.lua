-- Titans: a fifth enemy tier above the behemoths (biter, spitter, worm).
-- They reuse the vanilla animations at a larger scale, with an obsidian body,
-- molten accents and a glowing copy of the accent mask, so every frame (run,
-- attack, death) stays animated. They come out of nests of their own once
-- evolution passes the threshold of the aggression level (lib/aggression.lua).
-- The animation helpers (biterrunanimation, worm_*_animation...) are globals
-- defined by the base mod.

local graphics = require("lib.graphics")
local level = require("lib.aggression").get()
local titans = require("lib.titans")
local creature_preview = require("lib.creature-preview")
local enemy_autoplace = require("__base__.prototypes.entity.enemy-autoplace-utils")

local BITER, SPITTER, WORM = "duo-stars-titan-biter", "duo-stars-titan-spitter", "duo-stars-titan-worm"

local BITER_SCALE = 1.8     -- behemoth: 1.2
local SPITTER_SCALE = 1.8   -- behemoth: 1.2
local WORM_SCALE = 1.5      -- behemoth: 1.2

local BODY = {0.10, 0.07, 0.09, 1}            -- obsidian
local ACCENT = {1.0, 0.35, 0.05, 0.75}        -- molten orange
local SPITTER_BODY = {0.16, 0.07, 0.04, 1}
local SPITTER_ACCENT = {1.0, 0.55, 0.05, 0.8}
local WORM_TINT = {1.0, 0.3, 0.0, 0.8}
local GLOW = {1.0, 0.45, 0.1, 0.45}

--- Adds a glowing copy of every layer picked by `pick` next to it.
local function add_glow(node, pick)
  if type(node) ~= "table" then return node end
  if node.layers then
    for _, layer in pairs(table.deepcopy(node.layers)) do
      if pick(layer) then
        layer.tint = GLOW
        layer.tint_as_overlay = nil
        layer.draw_as_glow = true
        layer.blend_mode = "additive"
        table.insert(node.layers, layer)
      end
    end
  end
  for key, value in pairs(node) do
    if key ~= "layers" and type(value) == "table" then add_glow(value, pick) end
  end
  return node
end

local function overlay_mask(layer) return layer.tint_as_overlay end
local function any_mask(layer) return layer.flags and layer.flags[1] == "mask" end

local function scale_box(box, factor)
  return {{box[1][1] * factor, box[1][2] * factor}, {box[2][1] * factor, box[2][2] * factor}}
end

local function resistances(list)
  local result = {}
  for kind, values in pairs(list) do
    table.insert(result, {type = kind, decrease = values[1], percent = values[2]})
  end
  return result
end

local function corpse(base, name, scale, body, accent, add_animation)
  local result = table.deepcopy(data.raw.corpse[base])
  result.name = name
  result.icons = graphics.icon((name:gsub("%-corpse$", "")))
  result.icon = nil
  result.order = result.order .. "-e"
  add_animation(scale, body, accent, result)
  return result
end

-- Titans rendered from a 3D model replace the tinted vanilla animations
-- once tools/creatures has produced their sprites.
local BITER_MODEL = graphics.creature("rhino-beetle")
local SPITTER_MODEL = graphics.creature("worm-monster")

-- The worm's 22 attack frames hold two strikes; its attack plays the second,
-- like the vanilla spitter: it rears up during the warmup (11-16), spits
-- while lunging (17-19, where its mouth point is measured, see
-- tools/creatures/creatures.json) and rears back before walking again.
local WORM_ATTACK = {
  warmup_frame_sequence = {11, 12, 13, 14, 15, 16},
  warmup2_frame_sequence = {16, 16, 16, 16, 16, 16},
  attacking_frame_sequence = {16, 17, 18, 19, 19, 18, 19, 19, 18, 17},
  cooldown_frame_sequence = {16},
  prepared_frame_sequence = {16},
  back_to_walk_frame_sequence = {16, 15, 14, 13, 12, 11},
  warmup_animation_speed = 1 / 6 * 0.4,
  attacking_animation_speed = 1 / 10 * 0.4,
  cooldown_animation_speed = 0.4 * 0.125,
  prepared_animation_speed = 0.5 * 0.4,
  back_to_walk_animation_speed = 1 / 6 * 0.4,
}

--- Run, attack and corpse animations from a rendered model.
--- `distance_per_frame`: tiles walked per run frame, so the feet do not slide.
local function use_model(unit, dead, model, distance_per_frame)
  if not (model and model.run and model.attack and model.die) then return end
  unit.run_animation = graphics.creature_animation(model, "run")
  unit.attack_parameters.animation = graphics.creature_animation(model, "attack")
  if model.attack.mouth then
    unit.attack_parameters.projectile_creation_parameters = model.attack.mouth
  end
  unit.distance_per_frame = distance_per_frame
  unit.water_reflection = nil
  unit.alternative_attacking_frame_sequence = nil -- indexes the vanilla spitter frames
  -- the dead body does not glow
  local animation = graphics.creature_animation(model, "die")
  for i = #animation.layers, 1, -1 do
    if animation.layers[i].draw_as_glow then table.remove(animation.layers, i) end
  end
  dead.animation = animation
  dead.decay_animation = nil
  dead.use_decay_layer = false
end

-- ------------------------------------------------------------------- biter

local biter = table.deepcopy(data.raw.unit["behemoth-biter"])
biter.name = BITER
biter.icons = graphics.icon(BITER)
biter.icon = nil
biter.order = "b-a-e"
biter.factoriopedia_simulation = creature_preview(BITER, 2.2)
biter.max_health = 10000
biter.healing_per_tick = 0.2
biter.spawning_time_modifier = 16
biter.resistances = resistances{
  physical = {16, 20}, explosion = {16, 20}, fire = {0, 15}, laser = {0, 15}, electric = {0, 15},
}
biter.collision_box = {{-0.5, -0.5}, {0.5, 0.5}}
biter.selection_box = scale_box(biter.selection_box, 1.5)
biter.sticker_box = scale_box(biter.sticker_box, 1.5)
biter.attack_parameters.cooldown = 55
biter.attack_parameters.range = 2
biter.attack_parameters.ammo_type.action.action_delivery.target_effects.damage.amount = 200
biter.attack_parameters.animation = add_glow(biterattackanimation(BITER_SCALE, BODY, ACCENT), overlay_mask)
biter.run_animation = add_glow(biterrunanimation(BITER_SCALE, BODY, ACCENT), overlay_mask)
biter.water_reflection = biter_water_reflection(BITER_SCALE)
biter.movement_speed = 0.26
biter.distance_per_frame = 0.48
biter.vision_distance = 35
biter.absorptions_to_join_attack = {pollution = 1000}
-- Not their own nests, or expansions would push the share of Titan nests up.
biter.buildable_entities = {"biter-spawner", "spitter-spawner", "behemoth-worm-turret", WORM}
biter.corpse = BITER .. "-corpse"

-- ----------------------------------------------------------------- spitter

local spitter = table.deepcopy(data.raw.unit["behemoth-spitter"])
spitter.name = SPITTER
spitter.icons = graphics.icon(SPITTER)
spitter.icon = nil
spitter.order = "b-b-e"
spitter.factoriopedia_simulation = creature_preview(SPITTER, 1.8)
spitter.max_health = 5000
spitter.healing_per_tick = 0.2
spitter.spawning_time_modifier = 16
spitter.resistances = resistances{physical = {6, 10}, explosion = {0, 40}, laser = {0, 10}}
spitter.collision_box = {{-0.5, -0.5}, {0.5, 0.5}}
spitter.selection_box = scale_box(spitter.selection_box, 1.5)
spitter.sticker_box = scale_box(spitter.sticker_box, 1.5)
spitter.attack_parameters = spitter_behemoth_attack_parameters{
  acid_stream_name = "acid-stream-spitter-behemoth",
  range = 20,
  min_attack_distance = 12,
  cooldown = 100,
  cooldown_deviation = 0.15,
  damage_modifier = 110,
  scale = SPITTER_SCALE,
  tint1 = SPITTER_BODY,
  tint2 = SPITTER_ACCENT,
  range_mode = "bounding-box-to-bounding-box",
}
add_glow(spitter.attack_parameters.animation, overlay_mask)
spitter.run_animation = add_glow(spitterrunanimation(SPITTER_SCALE, SPITTER_BODY, SPITTER_ACCENT), overlay_mask)
spitter.water_reflection = spitter_water_reflection(SPITTER_SCALE)
spitter.movement_speed = 0.14
spitter.distance_per_frame = 0.126
spitter.vision_distance = 35
spitter.absorptions_to_join_attack = {pollution = 500}
spitter.buildable_entities = biter.buildable_entities
spitter.corpse = SPITTER .. "-corpse"

-- -------------------------------------------------------------------- worm

local worm = table.deepcopy(data.raw.turret["behemoth-worm-turret"])
worm.name = WORM
worm.icons = graphics.icon(WORM)
worm.icon = nil
worm.order = "b-c-e"
worm.factoriopedia_simulation = nil
worm.max_health = 9000
worm.healing_per_tick = 0.05
worm.resistances = resistances{physical = {14, 10}, explosion = {14, 40}, fire = {5, 75}, laser = {0, 80}}
worm.collision_box = scale_box(worm.collision_box, 1.25)
worm.selection_box = scale_box(worm.selection_box, 1.25)
worm.map_generator_bounding_box = scale_box(worm.map_generator_bounding_box, 1.25)
worm.folded_animation = add_glow(worm_folded_animation(WORM_SCALE, WORM_TINT), any_mask)
worm.preparing_animation = add_glow(worm_preparing_animation(WORM_SCALE, WORM_TINT, "forward"), any_mask)
worm.prepared_animation = add_glow(worm_prepared_animation(WORM_SCALE, WORM_TINT), any_mask)
worm.prepared_alternative_animation = add_glow(worm_prepared_alternative_animation(WORM_SCALE, WORM_TINT), any_mask)
worm.starting_attack_animation = add_glow(worm_start_attack_animation(WORM_SCALE, WORM_TINT), any_mask)
worm.ending_attack_animation = add_glow(worm_end_attack_animation(WORM_SCALE, WORM_TINT), any_mask)
worm.folding_animation = add_glow(worm_preparing_animation(WORM_SCALE, WORM_TINT, "backward"), any_mask)
worm.integration = worm_integration(WORM_SCALE, true)
-- Same range as the behemoth worm: titans hit harder, they do not reach further.
local WORM_RANGE = 48
worm.attack_parameters.range = WORM_RANGE
worm.attack_parameters.damage_modifier = 180
worm.attack_parameters.projectile_creation_parameters = worm_shoot_shiftings(WORM_SCALE, WORM_SCALE * scale_worm_stream)
worm.prepare_range = WORM_RANGE + 36
worm.build_base_evolution_requirement = level.titan.start
-- Behemoth worms sit at distance 8; titans as far or a little further (8 to 10).
local distance = math.floor(8 + (level.titan.start - 0.8) * 20 + 0.5)
worm.autoplace = enemy_autoplace.enemy_worm_autoplace("enemy_autoplace_base(" .. distance .. ", 6)")

local biter_corpse = corpse("behemoth-biter-corpse", BITER .. "-corpse", BITER_SCALE, BODY, ACCENT, add_biter_die_animation)
local spitter_corpse = corpse("behemoth-spitter-corpse", SPITTER .. "-corpse", SPITTER_SCALE, SPITTER_BODY,
  SPITTER_ACCENT, add_spitter_die_animation)
use_model(biter, biter_corpse, BITER_MODEL, 0.2)
use_model(spitter, spitter_corpse, SPITTER_MODEL, 0.12)
if SPITTER_MODEL and SPITTER_MODEL.attack and SPITTER_MODEL.attack.color.frame_count == 22 then
  spitter.alternative_attacking_frame_sequence = WORM_ATTACK
end

data:extend{biter, spitter, worm, biter_corpse, spitter_corpse}

-- ------------------------------------------------------------------- nests
-- Look A "the Carcass", chosen by the owner (2026-12-31): the silhouette of the
-- base nests in obsidian, rendered by tools/creatures/nests.py. The map never
-- places them: nests of the base game turn into them (scripts/titan-nests.lua).

local NEST_VARIATIONS = 2

--- One variation (a row of the sheets) of a nest's animation.
local function nest_animation(name, animation, row, extra)
  local result = graphics.creature_animation(graphics.creature(name), animation, extra)
  for _, layer in pairs(result.layers) do
    layer.filename = layer.filenames[1]
    layer.filenames, layer.lines_per_file, layer.direction_count = nil, nil, nil
    layer.y = (row - 1) * layer.height
  end
  return result
end

local function titan_nest(base, sprites, titan, companions)
  local name = titans.NESTS[base]
  local nest = table.deepcopy(data.raw["unit-spawner"][base])
  nest.name = name
  nest.icons = graphics.icon(name)
  nest.icon = nil
  nest.order = nest.order .. "-e"
  nest.factoriopedia_simulation = nil
  nest.autoplace = nil
  nest.captured_spawner_entity = nil
  nest.max_health = 1000 -- base nests: 350; both grow with evolution
  nest.healing_per_tick = 0.06
  nest.resistances = resistances{physical = {6, 20}, explosion = {8, 20}, fire = {5, 80}, laser = {0, 15}}
  nest.corpse = name .. "-corpse"
  -- Measured with the shares of lib/aggression.lua: a titan takes long to hatch.
  nest.spawning_cooldown = {223, 93}
  nest.result_units = {{titan, {{0, 0.6}, {1, 0.6}}}}
  for unit, weight in pairs(companions) do
    table.insert(nest.result_units, {unit, {{0, weight}, {1, weight}}})
  end
  local idle = {}
  for row = 1, NEST_VARIATIONS do
    idle[row] = nest_animation(sprites, "idle", row, {run_mode = "forward-then-backward", animation_speed = 0.12})
  end
  nest.graphics_set = {animations = idle}

  local dead = table.deepcopy(data.raw.corpse[base .. "-corpse"])
  dead.name = name .. "-corpse"
  dead.icons = graphics.icon(name)
  dead.icon = nil
  dead.order = dead.order .. "-e"
  dead.animation = {nest_animation(sprites, "die", 1)} -- its last frame is the remains
  dead.decay_animation = nil
  dead.decay_frame_transition_duration = nil
  data:extend{nest, dead}
end

titan_nest("biter-spawner", "titan-biter-nest", BITER, {["behemoth-biter"] = 0.25, ["big-biter"] = 0.15})
titan_nest("spitter-spawner", "titan-spitter-nest", SPITTER, {["behemoth-spitter"] = 0.25, ["big-spitter"] = 0.15})
