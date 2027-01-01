-- Lumen, the moon of light. A pale ground of crystalline dust, glowing light
-- crystals everywhere, titanium, coal and regolith. Everything to leave again
-- is found on site:
--   regolith smelts into iron. The Prism refracts light crystals into red,
--   green and blue light, and every step asks for one colour: red for the ores
--   (regolith, titanium), green for the circuits, blue for the processors. The
--   three together make the white light of the matrices and the fuel.
--   The puzzle is their balance: crystals give mostly red, and the colour
--   wheel turns a surplus into the next colour, at a small loss.
--   Titanium leaves the moon raw: Nauvis refines it (prototypes/titanium.lua).
--   The Lumen silo launches a 10-part rocket in a pillar of light.
-- The recipes of the first Lumen (flux, titanium plates made on the spot) are
-- kept for the players who already lived there: lib/lumen-legacy.lua.

local resources = require("lib.resources")
local graphics = require("lib.graphics")
local economy = require("lib.satellite-economy")
local silo_look = require("prototypes.satellite-economy.silo-look")
local look = require("prototypes.satellite-economy.lumen-look")
local legacy = require("lib.lumen-legacy")

local LUMEN, ID = "duo-stars-lumen", 1
local REFRACTION = "duo-stars-refraction"

data:extend({
  {type = "recipe-category", name = REFRACTION},
  {type = "item-subgroup", name = LUMEN .. "-products", group = "duo-stars-satellites", order = "a1"},
  {type = "item-subgroup", name = LUMEN .. "-buildings", group = "duo-stars-satellites", order = "a2"},
})

---------------------------------------------------------------- ground
-- A dark violet rock, cracked, where light runs in the cracks. The behaviour of
-- the tiles (sounds, speed, decoratives) is that of Aquilo's snow.
local GROUND = {flat = "snow-flat", crests = "snow-crests", lumpy = "snow-lumpy", patchy = "snow-patchy"}
local tiles = look.tiles()
for kind, source in pairs(GROUND) do
  local tile = table.deepcopy(data.raw.tile[source])
  tile.name = "duo-stars-lumen-dust-" .. kind
  tile.tint = nil
  tile.variants = tiles[tile.name].variants
  tile.map_color = tiles[tile.name].map_color
  tile.thawed_variant = nil
  tile.frozen_variant = nil
  tile.sprite_usage_surface = nil
  tile.subgroup = nil
  tile.factoriopedia_alternative = nil
  data:extend({tile})
end

-- Copies the fields of a look onto a prototype.
local function dress(prototype, fields)
  prototype.icon = nil
  for key, value in pairs(fields) do prototype[key] = value end
  return prototype
end

---------------------------------------------------------------- ores
resources.ore{
  name = "duo-stars-regolith",
  planet = LUMEN,
  tint = {r = 0.62, g = 0.58, b = 0.66, a = 1},
  map_color = {0.45, 0.42, 0.50},
  starting = true,
  base_density = 10,
  spots_per_km2 = 6,
}
resources.ore{
  name = "duo-stars-light-crystal",
  planet = LUMEN,
  glow = true,
  tint = {r = 1.0, g = 0.88, b = 0.55, a = 1},
  map_color = {1.0, 0.86, 0.45},
  starting = true,
  base_density = 6,
  spots_per_km2 = 5,
}
-- Coal from Nauvis, for the photonic processors and the first fires.
resources.add_to_planet(LUMEN, "coal", true)

economy.exclusive(data.raw.item["duo-stars-regolith"], LUMEN)
economy.exclusive(data.raw.item["duo-stars-light-crystal"], LUMEN)
economy.exclusive(data.raw.item["duo-stars-titanium-ore"], LUMEN)
data.raw.item["duo-stars-light-crystal"].fuel_categories = {"chemical"}
data.raw.item["duo-stars-light-crystal"].fuel_value = "2MJ"

---------------------------------------------------------------- crystal clusters
-- Big glowing clusters in four colours, mined by hand for the first crystals and
-- stone. Each colour has its own regions. The gold one keeps the first name.
local function cluster_name(color)
  return "duo-stars-light-crystal-cluster" .. (color == "gold" and "" or "-" .. color)
