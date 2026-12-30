-- Each piece of personal equipment has its own research per tier; one research
-- per tier unlocked them all. 0.20.6.json renamed that one after the
-- exoskeleton, which has a recipe at every tier from 2 to 6. The others take
-- its state: a force keeps exactly the tiers it had.
local LINES = {"battery-equipment", "energy-shield-equipment", "personal-laser-defense-equipment",
  "personal-roboport-equipment", "solar-panel-equipment", "reactor-equipment"}

for _, force in pairs(game.forces) do
  for tier = 2, 6 do
    local before = force.technologies["duo-stars-tier-" .. tier .. "-exoskeleton-equipment"]
    if before and before.researched then
      for _, line in pairs(LINES) do
        local technology = force.technologies["duo-stars-tier-" .. tier .. "-" .. line]
        if technology and not technology.researched then technology.researched = true end
      end
    end
  end
end
