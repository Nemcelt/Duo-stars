-- Nauvis petrochemistry (docs/NAUVIS.md, part B): three sources that cross.
--   * natural gas -> gas plant -> dry gas (petroleum gas, cracker fuel), NGL
--     and sulfur; NGL -> steam cracker -> ethylene (PVC, plastic, glycol);
--   * brine -> chlor-alkali cell -> chlorine (PVC, silane) and caustic soda
--     (ore washing, glass); the hydrogen is burned in the cell; brine and stone give
--     the soda alone, for those who wash a lot and have no use for chlorine;
--   * air -> air separator -> oxygen (steel converter, glycol, nitric acid,
--     sulfuric acid) and nitrogen (nitric acid, soldering of tier 3 boards, cable); oxygen and
--     nitrogen -> arc furnace -> nitric acid (explosives, piercing rounds,
--     rocket fuel, etched circuits);
--   * glycol cools the hot recipes from tier 4 up (alloys, boards 4 to 6),
--     comes back hot and is cooled again in the cooling tower.
-- The buildings' 3D looks and research pictures are in prototypes/petrochemistry/looks.lua.

local graphics = require("lib.graphics")
local recipes = require("lib.recipes")
local looks = require("prototypes.petrochemistry.looks")
local config = require("prototypes.tiers.config")

local auto, logistic, chemical, space =
  "automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack"

-- Recipe categories, one per new building.
local CAT = {
  gas = "duo-stars-gas-processing",
  cracking = "duo-stars-steam-cracking",
  electrolysis = "duo-stars-electrolysis",
  air = "duo-stars-air-separation",
  arc = "duo-stars-arc-synthesis",
  converter = "duo-stars-oxygen-steelmaking",
  cooling = "duo-stars-cooling",
}

-- An air separator needs air: at least this pressure (Nauvis 1000, Fulgora
-- 800, Vulcanus and Gleba above; Aquilo, the satellites but Muta, and space
-- platforms below).
local MIN_PRESSURE = 800

data:extend({
  {type = "item-subgroup", name = "duo-stars-petrochemistry", group = "intermediate-products", order = "b-ds"},
  {type = "item-subgroup", name = "duo-stars-petrochemistry-machines", group = "production", order = "e-ds"},
})
for _, category in pairs(CAT) do data:extend({{type = "recipe-category", name = category}}) end

---------------------------------------------------------------- fluids
-- name: vanilla fluid copied (gas or liquid), colour, order; fuel = fuel value.
local fluids = {
  {"duo-stars-dry-gas", "petroleum-gas", {0.05, 0.72, 0.62}, "a", fuel = "250kJ"},
  {"duo-stars-ngl", "light-oil", {0.90, 0.25, 0.62}, "b"},
  {"duo-stars-ethylene", "petroleum-gas", {0.88, 0.62, 0.90}, "c"},
  {"duo-stars-chlorine", "petroleum-gas", {0.92, 0.88, 0.25}, "d"},
  {"duo-stars-caustic-soda", "water", {0.90, 0.86, 0.96}, "e"},
  {"duo-stars-oxygen", "petroleum-gas", {0.50, 0.76, 1.00}, "f"},
  {"duo-stars-nitrogen", "petroleum-gas", {0.52, 0.46, 0.95}, "g"},
  {"duo-stars-nitric-acid", "sulfuric-acid", {0.96, 0.58, 0.20}, "h"},
  {"duo-stars-silane", "petroleum-gas", {0.70, 0.88, 0.90}, "i"},
  {"duo-stars-glycol", "water", {0.30, 0.85, 0.35}, "j"},
  {"duo-stars-hot-glycol", "water", {0.95, 0.35, 0.22}, "k"},
}
for _, def in pairs(fluids) do
  local proto = table.deepcopy(data.raw.fluid[def[2]])
  local color = {r = def[3][1], g = def[3][2], b = def[3][3], a = 1}
  proto.name = def[1]
  proto.icon = nil
  proto.icons = graphics.icon(def[1])
  proto.base_color = color
  proto.flow_color = color
  proto.order = "z[duo-stars]-" .. def[4]
  proto.fuel_value = def.fuel
  proto.subgroup = "fluid"
  data:extend({proto})
