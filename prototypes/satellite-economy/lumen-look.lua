-- The look of Lumen, the moon of light: pieces of prototypes only, nothing is
-- added to the game here (prototypes/satellite-economy/lumen.lua does it).
-- Sprites made by `python tools/lumen-art.py`, which knows the same frame
-- sizes: change both together.
--
-- Lights: every light is an additive sprite over a dark body, plus a light of
-- the game for the ground around. The four lights of the Prism take the tints
-- of its recipe (crafting_machine_tint: primary red, secondary green, tertiary
-- blue, quaternary white); {0, 0, 0, 0} keeps a light off. The tint is also the
-- colour thrown on the ground, so it carries the colour itself (look.lights).
-- No `effect` on them: "flicker" and "uranium-glow" follow the heat of a burner,
-- and the lights of the Prism, which burns its fuel, stayed off (seen in game).

local graphics = require("lib.graphics")

local look = {}

-- Order of the recipe tints. Same colours as the fluids.
look.LIGHTS = {"red", "green", "blue", "white"}
look.LIGHT_COLORS = {
  red = {1.00, 0.10, 0.14}, green = {0.12, 1.00, 0.30}, blue = {0.12, 0.35, 1.00}, white = {1.00, 0.92, 0.75},
}
-- Crystal clusters. The first one is the colour of the light crystal item.
look.CLUSTERS = {"gold", "rose", "cyan", "violet"}
local CLUSTER_COLORS = {
  gold = {1.00, 0.62, 0.20}, rose = {1.00, 0.25, 0.55}, cyan = {0.20, 0.75, 1.00}, violet = {0.58, 0.28, 1.00},
}
look.VEINS = {"orange", "magenta", "blue"}

local function sprite(folder, name, width, height, more)
  local result = {
    filename = graphics.path(folder .. "/lumen/" .. name .. ".png"), width = width, height = height, scale = 0.5,
  }
  for key, value in pairs(more or {}) do result[key] = value end
  return result
end

local function glow(folder, name, width, height, more)
  local result = sprite(folder, name, width, height, more)
  result.draw_as_glow, result.blend_mode = true, "additive"
  return result
end

local function shadow(folder, name, width, height, more)
  local result = sprite(folder, name, width, height, more)
  result.draw_as_shadow = true
  return result
end

--- An icon of this look: "lumen-prism", "lumen-lantern", "lumen-rock",
--- "light-pipe", "light-pipe-to-ground", "light-crystal-cluster-<colour>".
function look.icon(name)
  return graphics.icon("duo-stars-" .. name)
end

---------------------------------------------------------------- the Prism

--- crafting_machine_tint of a recipe of the Prism: look.lights("red", "blue").
function look.lights(...)
  local on = {}
  for _, name in pairs({...}) do on[name] = true end
  local tint = {}
  for index, key in ipairs({"primary", "secondary", "tertiary", "quaternary"}) do
    local name = look.LIGHTS[index]
    local color = look.LIGHT_COLORS[name]
    tint[key] = on[name] and {color[1], color[2], color[3], 1} or {0, 0, 0, 0}
  end
  return tint
end

--- graphics_set of the Prism (3x3): a spire per colour around a white heart,
--- whose rings turn while it works. Its fluid boxes get the common sockets.
function look.prism_graphics_set()
  local frames = 24
  local lights = {  -- tint, where its light falls, intensity on the ground
    red = {"primary", {-0.9, -0.8}, 0.9}, green = {"secondary", {0, 0.3}, 0.9},
    blue = {"tertiary", {0.9, -0.8}, 0.9}, white = {"quaternary", {0, -0.3}, 0.45},
  }
  local visualisations = {}
  for _, name in ipairs(look.LIGHTS) do
    local light = lights[name]
    table.insert(visualisations, {
      fadeout = true, apply_recipe_tint = light[1],
      animation = glow("entity", "prism-" .. name, 384, 384),
    })
    table.insert(visualisations, {
      fadeout = true, apply_recipe_tint = light[1],
      light = {intensity = light[3], size = 17, shift = light[2], color = look.LIGHT_COLORS[name]},
    })
  end
  return {
    animation = {layers = {
      shadow("entity", "prism-shadow", 320, 256, {shift = {0.5, 0}, repeat_count = frames, animation_speed = 0.2}),
      sprite("entity", "prism", 256, 256, {repeat_count = frames, animation_speed = 0.2}),
      sprite("entity", "prism-rings", 96, 96,
        {shift = {0, -0.5625}, frame_count = frames, line_length = 8, animation_speed = 0.2}),
    }},
    working_visualisations = visualisations,
  }
