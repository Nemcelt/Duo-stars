-- Gives each player a starter kit, scaled by difficulty.
-- The kit is added to the freeplay scenario's starting items, so every player
-- who joins receives it once, exactly like the vanilla starting inventory.

local difficulty = require("lib.difficulty")

local kits = {
  full = {
    ["burner-mining-drill"] = 10,
    ["stone-furnace"] = 10,
    ["offshore-pump"] = 1,
    ["boiler"] = 1,
    ["steam-engine"] = 2,
    ["transport-belt"] = 100,
    ["inserter"] = 50,
    ["small-electric-pole"] = 50,
    ["assembling-machine-1"] = 10,
    ["lab"] = 1,
  },
  reduced = {
    ["burner-mining-drill"] = 5,
    ["stone-furnace"] = 5,
    ["offshore-pump"] = 1,
    ["boiler"] = 1,
    ["steam-engine"] = 1,
    ["transport-belt"] = 50,
    ["inserter"] = 25,
    ["small-electric-pole"] = 25,
    ["assembling-machine-1"] = 4,
    ["lab"] = 1,
  },
  minimal = {
    ["burner-mining-drill"] = 3,
    ["stone-furnace"] = 3,
    ["transport-belt"] = 20,
    ["burner-inserter"] = 10,
  },
  none = {},
}

local starter_kit = {}

function starter_kit.on_init()
  if not remote.interfaces["freeplay"] then return end

  local kit = kits[difficulty.get().kit] or {}
  local items = remote.call("freeplay", "get_created_items")

  for name, count in pairs(kit) do
    -- Skip quietly rather than crash if a future game version renames an item.
    if prototypes.item[name] then
      items[name] = (items[name] or 0) + count
    else
      log("Duo Stars: unknown starter kit item '" .. name .. "', skipped")
    end
  end

  remote.call("freeplay", "set_created_items", items)
end

return starter_kit
