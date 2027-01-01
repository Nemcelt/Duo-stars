-- What the quality rewards can give: the items the force knows how to make
-- and that quality makes better. Of each family, only its best tier known:
-- "assembling-machine-3" and "duo-stars-assembling-machine-6" are one family.

local state = require("scripts.missions.state")
local generator = require("scripts.missions.generator")
local role_armor = require("scripts.role-armor")

local catalog = {}

-- Groups of the window where an item is chosen, in order.
catalog.GROUPS = {"buildings", "modules", "weapons", "equipment"}

local TURRETS = {["ammo-turret"] = true, ["electric-turret"] = true, ["fluid-turret"] = true, ["artillery-turret"] = true, turret = true}
-- Entities with little or nothing to gain from quality (belts, pipes, rails, walls...) are left out.
local BUILDINGS = {}
for _, kind in pairs({"assembling-machine", "furnace", "mining-drill", "lab", "beacon", "inserter", "roboport", "construction-robot",
  "logistic-robot", "solar-panel", "accumulator", "electric-pole", "boiler", "generator", "burner-generator", "reactor", "fusion-reactor",
  "fusion-generator", "agricultural-tower", "asteroid-collector", "thruster", "container", "logistic-container", "radar",
  "lightning-attractor", "locomotive", "cargo-wagon", "fluid-wagon", "artillery-wagon", "car", "spider-vehicle", "rocket-silo", "pump",
  "offshore-pump"}) do BUILDINGS[kind] = true end

-- The machines of the epic reward (owner's list, 2027-01-01); of each, the
-- first family known. Every turret counts as one more entry.
local MACHINES = {
  {"electric-furnace", "steel-furnace", "stone-furnace"}, {"electric-mining-drill", "burner-mining-drill"}, {"assembling-machine"},
  {"oil-refinery"}, {"lab"}, {"chemical-plant"}, {"pumpjack"},
}

--- The family of an item and its tier in it: "duo-stars-lab-3" -> "lab", 3.
local function family_of(name)
  local short = string.gsub(name, "^duo%-stars%-", "")
  local family, tier = string.match(short, "^(.-)%-(%d+)$")
  return family or short, tonumber(tier) or 1
end

local function group_of(item)
  local placed = item.place_result
  if placed then return TURRETS[placed.type] and "weapons" or BUILDINGS[placed.type] and "buildings" or nil end
  if item.place_as_equipment_result then return "equipment" end
  if item.type == "module" then return "modules" end
  if item.type == "gun" then return "weapons" end
  if item.type == "armor" and not role_armor.is_role_armor(item.name) then return "equipment" end
end

--- family -> {name, tier, group, turret}: the best tier the force can make.
--- What only lives on a moon is left out: it could not leave it.
function catalog.best()
  local data = prototypes.mod_data["duo-stars-exclusive-items"]
  local exclusive = data and data.data or {}
  local found = {}
  for name in pairs(generator.candidates(state.force())) do
    local item = prototypes.item[name]
    local group = not exclusive[name] and group_of(item)
    if group then
      local family, tier = family_of(name)
      if not found[family] or tier > found[family].tier then
        found[family] = {name = name, tier = tier, group = group, turret = item.place_result ~= nil and TURRETS[item.place_result.type] == true}
      end
    end
  end
  return found
end

--- Every item that can be chosen, as {name, group}, in the order of the crafting menu.
function catalog.items()
  local list = {}
  for _, entry in pairs(catalog.best()) do table.insert(list, {name = entry.name, group = entry.group}) end
  local function key(entry)
    local item = prototypes.item[entry.name]
    return {item.group.order, item.group.name, item.subgroup.order, item.subgroup.name, item.order, item.name}
  end
  local keys = {}
  for _, entry in pairs(list) do keys[entry] = key(entry) end
  table.sort(list, function(a, b)
    for i, value in ipairs(keys[a]) do
      if value ~= keys[b][i] then return value < keys[b][i] end
    end
    return false
  end)
  return list
end

--- The families the epic reward is drawn from: a list of lists, one per machine.
local function machine_pools()
  local best = catalog.best()
  local pools = {}
  for _, families in ipairs(MACHINES) do
    for _, family in ipairs(families) do
      if best[family] then table.insert(pools, {family}) break end
    end
  end
  local turrets = {}
  for family, entry in pairs(best) do if entry.turret then table.insert(turrets, family) end end
  table.sort(turrets)
  if #turrets > 0 then table.insert(pools, turrets) end
  return pools
end

--- A family drawn at random for the epic reward, or nil when none is known.
function catalog.draw_machine()
  local pools, rng = machine_pools(), state.rng()
  if #pools == 0 then return nil end
  local pool = pools[rng(1, #pools)]
  return pool[rng(1, #pool)]
end

--- The item of a family, at the best tier known now.
function catalog.item_of(family)
  local entry = catalog.best()[family]
  return entry and entry.name
end

--- For tools/selftest: every family the epic reward can give.
function catalog.machines()
  local list = {}
  for _, pool in ipairs(machine_pools()) do for _, family in ipairs(pool) do table.insert(list, family) end end
  return list
end

--- Gives one stack to the force: to the player `index` if connected, else to
--- the first connected player; what does not fit drops at their feet, or at
--- the spawn with nobody online.
function catalog.give(stack, index)
  local force = state.force()
  local player = index and game.get_player(index)
  if not (player and player.connected) then player = force.connected_players[1] end
  local left = stack.count - (player and player.insert(stack) or 0)
  if left <= 0 then return end
  local surface = player and player.physical_surface or state.nauvis()
  surface.spill_item_stack{position = player and player.physical_position or force.get_spawn_position(surface),
    stack = {name = stack.name, count = left, quality = stack.quality}, enable_looted = true}
end

return catalog
