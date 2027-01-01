-- Fluid pipes by metal: the bronze and titanium pipes are placeable pipes as
-- well as crafting parts, each with its own pipe-to-ground. Undergrounds only
-- pair with the same metal, like underground belts of one tier. Their
-- graphics and icons are the vanilla pipe ones, recoloured.

local recipes = require("lib.recipes")

-- Underground reach of each metal (vanilla pipe-to-ground: 10 in the base game).
local metals = {
  {
    id = "iron", pipe = "pipe", ground = "pipe-to-ground", range = 50,
  },
  {
    id = "bronze", pipe = "duo-stars-bronze-pipe", ground = "duo-stars-bronze-pipe-to-ground", range = 75,
    plate = "duo-stars-bronze", health = 1.5, volume = 150, order = "a[pipe]-b[bronze]",
    tint = {r = 1.0, g = 0.68, b = 0.42, a = 1},
    technology = "duo-stars-alloying",
  },
  {
    id = "titanium", pipe = "duo-stars-titanium-pipe", ground = "duo-stars-titanium-pipe-to-ground", range = 100,
    plate = "duo-stars-titanium-plate", health = 2, volume = 200, order = "a[pipe]-c[titanium]",
    tint = {r = 0.6, g = 0.78, b = 1.0, a = 1},
    technology = "duo-stars-titanium-refining",
  },
}

-- Sprites of the fluid inside the pipe keep their colours.
local function is_fluid_key(key)
  key = tostring(key)
  return string.find(key, "flow") or string.find(key, "fluid_background") or string.find(key, "window_background")
    or string.find(key, "visualization")
end

local function tint_pipe(t, tint)
  if type(t) ~= "table" then return end
  if (t.filename or t.filenames or t.stripes) and not (t.draw_as_shadow or t.draw_as_light or t.draw_as_glow) then
    t.tint = tint
  end
  for key, value in pairs(t) do
    if type(value) == "table" and key ~= "tint" and not is_fluid_key(key) then tint_pipe(value, tint) end
  end
end

local function underground_connection(entity)
  for _, connection in pairs(entity.fluid_box.pipe_connections) do
    if connection.connection_type == "underground" then return connection end
  end
end

local function make(base, name, metal, icons)
  local entity = table.deepcopy(base)
  entity.name = name
  entity.icon = nil
  entity.icons = icons
  entity.minable = {mining_time = 0.1, result = name}
  entity.placeable_by = nil
  entity.next_upgrade = nil
  entity.max_health = math.floor(base.max_health * metal.health)
  entity.fluid_box.volume = metal.volume
  entity.factoriopedia_simulation = nil
  tint_pipe(entity.pictures, metal.tint)
  tint_pipe(entity.fluid_box.pipe_covers, metal.tint)
  return entity
end

local previous
for _, metal in ipairs(metals) do
  local ground_icons
  if metal.id == "iron" then
    local connection = underground_connection(data.raw["pipe-to-ground"]["pipe-to-ground"])
    connection.max_underground_distance = metal.range
    connection.connection_category = {"duo-stars-iron-underground"}
  else
    local pipe_icons = {{icon = "__base__/graphics/icons/pipe.png", icon_size = 64, tint = metal.tint}}
    ground_icons = {{icon = "__base__/graphics/icons/pipe-to-ground.png", icon_size = 64, tint = metal.tint}}

    local pipe = make(data.raw.pipe.pipe, metal.pipe, metal, pipe_icons)
    pipe.localised_name = {"item-name." .. metal.pipe}
    local ground = make(data.raw["pipe-to-ground"]["pipe-to-ground"], metal.ground, metal, ground_icons)
    local connection = underground_connection(ground)
    connection.max_underground_distance = metal.range
    connection.connection_category = {"duo-stars-" .. metal.id .. "-underground"}

    -- The part item becomes the pipe item, next to the vanilla pipe.
    local item = data.raw.item[metal.pipe]
    item.icons = pipe_icons
    item.place_result = metal.pipe
    item.subgroup = "energy-pipe-distribution"
    item.order = metal.order

    data:extend({
      pipe, ground,
      {
        type = "item", name = metal.ground, icons = ground_icons,
        subgroup = "energy-pipe-distribution", order = metal.order .. "-ground",
        place_result = metal.ground, stack_size = 50,
      },
      {
        type = "recipe", name = metal.ground, enabled = false, energy_required = 0.5,
        ingredients = {
          {type = "item", name = metal.pipe, amount = 10},
          {type = "item", name = metal.plate, amount = 5},
        },
        results = {{type = "item", name = metal.ground, amount = 2}},
      },
    })
    recipes.unlock(metal.technology, {metal.ground})

    -- Upgrade planner: iron -> bronze -> titanium.
    data.raw.pipe[previous.pipe].next_upgrade = metal.pipe
    data.raw["pipe-to-ground"][previous.ground].next_upgrade = metal.ground
  end
  previous = metal
end