end
local cluster_names = {}
for _, color in ipairs(look.CLUSTERS) do
  local cluster = dress(table.deepcopy(data.raw["simple-entity"]["huge-rock"]), look.cluster(color))
  cluster.name = cluster_name(color)
  cluster.lower_pictures = nil
  cluster.created_effect = nil
  cluster.factoriopedia_simulation = nil
  cluster.minable = {
    mining_particle = "stone-particle",
    mining_time = 1.5,
    results = {
      {type = "item", name = "duo-stars-light-crystal", amount_min = 6, amount_max = 12},
      {type = "item", name = "stone", amount_min = 4, amount_max = 8},
    },
  }
  table.insert(cluster_names, cluster.name)
  data:extend({cluster})
end

-- Lumen's own rocks and pebbles, and what lies flat: shards and veins of light.
local rock = dress(table.deepcopy(data.raw["simple-entity"]["big-rock"]), look.rock())
rock.name = "duo-stars-lumen-rock"
rock.lower_pictures = nil
rock.factoriopedia_simulation = nil
data:extend({rock})

local function decorative(name, icon, fields)
  local prototype = dress(table.deepcopy(data.raw["optimized-decorative"]["small-rock"]), fields)
  prototype.name = name
  prototype.icons = look.icon(icon)
  prototype.trigger_effect = nil
  prototype.walking_sound = nil
  data:extend({prototype})
end
decorative("duo-stars-light-crystal-shards", "light-crystal-cluster-gold", look.shards())
decorative("duo-stars-lumen-pebbles", "lumen-rock", look.pebbles())
for _, color in ipairs(look.VEINS) do
  decorative("duo-stars-lumen-vein-" .. color, "light-crystal-cluster-gold", look.veins(color))
end
for _, name in pairs({"duo-stars-regolith", "duo-stars-light-crystal", "duo-stars-titanium-ore"}) do
  dress(data.raw.resource[name], look.ore(name))
end
data.raw.planet[LUMEN].surface_render_parameters = look.surface_render_parameters()

---------------------------------------------------------------- items
local products = LUMEN .. "-products"
economy.item("duo-stars-light-flux", LUMEN, products, "c", {fuel_categories = {"chemical"}, fuel_value = "2MJ"})
economy.item("duo-stars-photonic-fuel", LUMEN, products, "d", {fuel_categories = {"chemical"}, fuel_value = "20MJ",
  fuel_acceleration_multiplier = 1.8, fuel_top_speed_multiplier = 1.15, stack_size = 50})
economy.item("duo-stars-photonic-processor", LUMEN, products, "e")
economy.item("duo-stars-photonic-matrix", LUMEN, products, "f", {stack_size = 50})

-- The titanium sorted out of the ore: the only metal that leaves Lumen, as light
-- as the plate it becomes (1 kg, lib/satellite.lua).
data:extend({{
  type = "item", name = "duo-stars-raw-titanium", icons = graphics.icon("duo-stars-raw-titanium"),
  subgroup = "raw-material", order = "z[duo-stars]-s1-a", stack_size = 100, weight = 1000,
}})

---------------------------------------------------------------- light
-- Light is a fluid that glows in the pipes. It fades in a barrel: it never
-- leaves Lumen.
local RED, GREEN, BLUE, WHITE = "duo-stars-light-red", "duo-stars-light-green", "duo-stars-light-blue", "duo-stars-light-white"
for index, color in ipairs(look.LIGHTS) do
  local name = "duo-stars-light-" .. color
  data:extend({{
    type = "fluid", name = name, icons = graphics.icon(name), subgroup = "fluid",
    order = "z[duo-stars]-z[light]-" .. index, default_temperature = 15, auto_barrel = false,
    base_color = look.LIGHT_COLORS[color], flow_color = look.LIGHT_COLORS[color], draw_as_glow = true,
  }})
end

-- The spires of the Prism that shine for a recipe: lights(RED, BLUE).
local function lights(...)
  local colors = {}
  for _, name in pairs({...}) do table.insert(colors, (string.gsub(name, "^duo%-stars%-light%-", ""))) end
  return look.lights(table.unpack(colors))
end

---------------------------------------------------------------- buildings
-- Three colours in, three colours out, one tile between two ports.
local function port(kind, position, direction)
  return {
    production_type = kind, volume = kind == "input" and 1000 or 200, pipe_covers = pipecoverspictures(),
    pipe_connections = {{flow_direction = kind, direction = defines.direction[direction], position = position}},
  }
end

