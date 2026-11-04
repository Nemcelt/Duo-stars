-- Lumen, the moon of light. A pale ground of crystalline dust, glowing light
-- crystals everywhere, titanium, coal and regolith. Everything to leave again
-- is found on site:
--   regolith smelts into iron, and the Prism refines it into iron, copper
--   and stone; light crystals are refracted into light flux, which replaces
--   the oil chain: circuits, photonic processors and matrices, photonic fuel.
--   The Lumen silo launches a 10-part rocket in a pillar of light.

local resources = require("lib.resources")
local graphics = require("lib.graphics")
local economy = require("lib.satellite-economy")
local look = require("prototypes.satellite-economy.silo-look")

local LUMEN, ID = "duo-stars-lumen", 1
local REFRACTION = "duo-stars-refraction"
local LIGHT = {r = 1.0, g = 0.86, b = 0.55}

data:extend({
  {type = "recipe-category", name = REFRACTION},
  {type = "item-subgroup", name = LUMEN .. "-products", group = "duo-stars-satellites", order = "a1"},
  {type = "item-subgroup", name = LUMEN .. "-buildings", group = "duo-stars-satellites", order = "a2"},
})

---------------------------------------------------------------- ground
-- Aquilo's snow, repainted in pearl and gold: a crystalline dust.
local GROUND = {
  {"snow-flat", "duo-stars-lumen-dust-flat", {r = 0.90, g = 0.86, b = 1.00}, {150, 142, 176}},
  {"snow-crests", "duo-stars-lumen-dust-crests", {r = 1.00, g = 0.92, b = 0.76}, {176, 160, 128}},
  {"snow-lumpy", "duo-stars-lumen-dust-lumpy", {r = 0.84, g = 0.80, b = 0.98}, {138, 130, 168}},
  {"snow-patchy", "duo-stars-lumen-dust-patchy", {r = 0.97, g = 0.90, b = 0.94}, {164, 150, 160}},
}
for _, entry in pairs(GROUND) do
  local tile = table.deepcopy(data.raw.tile[entry[1]])
  tile.name = entry[2]
  tile.tint = entry[3]
  tile.map_color = entry[4]
  tile.thawed_variant = nil
  tile.frozen_variant = nil
  tile.sprite_usage_surface = nil
  tile.subgroup = nil
  tile.factoriopedia_alternative = nil
  data:extend({tile})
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
-- Big glowing clusters, mined by hand for the first crystals and stone, and
-- small shards scattered on the ground. Both glow in the dark.
local function variant(key, frame, shift, shadow)
  local layers = {
    {filename = graphics.path("entity/" .. key .. "/" .. key .. ".png"), width = frame[1], height = frame[2],
      scale = 0.5, shift = shift},
    {filename = graphics.path("entity/" .. key .. "/" .. key .. "-glow.png"), width = frame[1], height = frame[2],
      scale = 0.5, shift = shift, draw_as_glow = true, blend_mode = "additive"},
  }
  if shadow then
    table.insert(layers, {filename = graphics.path("entity/" .. key .. "/" .. key .. "-shadow.png"), width = frame[1],
      height = frame[2], scale = 0.5, shift = shift, draw_as_shadow = true})
  end
  return {layers = layers}
end

local clusters, shards = {}, {}
for i = 1, 4 do
  table.insert(clusters, variant("light-crystal-cluster-" .. i, {192, 256}, {0, -0.9}, true))
  table.insert(shards, variant("light-crystal-shards-" .. i, {96, 96}, {0, -0.2}))
end

local cluster = table.deepcopy(data.raw["simple-entity"]["huge-rock"])
cluster.name = "duo-stars-light-crystal-cluster"
cluster.icon = nil
cluster.icons = graphics.icon("duo-stars-light-crystal-cluster-1")
cluster.pictures = clusters
cluster.lower_pictures = nil
cluster.collision_box = {{-0.8, -0.6}, {0.8, 0.6}}
cluster.selection_box = {{-1.0, -1.2}, {1.0, 0.8}}
cluster.map_color = {1.0, 0.86, 0.45}
cluster.minable = {
  mining_particle = "stone-particle",
  mining_time = 1.5,
  results = {
    {type = "item", name = "duo-stars-light-crystal", amount_min = 6, amount_max = 12},
    {type = "item", name = "stone", amount_min = 4, amount_max = 8},
  },
}
cluster.autoplace = {probability_expression = "0.0035", order = "a[duo-stars]-a"}
cluster.created_effect = nil
cluster.factoriopedia_simulation = nil

local shard = table.deepcopy(data.raw["optimized-decorative"]["small-rock"])
shard.name = "duo-stars-light-crystal-shards"
shard.icon = nil
shard.icons = graphics.icon("duo-stars-light-crystal-cluster-1")
shard.pictures = shards
shard.autoplace = {probability_expression = "0.012", order = "a[duo-stars]-b"}
shard.trigger_effect = nil
data:extend({cluster, shard})

---------------------------------------------------------------- items
local products = LUMEN .. "-products"
economy.item("duo-stars-light-flux", LUMEN, products, "c", {fuel_categories = {"chemical"}, fuel_value = "2MJ"})
economy.item("duo-stars-photonic-fuel", LUMEN, products, "d", {fuel_categories = {"chemical"}, fuel_value = "20MJ",
  fuel_acceleration_multiplier = 1.8, fuel_top_speed_multiplier = 1.15, stack_size = 50})
economy.item("duo-stars-photonic-processor", LUMEN, products, "e")
economy.item("duo-stars-photonic-matrix", LUMEN, products, "f", {stack_size = 50})

