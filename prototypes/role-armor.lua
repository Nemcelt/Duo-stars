-- Role armor: each role (valkyrie, pilot) wears its own armor,
-- duo-stars-armor-<role>-<level>, given by scripts/role-armor.lua and never
-- crafted. The "Role armor" research (levels 2 to 6) upgrades the armor of
-- every player of the force. Stats live in config.role_armor.
--
-- The vanilla armors and the old Duo Stars armors 5 and 6 stay as hidden
-- legacy items, so that saves keep the equipment in their grids until the
-- script moves it; their recipes are hidden and their researches retired.

local config = require("prototypes.tiers.config")
local graphics = require("lib.graphics")

local role_armor = {}

local settings = config.role_armor

local function resistances(level, role)
  local flavour = settings.flavour[role]
  local list = {}
  for type, values in pairs(settings.levels[level].resistances) do
    local decrease, percent = values[1], values[2]
    percent = math.min(95, percent + (flavour.resistance_percent or 0))
    if type == "physical" then decrease = decrease + (flavour.physical_decrease or 0) end
    table.insert(list, {type = type, decrease = decrease, percent = percent})
  end
  table.sort(list, function(a, b) return a.type < b.type end)
  return list
end

local function grid(level, role)
  local size = settings.levels[level].grid
  if not size then return nil end
  local flavour = settings.flavour[role]
  local name = "duo-stars-role-armor-grid-" .. role .. "-" .. level
  data:extend({{
    type = "equipment-grid",
    name = name,
    width = size[1] + (flavour.grid_width or 0),
    height = size[2] + (flavour.grid_height or 0),
    equipment_categories = {"armor"},
  }})
  return name
end

-- Pictures made by tools/models/role_armor.py, one look every two levels as on
-- the characters (prototypes/looks/character.lua).
local function look_of(level) return math.ceil(level / 2) end

-- Research: the Valkyrie and the Pilot in the armor of the level.
local function technology_icon(level)
  return graphics.path("technology/duo-stars-role-armor-" .. look_of(level) .. ".png")
end

-- Item: the bust of the role, with the level in the corner from level 2.
local function item_icons(level, role)
  local icons = {{icon = graphics.path("icons/duo-stars-role-armor-" .. role .. "-" .. look_of(level) .. ".png"),
    icon_size = 64}}
  if level >= 2 then graphics.tier_badge(icons, level, 64) end
  return icons
end

local function armor_item(level, role)
  local entry = settings.levels[level]
  local base = data.raw.armor[entry.base]
  local name = config.role_armor_name(role, level)
  local item = table.deepcopy(base)
  item.name = name
  item.localised_name = {"duo-stars.tier-name", {"duo-stars-role-armor." .. role}, tostring(level)}
  item.localised_description = {"", {"item-description.duo-stars-role-armor"}, "\n",
    {"duo-stars-role-armor-flavour." .. role}}
  item.icon, item.icon_size, item.icons = nil, nil, item_icons(level, role)
  item.hidden = nil
  item.hidden_in_factoriopedia = nil
  item.equipment_grid = grid(level, role)
  item.inventory_size_bonus = entry.inventory + (settings.flavour[role].inventory or 0)
  if item.inventory_size_bonus == 0 then item.inventory_size_bonus = nil end
  item.resistances = resistances(level, role)
  item.provides_flight = entry.flight or nil
  -- one crafting-menu row per role, levels 1 to 6
  local row = "duo-stars-row-armor-" .. role
  if not data.raw["item-subgroup"][row] then
    local vanilla = data.raw["item-subgroup"]["armor"]
    data:extend({{type = "item-subgroup", name = row, group = vanilla.group, order = vanilla.order .. "-" .. role}})
  end
  item.subgroup = row
  item.order = "z[duo-stars-role-armor]-" .. role .. "-" .. level
  if item.factoriopedia_simulation and item.factoriopedia_simulation.init then
    item.factoriopedia_simulation = table.deepcopy(item.factoriopedia_simulation)
    item.factoriopedia_simulation.init = string.gsub(item.factoriopedia_simulation.init,
      "\"" .. string.gsub(entry.base, "%-", "%%-") .. "\"", "\"" .. name .. "\"")
  end
  return item
end

-- The old Duo Stars armors 5 and 6 (the removed armor tier line), kept as
-- hidden items with their grids and recipes for old saves and refunds.
local function legacy_tier_armor(tier)
  local name = "duo-stars-armor-" .. tier
  if data.raw.armor[name] then return end
  local source = data.raw.armor[tier == 5 and "mech-armor" or "duo-stars-armor-5"]
  local source_grid = data.raw["equipment-grid"][source.equipment_grid]
  local new_grid = table.deepcopy(source_grid)
  new_grid.name = "duo-stars-armor-grid-" .. tier
  new_grid.width = source_grid.width + 2
  new_grid.height = source_grid.height + 2
  local item = table.deepcopy(source)
  item.name = name
  item.localised_name = {"duo-stars.tier-name", {"item-name.mech-armor"}, tostring(tier)}
  item.equipment_grid = new_grid.name
  item.inventory_size_bonus = (source.inventory_size_bonus or 0) + 10
  for _, resistance in pairs(item.resistances or {}) do
    if resistance.percent then resistance.percent = math.min(95, resistance.percent + 5) end
  end
  item.hidden = true
  item.factoriopedia_simulation = nil
  data:extend({new_grid, item, {
    type = "recipe",
    name = name,
    enabled = false,
    hidden = true,
    energy_required = 10,
    ingredients = {
      {type = "item", name = source.name, amount = 1},
      {type = "item", name = "duo-stars-frame-" .. tier, amount = 8},
      {type = "item", name = "duo-stars-board-" .. tier, amount = 10},
    },
    results = {{type = "item", name = name, amount = 1}},
  }})