economy.building{
  name = "duo-stars-prism",
  satellite = LUMEN,
  id = ID,
  size = 3,
  categories = {REFRACTION},
  energy_source = {
    type = "burner",
    fuel_categories = {"chemical"},
    effectivity = 1,
    fuel_inventory_size = 1,
    emissions_per_minute = {pollution = 2},
    light_flicker = {color = {0, 0, 0}, minimum_intensity = 0, maximum_intensity = 0}, -- its spires light the ground
  },
  icons = look.icon("lumen-prism"),
  graphics_set = look.prism_graphics_set(),
  order = "a",
  fluid_boxes = {
    port("input", {-1, -1}, "north"), port("input", {1, -1}, "north"), port("input", {-1, 0}, "west"),
    port("output", {-1, 1}, "south"), port("output", {1, 1}, "south"), port("output", {1, 0}, "east"),
  },
  -- A tank and a wire start the colour wheel on a surplus only.
  wired = true,
}

economy.generator{
  name = "duo-stars-flux-lantern",
  satellite = LUMEN,
  id = ID,
  size = 2,
  power = "1MW",
  icons = look.icon("lumen-lantern"),
  look = look.lantern(),
  light = look.lantern().light,
  order = "b",
}

-- The pipe of glass: the same as an iron pipe, but the light shines all along.
-- Common pipes carry light too.
local function light_pipe(kind, name, fields, range)
  local pipe = dress(table.deepcopy(data.raw[kind][kind]), fields)
  pipe.name = name
  pipe.icons = look.icon(string.gsub(name, "^duo%-stars%-", ""))
  pipe.minable = {mining_time = 0.1, result = name}
  pipe.placeable_by = nil
  pipe.next_upgrade = nil
  pipe.factoriopedia_simulation = nil
  pipe.surface_conditions = nil
  for _, connection in pairs(pipe.fluid_box.pipe_connections) do
    if connection.connection_type == "underground" then
      connection.max_underground_distance = range
      connection.connection_category = {"duo-stars-light-underground"}
    end
  end
  data:extend({pipe})
  economy.item(name, LUMEN, LUMEN .. "-buildings", kind == "pipe" and "c" or "d", {
    place_result = name, stack_size = kind == "pipe" and 100 or 50, icons = pipe.icons,
  })
end
local windows = look.pipe_windows()
light_pipe("pipe", "duo-stars-light-pipe", {pictures = look.pipe_pictures(),
  horizontal_window_bounding_box = windows.horizontal, vertical_window_bounding_box = windows.vertical})
light_pipe("pipe-to-ground", "duo-stars-light-pipe-to-ground", {pictures = look.pipe_to_ground_pictures()}, 50)

---------------------------------------------------------------- recipes
local function on_lumen(params)
  params.id = ID
  return economy.recipe(params)
end

-- An icon with another one in its bottom-right corner.
local function corner(main, name)
  local icons = type(main) == "string" and graphics.icon(main) or graphics.base_icons(main)
  table.insert(icons, {icon = graphics.path("icons/" .. name .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}})
  return icons
end

on_lumen{name = "duo-stars-regolith-smelting", category = "smelting", time = 3.2,
  ingredients = {{"duo-stars-regolith", 1}}, results = {{"iron-plate", 1}},
  icons = graphics.icon("duo-stars-regolith"), subgroup = products, order = "a"}
-- Flux: the fuel of the first minutes.
on_lumen{name = "duo-stars-light-flux", category = REFRACTION, time = 2, tint = lights(WHITE),
  ingredients = {{"duo-stars-light-crystal", 1}}, amount = 2}

-- The colours. The wheel takes no productivity: it would make light from nothing.
local light = LUMEN .. "-light"
data:extend({{type = "item-subgroup", name = light, group = "duo-stars-satellites", order = "a0"}})
local function fluid(name, amount) return {name, amount, type = "fluid"} end

on_lumen{name = "duo-stars-light-refraction", category = REFRACTION, time = 2, tint = lights(RED, GREEN, BLUE),
  ingredients = {{"duo-stars-light-crystal", 2}},
  results = {fluid(RED, 30), fluid(GREEN, 20), fluid(BLUE, 10)},
  icons = graphics.icon("duo-stars-light-crystal"), subgroup = light, order = "a"}
for index, turn in ipairs({{RED, 20, GREEN, 10}, {GREEN, 20, BLUE, 10}, {BLUE, 10, RED, 30}}) do
  local from, to = turn[1], turn[3]
  on_lumen{name = to .. "-from-" .. string.gsub(from, "^duo%-stars%-light%-", ""), category = REFRACTION, time = 1,
    tint = lights(from, to), allow_productivity = false,
    ingredients = {fluid(from, turn[2])}, results = {fluid(to, turn[4])},
    icons = corner(from, to), subgroup = light, order = "b" .. index}
