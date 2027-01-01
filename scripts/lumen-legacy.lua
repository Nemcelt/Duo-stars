-- Keeps the recipes of the old Lumen for the players who already lived there
-- (lib/lumen-legacy.lua). A force lives on Lumen when something of its own
-- stands there, or when it has surveyed the moon: the research alone does not
-- count. This is decided once per save, at the first load of the new Lumen:
-- later, everyone who lands builds with the new recipes.

local legacy = require("lib.lumen-legacy")

local lumen_legacy = {}

local LUMEN = "duo-stars-lumen"

local function settled(force)
  local survey = force.technologies[LUMEN .. "-survey"]
  if survey and survey.researched then return true end
  local planet = game.planets[LUMEN]
  local surface = planet and planet.surface
  return surface ~= nil and surface.count_entities_filtered{force = force, limit = 1} > 0
end

-- Enables the old recipes whose research is done.
local function restore(force)
  if not storage.lumen_settlers[force.index] then return end
  for _, recipes in pairs({legacy.replaced, legacy.moved}) do
    for name, technology in pairs(recipes) do
      local recipe, research = force.recipes[name], force.technologies[technology]
      if recipe and research and research.researched then recipe.enabled = true end
    end
  end
end

--- Decides who lives on Lumen now, whatever was decided before (tools/selftest).
function lumen_legacy.decide()
  storage.lumen_settlers = {}
  for _, force in pairs(game.forces) do
    if settled(force) then storage.lumen_settlers[force.index] = true end
    restore(force)
  end
end

--- True when `force` keeps the recipes of the old Lumen.
function lumen_legacy.kept(force)
  return storage.lumen_settlers[force.index] == true
end

-- A new game has nobody on Lumen.
function lumen_legacy.on_init() storage.lumen_settlers = {} end

function lumen_legacy.on_configuration_changed()
  if not storage.lumen_settlers then return lumen_legacy.decide() end
  for _, force in pairs(game.forces) do restore(force) end
end

lumen_legacy.events = {
  [defines.events.on_technology_effects_reset] = function(event) restore(event.force) end,
  [defines.events.on_research_finished] = function(event) restore(event.research.force) end,
  [defines.events.on_forces_merged] = function(event)
    if storage.lumen_settlers[event.source_index] then storage.lumen_settlers[event.destination.index] = true end
    storage.lumen_settlers[event.source_index] = nil
    restore(event.destination)
  end,
}

return lumen_legacy
