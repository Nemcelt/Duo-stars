-- The look of Muta, the moon whose ground lives: pieces of prototypes only,
-- added to the game by muta-ground.lua and muta.lua. Sprites made by
-- `python tools/moon-scenery.py`, grounds by `python tools/moon-grounds.py`:
-- they know the same frame sizes, change both together.

require("sound-util")
local graphics = require("lib.graphics")
local arteries = require("lib.arteries")
local kit = require("prototypes.satellite-economy.look-kit")
local sprites = kit.of("muta")
local sprite, glow, shadow, variations, scatter = sprites.sprite, sprites.glow, sprites.shadow, kit.variations, kit.scatter

local look = {}

local PUS, BILE = {1.00, 0.62, 0.14}, {0.70, 0.90, 0.16}

-- Where the flesh rots: 0 to 1 (muta-ground.lua).
local ROT = "duo_stars_muta_rot"
look.ROT = ROT

local function icon(name) return graphics.icon("duo-stars-" .. name) end

-- The looks of a thing that does not move.
local function pictures(name, count, width, height)
  return variations(count, function(i)
    local more = {x = i * width}
    return {layers = {
      shadow("entity", name .. "-shadow", width, height, more),
      sprite("entity", name, width, height, more),
      glow("entity", name .. "-glow", width, height, more),
    }}
  end)
end

