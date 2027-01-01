-- The look of Cendre, the moon where lava flows: pieces of prototypes only,
-- added to the game by cendre-ground.lua and cendre.lua. Sprites made by
-- `python tools/moon-scenery.py`, grounds by `python tools/moon-grounds.py`:
-- they know the same frame sizes, change both together.

local graphics = require("lib.graphics")
local kit = require("prototypes.satellite-economy.look-kit")
local sprites = kit.of("cendre")
local sprite, glow, shadow, variations, scatter = sprites.sprite, sprites.glow, sprites.shadow, kit.variations, kit.scatter

local look = {}

local FIRE = {1.00, 0.46, 0.14}

-- Where the ground is still hot: 1 on the banks of the rivers and in a few places
-- inland, 0 in the cold (cendre-ground.lua).
local HEAT = "duo_stars_cendre_heat"
look.HEAT = HEAT

local function icon(name) return graphics.icon("duo-stars-" .. name) end

-- The looks of a thing: its shadow, its body, and what glows in it day and night.
local function pictures(name, count, width, height, shift)
  return variations(count, function(i)
    return {layers = {
      shadow("entity", name .. "-shadow", width, height, {x = i * width, shift = shift}),
      sprite("entity", name, width, height, {x = i * width, shift = shift}),
      glow("entity", name .. "-glow", width, height, {x = i * width, shift = shift}),
    }}
  end)
end

-- Sparks that rise and die out.
local function sparks(count, period, more)
  local result = {
    min_count = count, max_count = count + 3, period = period, particle_tick_offset = 37, render_layer = "air-object",
    offset_x = {-0.15, 0.15}, offset_y = {-0.1, 0.1}, offset_z = {0.6, 0.9},
    speed_x = {-0.008, 0.008}, speed_z = {0.008, 0.022},
    fade_in_progress_duration = 0.1, fade_out_progress_duration = 0.5, begin_scale = 0.55, end_scale = 0.15,
    animation = {
      filename = graphics.path("entity/lumen/spark.png"), width = 32, height = 32, scale = 0.5, frame_count = 1,
      tint = {1.0, 0.55, 0.18}, draw_as_glow = true, blend_mode = "additive",
    },
  }
  for key, value in pairs(more or {}) do result[key] = value end
  return result
end

local function smoke(scale)
  return {
    min_count = 2, max_count = 3, period = 300, particle_tick_offset = 90, render_layer = "air-object",
    offset_x = {-0.1, 0.1}, offset_y = {-0.1, 0.1}, offset_z = {0.9, 1.1},
    speed_x = {0.002, 0.006}, speed_z = {0.008, 0.013},
    fade_in_progress_duration = 0.2, fade_out_progress_duration = 0.6, begin_scale = 0.25 * scale, end_scale = 1.1 * scale,
    animation = {
      filename = "__base__/graphics/entity/smoke/smoke.png", width = 152, height = 120, line_length = 5, frame_count = 60,
      shift = {-0.53125, -0.4375}, animation_speed = 0.2, flags = {"smoke"}, tint = {0.20, 0.16, 0.15, 0.42},
    },
  }
end

---------------------------------------------------------------- what is heard
-- Made by tools/make-sounds.py, soft as the Maglev; no sound when a machine stops.
local function heard(name, volume) return {filename = "__duo-stars__/sound/cendre/" .. name .. ".ogg", volume = volume} end

--- working_sound of a machine: "simmer" (the crucible) or "fire" (the hearth).
function look.at_work(name)
  return {
    sound = heard(name, 0.5), fade_in_ticks = 30, fade_out_ticks = 60, max_sounds_per_prototype = 3,
    audible_distance_modifier = 0.6,
  }
end

---------------------------------------------------------------- what stands there
-- Fields of a simple-entity each.

--- The common rock: the first one mined opens the crucible.
function look.rock()
  return {
    icons = icon("cendre-rock"), pictures = pictures("rock", 3, 256, 192, {0, 0}),
    collision_box = {{-0.85, -0.55}, {0.85, 0.65}}, selection_box = {{-1.3, -1.3}, {1.3, 1.0}},
    map_color = {0.27, 0.20, 0.17},
    autoplace = {probability_expression = scatter(0.0007, 0.005, 7210, 50), order = "a[duo-stars]-d"},
  }
end

--- Organ pipes of basalt, in groves away from the fire.
function look.columns()
  return {
    icons = icon("basalt-columns"), pictures = pictures("column", 3, 384, 384, {0, 0}),
    collision_box = {{-1.3, -0.75}, {1.3, 0.85}}, selection_box = {{-1.7, -2.0}, {1.7, 1.1}},
    map_color = {0.20, 0.16, 0.15},
    autoplace = {probability_expression = "(" .. scatter(-0.0006, 0.010, 7211, 60) .. ") * (1 - 0.7 * " .. HEAT .. ")", order = "a[duo-stars]-a"},
  }
end

--- A small cone that spits, where the ground is hot.
function look.vent()
  return {
    icons = icon("magma-vent"), pictures = pictures("vent", 3, 256, 256, {0, 0}),
    collision_box = {{-0.95, -0.65}, {0.95, 0.75}}, selection_box = {{-1.75, -1.75}, {1.75, 1.6}},
    map_color = {1.0, 0.45, 0.10},
    autoplace = {probability_expression = "0.0003 + 0.006 * " .. HEAT .. " * max(0, " .. HEAT .. " - 0.35)", order = "a[duo-stars]-b"},
    stateless_visualisation = {
      {count = 1, period = 0, light = {intensity = 0.75, size = 11, shift = {0, -0.6}, color = FIRE}},
      sparks(5, 110), smoke(1),
    },
    ambient_sounds = {
      sound = {variations = {heard("vent-1", 0.5), heard("vent-2", 0.5), heard("vent-3", 0.5)}},
      radius = 12, min_entity_count = 1, max_entity_count = 4, entity_to_sound_ratio = 0.5, average_pause_seconds = 6,
    },
  }
