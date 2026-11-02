-- 0.7.0 splits the grouped tier technologies ("Defenses tier 2"...) into one
-- technology per building. A technology whose recipes were already unlocked
-- by the old grouped research counts as researched.

for _, force in pairs(game.forces) do
  for name, technology in pairs(force.technologies) do
    if string.sub(name, 1, 10) == "duo-stars-" and not technology.researched then
      local effects = technology.prototype.effects
      local all_unlocked = #effects > 0
      for _, effect in pairs(effects) do
        if effect.type ~= "unlock-recipe" or not force.recipes[effect.recipe].enabled then
          all_unlocked = false
          break
        end
      end
      if all_unlocked then technology.researched = true end
    end
  end
end
