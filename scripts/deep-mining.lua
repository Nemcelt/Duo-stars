-- Deep mining research (prototypes/deep-mining.lua): a drill or pumpjack
-- placed on a deep deposit stays stopped, with a status that says why, until
-- its force has done the research.
--
-- Factorio has no research effect for resource categories. Nothing is stored:
-- a drill is checked when it is built, and all of them when the research
-- changes. A drill that covers both a normal and a deep deposit is stopped too.

local config = require("prototypes.tiers.config").deep_mining

local deep_mining = {}

local DEEP = "^duo%-stars%-deep"

local function unlocked(force)
  local technology = force.technologies[config.technology]
  return technology == nil or technology.researched
end

-- Drills that can mine a deep deposit, by their resource categories (planet
-- add-ons included): {name, ...}.
local drill_names
local function deep_drills()
  if not drill_names then
    drill_names = {}
    for name, prototype in pairs(prototypes.get_entity_filtered({{filter = "type", type = "mining-drill"}})) do
      for category in pairs(prototype.resource_categories or {}) do
        if string.find(category, DEEP) then
          table.insert(drill_names, name)
          break
        end
      end
    end
  end
  return drill_names
end

--- True when a deep deposit lies in the mining area of `drill`. A drill sees
--- its resource only once it works, so look under it.
function deep_mining.on_deposit(drill)
  for _, resource in pairs(drill.surface.find_entities_filtered{type = "resource", area = drill.mining_area}) do
    if string.find(resource.prototype.resource_category, DEEP) then return true end
  end
  return false
end

local function update(drill)
  local locked = not unlocked(drill.force) and deep_mining.on_deposit(drill)
  if locked == drill.disabled_by_script then return end
  drill.disabled_by_script = locked
  drill.custom_status = locked and {
    diode = defines.entity_status_diode.red,
    label = {"duo-stars.deep-mining-locked"},
  } or nil
end

--- Checks every drill of `force` (all forces without it).
local function refresh(force)
  local names = deep_drills()
  if #names == 0 then return end
  for _, surface in pairs(game.surfaces) do
    for _, drill in pairs(surface.find_entities_filtered{name = names, force = force}) do update(drill) end
  end
end

local function refresh_all() refresh() end

local function on_built(event)
  local entity = event.entity or event.destination
  if not (entity and entity.valid and entity.type == "mining-drill") then return end
  for category in pairs(entity.prototype.resource_categories or {}) do
    if string.find(category, DEEP) then return update(entity) end
  end
end

local function on_research(event)
  if event.research.name == config.technology then refresh(event.research.force) end
end

deep_mining.on_configuration_changed = refresh_all

deep_mining.events = {
  [defines.events.on_built_entity] = on_built,
  [defines.events.on_robot_built_entity] = on_built,
  [defines.events.script_raised_built] = on_built,
  [defines.events.script_raised_revive] = on_built,
  [defines.events.on_entity_cloned] = on_built,
  [defines.events.on_research_finished] = on_research,
  [defines.events.on_research_reversed] = on_research,
  [defines.events.on_force_reset] = function(event) refresh(event.force) end,
  [defines.events.on_forces_merged] = function(event) refresh(event.destination) end,
}

return deep_mining
