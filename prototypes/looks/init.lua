-- Looks of the remodelled vanilla families: the 3D models of
-- tools/models/families (python tools/models/make.py fam.<key>).
--
-- Each family has a module prototypes/looks/<key with _>.lua (helpers in
-- prototypes/looks/kit.lua, which it requires) returning
--   {line = "<line id in prototypes/tiers/lines.lua>",
--    apply = function(proto, tier, sheet, key) ... end}
-- or, for a vanilla building without tiers (stone furnace, small pole...),
--   {entity = {type = "<prototype type>", name = "<name>"}, apply = ...}
-- (tier 1 only, applied by looks.apply_singles at the end of data.lua).
-- `apply` replaces every graphic of the prototype `proto` of that tier
-- (`sheet` is its entry in the generated prototypes/looks/sheets/<key>.lua);
-- the generator (prototypes/tiers/generator.lua) calls it for every tier of
-- the line, the vanilla ones included, in place of the tier paint. Icons and
-- research pictures come from the same renders (looks.icons, looks.technology_icons).
--
-- A family whose module or sheets are missing keeps the vanilla look.

local graphics = require("lib.graphics")

local looks = {}
for k, v in pairs(require("prototypes.looks.kit")) do looks[k] = v end

-- Family modules, by line id. Listed here so a missing module is skipped.
local MODULES = {
  "assembling_machine", "electric_furnace", "stone_furnace", "steel_furnace", "centrifuge", "oil_refinery",
  "chemical_plant", "lab", "beacon",
  "transport_belt", "underground_belt", "splitter",
  "inserter", "bulk_inserter", "small_electric_pole", "medium_electric_pole", "big_electric_pole", "substation",
  "electric_mining_drill", "burner_mining_drill", "pumpjack", "pump", "offshore_pump", "storage_tank",
  "boiler", "steam_engine", "solar_panel", "accumulator", "nuclear_reactor", "heat_exchanger", "steam_turbine",
  "heat_pipe",
  "gun_turret", "laser_turret", "flamethrower_turret", "artillery_turret", "radar", "roboport",
  "construction_robot", "logistic_robot", "stone_wall", "burner_inserter", "long_handed_inserter",
}

local by_line = {}
local singles = {}
for _, name in ipairs(MODULES) do
  local ok_module, module = pcall(require, "prototypes.looks." .. name)
  local ok_sheets, sheets = pcall(require, "prototypes.looks.sheets." .. name)
  if ok_module and type(module) == "table" and ok_sheets and type(sheets) == "table" then
    module.key = module.key or string.gsub(name, "_", "-")
    module.sheets = sheets
    if module.line then by_line[module.line] = module end
    if module.entity then table.insert(singles, module) end
  end
end

--- Gives the remodelled vanilla buildings without tiers their look, and their items their icon.
function looks.apply_singles()
  for _, family in ipairs(singles) do
    local proto = data.raw[family.entity.type] and data.raw[family.entity.type][family.entity.name]
    local sheet = family.sheets[1]
    if proto and sheet then
      family.apply(proto, 1, sheet, family.key)
      proto.water_reflection = nil
      local icons = {{icon = graphics.path("icons/families/" .. family.key .. "-1.png"), icon_size = 64}}
      proto.icon, proto.icons = nil, icons
      for _, item_type in ipairs({"item", "item-with-entity-data"}) do
        local item = data.raw[item_type] and data.raw[item_type][family.entity.name]
        if item then item.icon, item.icons = nil, table.deepcopy(icons) end
      end
    end
  end
end

--- The family of the line `line_id`, or nil (vanilla look).
function looks.family(line_id)
  return by_line[line_id]
end

--- Gives the prototype of tier `tier` of the line its look; true if it has one.
function looks.apply(line_id, proto, tier)
  local family = by_line[line_id]
  local sheet = family and family.sheets[tier]
  if not sheet then return false end
  family.apply(proto, tier, sheet, family.key)
  proto.water_reflection = nil  -- the vanilla building's reflection
  local icons = looks.icons(line_id, tier)
  if icons and proto.icons ~= false then
    proto.icon = nil
    proto.icons = icons
  end
  return true
end

--- Icon layers of a tier: the render, with the tier number in the corner from tier 2.
function looks.icons(line_id, tier, size)
  local family = by_line[line_id]
  if not (family and family.sheets[tier]) then return nil end
  local icons = {{icon = graphics.path("icons/families/" .. family.key .. "-" .. tier .. ".png"), icon_size = 64}}
  if tier >= 2 then graphics.tier_badge(icons, tier, size or 64) end
  return icons
end

--- Research picture of a tier (256 px), with the tier number from tier 2.
function looks.technology_icons(line_id, tier)
  local family = by_line[line_id]
  if not (family and family.sheets[tier]) then return nil end
  local icons = {{icon = graphics.path("technology/families/" .. family.key .. "-" .. tier .. ".png"), icon_size = 256}}
  if tier >= 2 then graphics.tier_badge(icons, tier, 256) end
  return icons
end

return looks
