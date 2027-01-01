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

--- Patches about `size` tiles wide with ragged edges; 0 on average, on every map
--- (one multioctave_noise covered whole maps). Takes the seeds `seed` + 10 to + 30.
function kit.patches(seed, size)
  local sum = {}
  for index, octave in ipairs({{1, 1}, {0.45, 0.4}, {0.3, 0.12}}) do
    sum[index] = string.format("%g * basis_noise{x = x, y = y, seed0 = map_seed, seed1 = %d, input_scale = 1/%g}",
      octave[1], seed + 10 * index, size * octave[2])
  end
  return "(" .. table.concat(sum, " + ") .. ")"
end

---------------------------------------------------------------- ground and scenery

--- A ground of `moon`, graphics/terrain/<moon>/ground-<kind>.png, 16 tiles wide.
--- params: like (the tile it behaves as), map_color, shines (a second picture, ground-<kind>-light),
--- probability (the likeliest of the grounds wins).
function kit.ground(moon, kind, params)
  local tile = table.deepcopy(data.raw.tile[params.like])
  tile.name = "duo-stars-" .. moon .. "-" .. kind
  local function picture(suffix)
    return {picture = graphics.path("terrain/" .. moon .. "/ground-" .. kind .. suffix .. ".png"), count = 1, scale = 0.5}
  end
  tile.variants = {
    transition = table.deepcopy(data.raw.tile["snow-patchy"].variants.transition),
    material_background = picture(""), material_light = params.shines and picture("-light") or nil,
    material_texture_width_in_tiles = 16, material_texture_height_in_tiles = 16,
  }
  tile.map_color = params.map_color
  tile.autoplace = {probability_expression = params.probability}
  for _, field in pairs({"tint", "subgroup", "factoriopedia_alternative", "sprite_usage_surface"}) do tile[field] = nil end
  data:extend({tile})
  return tile
end

--- A thing that stands on the ground and is mined by hand. results: {[item] = {least, most}}.
function kit.stands(name, fields, results, time, like)
  local entity = kit.dress(table.deepcopy(data.raw["simple-entity"][like or "huge-volcanic-rock"]), fields)
  entity.name = name
  if fields.animations then entity.pictures = nil end
  entity.lower_pictures, entity.created_effect, entity.factoriopedia_simulation = nil, nil, nil
  entity.minable = {mining_particle = fields.particle or "stone-particle", mining_time = time, results = {}}
  entity.particle = nil
  for item, amount in pairs(results) do
    table.insert(entity.minable.results, {type = "item", name = item, amount_min = amount[1], amount_max = amount[2]})
  end
  data:extend({entity})
end

--- A thing that lies on the ground, under everything.
function kit.lies(name, fields, icon)
  local decorative = kit.dress(table.deepcopy(data.raw["optimized-decorative"]["small-volcanic-rock"]), fields)
  decorative.name, decorative.icons = name, graphics.icon(icon)
  decorative.trigger_effect, decorative.walking_sound = nil, nil
  data:extend({decorative})
end

--- What floats or falls around a player: {smokes, effect} for a planet.
--- kinds: {{name, color, count, duration, scale = {start, end}, glows, speed = {x, y}, height}...}
function kit.in_the_air(kinds)
  local smokes, effects = {}, {}
  for index, kind in ipairs(kinds) do
    local smoke = table.deepcopy(data.raw["trivial-smoke"]["aquilo-snow-smoke"])
    smoke.name, smoke.color = kind.name, kind.color
    smoke.duration, smoke.fade_in_duration, smoke.fade_away_duration = 480, 90, 150
    smoke.start_scale, smoke.end_scale = kind.scale[1], kind.scale[2]
    if kind.glows then smoke.animation.draw_as_glow = true end
    smokes[index] = smoke
    effects[index] = {
      type = "create-trivial-smoke", smoke_name = kind.name, repeat_count = kind.count,
      speed = kind.speed, initial_height = 0.5, speed_multiplier = 1, speed_multiplier_deviation = 0.5,
      starting_frame = 8, starting_frame_deviation = 8, offset_deviation = {{-96, -48}, {96, 48}},
      speed_from_center = 0.02, speed_from_center_deviation = 0.05,
    }
  end
  return smokes, {type = "direct", action_delivery = {type = "instant", source_effects = effects}}
end

---------------------------------------------------------------- deposits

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