end

---------------------------------------------------------------- items
local function item(name, order, stack, icons)
  return {type = "item", name = name, icons = icons or graphics.icon(name), subgroup = "duo-stars-petrochemistry",
    order = order, stack_size = stack or 100}
end

-- Concentrated ore: the ore's icon with a drop of caustic soda.
local ores = {
  {ore = "iron-ore", plate = "iron-plate", icon = data.raw.item["iron-ore"]},
  {ore = "copper-ore", plate = "copper-plate", icon = data.raw.item["copper-ore"]},
  {ore = "duo-stars-lead-ore", plate = "duo-stars-lead-plate", icon = data.raw.item["duo-stars-lead-ore"]},
  {ore = "duo-stars-tin-ore", plate = "duo-stars-tin-plate", icon = data.raw.item["duo-stars-tin-ore"]},
}
local function concentrate_name(ore) return "duo-stars-" .. string.gsub(string.gsub(ore, "^duo%-stars%-", ""), "%-ore$", "") .. "-concentrate" end
for index, entry in pairs(ores) do
  entry.concentrate = concentrate_name(entry.ore)
  local icons = graphics.base_icons(entry.icon)
  table.insert(icons, {icon = graphics.path("icons/duo-stars-caustic-soda.png"), icon_size = 64, scale = 0.25, shift = {8, -8}})
  data:extend({item(entry.concentrate, "c" .. index, 50, icons)})
end
data:extend({item("duo-stars-pvc", "b", 100)})

---------------------------------------------------------------- buildings
local covers = pipecoverspictures()

local function box(kind, position, direction, volume)
  return {
    production_type = kind, volume = volume or (kind == "input" and 1000 or 100), pipe_covers = covers,
    pipe_connections = {{flow_direction = kind, direction = defines.direction[direction], position = position}},
  }
end

-- A crafting machine from a vanilla one (chemical plant or oil refinery):
-- params = {name, from, categories, energy, health, pollution, order,
-- size = "3x5" for the column buildings, fluid_boxes, energy_source, recipe}.
local machines = {}
local function machine(params)
  local proto = table.deepcopy(data.raw["assembling-machine"][params.from or "chemical-plant"])
  proto.name = params.name
  proto.minable = {mining_time = 0.2, result = params.name}
  proto.fast_replaceable_group = params.name
  proto.next_upgrade = nil
  proto.crafting_categories = params.categories
  proto.crafting_speed = 1
  proto.energy_usage = params.energy
  proto.max_health = params.health or proto.max_health
  proto.energy_source.emissions_per_minute = {pollution = params.pollution or 4}
  if params.size == "3x5" then
    proto.collision_box = {{-1.25, -2.35}, {1.25, 2.35}}
    proto.selection_box = {{-1.5, -2.5}, {1.5, 2.5}}
    proto.corpse = "steam-engine-remnants"
    proto.dying_explosion = "steam-engine-explosion"
    proto.circuit_connector = nil
    proto.circuit_wire_max_distance = nil
    proto.icon_draw_specification = nil
    proto.water_reflection = nil
    proto.use_mirroring = false
  end
  if params.fluid_boxes then proto.fluid_boxes = params.fluid_boxes end
  if params.no_fluid_off ~= nil then proto.fluid_boxes_off_when_no_fluid_recipe = params.no_fluid_off end
  if params.energy_source then proto.energy_source = params.energy_source end
  proto.surface_conditions = params.surface_conditions
  local icons = looks.apply(proto)
  data:extend({
    proto,
    {type = "item", name = params.name, icons = icons, subgroup = "duo-stars-petrochemistry-machines",
      order = params.order, place_result = params.name, stack_size = 10},
    {type = "recipe", name = params.name, energy_required = 10, enabled = false,
      ingredients = recipes.recipe{name = params.name, ingredients = params.recipe}.ingredients,
      results = {{type = "item", name = params.name, amount = 1}}},
  })
  machines[params.name] = proto
  return proto
