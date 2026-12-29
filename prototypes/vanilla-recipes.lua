-- Vanilla recipes that now need the new materials. The research unlocking a
-- changed recipe also requires the research unlocking each new ingredient.

local changes = {
  -- Electronics: tin wire in every circuit, silicon in the advanced ones.
  ["electronic-circuit"] = {add = {{"duo-stars-tin-wire", 1}}},
  ["advanced-circuit"] = {add = {{"duo-stars-silicon-wafer", 1}, {"duo-stars-solder", 2}}},
  ["processing-unit"] = {add = {{"duo-stars-silicon-wafer", 2}}},
  -- Mechanics: bronze gears and pipes where things move or carry fluid.
  ["engine-unit"] = {replace = {["iron-gear-wheel"] = "duo-stars-bronze-gear-wheel"}},
  ["fast-transport-belt"] = {replace = {["iron-gear-wheel"] = "duo-stars-bronze-gear-wheel"}},
  ["assembling-machine-2"] = {replace = {["iron-gear-wheel"] = "duo-stars-bronze-gear-wheel"}},
  ["pump"] = {replace = {["pipe"] = "duo-stars-bronze-pipe"}},
  -- Optics.
  ["small-lamp"] = {add = {{"duo-stars-glass", 1}}},
  ["radar"] = {add = {{"duo-stars-lens", 1}}},
  ["solar-panel"] = {add = {{"duo-stars-glass", 5}}},
  ["laser-turret"] = {add = {{"duo-stars-lens", 2}}},
  -- Lead.
  ["battery"] = {add = {{"duo-stars-lead-plate", 1}}},
  ["nuclear-reactor"] = {add = {{"duo-stars-lead-shielding", 100}}},
  ["uranium-fuel-cell"] = {add = {{"duo-stars-lead-plate", 2}}},
}

require("lib.recipes").change(changes)

-- Steel: 2 steel plates instead of 1 for the same iron and time, in furnaces
-- (5 iron plates) and in the foundry (30 molten iron). The oxygen converter
-- (prototypes/petrochemistry) keeps its lead over the furnace.
for _, name in pairs({"steel-plate", "casting-steel"}) do
  data.raw.recipe[name].results = {{type = "item", name = "steel-plate", amount = 2}}
end

-- Red circuits a little faster: 5 s instead of 6 (owner's request).
data.raw.recipe["advanced-circuit"].energy_required = 5

-- Flying robot frames a little faster and cheaper: 17 s instead of 20, 1
-- battery instead of 2 and 2 green circuits instead of 3 (owner's request).
local frame = data.raw.recipe["flying-robot-frame"]
frame.energy_required = 17
for _, ingredient in pairs(frame.ingredients) do
  if ingredient.name == "battery" then ingredient.amount = 1 end
  if ingredient.name == "electronic-circuit" then ingredient.amount = 2 end
end
