-- Filled barrels: what they hold, and their pictures.
-- They hold more (config.barrel_fluid): the base game makes a filled barrel
-- and its two recipes for every fluid, planet add-ons included, with 50 each.
-- Runs in data-final-fixes.lua, after that.

local amount = require("prototypes.tiers.config").barrel_fluid
local graphics = require("lib.graphics")

-- The base game draws the filled barrel and its two recipes with its own barrel,
-- under masks in the colours of the fluid: ours take their place, upright in the
-- inventory and to fill it, tipped to empty it (`barrel` in
-- tools/models/families/research/materials.py).
local GAME = "__base__/graphics/icons/fluid/barreling/"
local PICTURES = {
  ["barrel-side-mask"] = "item-barrel-side-mask", ["barrel-hoop-top-mask"] = "item-barrel-top-mask",
  ["barrel-fill"] = "item-barrel",
  ["barrel-fill-side-mask"] = "item-barrel-side-mask", ["barrel-fill-top-mask"] = "item-barrel-top-mask",
  ["barrel-empty"] = "item-barrel-tipped",
  ["barrel-empty-side-mask"] = "item-barrel-tipped-side-mask", ["barrel-empty-top-mask"] = "item-barrel-tipped-top-mask",
}
local swap = {}
for old, new in pairs(PICTURES) do swap[GAME .. old .. ".png"] = graphics.path("icons/families/" .. new .. "-1.png") end

local function set_pictures(prototype)
  for _, layer in pairs(prototype and prototype.icons or {}) do
    if swap[layer.icon] then layer.icon, layer.icon_size = swap[layer.icon], 64 end
  end
end

local function set_fluid(list, fluid)
  for _, entry in pairs(list or {}) do
    if entry.type == "fluid" and entry.name == fluid then
      entry.amount = amount
      entry.ignored_by_stats = amount  -- moving a fluid is not producing it
    end
  end
end

for fluid in pairs(data.raw.fluid) do
  local fill = data.raw.recipe[fluid .. "-barrel"]
  local empty = data.raw.recipe["empty-" .. fluid .. "-barrel"]
  if fill and empty then
    set_fluid(fill.ingredients, fluid)
    set_fluid(empty.results, fluid)
    set_pictures(data.raw.item[fluid .. "-barrel"])
    set_pictures(fill)
    set_pictures(empty)
  end
end
