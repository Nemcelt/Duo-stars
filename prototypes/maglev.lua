-- Maglev train: locomotive, cargo and fluid wagons, battery and charging
-- post. Balance and names: lib/maglev.lua. Runtime (charging a parked train,
-- people on the track): scripts/maglev.lua. Unlocked by the bonus research of
-- the Rail network project (lib/projects.lua).
--
-- The vehicles start from the vanilla ones: same rails, stations, signals and
-- couplers. They get their looks from prototypes/looks/maglev_*.lua.

local graphics = require("lib.graphics")
local maglev = require("lib.maglev")
local sounds = require("prototypes.maglev-sounds")

local SUBGROUP = "duo-stars-maglev"
local RED = {r = 0.92, g = 0.07, b = 0, a = 1}

data:extend({
  {type = "item-subgroup", name = SUBGROUP, group = "logistics", order = "e-maglev"}, -- after the trains
  {type = "fuel-category", name = maglev.CATEGORY},
  {type = "recipe-category", name = maglev.CATEGORY},
})

---------------------------------------------------------------- vehicles

-- No wheels, no sleepers knocking, no diesel and no brake smoke: its own
-- sounds come from prototypes/maglev-sounds.lua.
local function floats(vehicle)
  vehicle.wheels = nil
  vehicle.drive_over_tie_trigger = nil
  vehicle.drive_over_elevated_tie_trigger = nil
  vehicle.working_sound = nil
  vehicle.elevated_rail_sound = nil
  vehicle.stop_trigger = nil
  vehicle.factoriopedia_simulation = nil
  vehicle.friction_force = maglev.friction
  vehicle.air_resistance = maglev.air_resistance
  vehicle.color = table.deepcopy(RED)
end

local function vehicle(prototype_type, base, name)
  local proto = table.deepcopy(data.raw[prototype_type][base])
  proto.name = name
  proto.minable = {mining_time = 0.5, result = name}
  floats(proto)
  return proto
end

local locomotive = vehicle("locomotive", "locomotive", maglev.LOCOMOTIVE)
locomotive.max_speed = maglev.speed
locomotive.quality_affects_max_speed = false
locomotive.max_power = maglev.power .. "MW"
locomotive.weight = maglev.weight
locomotive.braking_force = maglev.braking.locomotive
locomotive.reversing_power_modifier = 1
locomotive.energy_source = {type = "burner", fuel_categories = {maglev.CATEGORY}, effectivity = 1,
  fuel_inventory_size = 1, burnt_inventory_size = 1}
locomotive.icons_positioning = nil
sounds.locomotive(locomotive)

-- A wagon without a max_speed does not count in the speed of its train: the
-- Maglev pulls it at full speed, and it gives nothing to a standard one.
local cargo = vehicle("cargo-wagon", "cargo-wagon", maglev.CARGO_WAGON)
local fluid = vehicle("fluid-wagon", "fluid-wagon", maglev.FLUID_WAGON)
for _, wagon in pairs({cargo, fluid}) do
  wagon.max_speed = nil
  wagon.braking_force = maglev.braking.wagon
end
-- The hatches of the vanilla wagon do not fit this one.
cargo.horizontal_doors, cargo.vertical_doors = nil, nil
cargo.door_opening_sound, cargo.door_closing_sound = nil, nil

---------------------------------------------------------------- charging post

local post = table.deepcopy(data.raw.furnace["electric-furnace"])
post.name = maglev.CHARGER
post.minable = {mining_time = 0.5, result = maglev.CHARGER}
post.next_upgrade = nil
post.fast_replaceable_group = nil
post.crafting_categories = {maglev.CATEGORY}
post.crafting_speed = 1
post.energy_usage = maglev.charger.power .. "MW"
post.energy_source = {type = "electric", usage_priority = "secondary-input", drain = "20kW"}
post.module_slots = 0
post.allowed_effects = {}
post.effect_receiver = {uses_module_effects = false, uses_beacon_effects = false, uses_surface_effects = false}
post.icons_positioning = nil
post.icon_draw_specification = {shift = {0, -0.1}}
sounds.charger(post)