end

machine{name = "duo-stars-gas-plant", from = "oil-refinery", categories = {CAT.gas}, energy = "500kW", health = 400,
  pollution = 6, order = "a",
  recipe = {{"steel-plate", 15}, {"duo-stars-bronze-pipe", 10}, {"electronic-circuit", 10}, {"stone-brick", 10}}}

machine{name = "duo-stars-steam-cracker", size = "3x5", categories = {CAT.cracking}, energy = "750kW", health = 350, order = "b",
  fluid_boxes = {
    box("input", {0, -2}, "north"),   -- NGL
    box("input", {-1, -1}, "west"),   -- steam
    box("output", {0, 2}, "south"),   -- ethylene
  },
  -- Fired with dry gas, like a real cracker furnace.
  energy_source = {
    type = "fluid", burns_fluid = true, scale_fluid_usage = true, effectivity = 1,
    emissions_per_minute = {pollution = 8},
    fluid_box = {
      volume = 200, filter = "duo-stars-dry-gas", production_type = "input", pipe_covers = covers,
      pipe_connections = {
        {flow_direction = "input-output", direction = defines.direction.east, position = {1, 1}},
        {flow_direction = "input-output", direction = defines.direction.west, position = {-1, 1}},
      },
    },
  },
  recipe = {{"steel-plate", 20}, {"duo-stars-bronze-pipe", 15}, {"advanced-circuit", 5}, {"stone-brick", 20}}}

machine{name = "duo-stars-chlor-alkali-cell", categories = {CAT.electrolysis}, energy = "1MW", order = "c",
  recipe = {{"steel-plate", 5}, {"duo-stars-bronze-pipe", 5}, {"electronic-circuit", 5}, {"duo-stars-lead-plate", 10}}}

machine{name = "duo-stars-air-separator", size = "3x5", categories = {CAT.air}, energy = "1.5MW", health = 350, order = "d",
  pollution = 1, no_fluid_off = false,
  fluid_boxes = {
    box("output", {0, -2}, "north"),  -- oxygen
    box("output", {0, 2}, "south"),   -- nitrogen
  },
  surface_conditions = {{property = "pressure", min = MIN_PRESSURE}},
  recipe = {{"steel-plate", 20}, {"duo-stars-bronze-pipe", 10}, {"advanced-circuit", 5}, {"engine-unit", 5}}}

machine{name = "duo-stars-arc-furnace", categories = {CAT.arc}, energy = "2MW", order = "e", pollution = 2,
  recipe = {{"steel-plate", 10}, {"advanced-circuit", 5}, {"copper-cable", 20}, {"stone-brick", 10}}}

machine{name = "duo-stars-oxygen-converter", categories = {CAT.converter}, energy = "600kW", health = 400, order = "f",
  pollution = 6,
  recipe = {{"steel-plate", 15}, {"stone-brick", 20}, {"advanced-circuit", 3}, {"duo-stars-bronze-pipe", 5}}}

machine{name = "duo-stars-cooling-tower", categories = {CAT.cooling}, energy = "100kW", order = "g", pollution = 0,
  recipe = {{"steel-plate", 10}, {"concrete", 20}, {"duo-stars-bronze-pipe", 10}, {"pump", 2}}}

---------------------------------------------------------------- recipes
local function stacks(list)
  local out = {}
  for _, entry in pairs(list) do
    table.insert(out, {type = entry[3] or "item", name = entry[1], amount = entry[2]})
  end
  return out
end

-- recipe{name, category, time, ingredients, results, main, icons}: entries
-- are {name, amount, "fluid"}.
local function recipe(params)
  local proto = {
    type = "recipe", name = params.name, categories = {params.category}, energy_required = params.time or 2,
    enabled = false, allow_productivity = params.productivity ~= false,
    ingredients = stacks(params.ingredients), results = stacks(params.results),
    main_product = params.main, icons = params.icons, subgroup = params.subgroup or "duo-stars-petrochemistry",
    order = params.order, surface_conditions = params.surface_conditions,
  }
  data:extend({proto})
  return proto