end

local function technology(level)
  local cost = settings.research[level]
  local prerequisites = {}
  if level > 2 then table.insert(prerequisites, "duo-stars-role-armor-" .. (level - 1)) end
  for _, name in pairs(cost.prerequisites) do table.insert(prerequisites, name) end
  local ingredients = {}
  for _, pack in pairs(cost.packs) do table.insert(ingredients, {pack, 1}) end
  local effects = {{type = "nothing", effect_description = {"duo-stars-effect.role-armor", tostring(level)}}}
  -- Levels that raise the role stage (config.duo.stages) say so.
  local stages = config.duo.stages
  if stages[level] > stages[level - 1] then
    table.insert(effects, {type = "nothing", effect_description = {"duo-stars-effect.role-stage", tostring(stages[level])}})
  end
  return {
    type = "technology",
    name = "duo-stars-role-armor-" .. level,
    icon = technology_icon(level),
    icon_size = 256,
    upgrade = true,
    effects = effects,
    prerequisites = prerequisites,
    unit = {count = cost.count, time = cost.time, ingredients = ingredients},
  }
end

--- data.lua: role armors, legacy items and the Role armor research.
function role_armor.create()
  legacy_tier_armor(5)
  legacy_tier_armor(6)
  for level = 1, settings.max_level do
    for _, role in pairs(settings.roles) do data:extend({armor_item(level, role)}) end
  end
  for level = 2, settings.max_level do data:extend({technology(level)}) end
end

-- Character look of each level until the art gives the role armors their own
-- sets: the vanilla set that shows this armor.
local INTERIM_LOOK = {"heavy-armor", "heavy-armor", "power-armor", "power-armor", "mech-armor", "mech-armor"}

local function interim_animations()
  for _, character in pairs(data.raw.character) do
    local listed = {}
    for _, animation in pairs(character.animations or {}) do
      for _, armor in pairs(animation.armors or {}) do listed[armor] = true end
    end
    for level = 1, settings.max_level do
      for _, role in pairs(settings.roles) do
        local name = config.role_armor_name(role, level)
        if not listed[name] then
          for _, animation in pairs(character.animations or {}) do
            for _, armor in pairs(animation.armors or {}) do
              if armor == INTERIM_LOOK[level] then
                table.insert(animation.armors, name)
                listed[name] = true
                break
              end
            end
            if listed[name] then break end
          end
        end
      end
    end
  end
end

--- data-final-fixes: armor is no longer crafted. Legacy armor recipes are
--- hidden and lose their unlocks; an old armor research that unlocks nothing
--- else is retired, and every research that needed it needs the Role armor
--- level that replaces it instead (heavy armor, level 1: its own prerequisites).
function role_armor.finalize()
  for name in pairs(settings.legacy) do
    local item = data.raw.armor[name]
    if item then item.hidden = true end
    local recipe = data.raw.recipe[name]
    if recipe then
      recipe.hidden = true
      recipe.enabled = false
    end
  end

  for _, tech in pairs(data.raw.technology) do
    if tech.effects then
      for i = #tech.effects, 1, -1 do
        local effect = tech.effects[i]
        if effect.type == "unlock-recipe" and settings.legacy[effect.recipe] then table.remove(tech.effects, i) end
      end
    end
  end

  local replacement = {}
  for name, level in pairs(settings.legacy_technologies) do
    local tech = data.raw.technology[name]
    -- Only the vanilla armor researches: the Duo Stars equipment tiers stay.
    if tech and not string.find(name, "^duo%-stars%-") and #(tech.effects or {}) == 0 then
      tech.hidden = true
      tech.enabled = false
      replacement[name] = level >= 2 and {"duo-stars-role-armor-" .. level} or (tech.prerequisites or {})
    end
  end

  local function resolve(name, seen)
    if not replacement[name] then return {name} end
    if seen[name] then return {} end
    seen[name] = true
    local list = {}
    for _, other in pairs(replacement[name]) do
      for _, resolved in pairs(resolve(other, seen)) do table.insert(list, resolved) end
    end
    return list
  end

  for name, tech in pairs(data.raw.technology) do
    if not replacement[name] and tech.prerequisites then
      local changed, list, seen = false, {}, {}
      for _, prerequisite in pairs(tech.prerequisites) do
        if replacement[prerequisite] then changed = true end
        for _, resolved in pairs(resolve(prerequisite, {})) do
          if not seen[resolved] and resolved ~= name then
            seen[resolved] = true
            table.insert(list, resolved)
          end
        end
      end
      if changed then tech.prerequisites = list end
    end
  end

  interim_animations()
end

return role_armor