-- What the trains draw from the network: a buffer of one second that the
-- script empties into them. It stands inside the post and goes with it.
local power = {
  type = "electric-energy-interface",
  name = maglev.CHARGER_POWER,
  localised_name = {"entity-name." .. maglev.CHARGER},
  icon = graphics.path("icons/families/maglev-charger-1.png"),
  icon_size = 64,
  hidden = true,
  hidden_in_factoriopedia = true,
  flags = {"placeable-neutral", "placeable-off-grid", "not-on-map", "not-blueprintable", "not-deconstructable",
    "not-repairable", "not-in-kill-statistics", "hide-alt-info"},
  max_health = 1,
  collision_box = {{-0.4, -0.4}, {0.4, 0.4}},
  collision_mask = {layers = {}},
  selectable_in_game = false,
  gui_mode = "none",
  allow_copy_paste = false,
  energy_source = {type = "electric", usage_priority = "secondary-input", buffer_capacity = maglev.charger.power .. "MJ",
    input_flow_limit = maglev.charger.power .. "MW", output_flow_limit = "0W", render_no_power_icon = false,
    render_no_network_icon = false},
  energy_production = "0W",
  energy_usage = "0W",
}

data:extend({locomotive, cargo, fluid, post, power})

---------------------------------------------------------------- items and recipes

-- Icons of the vehicles and the post: their look (looks.apply_singles).
local ICON_FROM = {
  [maglev.LOCOMOTIVE] = data.raw["item-with-entity-data"]["locomotive"],
  [maglev.CARGO_WAGON] = data.raw["item-with-entity-data"]["cargo-wagon"],
  [maglev.FLUID_WAGON] = data.raw["item-with-entity-data"]["fluid-wagon"],
  [maglev.CHARGER] = data.raw.item["electric-furnace"],
}

local function battery_icon(name)
  return {{icon = graphics.path("icons/families/item-" .. name .. "-1.png"), icon_size = 64}}
end

for index, name in ipairs(maglev.ORDER) do
  local item
  if ICON_FROM[name] then
    item = table.deepcopy(ICON_FROM[name])
    item.name = name
    item.place_result = name
  else
    item = {type = "item", name = name, icons = battery_icon("maglev-battery-empty"), stack_size = 1,
      flags = {"not-stackable"}}
  end
  item.subgroup = SUBGROUP
  item.order = string.format("a-%02d", index)
  local recipe = maglev.recipes[name]
  local ingredients = {}
  for _, entry in ipairs(recipe.ingredients) do
    table.insert(ingredients, {type = "item", name = entry[1], amount = entry[2]})
  end
  data:extend({item, {
    type = "recipe",
    name = name,
    enabled = false,
    energy_required = recipe.time,
    ingredients = ingredients,
    results = {{type = "item", name = name, amount = 1}},
  }})
end

data:extend({
  {
    type = "item",
    name = maglev.BATTERY,
    icons = battery_icon("maglev-battery"),
    subgroup = SUBGROUP,
    order = "b",
    stack_size = 1,
    flags = {"not-stackable"},
    fuel_categories = {maglev.CATEGORY},
    fuel_value = maglev.battery .. "MJ",
    burnt_result = maglev.EMPTY_BATTERY,
    auto_recycle = false,
  },
  {
    type = "recipe",
    name = maglev.CHARGE_RECIPE,
    icons = battery_icon("maglev-battery"),
    categories = {maglev.CATEGORY},
    subgroup = SUBGROUP,
    order = "b",
    enabled = false,
    energy_required = maglev.battery / maglev.charger.power,
    ingredients = {{type = "item", name = maglev.EMPTY_BATTERY, amount = 1}},
    results = {{type = "item", name = maglev.BATTERY, amount = 1}},
    hide_from_player_crafting = true,
    allow_productivity = false,
    allow_decomposition = false,
    auto_recycle = false,
  },
})