end

---------------------------------------------------------------- the lantern

--- The flux lantern (2x2): its animation at rest and at work, and its light.
function look.lantern()
  local function layers(lit)
    local result = {
      shadow("entity", "lantern-shadow", 256, 256),
      sprite("entity", "lantern", 256, 256),
    }
    if lit then table.insert(result, glow("entity", "lantern-glow", 256, 256)) end
    return {layers = result}
  end
  return {idle = layers(false), working = layers(true), light = table.deepcopy(look.LIGHT_COLORS.white)}
end

---------------------------------------------------------------- the pipe of light

-- Frames of light-pipe.png, as in tools/models/lumen.py.
local PIPE_KINDS = {
  "straight_horizontal_window", "straight_horizontal", "straight_vertical", "straight_vertical_window",
  "straight_vertical_single", "corner_up_right", "corner_up_left", "corner_down_right", "corner_down_left",
  "t_up", "t_down", "t_right", "t_left", "cross", "ending_up", "ending_down", "ending_right", "ending_left",
}
local PIPE_WIDTH, PIPE_HEIGHT, PIPE_SHIFT = 144, 128, {0.203125, -0.203125}

local function pipe_sprite(name, index, columns)
  return sprite("entity", name, PIPE_WIDTH, PIPE_HEIGHT, {
    x = index % columns * PIPE_WIDTH, y = math.floor(index / columns) * PIPE_HEIGHT,
    shift = PIPE_SHIFT, priority = "extra-high",
  })
end

--- Pictures of a pipe of glass, with the fluid textures and the connection
--- icons of the base game.
function look.pipe_pictures()
  local pictures = {}
  for name, picture in pairs(data.raw.pipe.pipe.pictures) do
    if string.find(name, "visualization", 1, true) or string.find(name, "flow", 1, true)
        or name == "fluid_background" then
      pictures[name] = table.deepcopy(picture)
    end
  end
  for index, kind in ipairs(PIPE_KINDS) do pictures[kind] = pipe_sprite("light-pipe", index - 1, 6) end
  pictures.horizontal_window_background =
    sprite("entity", "light-pipe-window-h", 96, 22, {shift = {0, -0.25}, priority = "extra-high"})
  pictures.vertical_window_background =
    sprite("entity", "light-pipe-window-v", 22, 96, {shift = {0, -0.25}, priority = "extra-high"})
  return pictures
end

--- Where the fluid shows. The game opens a window every other tile only: ours is
--- a tile and a half long, so that the light fills the glass up to the next joint.
function look.pipe_windows()
  return {
    horizontal = {{-0.75, -0.39}, {0.75, -0.11}},
    vertical = {{-0.14, -1.0}, {0.14, 0.5}},
  }
end

--- Pictures of the pipe of light to ground, by direction.
function look.pipe_to_ground_pictures()
  local pictures = {}
  for index, direction in ipairs({"north", "east", "south", "west"}) do
    pictures[direction] = pipe_sprite("light-pipe-to-ground", index - 1, 4)
  end
  return pictures
end

---------------------------------------------------------------- crystals and rocks

local function variations(count, make)
  local result = {}
  for index = 1, count do result[index] = make(index - 1) end
  return result
end