end
on_lumen{name = "duo-stars-light-recombination", category = REFRACTION, time = 1, tint = lights(WHITE),
  ingredients = {fluid(RED, 10), fluid(GREEN, 10), fluid(BLUE, 10)}, results = {fluid(WHITE, 30)},
  icons = graphics.icon(WHITE), subgroup = light, order = "c"}

-- Red: the ores.
on_lumen{name = "duo-stars-red-regolith-refining", category = REFRACTION, time = 4, tint = lights(RED),
  ingredients = {{"duo-stars-regolith", 6}, fluid(RED, 10)},
  results = {{"iron-plate", 3}, {"copper-plate", 2}, {"stone", 1}},
  icons = corner("duo-stars-regolith", RED), subgroup = products, order = "b"}
on_lumen{name = "duo-stars-titanium-sorting", category = REFRACTION, time = 4, tint = lights(RED),
  ingredients = {{"duo-stars-titanium-ore", 4}, fluid(RED, 20)},
  results = {{"duo-stars-raw-titanium", 2}, {"duo-stars-regolith", 1}},
  icons = corner("duo-stars-raw-titanium", RED), subgroup = products, order = "b1"}
-- Green: the circuits. Blue: the processors.
on_lumen{name = "duo-stars-green-electronic-circuit", category = REFRACTION, time = 2, tint = lights(GREEN),
  ingredients = {{"iron-plate", 1}, {"copper-cable", 3}, fluid(GREEN, 10)},
  results = {{"electronic-circuit", 2}},
  icons = corner(data.raw.item["electronic-circuit"], GREEN), subgroup = products, order = "b2"}
on_lumen{name = "duo-stars-blue-photonic-processor", category = REFRACTION, time = 6, tint = lights(BLUE),
  ingredients = {{"electronic-circuit", 2}, {"coal", 1}, fluid(BLUE, 20)},
  results = {{"duo-stars-photonic-processor", 1}},
  icons = corner("duo-stars-photonic-processor", BLUE), subgroup = products, order = "e"}
-- White: the matrices and the fuel of the rocket.
on_lumen{name = "duo-stars-white-photonic-matrix", category = REFRACTION, time = 10, tint = lights(WHITE),
  ingredients = {{"duo-stars-photonic-processor", 2}, {"duo-stars-raw-titanium", 2}, fluid(WHITE, 30)},
  results = {{"duo-stars-photonic-matrix", 1}},
  icons = corner("duo-stars-photonic-matrix", WHITE), subgroup = products, order = "f"}
on_lumen{name = "duo-stars-white-photonic-fuel", category = REFRACTION, time = 4, tint = lights(WHITE),
  ingredients = {{"coal", 1}, fluid(WHITE, 30)},
  results = {{"duo-stars-photonic-fuel", 1}},
  icons = corner("duo-stars-photonic-fuel", WHITE), subgroup = products, order = "d"}
-- The survey pack is made with Lumen's own processors.
on_lumen{name = "duo-stars-lumen-survey-data", time = 10, allow_productivity = false,
  ingredients = {{"duo-stars-raw-titanium", 2}, {"duo-stars-photonic-processor", 1}},
  results = {{LUMEN .. "-data", 1}},
  icons = corner(LUMEN .. "-data", "duo-stars-raw-titanium"), subgroup = "science-pack", order = "z[duo-stars]-1"}

-- Buildings, crafted by hand from what lies around.
on_lumen{name = "duo-stars-prism", time = 5,
  ingredients = {{"iron-plate", 15}, {"iron-gear-wheel", 5}, {"stone-brick", 10}, {"duo-stars-light-crystal", 10}}}
on_lumen{name = "duo-stars-flux-lantern", time = 5,
  ingredients = {{"iron-plate", 10}, {"iron-gear-wheel", 4}, {"stone-brick", 10}, {"duo-stars-light-crystal", 8}}}

on_lumen{name = "duo-stars-light-pipe", time = 0.5, amount = 2, allow_productivity = false,
  ingredients = {{"iron-plate", 1}, {"duo-stars-light-crystal", 1}}}
on_lumen{name = "duo-stars-light-pipe-to-ground", time = 0.5, amount = 2, allow_productivity = false,
  ingredients = {{"duo-stars-light-pipe", 10}, {"iron-plate", 5}}}

