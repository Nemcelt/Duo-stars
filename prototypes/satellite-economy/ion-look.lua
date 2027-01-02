-- The look of Ion, the moon whose sky strikes: pieces of prototypes only, added
-- to the game by ion-ground.lua, ion-storm.lua and ion.lua. Sprites made by
-- `python tools/moon-scenery.py`, grounds by `python tools/moon-grounds.py`:
-- they know the same frame sizes, change both together.

local graphics = require("lib.graphics")
local kit = require("prototypes.satellite-economy.look-kit")
local sprites = kit.of("ion")
local sprite, glow, shadow, variations, scatter = sprites.sprite, sprites.glow, sprites.shadow, kit.variations, kit.scatter

local look = {}

local AZURE = {0.35, 0.68, 1.00}

-- Where the sand melted: 0 to 1 (ion-ground.lua). Craters and splinters gather there.
local MELTED = "duo_stars_ion_melted"
look.MELTED = MELTED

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

-- The looks of a thing whose light alone moves: a still body, a row of 16 arcs each.
local function crackling(name, count, size, speed)
  return variations(count, function(i)
    local still = {x = i * size, repeat_count = 16, animation_speed = speed}
    return {layers = {
      shadow("entity", name .. "-shadow", size, size, still),
      sprite("entity", name, size, size, still),
      glow("entity", name .. "-glow", size, size, {y = i * size, frame_count = 16, line_length = 16, animation_speed = speed}),
    }}
  end)
end

local function shines(intensity, size, shift)
  return {{count = 1, period = 0, light = {intensity = intensity, size = size, shift = shift, color = AZURE}}}
end

---------------------------------------------------------------- what is heard
-- Made by tools/make-sounds.py, soft as the Maglev; no sound when a machine stops.
local function heard(name, volume) return {filename = "__duo-stars__/sound/ion/" .. name .. ".ogg", volume = volume} end

--- working_sound of a machine: "coil" or "dynamo".
function look.at_work(name)
  return {
    sound = heard(name, 0.5), fade_in_ticks = 30, fade_out_ticks = 60, max_sounds_per_prototype = 2,
    audible_distance_modifier = 0.6,
  }
end

local function murmur(names, pause)
  local sounds = {}
  for index, name in ipairs(names) do sounds[index] = heard(name, 0.45) end
  return {
    sound = {variations = sounds}, radius = 12, min_entity_count = 1, max_entity_count = 4, entity_to_sound_ratio = 0.5,
    average_pause_seconds = pause,
  }
end

---------------------------------------------------------------- what stands there
-- Fields of a simple-entity each.

--- The common rock, a slate that the lightning went through: the first one mined opens the coil.
function look.rock()
  return {
    icons = icon("ion-rock"), pictures = pictures("rock", 3, 256, 192),
    collision_box = {{-0.85, -0.55}, {0.85, 0.65}}, selection_box = {{-1.3, -1.4}, {1.3, 1.0}},
    map_color = {0.30, 0.42, 0.66},
    autoplace = {probability_expression = scatter(0.0012, 0.006, 7510, 45), order = "a[duo-stars]-f"},
  }
end

--- A bowl of glass. Lightning prefers it to any machine within 16 tiles
--- (ion-storm.lua), so they stand close together, and one always waits beside the
--- landing site.
function look.crater()
  return {
    icons = icon("ion-crater"), pictures = pictures("crater", 3, 512, 512),
    collision_box = {{-1.95, -1.65}, {1.95, 1.75}}, selection_box = {{-3.2, -3.2}, {3.2, 3.2}},
    map_color = {0.45, 0.80, 1.00}, render_layer = "lower-object",
    resistances = {{type = "electric", percent = 100}},
    autoplace = {
      probability_expression = "(distance > 13) * (0.0016 + 0.004 * " .. MELTED .. ") + 1000 * (abs(x - 18.5) < 0.6) * (abs(y - 3.5) < 0.6)",
      order = "a[duo-stars]-a",
    },
    stateless_visualisation = shines(0.6, 12, {0, 0}),
  }
end

--- Sand that climbed the bolt and set; its branches still crackle.
function look.tree()
  return {
    icons = icon("ion-tree"), animations = crackling("tree", 3, 320, 0.22), random_animation_offset = true,
    collision_box = {{-0.55, -0.05}, {0.55, 0.95}}, selection_box = {{-1.6, -2.0}, {1.6, 1.4}},
    map_color = {0.55, 0.78, 0.95},
    autoplace = {probability_expression = scatter(0.0016, 0.011, 7511, 42), order = "a[duo-stars]-b"},
    stateless_visualisation = shines(0.4, 8, {0, -0.3}),
    ambient_sounds = murmur({"crackle-1", "crackle-2", "crackle-3"}, 8),
  }
end

--- Two horns of rock and the arc between them, that never stops.
function look.arch()
  return {
    icons = icon("ion-arch"), animations = crackling("arch", 2, 320, 0.3), random_animation_offset = true,
    collision_box = {{-1.45, -0.1}, {1.45, 0.6}}, selection_box = {{-1.75, -1.75}, {1.75, 0.95}},
    map_color = {0.60, 0.85, 1.00},
    autoplace = {probability_expression = "(distance > 9) * (" .. scatter(0.0006, 0.004, 7512, 55) .. ")", order = "a[duo-stars]-c"},
    stateless_visualisation = shines(0.55, 9, {0, -1}),
    ambient_sounds = murmur({"crackle-1", "crackle-2", "crackle-3"}, 6),
  }
