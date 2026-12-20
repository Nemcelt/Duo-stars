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

---------------------------------------------------------------- panel and research
-- The panel (scripts/adjustable-inserter.lua) sets the pickup and drop tiles
-- on a 7x7 grid and the drop point inside its tile on a 3x3 grid. Research
-- widens what it may set, as Bob's adjustable inserters did:
--   at start           the inserter's own line, 1 tile (the base game)
--   sides              all four sides, 1 tile
--   reach-1            2 tiles
--   offset             the drop point inside the tile (near or far lane)
--   diagonal           diagonal tiles
--   reach-2            3 tiles
-- Markers: tools/make-inserter-markers.py.

local graphics = require("lib.graphics")
local util = require("util")

local sprites = {}
for d = 0, 7 do
  for _, kind in pairs({"pickup", "drop"}) do
    for _, suffix in pairs({"", "-ghost"}) do
      local name = "inserter-" .. kind .. "-" .. d .. suffix
      table.insert(sprites, {type = "sprite", name = "duo-stars-" .. name, filename = graphics.path("gui/" .. name .. ".png"),
                             size = 64, flags = {"gui-icon"}})
    end
  end
end
table.insert(sprites, {type = "sprite", name = "duo-stars-inserter-lock", filename = graphics.path("gui/inserter-lock.png"),
                       size = 64, flags = {"gui-icon"}})
data:extend(sprites)

local RED, GREEN, BLUE = "automation-science-pack", "logistic-science-pack", "chemical-science-pack"
local BASE_ICON = "__base__/graphics/technology/fast-inserter.png"

local function icons(badge)
  if badge == "range" then
    return util.technology_icon_constant_range(BASE_ICON)
  end
  return {
    {icon = BASE_ICON, icon_size = 256},
    {icon = graphics.path("gui/inserter-badge-" .. badge .. ".png"), icon_size = 128, scale = 0.5, shift = {50, 50}},
  }
end

local function exists(name) return data.raw.technology[name] ~= nil end

local function technology(name, badge, prerequisites, packs, count, time)
  local ingredients = {}
  for _, pack in pairs(packs) do table.insert(ingredients, {pack, 1}) end
  local kept = {}
  for _, prerequisite in pairs(prerequisites) do
    if exists(prerequisite) or string.find(prerequisite, "^duo%-stars%-inserter%-") then table.insert(kept, prerequisite) end
  end
  return {
    type = "technology",
    name = "duo-stars-inserter-" .. name,
    icons = icons(badge),
    effects = {{type = "nothing", effect_description = {"duo-stars-gui.inserter-effect-" .. name}}},
    prerequisites = kept,
    unit = {count = count, time = time, ingredients = ingredients},
    order = "a-d-a[duo-stars-inserter]-" .. name,
  }
end

data:extend({
  technology("sides", "sides", {"automation"}, {RED}, 30, 10),
  technology("reach-1", "range", {"duo-stars-inserter-sides", "logistic-science-pack"}, {RED, GREEN}, 75, 15),
  technology("offset", "offset", {"duo-stars-inserter-reach-1"}, {RED, GREEN}, 75, 15),
  technology("diagonal", "diagonal", {"duo-stars-inserter-reach-1"}, {RED, GREEN}, 100, 15),
  technology("reach-2", "range", {"duo-stars-inserter-diagonal", "chemical-science-pack"}, {RED, GREEN, BLUE}, 150, 30),
})