end

-- Icon of `main` (a file in graphics/icons) or of a prototype, with the icon
-- of the prototype `corner` at half size in the bottom-right corner.
local function corner_icons(main, corner)
  local icons = type(main) == "string" and graphics.icon(main) or graphics.base_icons(main)
  for _, layer in pairs(graphics.base_icons(corner)) do
    local shift = layer.shift or {0, 0}
    layer.scale = (layer.scale or 0.5 * 64 / (layer.icon_size or 64)) * 0.5
    layer.shift = {8 + shift[1] / 2, 8 + shift[2] / 2}
    table.insert(icons, layer)
  end
  return icons
end
local function icon_of(name) return {icons = graphics.icon(name)} end

-- Gas plant: no more natural gas straight into petroleum gas.
recipe{name = "duo-stars-natural-gas-processing", category = CAT.gas, time = 5, order = "a",
  ingredients = {{"duo-stars-natural-gas", 100, "fluid"}},
  results = {{"duo-stars-dry-gas", 60, "fluid"}, {"duo-stars-ngl", 30, "fluid"}, {"sulfur", 1}},
  icons = corner_icons("duo-stars-natural-gas", icon_of("duo-stars-ngl"))}
recipe{name = "duo-stars-dry-gas-reforming", category = "chemistry", time = 2, order = "b",
  ingredients = {{"duo-stars-dry-gas", 40, "fluid"}},
  results = {{"petroleum-gas", 30, "fluid"}},
  icons = corner_icons(data.raw.fluid["petroleum-gas"], icon_of("duo-stars-dry-gas"))}

-- Steam cracker.
recipe{name = "duo-stars-ethylene", category = CAT.cracking, time = 2, order = "c",
  ingredients = {{"duo-stars-ngl", 30, "fluid"}, {"steam", 20, "fluid"}},
  results = {{"duo-stars-ethylene", 20, "fluid"}}}

-- Chlor-alkali cell (the hydrogen is burned on the spot).
recipe{name = "duo-stars-brine-electrolysis", category = CAT.electrolysis, time = 2, order = "d",
  ingredients = {{"duo-stars-brine", 100, "fluid"}},
  results = {{"duo-stars-chlorine", 100, "fluid"}, {"duo-stars-caustic-soda", 40, "fluid"}},
  icons = corner_icons("duo-stars-chlorine", icon_of("duo-stars-caustic-soda"))}

-- Soda without chlorine, as with lime: washing no longer stops when the
-- chlorine has nowhere to go. Same yield of soda as the cell.
recipe{name = "duo-stars-stone-soda", category = "chemistry", time = 2, order = "da",
  ingredients = {{"duo-stars-brine", 100, "fluid"}, {"stone", 2}},
  results = {{"duo-stars-caustic-soda", 40, "fluid"}},
  icons = corner_icons("duo-stars-caustic-soda", data.raw.item["stone"])}

-- Air separator: electricity only.
recipe{name = "duo-stars-air-separation", category = CAT.air, time = 2, order = "e", productivity = false,
  ingredients = {},
  results = {{"duo-stars-oxygen", 40, "fluid"}, {"duo-stars-nitrogen", 60, "fluid"}},
  icons = corner_icons("duo-stars-oxygen", icon_of("duo-stars-nitrogen")),
  surface_conditions = {{property = "pressure", min = MIN_PRESSURE}}}

-- Arc furnace.
recipe{name = "duo-stars-nitric-acid", category = CAT.arc, time = 2, order = "f",
  ingredients = {{"duo-stars-oxygen", 20, "fluid"}, {"duo-stars-nitrogen", 20, "fluid"}},
  results = {{"duo-stars-nitric-acid", 20, "fluid"}}}

