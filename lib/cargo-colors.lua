-- Wagon colour of the main cargo (scripts/train-cargo.lua): only ores and
-- fluids colour a wagon. Ores missing here take the map colour of their
-- resource, fluids their own base colour; any other cargo leaves the wagon
-- its own colour (its icon still shows).
-- Alpha 0.5, like the vanilla locomotive colour: the mask stays readable.

local function rgb(r, g, b) return {r = r / 255, g = g / 255, b = b / 255, a = 0.5} end

local colors = {}

colors.neutral = rgb(150, 150, 150)

colors.items = {
  -- ores
  ["iron-ore"] = rgb(80, 120, 170),
  ["copper-ore"] = rgb(205, 110, 60),
  ["stone"] = rgb(175, 150, 110),
  ["coal"] = rgb(35, 35, 35),
  ["uranium-ore"] = rgb(90, 210, 40),
  ["duo-stars-lead-ore"] = rgb(95, 95, 120),
  ["duo-stars-tin-ore"] = rgb(200, 205, 210),
  ["duo-stars-quartz"] = rgb(235, 225, 240),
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
