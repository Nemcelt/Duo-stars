-- Trade parts (docs/NAUVIS.md, part C): on top of its frame and control
-- board, a tier 2 to 6 building needs one part of its trade, made of the
-- tier's materials. Five trades:
--   mechanics  bearing      assemblers, drills, inserters, trains, centrifuge, recycler
--   fluids     valve block  pumps, oil and gas buildings, tanks, petrochemistry
--   electric   stator       poles, solar, accumulators, engines and turbines
--   heat       refractory   furnaces, boilers, reactor, arc furnace, converter
--   defense    sight        turrets, artillery, radar, walls
-- Each building line says its trade (`trade` in prototypes/tiers/lines.lua);
-- how many parts a building takes is in prototypes/tiers/config.lua
-- (config.trade_parts). Tier N parts come with the tier N components research.
-- Only Nauvis materials and the satellites' metals go in: the parts are made
-- on Nauvis.

local recipes = require("lib.recipes")

data:extend({
  {type = "item-subgroup", name = "duo-stars-trade-parts", group = "intermediate-products", order = "a-ds4"},
})

-- parts[trade] = {item prefix, order letter, {[tier] = {time, ingredients}}}.
-- An ingredient is {name, amount} or {name, amount, "fluid"}.
local parts = {
  mechanics = {"duo-stars-bearing", "a", {
    [2] = {2, {{"duo-stars-bronze", 2}, {"steel-plate", 1}}},
    [3] = {3, {{"duo-stars-bronze", 3}, {"steel-plate", 1}, {"lubricant", 20, "fluid"}}},
    [4] = {3, {{"duo-stars-titanium-gear-wheel", 2}, {"duo-stars-titanium-plate", 2}}},
    [5] = {4, {{"duo-stars-argenfer", 3}, {"duo-stars-titanium-gear-wheel", 1}}},
    [6] = {5, {{"duo-stars-cryolithe", 2}, {"duo-stars-argenfer", 1}}},
  }},
  fluids = {"duo-stars-valve-block", "b", {
    [2] = {2, {{"duo-stars-bronze-pipe", 4}, {"iron-gear-wheel", 1}}},
    [3] = {3, {{"duo-stars-bronze-pipe", 4}, {"duo-stars-pvc", 1}}},
    [4] = {3, {{"duo-stars-titanium-pipe", 4}, {"duo-stars-pvc", 1}}},
    [5] = {4, {{"duo-stars-goldanium", 1}, {"duo-stars-titanium-pipe", 2}}},
    [6] = {5, {{"duo-stars-cryolithe", 2}, {"duo-stars-titanium-pipe", 2}}},
  }},
  electric = {"duo-stars-stator", "c", {
    [2] = {2, {{"duo-stars-tin-wire", 8}, {"iron-plate", 2}}},
    [3] = {3, {{"duo-stars-tin-wire", 8}, {"duo-stars-pvc", 1}, {"steel-plate", 1}}},
    [4] = {3, {{"duo-stars-titanium-plate", 2}, {"duo-stars-tin-wire", 8}, {"duo-stars-pvc", 1}}},
    [5] = {4, {{"duo-stars-gold-wire", 8}, {"duo-stars-titanium-plate", 2}}},
    [6] = {5, {{"duo-stars-cryonite-lens", 1}, {"duo-stars-gold-wire", 6}}},
  }},
  heat = {"duo-stars-refractory", "d", {
    [2] = {2, {{"stone-brick", 4}, {"duo-stars-quartz", 2}}},
    [3] = {3, {{"duo-stars-silicon", 2}, {"stone-brick", 4}}},
    [4] = {3, {{"duo-stars-titacier", 2}, {"stone-brick", 4}}},
    [5] = {4, {{"duo-stars-goldanium", 1}, {"stone-brick", 4}}},
    [6] = {5, {{"duo-stars-cryolithe", 2}, {"stone-brick", 4}}},
  }},
  defense = {"duo-stars-sight", "e", {
    [2] = {2, {{"duo-stars-lens", 1}, {"electronic-circuit", 2}}},
    [3] = {3, {{"duo-stars-lens", 2}, {"advanced-circuit", 1}}},
    [4] = {3, {{"duo-stars-titanium-plate", 2}, {"duo-stars-lens", 2}, {"advanced-circuit", 1}}},
    [5] = {4, {{"duo-stars-silver-paste", 2}, {"duo-stars-lens", 2}}},
    [6] = {5, {{"duo-stars-cryonite-lens", 2}, {"duo-stars-silver-paste", 1}}},
  }},
}

local unlocks = {}
for _, part in pairs(parts) do
  local prefix, order, tiers = part[1], part[2], part[3]
  for tier, def in pairs(tiers) do
    local name = prefix .. "-" .. tier
    local ingredients, fluid = {}, false
    for _, ingredient in pairs(def[2]) do
      table.insert(ingredients, {type = ingredient[3] or "item", name = ingredient[1], amount = ingredient[2]})
      fluid = fluid or ingredient[3] == "fluid"
    end
    data:extend({
      recipes.item(name, "duo-stars-trade-parts", order .. tier, 50),
      {
        type = "recipe", name = name, enabled = false, allow_productivity = true,
        energy_required = def[1],
        categories = fluid and {"crafting-with-fluid"} or nil,
        ingredients = ingredients,
        results = {{type = "item", name = name, amount = 1}},
      },
    })
    unlocks[tier] = unlocks[tier] or {}
    table.insert(unlocks[tier], name)
  end
end

-- With the frames and boards of the same tier (and the research of each ingredient).
for tier, names in pairs(unlocks) do
  table.sort(names)
  recipes.unlock("duo-stars-tier-" .. tier .. "-components", names)
end