-- The silo of each Lumen: `titanium` is the metal it is made of.
local function lumen_silo(name, titanium)
  local silo, part = economy.silo{
    name = name,
    icon = LUMEN .. "-silo",
    satellite = LUMEN,
    id = ID,
    parts = 10,
    part_recipe = {time = 3, ingredients = {
      {"duo-stars-photonic-matrix", 1}, {titanium, 2}, {"duo-stars-photonic-fuel", 1}}},
    look = silo_look.lumen,
  }
  on_lumen{name = silo, time = 20,
    ingredients = {{"steel-plate", 100}, {titanium, 100}, {"stone-brick", 150},
      {"duo-stars-photonic-matrix", 30}, {"electronic-circuit", 50}}}
  return silo, part
end
local silo, part = lumen_silo("duo-stars-lumen-raw-silo", "duo-stars-raw-titanium")

-- Known on landing: iron from regolith. The rest comes as the players go.
economy.unlock(LUMEN, {"duo-stars-regolith-smelting"})
economy.stages(LUMEN, {
  {key = "refining", trigger = {type = "mine-entity", entities = cluster_names},
    recipes = {"duo-stars-prism", "duo-stars-light-flux", "duo-stars-light-refraction", "duo-stars-red-regolith-refining",
      "duo-stars-light-pipe", "duo-stars-light-pipe-to-ground"}},
  {key = "power", trigger = {type = "craft-item", item = "duo-stars-prism"},
    recipes = {"duo-stars-light-green-from-red", "duo-stars-light-blue-from-green", "duo-stars-light-red-from-blue",
      "duo-stars-flux-lantern", "duo-stars-green-electronic-circuit"}},
  {key = "processors", trigger = {type = "build-entity", entity = "duo-stars-flux-lantern"},
    recipes = {"duo-stars-titanium-sorting", "duo-stars-blue-photonic-processor", "duo-stars-light-recombination",
      "duo-stars-white-photonic-fuel"}},
  {key = "rocket", trigger = {type = "craft-item", item = "duo-stars-photonic-processor", count = 10},
    recipes = {"duo-stars-white-photonic-matrix", silo, part}},
}, "duo-stars-lumen-survey-data")

---------------------------------------------------------------- the first Lumen
-- Recipes of before 0.23.0, for the players who already lived there.
on_lumen{name = "duo-stars-regolith-refining", category = REFRACTION, time = 4, tint = lights(WHITE),
  ingredients = {{"duo-stars-regolith", 6}, {"duo-stars-light-flux", 1}},
  results = {{"iron-plate", 3}, {"copper-plate", 2}, {"stone", 1}},
  icons = corner("duo-stars-regolith", "duo-stars-light-flux"), subgroup = products, order = "z1"}
on_lumen{name = "duo-stars-lumen-electronic-circuit", category = REFRACTION, time = 2, tint = lights(WHITE),
  ingredients = {{"iron-plate", 1}, {"copper-cable", 3}, {"duo-stars-light-flux", 1}},
  results = {{"electronic-circuit", 2}},
  icons = corner(data.raw.item["electronic-circuit"], "duo-stars-light-flux"), subgroup = products, order = "z2"}
on_lumen{name = "duo-stars-photonic-processor", category = REFRACTION, time = 6, tint = lights(WHITE),
  ingredients = {{"electronic-circuit", 2}, {"duo-stars-light-flux", 2}, {"coal", 1}}}
on_lumen{name = "duo-stars-photonic-matrix", category = REFRACTION, time = 10, tint = lights(WHITE),
  ingredients = {{"duo-stars-photonic-processor", 2}, {"duo-stars-titanium-plate", 2}, {"duo-stars-light-flux", 4}}}
on_lumen{name = "duo-stars-photonic-fuel", category = REFRACTION, time = 4, tint = lights(WHITE),
  ingredients = {{"duo-stars-light-flux", 3}, {"coal", 1}}}
local old_silo = lumen_silo(LUMEN .. "-silo", "duo-stars-titanium-plate")
data.raw.recipe[LUMEN .. "-data"].ingredients = {
  {type = "item", name = "duo-stars-titanium-plate", amount = 2},
  {type = "item", name = "duo-stars-photonic-processor", amount = 1},
}
-- No research gives them any more, and the Factoriopedia does not show them.
local discovery = data.raw.technology[LUMEN .. "-discovery"]
for index = #discovery.effects, 1, -1 do
  local effect = discovery.effects[index]
  if effect.type == "unlock-recipe" and legacy.replaced[effect.recipe] then table.remove(discovery.effects, index) end
end
for name in pairs(legacy.replaced) do data.raw.recipe[name].hidden_in_factoriopedia = true end
data.raw.item[old_silo].hidden_in_factoriopedia = true
data.raw["rocket-silo"][old_silo].hidden_in_factoriopedia = true