-- Chemical plant.
recipe{name = "duo-stars-silane", category = "chemistry", time = 2, order = "g",
  ingredients = {{"duo-stars-silicon", 1}, {"duo-stars-chlorine", 20, "fluid"}},
  results = {{"duo-stars-silane", 20, "fluid"}}}
recipe{name = "duo-stars-pvc", category = "chemistry", time = 2, order = "h",
  ingredients = {{"duo-stars-ethylene", 20, "fluid"}, {"duo-stars-chlorine", 10, "fluid"}},
  results = {{"duo-stars-pvc", 2}}}
recipe{name = "duo-stars-ethylene-plastic", category = "chemistry", time = 1, order = "i",
  ingredients = {{"duo-stars-ethylene", 20, "fluid"}},
  results = {{"plastic-bar", 3}},
  icons = corner_icons(data.raw.item["plastic-bar"], icon_of("duo-stars-ethylene"))}
recipe{name = "duo-stars-glycol", category = "chemistry", time = 2, order = "j",
  ingredients = {{"duo-stars-ethylene", 10, "fluid"}, {"duo-stars-oxygen", 10, "fluid"}},
  results = {{"duo-stars-glycol", 20, "fluid"}}}

-- Cooling tower: a little glycol is lost on each pass.
recipe{name = "duo-stars-glycol-cooling", category = CAT.cooling, time = 1, order = "k", productivity = false,
  ingredients = {{"duo-stars-hot-glycol", 100, "fluid"}, {"water", 20, "fluid"}},
  results = {{"duo-stars-glycol", 95, "fluid"}},
  icons = corner_icons("duo-stars-glycol", icon_of("duo-stars-hot-glycol"))}

-- Oxygen converter: steel faster and with less iron than in a furnace
-- (5 plates for 2 steel, 16 s at speed 1).
recipe{name = "duo-stars-oxygen-steel", category = CAT.converter, time = 4, order = "l",
  subgroup = "raw-material",
  ingredients = {{"iron-plate", 4}, {"coal", 1}, {"duo-stars-oxygen", 20, "fluid"}},
  results = {{"steel-plate", 2}},
  icons = corner_icons(data.raw.item["steel-plate"], icon_of("duo-stars-oxygen"))}

-- Nitric acid instead of water: twice the explosives.
recipe{name = "duo-stars-nitric-explosives", category = "chemistry", time = 4, order = "m",
  ingredients = {{"sulfur", 1}, {"coal", 1}, {"duo-stars-nitric-acid", 10, "fluid"}},
  results = {{"explosives", 4}},
  icons = corner_icons(data.raw.item["explosives"], icon_of("duo-stars-nitric-acid"))}
data.raw.recipe["duo-stars-nitric-explosives"].categories = {"chemistry", "cryogenics"}
-- Piercing rounds with a nitrocellulose charge: less copper, one more magazine.
recipe{name = "duo-stars-nitric-piercing-rounds", category = "crafting-with-fluid", time = 6, order = "n",
  subgroup = "ammo",
  ingredients = {{"firearm-magazine", 2}, {"steel-plate", 1}, {"copper-plate", 1}, {"duo-stars-nitric-acid", 10, "fluid"}},
  results = {{"piercing-rounds-magazine", 3}},
  icons = corner_icons(data.raw.ammo["piercing-rounds-magazine"], icon_of("duo-stars-nitric-acid"))}

-- Other ways to make common things, beside the usual recipe and never better at
-- everything: each saves a material and asks for a fluid, and most of them for
-- far more electricity. They come with the research of their fluid.
--   * nitrogen, always left over by the air separator: half more cable;
--   * etched circuits: no cable at all, a third less copper;
--   * glass melted with soda: a third less quartz;
--   * sulfuric acid made with oxygen: no iron, half more acid.
recipe{name = "duo-stars-nitrogen-cable", category = "crafting-with-fluid", time = 1, order = "na",
  ingredients = {{"copper-plate", 2}, {"duo-stars-nitrogen", 10, "fluid"}},
  results = {{"copper-cable", 6}},
  icons = corner_icons(data.raw.item["copper-cable"], icon_of("duo-stars-nitrogen"))}
