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
  "inserter", "bulk_inserter", "stack_inserter", "small_electric_pole", "medium_electric_pole", "big_electric_pole", "substation",
  "electric_mining_drill", "burner_mining_drill", "pumpjack", "pump", "offshore_pump", "storage_tank",
  "boiler", "steam_engine", "solar_panel", "accumulator", "nuclear_reactor", "heat_exchanger", "steam_turbine",
  "heat_pipe",
  "gun_turret", "laser_turret", "flamethrower_turret", "artillery_turret", "radar", "roboport",
  "construction_robot", "logistic_robot", "stone_wall", "gate", "burner_inserter", "long_handed_inserter",
  -- Space Age
  "foundry", "big_mining_drill", "electromagnetic_plant", "recycler", "lightning_rod", "lightning_collector",
  "biochamber", "agricultural_tower", "captive_biter_spawner", "biolab", "cryogenic_plant", "heating_tower",
  "fusion_reactor", "fusion_generator", "asteroid_collector", "thruster", "crusher", "space_platform_hub",
  "cargo_bay", "cargo_landing_pad", "rocket_silo", "tesla_turret", "rocket_turret", "railgun_turret",
  "capture_robot", "landing_pad_unloading_bay",
  -- rails, trains, vehicles, pipes, lamps
  "straight_rail", "half_diagonal_rail", "curved_rail_a", "curved_rail_b", "rail_ramp", "elevated_straight_rail",
  "elevated_half_diagonal_rail", "elevated_curved_rail_a", "elevated_curved_rail_b", "rail_support",
  "rail_signal", "rail_chain_signal", "train_stop", "locomotive", "cargo_wagon", "fluid_wagon", "artillery_wagon",
  "maglev_locomotive", "maglev_cargo_wagon", "maglev_fluid_wagon", "maglev_charger",
  "car", "tank", "pipe", "pipe_to_ground", "small_lamp", "large_lamp", "street_lamp",
  "wooden_chest", "iron_chest", "steel_chest", "active_provider_chest", "passive_provider_chest",
  "storage_chest", "buffer_chest", "requester_chest",
}

local by_line = {}
local singles = {}
-- Remodelled entities: name -> {family key, tier} (for the research pictures).
local remodelled = {}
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
      remodelled[proto.name] = {key = family.key, tier = 1}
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
  remodelled[proto.name] = {key = family.key, tier = tier}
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


local function picture(key, tier)
  local icons = {{icon = graphics.path("technology/families/" .. key .. "-" .. tier .. ".png"), icon_size = 256}}
  if tier >= 2 then graphics.tier_badge(icons, tier, 256) end
  return icons
end

-- An entry of prototypes/looks/items.lua or technologies.lua: picture, tier.
local function listed_picture(entry)
  if type(entry) == "table" then return entry[1], entry[2] end
  return entry, 1
end

--- Icon of a tier of a line drawn by icon-only pictures named after it
--- (`pictured` in prototypes/tiers/lines.lua: the personal equipment).
function looks.pictured_icons(line_id, tier)
  local icons = {{icon = graphics.path("icons/families/" .. line_id .. "-" .. tier .. ".png"), icon_size = 64}}
  if tier >= 2 then graphics.tier_badge(icons, tier, 64) end
  return icons
end

--- Research picture of a tier of such a line, with the game's equipment mark.
function looks.pictured_technology(line_id, tier)
  local icons = picture(line_id, tier)
  table.insert(icons, {icon = "__core__/graphics/icons/technology/constants/constant-equipment.png",
    icon_size = 128, scale = 0.5, shift = {50, 50}, floating = true})
  return icons
end

-- The entity a recipe builds, or nil.
local function built_by(recipe)
  local result = recipe and recipe.results and recipe.results[1]
  local name = result and result.name
  for _, item_type in ipairs({"item", "item-with-entity-data", "rail-planner"}) do
    local item = name and data.raw[item_type] and data.raw[item_type][name]
    if item and item.place_result then return item.place_result end
  end
end

-- Game picture of an item -> the picture that replaces it.
local swapped = {}

--- Recipes with a picture of their own were drawn with the game's pictures of
--- their product and ingredients: they take the ones the items show now.
--- `swapped` holds what the items showed before. So do the researches drawn
--- with the icon of an item.
local function follow_items()
  for _, technology in pairs(data.raw.technology) do
    for _, layer in pairs(technology.icons or {}) do
      if swapped[layer.icon] then layer.icon, layer.icon_size = swapped[layer.icon], 64 end
    end
  end
  for _, recipe in pairs(data.raw.recipe) do
    if swapped[recipe.icon] then recipe.icon, recipe.icon_size = swapped[recipe.icon], 64 end
    for _, layer in pairs(recipe.icons or {}) do
      if swapped[layer.icon] then layer.icon, layer.icon_size = swapped[layer.icon], 64 end
    end
  end
