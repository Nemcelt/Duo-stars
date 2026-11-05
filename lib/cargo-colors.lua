-- Wagon colour of the main cargo (scripts/train-cargo.lua), by item or fluid
-- name. Items missing here take the map colour of the ore they are mined
-- from, fluids their own base colour, anything else the neutral colour.
-- Alpha 0.5, like the vanilla locomotive colour: the mask stays readable.

local function rgb(r, g, b) return {r = r / 255, g = g / 255, b = b / 255, a = 0.5} end

local colors = {}

colors.neutral = rgb(150, 150, 150)

colors.items = {
  -- ores and raw materials
  ["iron-ore"] = rgb(80, 120, 170),
  ["copper-ore"] = rgb(205, 110, 60),
  ["stone"] = rgb(175, 150, 110),
  ["coal"] = rgb(35, 35, 35),
  ["uranium-ore"] = rgb(90, 210, 40),
  ["wood"] = rgb(130, 85, 45),
  ["duo-stars-lead-ore"] = rgb(95, 95, 120),
  ["duo-stars-tin-ore"] = rgb(200, 205, 210),
  ["duo-stars-quartz"] = rgb(235, 225, 240),
  -- plates and intermediates
  ["iron-plate"] = rgb(140, 160, 185),
  ["copper-plate"] = rgb(225, 125, 70),
  ["steel-plate"] = rgb(205, 210, 215),
  ["stone-brick"] = rgb(190, 165, 120),
  ["duo-stars-lead-plate"] = rgb(110, 110, 135),
  ["duo-stars-tin-plate"] = rgb(220, 225, 230),
  ["duo-stars-bronze"] = rgb(185, 125, 55),
  ["duo-stars-glass"] = rgb(170, 220, 230),
  ["duo-stars-titanium-plate"] = rgb(170, 175, 195),
  ["plastic-bar"] = rgb(245, 245, 245),
  ["sulfur"] = rgb(235, 215, 40),
  ["solid-fuel"] = rgb(90, 70, 50),
  ["rocket-fuel"] = rgb(230, 80, 30),
  ["nuclear-fuel"] = rgb(60, 230, 60),
  ["uranium-235"] = rgb(30, 255, 30),
  ["uranium-238"] = rgb(70, 130, 40),
  ["iron-gear-wheel"] = rgb(120, 135, 150),
  ["copper-cable"] = rgb(215, 115, 55),
  ["electronic-circuit"] = rgb(60, 180, 60),
  ["advanced-circuit"] = rgb(200, 40, 40),
  ["processing-unit"] = rgb(40, 90, 210),
  ["low-density-structure"] = rgb(220, 160, 90),
  ["concrete"] = rgb(125, 125, 125),
  ["refined-concrete"] = rgb(95, 95, 105),
  ["landfill"] = rgb(115, 95, 65),
  ["explosives"] = rgb(200, 60, 40),
  ["battery"] = rgb(230, 190, 50),
  -- science packs
  ["automation-science-pack"] = rgb(220, 40, 40),
  ["logistic-science-pack"] = rgb(60, 200, 60),
  ["military-science-pack"] = rgb(70, 70, 80),
  ["chemical-science-pack"] = rgb(60, 180, 230),
  ["production-science-pack"] = rgb(170, 60, 200),
  ["utility-science-pack"] = rgb(240, 200, 40),
  ["space-science-pack"] = rgb(240, 240, 240),
}

-- Fluids whose base colour is too pale or too close to another one on a wagon.
colors.fluids = {
  ["water"] = rgb(40, 110, 230),
  ["crude-oil"] = rgb(30, 25, 30),
  ["heavy-oil"] = rgb(170, 70, 20),
  ["light-oil"] = rgb(235, 170, 40),
  ["petroleum-gas"] = rgb(130, 60, 140),
  ["lubricant"] = rgb(50, 170, 60),
  ["sulfuric-acid"] = rgb(220, 220, 40),
  ["steam"] = rgb(220, 220, 225),
}

return colors
