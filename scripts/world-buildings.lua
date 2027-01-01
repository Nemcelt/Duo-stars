-- Buildings of the planet add-ons (docs/ADDONS.md), told apart without naming
-- any add-on: a declared world is a planet with a surface property of its own
-- (lib/worlds.lua), and the mod that made this planet made its buildings.
-- Their tiers 2 to 6 are made by Duo Stars, in the replaceable group named
-- after the add-on's building.

local world_buildings = {}

local PROPERTY = "^duo%-stars%-world%-"

-- Both only depend on the prototypes: rebuilt at each load, the same for everyone.
local mods
local known = {}

local function world_mods()
  if mods then return mods end
  mods = {}
  for name, planet in pairs(game.planets) do
    for property in pairs(planet.prototype.surface_properties or {}) do
      if string.find(property, PROPERTY) then mods[prototypes.get_history("planet", name).created] = true end
    end
  end
  return mods
end

local function made_by_world(entity)
  return entity ~= nil and world_mods()[prototypes.get_history(entity.type, entity.name).created] == true
end

--- True for the planet of an add-on.
function world_buildings.is_world(planet)
  for property in pairs(planet.prototype.surface_properties or {}) do
    if string.find(property, PROPERTY) then return true end
  end
  return false
end

--- True when `entity` (a prototype) is a building of a planet add-on, whatever its tier.
function world_buildings.is(entity)
  if known[entity.name] == nil then
    local group = entity.fast_replaceable_group
    known[entity.name] = made_by_world(entity)
      or (group ~= nil and group ~= "" and made_by_world(prototypes.entity[group]))
  end
  return known[entity.name]
end

return world_buildings