recipe{name = "duo-stars-etched-circuit", category = "crafting-with-fluid", time = 2, order = "nb",
  ingredients = {{"iron-plate", 4}, {"copper-plate", 4}, {"duo-stars-tin-wire", 4}, {"duo-stars-nitric-acid", 10, "fluid"}},
  results = {{"electronic-circuit", 4}},
  icons = corner_icons(data.raw.item["electronic-circuit"], icon_of("duo-stars-nitric-acid"))}
recipe{name = "duo-stars-soda-glass", category = "duo-stars-alloying", time = 6, order = "nc",
  ingredients = {{"duo-stars-quartz", 2}, {"duo-stars-caustic-soda", 10, "fluid"}},
  results = {{"duo-stars-glass", 3}},
  icons = corner_icons(data.raw.item["duo-stars-glass"], icon_of("duo-stars-caustic-soda"))}
recipe{name = "duo-stars-oxygen-acid", category = "chemistry", time = 1, order = "nd",
  ingredients = {{"sulfur", 5}, {"duo-stars-oxygen", 20, "fluid"}, {"water", 100, "fluid"}},
  results = {{"sulfuric-acid", 75, "fluid"}},
  icons = corner_icons(data.raw.fluid["sulfuric-acid"], icon_of("duo-stars-oxygen"))}
-- Recycling still follows the usual recipes.
for _, name in pairs({"duo-stars-nitrogen-cable", "duo-stars-etched-circuit", "duo-stars-soda-glass"}) do
  data.raw.recipe[name].auto_recycle = false
end
-- In the plants of Fulgora and Aquilo too, like the recipes they replace.
for name, category in pairs({["duo-stars-nitrogen-cable"] = "electromagnetics", ["duo-stars-etched-circuit"] = "electromagnetics",
    ["duo-stars-oxygen-acid"] = "cryogenics"}) do
  table.insert(data.raw.recipe[name].categories, category)
end

-- Ore washing: +50 % plates from washed ore.
for index, entry in pairs(ores) do
  recipe{name = entry.concentrate, category = "chemistry", time = 2, order = "o" .. index,
    ingredients = {{entry.ore, 5}, {"duo-stars-caustic-soda", 10, "fluid"}, {"water", 20, "fluid"}},
    results = {{entry.concentrate, 5}}}
  recipe{name = entry.concentrate .. "-smelting", category = "smelting", time = 6.4, order = "p" .. index,
    subgroup = "raw-material",
    ingredients = {{entry.concentrate, 2}},
    results = {{entry.plate, 3}},
    icons = corner_icons(data.raw.item[entry.plate], data.raw.item[entry.concentrate])}
end

---------------------------------------------------------------- research
-- A research picture: the vanilla research picture with the fluid in the corner.
local function tech_icons(base, fluid)
  local technology = data.raw.technology[base]
  local icons = technology.icons and table.deepcopy(technology.icons)
    or {{icon = technology.icon, icon_size = technology.icon_size or 256}}
  table.insert(icons, {icon = graphics.path("icons/" .. fluid .. ".png"), icon_size = 64, scale = 1.25, shift = {64, -64}})
  return icons
end

local function technology(params)
  local ingredients = {}
  for _, pack in pairs(params.packs) do table.insert(ingredients, {pack, 1}) end
  local effects = {}
  for _, unlocked in pairs(params.recipes) do table.insert(effects, {type = "unlock-recipe", recipe = unlocked}) end
  data:extend({{
    type = "technology", name = params.name,
    icons = looks.technology_icons(params.name) or tech_icons(params.icon, params.fluid),
    prerequisites = params.prerequisites, effects = effects,
    unit = {count = params.count, time = params.time or 30, ingredients = ingredients},
  }})
  recipes.require_ingredients(params.name)
end

local concentrates = {"duo-stars-stone-soda"}
for _, entry in pairs(ores) do
  table.insert(concentrates, entry.concentrate)
  table.insert(concentrates, entry.concentrate .. "-smelting")
