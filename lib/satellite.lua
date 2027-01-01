-- Builds a satellite: a small planet orbiting its parent, with one exclusive
-- ore refined on site, a data pack only craftable on site, a discovery
-- technology (travel there) and a survey technology (researched with the data
-- pack) that the parent planet's discovery requires.

local resources = require("lib.resources")
local graphics = require("lib.graphics")

local satellite = {}

local SURFACE_PROPERTY = "duo-stars-satellite"

function satellite.define_surface_property()
  data:extend({{
    type = "surface-property",
    name = SURFACE_PROPERTY,
    default_value = 0,
    hidden = true,
  }})
end

local function on_site(id)
  return {{property = SURFACE_PROPERTY, min = id, max = id}}
end
--- Surface conditions: only on the satellite `id`.
satellite.on_site = on_site

local function parent_position(parent)
  local angle = parent.orientation * 2 * math.pi
  return {x = parent.distance * math.sin(angle), y = -parent.distance * math.cos(angle)}
end

-- Map generation: the given land tiles only (no water), rocks (or the
-- satellite's own decoratives and entities), the satellite ore.
local function map_gen(params)
  local settings = table.deepcopy(data.raw.planet.nauvis.map_gen_settings)
  -- this control brings rocks of the base game that the lists below do not name
  settings.autoplace_controls = params.own_rocks and {} or {rocks = {}}
  local tile_settings = {}
  for _, tile in pairs(params.tiles) do tile_settings[tile] = {} end
  local decoratives, entities = {}, {}
  for _, name in pairs(params.decoratives or {"medium-rock", "small-rock", "tiny-rock"}) do decoratives[name] = {} end
  for _, name in pairs(params.entities or {"big-rock", "huge-rock"}) do entities[name] = {} end
  settings.autoplace_settings = {
    tile = {settings = tile_settings},
    decorative = {settings = decoratives},
    entity = {settings = entities},
  }
  settings.cliff_settings = nil
  return settings
end

local function technology(params)
  local ingredients = {}
  for _, pack in pairs(params.packs) do table.insert(ingredients, {pack, 1}) end
  return {
    type = "technology",
    name = params.name,
    icons = params.icons,
    effects = params.effects,
    prerequisites = params.prerequisites,
    unit = {count = params.count, time = params.time or 30, ingredients = ingredients},
  }
end

--- params: name, id, parent, orientation, tiles, decoratives, entities, ore, product, pack_ingredients,
---   own_rocks (true: only the rocks it names, none of the base game),
---   discovery_prerequisites, discovery_packs, connections = {{from, to, length, asteroids}},
---   surface_properties, weather
function satellite.create(params)
  local name = params.name
  local parent = data.raw.planet[params.parent]

  local planet = table.deepcopy(parent)
  planet.name = name
  planet.order = parent.order .. "-ds"
  planet.icon = nil
  planet.icons = {{icon = graphics.path("planets/" .. name .. ".png"), icon_size = 64}}
  planet.starmap_icon = graphics.path("planets/starmap-" .. name .. ".png")
  planet.starmap_icon_size = 512
  planet.starmap_icons = nil
  planet.origin = parent_position(parent)
  planet.distance = 2.2
  planet.orientation = params.orientation
  planet.label_orientation = params.orientation
  planet.magnitude = 0.45
  planet.gravity_pull = 5
  planet.map_seed_offset = 1000 * params.id
  planet.map_gen_settings = map_gen(params)
  planet.pollutant_type = nil
  -- weather: keep the parent's falling snow or dust around the player.
  if not params.weather then
    planet.player_effects = nil
    planet.ticks_between_player_effects = nil
  end
  planet.surface_properties = params.surface_properties
  planet.surface_properties[SURFACE_PROPERTY] = params.id
  data:extend({planet})

  -- Exclusive ore, placed near the landing site and in a few patches.
  resources.ore{
    name = params.ore.name,
    tint = params.ore.tint,
    glow = params.ore.glow,
    map_color = params.ore.map_color,
    planet = name,
    starting = true,
    base_density = 8,
    spots_per_km2 = 6,
  }

  -- The metal and the survey data are the only things that leave a satellite.
  -- Their weight is set: Factorio would otherwise derive it from the ore,
  -- which is too heavy for any rocket, and pass it on to every alloy, part
  -- and tier 4-6 building made from them. 1 kg: 1000 per rocket.
  local product = params.product
  local pack = name .. "-data"
  data:extend({
    {
      type = "item",
      name = product.name,
      icons = graphics.icon(product.name),
      subgroup = "raw-material",
      order = "z[duo-stars]-s" .. params.id,
      stack_size = 100,
      weight = 1000,
    },
    {
      type = "recipe",
      name = product.name,
      categories = {"smelting"},
      energy_required = 6.4,
      enabled = false,
      allow_productivity = true,
      surface_conditions = on_site(params.id),
      ingredients = {{type = "item", name = params.ore.name, amount = 2}},
      results = {{type = "item", name = product.name, amount = 1}},
    },
    {
      type = "item",
      name = pack,
      icons = graphics.icon(pack),
      subgroup = "science-pack",
      order = "z[duo-stars]-" .. params.id,
      stack_size = 200,
      weight = 1000,
    },
    {
      type = "recipe",
      name = pack,
      energy_required = 10,
      enabled = false,
      surface_conditions = on_site(params.id),
      ingredients = params.pack_ingredients,
      results = {{type = "item", name = pack, amount = 1}},
    },
  })

  for _, connection in pairs(params.connections) do
    data:extend({{
      type = "space-connection",
      name = connection.from .. "-" .. connection.to,
      subgroup = "planet-connections",
      from = connection.from,
      to = connection.to,
      order = "z-" .. name,
      icons = table.deepcopy(planet.icons),
      length = connection.length,
      asteroid_spawn_definitions = table.deepcopy(data.raw["space-connection"][connection.asteroids].asteroid_spawn_definitions),
    }})
  end

  local icons = {{icon = planet.starmap_icon, icon_size = 512}}
  data:extend({
    technology{
      name = name .. "-discovery",
      icons = icons,
      effects = {
        {type = "unlock-space-location", space_location = name},
        {type = "unlock-recipe", recipe = product.name},
        {type = "unlock-recipe", recipe = pack},
      },
      prerequisites = params.discovery_prerequisites,
      packs = params.discovery_packs,
      count = 500,
      time = 60,
    },
    technology{
      name = name .. "-survey",
      icons = icons,
      effects = {{type = "nothing", effect_description = {"duo-stars.survey-effect", {"space-location-name." .. params.parent}}}},
      prerequisites = {name .. "-discovery"},
      packs = {pack},
      count = 200,
    },
  })

  -- The parent planet can only be reached once its satellite is surveyed.
  local discovery = data.raw.technology["planet-discovery-" .. params.parent]
  if discovery then table.insert(discovery.prerequisites, name .. "-survey") end
end

--- Lets every lab that accepts space science also accept the satellite packs.
function satellite.add_packs_to_labs()
  local packs = {}
  for name in pairs(data.raw.item) do
    if string.find(name, "^duo%-stars%-.+%-data$") then table.insert(packs, name) end
  end
  for _, lab in pairs(data.raw.lab) do
    local accepts_space = false
    for _, input in pairs(lab.inputs or {}) do
      if input == "space-science-pack" then accepts_space = true end
    end
    if accepts_space then
      for _, pack in pairs(packs) do table.insert(lab.inputs, pack) end
    end
  end
end

return satellite