end

--- A ball of lightning over its nest of glass.
function look.orb()
  return {
    icons = icon("ion-orb"), animations = crackling("orb", 2, 256, 0.25), random_animation_offset = true,
    collision_box = {{-0.75, -0.45}, {0.75, 0.75}}, selection_box = {{-1.15, -1.45}, {1.15, 1.15}},
    map_color = {0.50, 0.80, 1.00},
    autoplace = {probability_expression = "(distance > 9) * (" .. scatter(0.0004, 0.0035, 7513, 50) .. ")", order = "a[duo-stars]-d"},
    stateless_visualisation = shines(0.65, 11, {0, -0.5}),
    ambient_sounds = murmur({"hover-1", "hover-2"}, 7),
  }
end

---------------------------------------------------------------- what lies there
-- Fields of an optimized-decorative each.

function look.pebbles()
  return {
    pictures = pictures("pebble", 6, 96, 96),
    autoplace = {probability_expression = scatter(0.008, 0.06, 7514, 28), order = "a[duo-stars]-g"},
  }
end

--- Splinters of glass, where the sand melted.
function look.splinters()
  return {
    pictures = pictures("splinter", 6, 96, 96),
    autoplace = {probability_expression = "0.003 + 0.10 * " .. MELTED .. " * max(0, " .. scatter(-0.1, 1.4, 7515, 14) .. ")", order = "a[duo-stars]-h"},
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

--- What a bolt drew in the sand, ten tiles wide.
function look.figures()
  return flat("figure", 6, 640, 2.5, "0.0022 * (1 - " .. MELTED .. ")", "a[duo-stars]-i")
end

--- Burnt sand with beads of glass.
function look.scorches()
  return flat("scorch", 4, 384, 1.8, "0.0024 * (1 - " .. MELTED .. ")", "a[duo-stars]-j")
end

---------------------------------------------------------------- the storm

--- Fields of the explosion drawn in a crater that the lightning struck.
function look.strike()
  return {
    icons = icon("ion-crater"), height = 0, render_layer = "object",
    light = {intensity = 1, size = 40, color = AZURE}, light_intensity_factor_initial = 1, light_intensity_factor_final = 0,
    animations = {glow("entity", "crater-strike", 256, 256, {scale = 1, frame_count = 24, line_length = 6, animation_speed = 0.2})},
  }
end

--- Fields of the explosion that is a far flash in the clouds: a wide light that
--- rises and dies, and a rumble now and then.
function look.flash()
  return {
    icons = icon("ion-rock"), height = 0,
    light = {intensity = 0.35, size = 130, color = {0.50, 0.66, 1.00}},
    light_intensity_factor_initial = 0.4, light_intensity_factor_final = 0,
    light_intensity_peak_start_progress = 0.25, light_intensity_peak_end_progress = 0.35,
    sound = {variations = {heard("thunder-1", 0.35), heard("thunder-2", 0.35), heard("thunder-3", 0.35)},
      aggregation = {max_count = 1, remove = true}, audible_distance_modifier = 4},
    animations = {{filename = "__core__/graphics/empty.png", width = 1, height = 1, frame_count = 1, repeat_count = 36, animation_speed = 0.5}},
  }
end

---------------------------------------------------------------- deposits, ground, sky, pipe

local ORES = {
  ["duo-stars-ion-debris"] = {"debris", {0.50, 0.48, 0.50}},
  ["duo-stars-ion-crystal"] = {"crystal", {0.30, 0.80, 1.00}, {3.2, 0.3, 0.7}},
  ["duo-stars-silver-ore"] = {"silver", {0.84, 0.86, 0.94}},
}
look.ORES = ORES

function look.ore(name) return kit.ore(sprites, ORES[name][1], ORES[name][2], ORES[name][3]) end

--- The four grounds: {like, map_color, shines} (look-kit.lua).
look.GROUND = {
  sand = {like = "fulgoran-sand", map_color = {50, 60, 96}, shines = true},
  drift = {like = "fulgoran-dunes", map_color = {70, 78, 112}},
  slate = {like = "fulgoran-rock", map_color = {36, 39, 56}},
  glass = {like = "fulgoran-dust", map_color = {24, 66, 122}, shines = true},
}

function look.sky() return kit.sky("ion", {0.11, 0.14, 0.30}, {0.06, 0.07, 0.19}) end

function look.pipe() return kit.pipe(sprites, "plasma-pipe") end

--- Smokes and effect of a planet: dust that the wind drives, and sparks in it.
function look.driven_dust()
  return kit.in_the_air({
    {name = "duo-stars-ion-dust", color = {0.34, 0.38, 0.56}, count = 1, scale = {0.8, 1.1}, speed = {0.085, 0.012}},
    {name = "duo-stars-ion-spark", color = {0.35, 0.70, 1.00}, count = 1, scale = {0.7, 0.4}, speed = {0.060, -0.022}, glows = true},
  })
end

return look
