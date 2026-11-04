-- Temporary looks of the Nauvis petrochemistry buildings, until their 3D
-- models exist (tools/models): a tinted vanilla sprite, and an icon made of
-- the vanilla icon (tinted too) with the building's main fluid in a corner.
--
-- Everything about how a building looks is in this file. To swap in the real
-- sprites, change the building's entry in `looks.buildings` (or give it a
-- `graphics` function returning its graphics_set and icons); nothing else
-- refers to the vanilla sprites.

local graphics = require("lib.graphics")

local looks = {}

local function tinted(node, tint)
  local copy = table.deepcopy(node)
  graphics.tint_sprites(copy, tint)
  return copy
end

-- Vanilla building icon, tinted, with the fluid in the top-right corner (the
-- tier number goes bottom-right and the material mark top-left).
local function icons(icon_item, fluid, tint)
  local layers = graphics.base_icons(data.raw.item[icon_item])
  for _, layer in pairs(layers) do layer.tint = tint end
  table.insert(layers, {icon = graphics.path("icons/" .. fluid .. ".png"), icon_size = 64, scale = 0.25, shift = {8, -8}})
  return layers
end

-- graphics_set of a vanilla crafting machine or furnace.
local function machine(type, name)
  return function(tint)
    return tinted(data.raw[type][name].graphics_set, tint)
  end
end

-- graphics_set from a vertical 3x5 generator (steam engine, steam turbine):
-- its north and east pictures become the four directions of the machine.
local function column(name)
  return function(tint)
    local pictures = data.raw.generator[name].pictures
    local vertical = tinted(pictures.north.animation, tint)
    local horizontal = tinted(pictures.east.animation, tint)
    return {animation = {north = vertical, east = horizontal, south = vertical, west = horizontal}}
  end
end

-- One entry per building: the vanilla look it borrows, the icon it starts
-- from, the fluid shown on the icon, and the tint.
looks.buildings = {
  ["duo-stars-gas-plant"] = {sprite = machine("assembling-machine", "oil-refinery"), icon = "oil-refinery",
    fluid = "duo-stars-natural-gas", tint = {r = 0.80, g = 1.00, b = 0.70, a = 1}},
  ["duo-stars-steam-cracker"] = {sprite = column("steam-engine"), icon = "steam-engine",
    fluid = "duo-stars-ethylene", tint = {r = 1.00, g = 0.80, b = 0.95, a = 1}},
  ["duo-stars-chlor-alkali-cell"] = {sprite = machine("assembling-machine", "chemical-plant"), icon = "chemical-plant",
    fluid = "duo-stars-chlorine", tint = {r = 0.90, g = 1.00, b = 0.55, a = 1}},
  ["duo-stars-air-separator"] = {sprite = column("steam-turbine"), icon = "steam-turbine",
    fluid = "duo-stars-oxygen", tint = {r = 0.70, g = 0.85, b = 1.00, a = 1}},
  ["duo-stars-arc-furnace"] = {sprite = machine("furnace", "electric-furnace"), icon = "electric-furnace",
    fluid = "duo-stars-nitric-acid", tint = {r = 0.85, g = 0.70, b = 1.00, a = 1}},
  ["duo-stars-oxygen-converter"] = {sprite = machine("furnace", "electric-furnace"), icon = "electric-furnace",
    fluid = "duo-stars-oxygen", tint = {r = 1.00, g = 0.72, b = 0.50, a = 1}},
  ["duo-stars-cooling-tower"] = {sprite = machine("assembling-machine", "assembling-machine-3"), icon = "assembling-machine-3",
    fluid = "duo-stars-glycol", tint = {r = 0.70, g = 1.00, b = 0.95, a = 1}},
}

--- Gives `proto` (a crafting machine) its look; returns the icons for its item.
function looks.apply(proto)
  local look = looks.buildings[proto.name]
  local icon_layers
  if look.graphics then
    proto.graphics_set, icon_layers = look.graphics()
  else
    proto.graphics_set = look.sprite(look.tint)
    icon_layers = icons(look.icon, look.fluid, look.tint)
  end
  proto.graphics_set_flipped = nil
  proto.icon = nil
  proto.icons = icon_layers
  return table.deepcopy(icon_layers)
end

return looks
