-- Deep deposits now need the Deep mining research: a force that already mines
-- one keeps its outposts running and gets the research.
local TECHNOLOGY = "duo-stars-deep-mining"
local DEEP = "^duo%-stars%-deep"

local function mines_deep(force)
  for _, surface in pairs(game.surfaces) do
    for _, drill in pairs(surface.find_entities_filtered{type = "mining-drill", force = force}) do
      local reaches = false
      for category in pairs(drill.prototype.resource_categories or {}) do
        if string.find(category, DEEP) then reaches = true end
      end
      if reaches then
        for _, resource in pairs(surface.find_entities_filtered{type = "resource", area = drill.mining_area}) do
          if string.find(resource.prototype.resource_category, DEEP) then return true end
        end
      end
    end
  end
  return false
end

for _, force in pairs(game.forces) do
  local technology = force.technologies[TECHNOLOGY]
  if technology and not technology.researched and mines_deep(force) then technology.researched = true end
end