---------------------------------------------------------------- buildings
economy.building{
  name = "duo-stars-prism",
  satellite = LUMEN,
  id = ID,
  size = 3,
  categories = {REFRACTION},
  speed = 1,
  energy_usage = "200kW",
  energy_source = {
    type = "burner",
    fuel_categories = {"chemical"},
    effectivity = 1,
    fuel_inventory_size = 1,
    emissions_per_minute = {pollution = 2},
    light_flicker = {color = LIGHT, minimum_intensity = 0.4, maximum_intensity = 0.8},
  },
  frame = {352, 416},
  shift = {0.5, -1.25},
  light = LIGHT,
  order = "a",
}

economy.generator{
  name = "duo-stars-flux-lantern",
  satellite = LUMEN,
  id = ID,
  size = 2,
  power = "1MW",
  frame = {224, 320},
  shift = {0.4, -1.0},
  light = LIGHT,
  order = "b",
}

---------------------------------------------------------------- recipes
local function on_lumen(params)
  params.id = ID
  return economy.recipe(params)
end

on_lumen{name = "duo-stars-regolith-smelting", category = "smelting", time = 3.2,
  ingredients = {{"duo-stars-regolith", 1}}, results = {{"iron-plate", 1}},
  icons = graphics.icon("duo-stars-regolith"), subgroup = products, order = "a"}

on_lumen{name = "duo-stars-light-flux", category = REFRACTION, time = 2,
  ingredients = {{"duo-stars-light-crystal", 1}}, amount = 2}
on_lumen{name = "duo-stars-regolith-refining", category = REFRACTION, time = 4,
  ingredients = {{"duo-stars-regolith", 6}, {"duo-stars-light-flux", 1}},
  results = {{"iron-plate", 3}, {"copper-plate", 2}, {"stone", 1}},
  icons = {{icon = graphics.path("icons/duo-stars-regolith.png"), icon_size = 64},
    {icon = graphics.path("icons/duo-stars-light-flux.png"), icon_size = 64, scale = 0.25, shift = {8, 8}}},
  subgroup = products, order = "b"}
on_lumen{name = "duo-stars-lumen-electronic-circuit", category = REFRACTION, time = 2,
  ingredients = {{"iron-plate", 1}, {"copper-cable", 3}, {"duo-stars-light-flux", 1}},
  results = {{"electronic-circuit", 2}},
  icons = {{icon = "__base__/graphics/icons/electronic-circuit.png", icon_size = 64},
    {icon = graphics.path("icons/duo-stars-light-flux.png"), icon_size = 64, scale = 0.25, shift = {8, 8}}},
  subgroup = products, order = "b2"}
on_lumen{name = "duo-stars-photonic-processor", category = REFRACTION, time = 6,
  ingredients = {{"electronic-circuit", 2}, {"duo-stars-light-flux", 2}, {"coal", 1}}}
on_lumen{name = "duo-stars-photonic-matrix", category = REFRACTION, time = 10,
  ingredients = {{"duo-stars-photonic-processor", 2}, {"duo-stars-titanium-plate", 2}, {"duo-stars-light-flux", 4}}}
on_lumen{name = "duo-stars-photonic-fuel", category = REFRACTION, time = 4,
  ingredients = {{"duo-stars-light-flux", 3}, {"coal", 1}}}

-- Buildings, crafted by hand from what lies around.
on_lumen{name = "duo-stars-prism", time = 5,
  ingredients = {{"iron-plate", 15}, {"iron-gear-wheel", 5}, {"stone-brick", 10}, {"duo-stars-light-crystal", 10}}}
on_lumen{name = "duo-stars-flux-lantern", time = 5,
  ingredients = {{"iron-plate", 10}, {"iron-gear-wheel", 4}, {"stone-brick", 10}, {"duo-stars-light-crystal", 8}}}

local silo, part = economy.silo{
  satellite = LUMEN,
  id = ID,
  parts = 10,
  part_recipe = {time = 3, ingredients = {
    {"duo-stars-photonic-matrix", 1}, {"duo-stars-titanium-plate", 2}, {"duo-stars-photonic-fuel", 1}}},
  look = look.lumen,
}
on_lumen{name = silo, time = 20,
  ingredients = {{"steel-plate", 100}, {"duo-stars-titanium-plate", 100}, {"stone-brick", 150},
    {"duo-stars-photonic-matrix", 30}, {"electronic-circuit", 50}}}

-- Known on landing: iron from regolith. The rest comes as the players go.
economy.unlock(LUMEN, {"duo-stars-regolith-smelting"})
economy.stages(LUMEN, {
  {key = "refining", trigger = {type = "mine-entity", entities = {"duo-stars-light-crystal-cluster"}},
    recipes = {"duo-stars-prism", "duo-stars-light-flux", "duo-stars-regolith-refining"}},
  {key = "power", trigger = {type = "craft-item", item = "duo-stars-prism"},
    recipes = {"duo-stars-flux-lantern", "duo-stars-lumen-electronic-circuit"}},
  {key = "processors", trigger = {type = "build-entity", entity = "duo-stars-flux-lantern"},
    recipes = {"duo-stars-photonic-processor", "duo-stars-photonic-fuel"}},
  {key = "rocket", trigger = {type = "craft-item", item = "duo-stars-photonic-processor", count = 10},
    recipes = {"duo-stars-photonic-matrix", silo, part}},
})

-- The survey pack is made with Lumen's own processors.
data.raw.recipe[LUMEN .. "-data"].ingredients = {
  {type = "item", name = "duo-stars-titanium-plate", amount = 2},
  {type = "item", name = "duo-stars-photonic-processor", amount = 1},
}