end

--- Blades of obsidian over a puddle that has not set.
function look.blades()
  return {
    icons = icon("obsidian-blades"), pictures = pictures("blade", 3, 256, 256, {0, 0}),
    collision_box = {{-0.55, -0.35}, {0.55, 0.45}}, selection_box = {{-0.85, -1.95}, {0.85, 0.75}},
    map_color = {0.35, 0.14, 0.08},
    autoplace = {probability_expression = "0.0003 + 0.005 * max(0, " .. HEAT .. " - 0.2)", order = "a[duo-stars]-c"},
    stateless_visualisation = {
      {count = 1, period = 0, light = {intensity = 0.45, size = 6, shift = {0, 0.1}, color = FIRE}},
      sparks(1, 240, {offset_z = {0.1, 0.4}}),
    },
  }
end

---------------------------------------------------------------- what lies there
-- Fields of an optimized-decorative each.

function look.pebbles()
  return {
    pictures = pictures("pebble", 6, 96, 96, {0, 0}),
    autoplace = {probability_expression = scatter(0.012, 0.07, 7212, 30), order = "a[duo-stars]-e"},
  }
end

--- Open cracks full of fire, ten tiles wide.
function look.fissures()
  return {
    pictures = variations(6, function(i)
      local name = "fissure-" .. i + 1
      return {layers = {sprite("terrain", name, 640, 640), glow("terrain", name .. "-glow", 640, 640)}}
    end),
    collision_box = {{-2.5, -2.5}, {2.5, 2.5}},
    render_layer = "decals", tile_layer = 254, -- under the deposits
    autoplace = {probability_expression = "0.0005 + 0.006 * max(0, " .. HEAT .. " - 0.25)", order = "a[duo-stars]-f"},
  }
end

---------------------------------------------------------------- deposits, ground, sky, pipe

local ORES = {
  ["duo-stars-slag"] = {"slag", {0.46, 0.36, 0.38}},
  ["duo-stars-ember-ash"] = {"ember-ash", {1.00, 0.40, 0.08}, {3.2, 0.4, 0.8}},
  ["duo-stars-gold-ore"] = {"gold", {0.95, 0.76, 0.22}},
}
look.ORES = ORES

function look.ore(name) return kit.ore(sprites, ORES[name][1], ORES[name][2], ORES[name][3]) end

--- The four grounds: {behaves like, map_color, what shines in it}.
look.GROUND = {
  crust = {"volcanic-cracks", {52, 44, 42}},
  ember = {"volcanic-cracks-warm", {86, 46, 32}, true},
  ropes = {"volcanic-folds", {46, 39, 38}},
  ash = {"volcanic-ash-flats", {70, 61, 58}},
}
function look.ground(kind)
  local variants = {
    transition = table.deepcopy(data.raw.tile["snow-patchy"].variants.transition),
    material_background = {picture = graphics.path("terrain/cendre/ground-" .. kind .. ".png"), count = 1, scale = 0.5},
    material_texture_width_in_tiles = 16, material_texture_height_in_tiles = 16,
  }
  if look.GROUND[kind][3] then
    variants.material_light = {picture = graphics.path("terrain/cendre/ground-" .. kind .. "-light.png"), count = 1, scale = 0.5}
  end
  return variants
end

function look.sky() return kit.sky("cendre", {0.34, 0.15, 0.07}, {0.20, 0.12, 0.09}) end

function look.pipe() return kit.pipe(sprites, "magma-pipe") end

---------------------------------------------------------------- the ash that falls

--- {smokes, effects}: two flakes, grey and burning, and how they fall around a player.
function look.falling_ash()
  local function flake(name, color, burning)
    local smoke_ = table.deepcopy(data.raw["trivial-smoke"]["aquilo-snow-smoke"])
    smoke_.name, smoke_.color = name, color
    smoke_.duration, smoke_.fade_in_duration, smoke_.fade_away_duration = 480, 90, 150
    smoke_.start_scale, smoke_.end_scale = burning and 0.8 or 1, burning and 0.5 or 1
    if burning then smoke_.animation.draw_as_glow = true end
    return smoke_
  end
  local function falls(name, count)
    return {
      type = "create-trivial-smoke", smoke_name = name, repeat_count = count,
      speed = {0.03, 0.045}, initial_height = 0.5, speed_multiplier = 1, speed_multiplier_deviation = 0.5,
      starting_frame = 8, starting_frame_deviation = 8, offset_deviation = {{-96, -48}, {96, 48}},
      speed_from_center = 0.02, speed_from_center_deviation = 0.05,
    }
  end
  local ASH, EMBER = "duo-stars-falling-ash", "duo-stars-falling-ember"
  return {flake(ASH, {0.64, 0.56, 0.52}), flake(EMBER, {1.0, 0.50, 0.14}, true)}, {
    type = "direct",
    action_delivery = {type = "instant", source_effects = {falls(ASH, 3), falls(EMBER, 1)}},
  }
end

return look
