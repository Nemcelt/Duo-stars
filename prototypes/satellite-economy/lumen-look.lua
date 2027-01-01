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
local kit = require("prototypes.satellite-economy.look-kit")
local sprites = kit.of("lumen")
local sprite, glow, shadow, variations, scatter = sprites.sprite, sprites.glow, sprites.shadow, kit.variations, kit.scatter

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

--- {pipe, ground}: fields of the pipe and of its way underground.
function look.pipe() return kit.pipe(sprites, "light-pipe") end

---------------------------------------------------------------- crystals and rocks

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
  -- Brighter than uranium: the crystals are the first light of the night.
  return kit.ore(sprites, key, ore.map_color, ore.glow and {3.6, 0.5, 0.85})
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

--- Violet fog, pink dusk, and nights dark enough for the lights.
function look.sky() return kit.sky("lumen", {0.20, 0.10, 0.30}, {0.08, 0.14, 0.24}) end

return look
