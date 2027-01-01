-- Tips & Tricks: how a satellite works, from landing empty-handed to the
-- rocket home. The general tips appear with Lumen's discovery, each
-- satellite's own tip with its discovery.

local function tip(name, order, params)
  local item = {
    type = "tips-and-tricks-item",
    name = name,
    category = "duo-stars",
    order = order,
    indent = params.indent,
    is_title = params.is_title,
    tag = params.tag,
    trigger = {type = "research", technology = (params.satellite or "duo-stars-lumen") .. "-discovery"},
    dependencies = params.dependencies,
  }
  data:extend({item})
end

data:extend({{type = "tips-and-tricks-item-category", name = "duo-stars", order = "l-[duo-stars]"}})

tip("duo-stars-satellites", "a", {is_title = true, tag = "[planet=duo-stars-lumen]"})
tip("duo-stars-satellite-landing", "b", {indent = 1, tag = "[item=stone-furnace]", dependencies = {"duo-stars-satellites"}})
tip("duo-stars-satellite-power", "c", {indent = 1, tag = "[virtual-signal=signal-lightning]", dependencies = {"duo-stars-satellites"}})
tip("duo-stars-satellite-leaving", "d", {indent = 1, tag = "[item=duo-stars-lumen-raw-silo]", dependencies = {"duo-stars-satellites"}})

for i, name in pairs({"lumen", "cendre", "ion", "muta", "givre"}) do
  tip("duo-stars-satellite-" .. name, "e" .. i, {indent = 1, satellite = "duo-stars-" .. name,
    tag = "[planet=duo-stars-" .. name .. "]", dependencies = {"duo-stars-satellites"}})
end