-- A sparse scatter, denser in the regions of this colour. Every kind needs a
-- noise of its own: with one expression for all, the game placed the first only.
local function scatter(base, peak, seed, scale)
  return string.format(
    "%g + %g * max(0, multioctave_noise{x = x, y = y, persistence = 0.5, seed0 = map_seed, seed1 = %d, octaves = 2, input_scale = 1/%d})",
    base, peak, seed, scale)
end

--- A crystal cluster of a colour (look.CLUSTERS): fields of a simple-entity.
--- Its light and the sparks that rise from it need no script.
function look.cluster(color)
  local tint, index = CLUSTER_COLORS[color], 0
  for i, name in ipairs(look.CLUSTERS) do if name == color then index = i end end
  local name, shift = "cluster-" .. color, {0.25, -0.453125}
  return {
    icons = look.icon("light-crystal-cluster-" .. color),
    pictures = variations(3, function(i)
      return {layers = {
        shadow("entity", name .. "-shadow", 256, 256, {x = i * 256, shift = shift}),
        sprite("entity", name, 256, 256, {x = i * 256, shift = shift}),
        glow("entity", name .. "-glow", 256, 256, {x = i * 256, shift = shift}),
      }}
    end),
    collision_box = {{-0.8, -0.5}, {0.8, 0.6}},
    selection_box = {{-1.0, -1.7}, {1.0, 0.9}},
    map_color = tint,
    autoplace = {probability_expression = scatter(0.0006, 0.006, 7100 + index, 70), order = "a[duo-stars]-a" .. index},
    stateless_visualisation = {
      {count = 1, period = 0, light = {intensity = 0.95, size = 15, shift = {0, -0.6}, color = tint}},
      {
        min_count = 3, max_count = 5, period = 260, particle_tick_offset = 61, render_layer = "air-object",
        offset_x = {-0.9, 0.9}, offset_y = {-0.9, 0.2}, offset_z = {0.1, 0.5},
        speed_x = {-0.003, 0.003}, speed_z = {0.004, 0.009},
        fade_in_progress_duration = 0.25, fade_out_progress_duration = 0.4, begin_scale = 0.7, end_scale = 0.3,
        animation = glow("entity", "spark", 32, 32, {frame_count = 1, tint = tint}),
      },
    },
  }
end

--- Small shards, two shapes of each colour: fields of an optimized-decorative.
function look.shards()
  local shift = {0, -0.125}
  return {
    pictures = variations(8, function(i)
      return {layers = {
        sprite("entity", "shards", 96, 96, {x = i * 96, shift = shift}),
        glow("entity", "shards-glow", 96, 96, {x = i * 96, shift = shift}),
      }}
    end),
    autoplace = {probability_expression = "0.012", order = "a[duo-stars]-b"},
  }
end

--- A block of Lumen's own rock, instead of the brown big-rock: fields of a simple-entity.
function look.rock()
  local shift = {0.25, -0.109375}
  return {
    icons = look.icon("lumen-rock"),
    pictures = variations(3, function(i)
      return {layers = {
        shadow("entity", "rocks-shadow", 256, 192, {x = i * 256, shift = shift}),
        sprite("entity", "rocks", 256, 192, {x = i * 256, shift = shift}),
      }}
    end),
    collision_box = {{-0.75, -0.55}, {0.75, 0.75}},
    selection_box = {{-1.2, -1.2}, {1.2, 1.2}},
    map_color = {0.20, 0.18, 0.27},
    autoplace = {probability_expression = scatter(0.0004, 0.004, 7110, 50), order = "a[duo-stars]-c"},
  }
end

--- Pebbles of the same rock, instead of small-rock and tiny-rock: fields of an optimized-decorative.
function look.pebbles()
  local shift = {0.09375, 0}
  return {
    pictures = variations(6, function(i)
      return {layers = {
        shadow("entity", "pebbles-shadow", 96, 96, {x = i * 96, shift = shift}),
        sprite("entity", "pebbles", 96, 96, {x = i * 96, shift = shift}),
      }}
    end),
    autoplace = {probability_expression = scatter(0.008, 0.06, 7111, 30), order = "a[duo-stars]-d"},
  }