end

--- Recipes whose single game picture shows things we redrew (prototypes/looks/recipes.lua).
local function compose_recipes()
  for recipe_name, layers in pairs(require("prototypes.looks.recipes")) do
    local recipe = data.raw.recipe[recipe_name]
    local icons = {}
    for _, layer in ipairs(layers) do
      local item = data.raw.item[layer[1]]
      if not (recipe and item and item.icon) then icons = nil break end
      table.insert(icons, {icon = item.icon, icon_size = item.icon_size or 64, scale = layer[2] * 64 / (item.icon_size or 64),
        shift = layer[3]})
    end
    if icons then recipe.icon, recipe.icon_size, recipe.icons = nil, nil, icons end
  end
end

-- True when a picture has a layer drawn as light.
local function glows(node)
  if type(node) ~= "table" then return false end
  if node.draw_as_light then return true end
  for _, value in pairs(node) do if glows(value) then return true end end
  return false
end

--- On belts and on the ground, the game draws `pictures` when an item has some
--- (uranium 235, eggs, seeds...): they kept its old picture beside our icon.
--- Without them it draws the icon; what glowed in the dark still does.
local function belt_pictures(item, picture_path)
  if not item.pictures then return end
  local lit = glows(item.pictures)
  item.pictures = nil
  if not lit then return end
  item.pictures = {layers = {
    {filename = picture_path, size = 64, scale = 0.5, mipmap_count = 4},
    {filename = picture_path, size = 64, scale = 0.5, mipmap_count = 4, blend_mode = "additive", draw_as_light = true,
      tint = {0.3, 0.3, 0.3, 0.3}},
  }}
end

--- Research pictures of the vanilla researches: a research that unlocks a
--- remodelled building shows it (the first one it unlocks); the pictures
--- listed in prototypes/looks/technologies.lua ({research = family key},
--- icon-only families) replace the others. Only researches drawn by the base
--- game or Space Age change. Items listed in prototypes/looks/items.lua ({item = key})
--- take the render of that family as their icon.
function looks.apply_technologies()
  local ok, listed = pcall(require, "prototypes.looks.technologies")
  if not ok or type(listed) ~= "table" then listed = {} end
  for name, technology in pairs(data.raw.technology) do
    local icon = technology.icon or (technology.icons and technology.icons[1] and technology.icons[1].icon) or ""
    if string.find(icon, "^__base__") or string.find(icon, "^__space%-age__") or string.find(icon, "^__quality__") then
      local icons
      if listed[name] then
        icons = picture(listed_picture(listed[name]))
      else
        for _, effect in ipairs(technology.effects or {}) do
          local entity = effect.type == "unlock-recipe" and built_by(data.raw.recipe[effect.recipe])
          local found = entity and remodelled[entity]
          if found then
            icons = picture(found.key, found.tier)
            break
          end
        end
      end
      if icons then
        -- keep the engine's bonus marks (constant speed, damage...) of series researches
        for _, layer in ipairs(technology.icons or {}) do
          if string.find(layer.icon or "", "^__core__") then table.insert(icons, table.deepcopy(layer)) end
        end
        technology.icon, technology.icon_size, technology.icons = nil, nil, icons
      end
    end
  end
  local ok_items, items = pcall(require, "prototypes.looks.items")
  if ok_items and type(items) == "table" then
    for item_name, entry in pairs(items) do
      local key, tier = listed_picture(entry)
      for _, item_type in pairs({"item", "tool", "ammo", "capsule", "module", "armor", "gun", "repair-tool",
          "item-with-entity-data", "rail-planner", "spidertron-remote",
          "space-platform-starter-pack"}) do
        local item = data.raw[item_type] and data.raw[item_type][item_name]
        if item then
          -- a single icon, not icons: the base game's barrel generator (base/data-updates.lua)
          -- reads the empty barrel's singular icon and makes no fluid barrel at all without it
          local picture_path = graphics.path("icons/families/" .. key .. "-" .. tier .. ".png")
          local old = item.icon and item or (item.icons and #item.icons == 1 and item.icons[1]) or {}
          if old.icon and (old.icon_size or 64) == 64 then swapped[old.icon] = picture_path end
          item.icons = nil
          item.icon, item.icon_size = picture_path, 64
          belt_pictures(item, picture_path)
          if tier >= 2 then item.icon, item.icons = nil, looks.pictured_icons(key, tier) end
        end
      end
    end
  end
  follow_items()
  compose_recipes()
end

return looks
