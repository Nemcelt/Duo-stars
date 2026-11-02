-- Adjustable inserters: every inserter accepts custom pickup and drop
-- positions, set through the Duo Stars panel next to the inserter GUI.
-- The long-handed inserter becomes redundant and is removed from the game.

for _, inserter in pairs(data.raw.inserter) do
  inserter.allow_custom_vectors = true
end

local long_handed = "long-handed-inserter"

if data.raw.recipe[long_handed] then
  data.raw.recipe[long_handed].hidden = true
  data.raw.recipe[long_handed].enabled = false
end
if data.raw.item[long_handed] then
  data.raw.item[long_handed].hidden = true
end

for _, technology in pairs(data.raw.technology) do
  if technology.effects then
    for i = #technology.effects, 1, -1 do
      local effect = technology.effects[i]
      if effect.type == "unlock-recipe" and effect.recipe == long_handed then
        table.remove(technology.effects, i)
      end
    end
  end
end