-- The looks of a thing that moves: a row of `frames` pictures each. `sequence`:
-- the order they are shown in (default: one after the other).
local function moving(name, count, size, frames, speed, sequence)
  return variations(count, function(i)
    local function film(kind, suffix)
      return kind("entity", name .. suffix, size, size, {
        y = i * size, frame_count = frames, line_length = frames, animation_speed = speed, frame_sequence = sequence,
      })
    end
    return {layers = {
      shadow("entity", name .. "-shadow", size, size, {x = i * size, repeat_count = sequence and #sequence or frames, animation_speed = speed}),
      film(sprite, ""), film(glow, "-glow"),
    }}
  end)
end

-- What makes soft flesh of a thing mined by hand.
local function soft(fields)
  fields.random_animation_offset = true
  fields.particle = "blood-particle"
  fields.mining_sound = sound_variations("__space-age__/sound/mining/axe-mining-yumako-tree", 5, 0.4)
  fields.mined_sound = sound_variations("__space-age__/sound/mining/mined-yumako-tree", 6, 0.3)
  fields.impact_category = "organic"
  return fields
end

local function shines(color, intensity, size, shift)
  return {count = 1, period = 0, light = {intensity = intensity, size = size, shift = shift, color = color}}
end

-- Spores let go by what rots.
local function spores(count, period)
  return {
    min_count = count, max_count = count + 2, period = period, particle_tick_offset = 53, render_layer = "air-object",
    offset_x = {-0.4, 0.4}, offset_y = {-0.2, 0.2}, offset_z = {0.5, 0.9},
    speed_x = {-0.006, 0.006}, speed_z = {0.003, 0.009},
    fade_in_progress_duration = 0.2, fade_out_progress_duration = 0.5, begin_scale = 0.45, end_scale = 0.25,
    animation = {
      filename = graphics.path("entity/lumen/spark.png"), width = 32, height = 32, scale = 0.5, frame_count = 1,
      tint = {0.75, 0.85, 0.20}, draw_as_glow = true, blend_mode = "additive",
    },
  }
end

---------------------------------------------------------------- what is heard
-- Made by tools/make-sounds.py, soft as the Maglev; no sound when a machine stops.
local function heard(name, volume) return {filename = "__duo-stars__/sound/muta/" .. name .. ".ogg", volume = volume} end

--- working_sound of a machine: "heart" (the vat) or "belch" (the burner).
function look.at_work(name)
  return {
    sound = heard(name, 0.5), fade_in_ticks = 30, fade_out_ticks = 60, max_sounds_per_prototype = 2,
    audible_distance_modifier = 0.6,
  }
end

local function murmur(names, pause)
  local sounds = {}
  for index, name in ipairs(names) do sounds[index] = heard(name, 0.5) end
  return {
    sound = {variations = sounds}, radius = 12, min_entity_count = 1, max_entity_count = 4, entity_to_sound_ratio = 0.5,
    average_pause_seconds = pause,
  }
end

---------------------------------------------------------------- what stands there
-- Fields of a simple-entity each.

--- The common rock, a tumour that hardened: the first one mined opens the vat.
function look.rock()
  return soft{
    icons = icon("muta-rock"), pictures = pictures("rock", 3, 256, 192),
    collision_box = {{-0.85, -0.55}, {0.85, 0.65}}, selection_box = {{-1.3, -1.4}, {1.3, 1.0}},
    map_color = {0.55, 0.28, 0.25},
    autoplace = {probability_expression = scatter(0.0012, 0.006, 7410, 45), order = "a[duo-stars]-f"},
  }
end

--- A sac of pus that breathes.
function look.boil()
  return soft{
    icons = icon("muta-boil"), animations = moving("boil", 3, 256, 16, 0.14),
    collision_box = {{-0.95, -0.65}, {0.95, 0.85}}, selection_box = {{-1.4, -1.35}, {1.4, 1.55}},
    map_color = {0.95, 0.60, 0.15},
    autoplace = {probability_expression = scatter(0.0022, 0.009, 7411, 40), order = "a[duo-stars]-a"},
    stateless_visualisation = {shines(PUS, 0.6, 9, {0, -0.3})},
    ambient_sounds = murmur({"gurgle-1", "gurgle-2", "gurgle-3"}, 7),
  }
end

--- A mouth in the ground, that opens and shuts. It only eats the eye.
function look.maw()
  return soft{
    icons = icon("muta-maw"), animations = moving("maw", 3, 256, 16, 0.10),
    collision_box = {{-1.15, -0.80}, {1.15, 0.90}}, selection_box = {{-1.8, -1.55}, {1.8, 1.6}},
    map_color = {0.95, 0.20, 0.35},
    autoplace = {probability_expression = "(distance > 9) * (" .. scatter(0.0010, 0.006, 7412, 50) .. ")", order = "a[duo-stars]-b"},
    stateless_visualisation = {shines({1.0, 0.20, 0.30}, 0.6, 8, {0, 0})},
    ambient_sounds = murmur({"breath-1", "breath-2"}, 9),
  }
end

-- It looks one way, blinks, looks the other way: pictures 1 to 6 from left to right, 7 and 8 to shut.
local GAZE = {}
for _, step in ipairs({{3, 26}, {7, 1}, {8, 2}, {7, 1}, {3, 10}, {2, 1}, {1, 30}, {2, 1}, {3, 1}, {4, 1}, {5, 1}, {6, 34}, {5, 1}, {4, 4}, {7, 1}, {8, 2}, {7, 1}, {4, 16}}) do
  for _ = 1, step[2] do GAZE[#GAZE + 1] = step[1] end
end

--- Eyes that look around and blink, in clusters on the skin.
function look.eye()
  return soft{
    icons = icon("muta-eye"), animations = moving("eye", 3, 192, 8, 0.2, GAZE),
    collision_box = {{-0.55, -0.40}, {0.55, 0.50}}, selection_box = {{-1.15, -1.6}, {1.15, 0.85}},
    map_color = {0.85, 0.85, 0.60},
    autoplace = {probability_expression = "max(0, " .. scatter(-0.0006, 0.018, 7413, 35) .. ") * (1 - " .. ROT .. ")", order = "a[duo-stars]-c"},
    stateless_visualisation = {shines(BILE, 0.25, 4, {0, -0.4})},
  }
end

--- Tentacles that sway, where the flesh rots.
function look.tentacle()
  return soft{
    icons = icon("muta-tentacle"), animations = moving("tentacle", 3, 256, 16, 0.12),
    collision_box = {{-0.60, -0.40}, {0.60, 0.50}}, selection_box = {{-1.9, -1.55}, {1.9, 0.85}},
    map_color = {0.60, 0.25, 0.45},
    autoplace = {probability_expression = "0.0008 + 0.016 * " .. ROT .. " * max(0, " .. ROT .. " - 0.3)", order = "a[duo-stars]-d"},
    stateless_visualisation = {shines(PUS, 0.3, 6, {0, -0.3}), spores(1, 260)},
  }
end

--- The cage of something that the moon swallowed.
function look.ribs()
  return {
    icons = icon("muta-ribs"), pictures = pictures("rib", 3, 384, 320),
    collision_box = {{-1.25, -0.7}, {1.25, 1.0}}, selection_box = {{-1.85, -1.8}, {1.85, 1.75}},
    map_color = {0.80, 0.72, 0.55},
    autoplace = {probability_expression = "(distance > 12) * (" .. scatter(0.0005, 0.0035, 7414, 60) .. ")", order = "a[duo-stars]-e"},
  }
end

-- Starts on the same picture as the others: `run_mode = "backward"` starts on the last
-- one, and the blood jumped where two pieces met.
local BACKWARD = {1, 16, 15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2}

--- {[name] = fields}: an artery that beats, in pieces of 8 tiles. Under the
--- deposits, the belts and everybody's feet; the blood that passes is a light.
function look.arteries()
  local result = {}
  for _, kind in pairs(arteries.KINDS) do
    for _, forward in pairs({true, false}) do
      local function film(kind_of, file, size, scale)
        return kind_of("entity", file, size, size, {
          scale = scale, frame_count = 16, line_length = 4, animation_speed = 0.18, frame_sequence = not forward and BACKWARD or nil,
        })
      end
      result[arteries.name(kind, forward)] = {
        icons = icon("muta-artery"),
        animations = {{layers = {
          film(sprite, "artery-" .. kind, 480, 2 / 3), film(glow, "artery-" .. kind .. "-glow", 240, 4 / 3),
        }}},
      }
    end
  end
  return result
end

---------------------------------------------------------------- what lies there
-- Fields of an optimized-decorative each.

function look.pustules()
  return {
    pictures = pictures("pebble", 6, 96, 96),
    autoplace = {probability_expression = scatter(0.008, 0.06, 7415, 28), order = "a[duo-stars]-g"},
  }
end

--- Tufts of villi.
function look.villi()
  return {
    pictures = pictures("villi", 6, 96, 96),
    autoplace = {probability_expression = "max(0, " .. scatter(-0.02, 0.30, 7416, 16) .. ") * (1 - " .. ROT .. ")", order = "a[duo-stars]-h"},
  }
end

local function flat(name, count, size, half, probability, order)
  return {
    pictures = variations(count, function(i)
      local file = name .. "-" .. i + 1
      return {layers = {sprite("terrain", file, size, size), glow("terrain", file .. "-glow", size, size)}}
    end),
    collision_box = {{-half, -half}, {half, half}},
    render_layer = "decals", tile_layer = 254, -- under the deposits
    autoplace = {probability_expression = probability, order = order},
  }
end

--- Knots of vessels, ten tiles wide.
function look.veins()
  return flat("vein", 6, 640, 2.5, "0.0032 * (1 - " .. ROT .. ")", "a[duo-stars]-i")
end

--- Puddles of bile that shine, in the rot.
function look.puddles()
  return flat("bile", 4, 384, 1.8, "0.0002 + 0.008 * max(0, " .. ROT .. " - 0.3)", "a[duo-stars]-j")
end

---------------------------------------------------------------- deposits, ground, sky, pipe

local ORES = {
  ["duo-stars-silt"] = {"silt", {0.46, 0.34, 0.24}},
  ["duo-stars-biomass"] = {"biomass", {0.60, 0.85, 0.20}, {3.2, 0.3, 0.6}},
  ["duo-stars-mutanium-ore"] = {"mutanium", {0.58, 0.28, 0.90}, {3.2, 0.3, 0.7}},
}
look.ORES = ORES

function look.ore(name) return kit.ore(sprites, ORES[name][1], ORES[name][2], ORES[name][3]) end

--- The four grounds: {like, map_color, shines} (look-kit.lua).
look.GROUND = {
  flesh = {like = "midland-cracked-lichen", map_color = {104, 36, 34}},
  gut = {like = "lowland-cream-red", map_color = {124, 62, 58}},
  rot = {like = "midland-cracked-lichen-dark", map_color = {62, 44, 54}, shines = true},
  skin = {like = "midland-yellow-crust", map_color = {132, 78, 66}},
}

function look.sky() return kit.sky("muta", {0.26, 0.07, 0.08}, {0.18, 0.11, 0.05}) end

function look.pipe() return kit.pipe(sprites, "bile-pipe") end

--- Smokes and effect of a planet: spores that rise, a few of them shine.
function look.floating_spores()
  return kit.in_the_air({
    {name = "duo-stars-spore", color = {0.52, 0.40, 0.30}, count = 1, scale = {0.7, 1}, speed = {0.014, -0.010}},
    {name = "duo-stars-bright-spore", color = {0.72, 0.80, 0.16}, count = 1, scale = {0.8, 0.5}, speed = {0.010, -0.018}, glows = true},
  })
end

return look
