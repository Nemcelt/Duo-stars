-- Keeps the recipes of an old moon for the players who already lived there
-- (lib/moon-legacy.lua). A force lives on a moon when something of its own
-- stands there, or when it has surveyed it: the research alone does not count.
-- This is decided once per save and per change of a moon (a key of legacy.moons),
-- at the first load of the new moon: later, everyone who lands builds with the new recipes.

local legacy = require("lib.moon-legacy")

local moon_legacy = {}

local function settled(force, moon)
  local survey = force.technologies[moon .. "-survey"]
  if survey and survey.researched then return true end
  local planet = game.planets[moon]
  local surface = planet and planet.surface
  return surface ~= nil and surface.count_entities_filtered{force = force, limit = 1} > 0
end

-- Enables the old recipes whose research is done.
local function restore(force)
  -- Nothing decided yet: another script may act before this one after an update.
  if not storage.moon_settlers then return end
  for key, old in pairs(legacy.moons) do
    if storage.moon_settlers[key] and storage.moon_settlers[key][force.index] then
      for _, recipes in pairs({old.replaced, old.moved}) do
        for name, technology in pairs(recipes) do
          local recipe, research = force.recipes[name], force.technologies[technology]
          if recipe and research and research.researched then recipe.enabled = true end
        end
      end
    end
  end
end

--- Decides who keeps the old recipes `key` now, whatever was decided before (tools/selftest).
function moon_legacy.decide(key)
  storage.moon_settlers[key] = {}
  for _, force in pairs(game.forces) do
    if settled(force, legacy.moons[key].moon or key) then storage.moon_settlers[key][force.index] = true end
    restore(force)
  end
end

--- True when `force` keeps the old recipes `key`.
function moon_legacy.kept(force, key)
  return storage.moon_settlers[key][force.index] == true
end

-- A new game has nobody on the moons.
function moon_legacy.on_init()
  storage.moon_settlers = {}
  for key in pairs(legacy.moons) do storage.moon_settlers[key] = {} end
end

function moon_legacy.on_configuration_changed()
  -- 0.23.0 only knew Lumen.
  storage.moon_settlers = storage.moon_settlers or {["duo-stars-lumen"] = storage.lumen_settlers}
  storage.lumen_settlers = nil
  -- Who comes from before the first change of a moon never had what came in between.
  local skipped = {}
  for key, old in pairs(legacy.moons) do skipped[key] = old.moon ~= nil and storage.moon_settlers[old.moon] == nil end
  for key in pairs(legacy.moons) do
    if not storage.moon_settlers[key] then
      if skipped[key] then storage.moon_settlers[key] = {} else moon_legacy.decide(key) end
    end
  end
  for _, force in pairs(game.forces) do restore(force) end
end

moon_legacy.events = {
  [defines.events.on_technology_effects_reset] = function(event) restore(event.force) end,
  [defines.events.on_research_finished] = function(event) restore(event.research.force) end,
  [defines.events.on_forces_merged] = function(event)
    for _, settlers in pairs(storage.moon_settlers) do
      if settlers[event.source_index] then settlers[event.destination.index] = true end
      settlers[event.source_index] = nil
    end
    restore(event.destination)
  end,
}

return moon_legacy