end

-- Green. The name "duo-stars-natural-gas" is kept (saves, other mods).
technology{name = "duo-stars-natural-gas", icon = "oil-processing", fluid = "duo-stars-natural-gas",
  prerequisites = {"oil-processing", "duo-stars-alloying"}, count = 100, packs = {auto, logistic},
  recipes = {"duo-stars-gas-plant", "duo-stars-natural-gas-processing", "duo-stars-dry-gas-reforming"}}
technology{name = "duo-stars-brine-electrolysis", icon = "oil-processing", fluid = "duo-stars-chlorine",
  prerequisites = {"oil-processing", "duo-stars-alloying"}, count = 100, packs = {auto, logistic},
  recipes = {"duo-stars-chlor-alkali-cell", "duo-stars-brine-electrolysis", "duo-stars-soda-glass"}}
technology{name = "duo-stars-ore-washing", icon = "oil-processing", fluid = "duo-stars-caustic-soda",
  prerequisites = {"duo-stars-brine-electrolysis"}, count = 150, packs = {auto, logistic},
  recipes = concentrates}
-- Its yield, one research per level (config.ore_washing_yield).
for level, definition in ipairs(config.ore_washing_yield) do
  local name = "duo-stars-ore-washing-yield-"
  local previous = config.ore_washing_yield[level - 1]
  local prerequisites = {level == 1 and "duo-stars-ore-washing" or name .. (level - 1)}
  -- The pack a level is the first to ask for.
  local newest = definition.packs[#definition.packs]
  if not previous or previous.packs[#previous.packs] ~= newest then table.insert(prerequisites, newest) end
  local ingredients, effects = {}, {}
  for _, pack in ipairs(definition.packs) do table.insert(ingredients, {pack, 1}) end
  for _, entry in ipairs(ores) do
    table.insert(effects, {type = "change-recipe-productivity", recipe = entry.concentrate, change = definition.bonus})
  end
  data:extend({{
    type = "technology", name = name .. level, icons = tech_icons("oil-processing", "duo-stars-caustic-soda"),
    prerequisites = prerequisites, effects = effects, upgrade = true,
    unit = {count = definition.count, time = 30, ingredients = ingredients},
  }})
end
-- Silicon wafers need chlorine before blue science: advanced circuits use them.
recipes.unlock("duo-stars-silicon-wafer", {"duo-stars-silane"})

-- Blue.
technology{name = "duo-stars-steam-cracking", icon = "advanced-oil-processing", fluid = "duo-stars-ethylene",
  prerequisites = {chemical, "duo-stars-natural-gas", "duo-stars-brine-electrolysis", "plastics"}, count = 200,
  packs = {auto, logistic, chemical},
  recipes = {"duo-stars-steam-cracker", "duo-stars-ethylene", "duo-stars-pvc", "duo-stars-ethylene-plastic"}}
technology{name = "duo-stars-air-separation", icon = "advanced-oil-processing", fluid = "duo-stars-oxygen",
  prerequisites = {chemical, "engine"}, count = 200, packs = {auto, logistic, chemical},
  recipes = {"duo-stars-air-separator", "duo-stars-air-separation", "duo-stars-nitrogen-cable", "duo-stars-oxygen-acid"}}
technology{name = "duo-stars-nitric-acid", icon = "explosives", fluid = "duo-stars-nitric-acid",
  prerequisites = {"duo-stars-air-separation", "explosives", "military-2"}, count = 200,
  packs = {auto, logistic, chemical},
  recipes = {"duo-stars-arc-furnace", "duo-stars-nitric-acid", "duo-stars-etched-circuit", "duo-stars-nitric-explosives",
    "duo-stars-nitric-piercing-rounds"}}
technology{name = "duo-stars-oxygen-steelmaking", icon = "steel-processing", fluid = "duo-stars-oxygen",
  prerequisites = {"duo-stars-air-separation", "steel-processing"}, count = 200, packs = {auto, logistic, chemical},
  recipes = {"duo-stars-oxygen-converter", "duo-stars-oxygen-steel"}}

-- Before tier 4: red, green, blue and space (production and utility packs only
-- come with Aquilo, and Titacier is cooled from Lumen on).
technology{name = "duo-stars-glycol", icon = "advanced-oil-processing", fluid = "duo-stars-glycol",
  prerequisites = {"duo-stars-steam-cracking", "duo-stars-air-separation", space, "concrete"}, count = 300,
  packs = {auto, logistic, chemical, space},
  recipes = {"duo-stars-glycol", "duo-stars-cooling-tower", "duo-stars-glycol-cooling"}}

---------------------------------------------------------------- existing chains
-- Recipes whose product is named after another recipe: their research is wired by hand.
local function needs(technology, required)
  local prerequisites = data.raw.technology[technology].prerequisites
  for _, name in pairs(prerequisites) do if name == required then return end end
  table.insert(prerequisites, required)
end

-- Silane, tier 3 boards and cooling need what the cell, the separator and
-- the cracker make.
needs("duo-stars-silicon-wafer", "duo-stars-brine-electrolysis")
needs("duo-stars-tier-3-components", "duo-stars-air-separation")
needs("duo-stars-tier-3-components", "duo-stars-steam-cracking")
-- Nauvis knows cooling before anyone leaves for Lumen: titanium alloys need it next.
needs("duo-stars-lumen-discovery", "duo-stars-glycol")

-- The alloy furnace gets a glycol inlet and a hot glycol outlet, shown only
-- for recipes that use them (2x2: one pipe on each side).
local furnace = data.raw["assembling-machine"]["duo-stars-alloy-furnace"]
furnace.fluid_boxes = {
  box("input", {-0.5, -0.5}, "north"),
  box("output", {0.5, 0.5}, "south"),
}
furnace.fluid_boxes_off_when_no_fluid_recipe = true

-- Hot recipes from tier 4 up take glycol and give it back hot. All of them
-- are made on Nauvis (or anywhere but the satellites, whose own recipes stay
-- free of glycol). Amounts per craft.
local COOLED = {
  ["duo-stars-titacier"] = 10, ["duo-stars-argenfer"] = 10, ["duo-stars-goldanium"] = 15,
  ["duo-stars-cryolithe"] = 15, ["duo-stars-duo-alloy"] = 25,
  ["duo-stars-board-4"] = 10, ["duo-stars-board-5"] = 15, ["duo-stars-board-6"] = 20,
}
local boards = {["duo-stars-board-4"] = true, ["duo-stars-board-5"] = true, ["duo-stars-board-6"] = true}
local changes = {}
for name, amount in pairs(COOLED) do
  changes[name] = {
    add = {{"duo-stars-glycol", amount, "fluid"}},
    results = {{"duo-stars-hot-glycol", amount, "fluid"}},
    categories = boards[name] and {"crafting-with-fluid"} or nil,
  }
end
-- Tier 3: boards soldered under nitrogen, frames sealed with PVC.
changes["duo-stars-board-3"] = {add = {{"duo-stars-nitrogen", 20, "fluid"}},
  categories = {"crafting-with-fluid"}}
changes["duo-stars-frame-3"] = {replace = {["plastic-bar"] = "duo-stars-pvc"}}
-- Rocket fuel: solid fuel burned with nitric acid as oxidiser, instead of light oil.
changes["rocket-fuel"] = {replace = {["light-oil"] = "duo-stars-nitric-acid"}}
recipes.change(changes)
for name in pairs(COOLED) do
  if not data.raw.recipe[name].main_product then data.raw.recipe[name].main_product = name end
end
-- Light oil still has its uses (solid fuel, lubricant): only the ingredient changed.
local rocket_fuel = data.raw.recipe["rocket-fuel"]
for _, ingredient in pairs(rocket_fuel.ingredients) do
  if ingredient.name == "duo-stars-nitric-acid" then ingredient.type = "fluid" end
end
needs("rocket-fuel", "duo-stars-nitric-acid")

return {machines = machines, categories = CAT}