end

---------------------------------------------------------------- deposits

local ORES = {
  ["regolith"] = {map_color = {0.60, 0.56, 0.68}},
  ["titanium"] = {map_color = {0.30, 0.50, 0.85}},
  ["light-crystal"] = {map_color = {1.00, 0.72, 0.20}, glow = true},
}

--- A deposit: fields of a resource (stages, map_color, and for the light
--- crystals the glow and its pulse). Takes "regolith", "titanium",
--- "light-crystal", or the name of the resource ("duo-stars-titanium-ore").
function look.ore(name)
  local key = string.gsub(string.gsub(name, "^duo%-stars%-", ""), "%-ore$", "")
  local ore = ORES[key] or error("No deposit of this name on Lumen: " .. tostring(name))
  local frames = {frame_count = 8, variation_count = 8, priority = "extra-high"}
  local result = {
    stages = {sheet = sprite("entity", "ore-" .. key, 128, 128, frames)},
    map_color = table.deepcopy(ore.map_color),
  }
  if ore.glow then
    result.stages_effect = {sheet = sprite("entity", "ore-" .. key .. "-glow", 128, 128, frames)}
    result.stages_effect.sheet.blend_mode = "additive"
    result.stages_effect.sheet.flags = {"light"}
    -- As uranium, but brighter: the crystals are the first light of the night.
    result.effect_animation_period, result.effect_animation_period_deviation = 5, 1
    result.effect_darkness_multiplier = 3.6
    result.min_effect_alpha, result.max_effect_alpha = 0.5, 0.85
  end
  return result
end

---------------------------------------------------------------- ground and sky

--- The four grounds, by tile name: {variants, map_color}. They need no tint.
function look.tiles()
  local transition = data.raw.tile["snow-patchy"].variants.transition
  local tiles = {}
  for kind, color in pairs({flat = {66, 60, 85}, crests = {73, 62, 80}, lumpy = {57, 52, 75}, patchy = {67, 56, 78}}) do
    tiles["duo-stars-lumen-dust-" .. kind] = {
      variants = {
        transition = table.deepcopy(transition),
        material_background = {
          picture = graphics.path("terrain/lumen/ground-" .. kind .. ".png"), count = 4, scale = 0.5,
        },
      },
      map_color = color,
    }
  end
  return tiles
end

--- Glowing cracks of a colour (look.VEINS), ten tiles wide: fields of an optimized-decorative.
function look.veins(color)
  local index = 0
  for i, name in ipairs(look.VEINS) do if name == color then index = i end end
  return {
    pictures = variations(3, function(i) return glow("terrain", "vein-" .. (i * 3 + index), 640, 640) end),
    collision_box = {{-2, -2}, {2, 2}},
    render_layer = "ground-patch",
    autoplace = {probability_expression = scatter(0.0008, 0.008, 7120 + index, 90), order = "a[duo-stars]-e" .. index},
  }
end

--- surface_render_parameters of the planet: violet fog, pink dusk, and nights
--- dark enough for the lights.
function look.surface_render_parameters()
  local fog = require("__core__/lualib/surface-render-parameter-effects").default_fog_effect_properties()
  fog.color1, fog.color2 = {0.20, 0.10, 0.30}, {0.08, 0.14, 0.24}
  local function table_of(name) return graphics.path("lut/lumen-" .. name .. ".png") end
  return {
    fog = fog,
    day_night_cycle_color_lookup = {
      {0, table_of("day")}, {0.22, table_of("day")}, {0.35, table_of("dusk")}, {0.47, table_of("night")},
      {0.53, table_of("night")}, {0.66, table_of("dusk")}, {0.8, table_of("day")},
    },
  }
end

return look
