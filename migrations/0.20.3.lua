-- Discovering Lumen lets players travel to the space platforms: the forces that
-- already discovered it were stuck on Nauvis.
for _, force in pairs(game.forces) do
  local discovery = force.technologies["duo-stars-lumen-discovery"]
  if discovery and discovery.researched then force.unlock_travel_to_space_platforms = true end
end

-- The mutant stromatolites never grew on Muta: they appear where it is already
-- explored.
local muta = game.planets["duo-stars-muta"]
local surface = muta and muta.surface
if surface and surface.count_entities_filtered{name = "duo-stars-muta-rock", limit = 1} == 0 then
  surface.regenerate_entity("duo-stars-muta-rock")
end
