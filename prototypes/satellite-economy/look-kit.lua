-- What the looks of the moons share (lumen-look.lua, cendre-look.lua...): sprites
-- of graphics/entity/<moon> and graphics/terrain/<moon>, scattering, deposits,
-- the pipe of glass and the sky. Pieces of prototypes only.
--
-- Every light is an additive sprite over a dark body, plus a light of the game
-- for the ground around.

local graphics = require("lib.graphics")

local kit = {}

--- The sprites of a moon: {sprite, glow, shadow}, each (folder, name, width, height, more).
function kit.of(moon)
  local sprites = {}
  function sprites.sprite(folder, name, width, height, more)
    local result = {
      filename = graphics.path(folder .. "/" .. moon .. "/" .. name .. ".png"), width = width, height = height, scale = 0.5,
    }
    for key, value in pairs(more or {}) do result[key] = value end
    return result
  end
  function sprites.glow(...)
    local result = sprites.sprite(...)
    result.draw_as_glow, result.blend_mode = true, "additive"
    return result
  end
  function sprites.shadow(...)
    local result = sprites.sprite(...)
    result.draw_as_shadow = true
    return result
  end
  return sprites
end

--- Copies the fields of a look onto a prototype.
function kit.dress(prototype, fields)
  prototype.icon = nil
  for key, value in pairs(fields) do prototype[key] = value end
  return prototype
end

function kit.variations(count, make)
  local result = {}
  for index = 1, count do result[index] = make(index - 1) end
  return result
end

--- A sparse scatter, denser in some regions. Every kind needs a noise (`seed`) of its
--- own: with one expression for all, the game placed the first only.
function kit.scatter(base, peak, seed, scale)
  return string.format(
    "%g + %g * max(0, multioctave_noise{x = x, y = y, persistence = 0.5, seed0 = map_seed, seed1 = %d, octaves = 2, input_scale = 1/%d})",
    base, peak, seed, scale)
end

--- The sheets of a deposit: fields of a resource. glow: {darkness_multiplier, min_alpha, max_alpha},
--- when it shines (sheet ore-<key>-glow).
function kit.ore(sprites, key, map_color, glow)
  local frames = {frame_count = 8, variation_count = 8, priority = "extra-high"}
  local result = {
    stages = {sheet = sprites.sprite("entity", "ore-" .. key, 128, 128, frames)},
    map_color = table.deepcopy(map_color),
  }
  if glow then
    result.stages_effect = {sheet = sprites.sprite("entity", "ore-" .. key .. "-glow", 128, 128, frames)}
    result.stages_effect.sheet.blend_mode = "additive"
    result.stages_effect.sheet.flags = {"light"}
    result.effect_animation_period, result.effect_animation_period_deviation = 5, 1
    result.effect_darkness_multiplier = glow[1]
    result.min_effect_alpha, result.max_effect_alpha = glow[2], glow[3]
  end
  return result
end

---------------------------------------------------------------- the pipe of glass

-- Frames of <name>.png, as in tools/models/moon_pipe.py.
local PIPE_KINDS = {
  "straight_horizontal_window", "straight_horizontal", "straight_vertical", "straight_vertical_window",
  "straight_vertical_single", "corner_up_right", "corner_up_left", "corner_down_right", "corner_down_left",
  "t_up", "t_down", "t_right", "t_left", "cross", "ending_up", "ending_down", "ending_right", "ending_left",
}
local PIPE_WIDTH, PIPE_HEIGHT, PIPE_SHIFT = 144, 128, {0.203125, -0.203125}

--- {pipe, ground}: fields of a pipe and of a pipe to ground, with the fluid
--- textures and the connection icons of the base game.
function kit.pipe(sprites, name)
  local function piece(file, index, columns)
    return sprites.sprite("entity", file, PIPE_WIDTH, PIPE_HEIGHT, {
      x = index % columns * PIPE_WIDTH, y = math.floor(index / columns) * PIPE_HEIGHT,
      shift = PIPE_SHIFT, priority = "extra-high",
    })
  end
  local pictures, ground = {}, {}
  for key, picture in pairs(data.raw.pipe.pipe.pictures) do
    if string.find(key, "visualization", 1, true) or string.find(key, "flow", 1, true) or key == "fluid_background" then
      pictures[key] = table.deepcopy(picture)
    end
  end
  for index, kind in ipairs(PIPE_KINDS) do pictures[kind] = piece(name, index - 1, 6) end
  for key, size in pairs({horizontal = {96, 22}, vertical = {22, 96}}) do
    pictures[key .. "_window_background"] = sprites.sprite("entity", name .. "-window-" .. string.sub(key, 1, 1), size[1], size[2],
      {shift = {0, -0.25}, priority = "extra-high"})
  end
  for index, direction in ipairs({"north", "east", "south", "west"}) do
    ground[direction] = piece(name .. "-to-ground", index - 1, 4)
  end
  return {
    -- Where the fluid shows. The game opens a window every other tile only: ours is
    -- a tile and a half long, so that the light fills the glass up to the next joint.
    pipe = {pictures = pictures, horizontal_window_bounding_box = {{-0.75, -0.39}, {0.75, -0.11}},
      vertical_window_bounding_box = {{-0.14, -1.0}, {0.14, 0.5}}},
    ground = {pictures = ground},
  }
end

---------------------------------------------------------------- the sky

--- surface_render_parameters of a planet: its fog, and the colour tables
--- graphics/lut/<moon>-{day,dusk,night}.png, with nights dark enough for the lights.
function kit.sky(moon, color1, color2)
  local fog = require("__core__/lualib/surface-render-parameter-effects").default_fog_effect_properties()
  fog.color1, fog.color2 = color1, color2
  local function table_of(name) return graphics.path("lut/" .. moon .. "-" .. name .. ".png") end
  return {
    fog = fog,
    day_night_cycle_color_lookup = {
      {0, table_of("day")}, {0.22, table_of("day")}, {0.35, table_of("dusk")}, {0.47, table_of("night")},
      {0.53, table_of("night")}, {0.66, table_of("dusk")}, {0.8, table_of("day")},
    },
  }
end

return kit
