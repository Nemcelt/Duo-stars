-- Locomotive speed research: 5 levels (config.locomotive_speed), each raising
-- the top speed of every train by a share of the vanilla locomotive speed.
--
-- Factorio has no research effect for train speed and a locomotive's
-- max_speed cannot change during a game. Duo Stars therefore gives every
-- locomotive the top speed of the last level in its prototype, and
-- scripts/train-speed.lua holds each force's moving trains to the speed its
-- research allows. Why a speed cap and not one hidden locomotive per level
-- swapped in place: see the header of scripts/train-speed.lua.
--
-- technologies() runs in data.lua; raise_top_speeds() in data-final-fixes.lua,
-- so it also catches locomotives and wagons added by other mods.

local config = require("prototypes.tiers.config")
local maglev = require("lib.maglev")

local train_speed = {}

--- Name of the technology of a level.
function train_speed.technology_name(level)
  return "duo-stars-locomotive-speed-" .. level
end

--- Top speed of the last level relative to vanilla (1.5 for +50 %).
function train_speed.max_factor()
  local factor = 1
  for _, level in ipairs(config.locomotive_speed) do factor = factor + level.bonus end
  return factor
end

function train_speed.technologies()
  local icons = {
    -- Placeholder picture until the remodelled trains get their own.
    {icon = "__base__/graphics/technology/railway.png", icon_size = 256},
    {icon = "__core__/graphics/icons/technology/constants/constant-speed.png", icon_size = 128,
      scale = 0.5, shift = {50, 50}, floating = true},
  }
  for level, definition in ipairs(config.locomotive_speed) do
    local science = config.science[definition.science]
    local ingredients = {}
    for _, pack in ipairs(science.packs) do table.insert(ingredients, {pack, 1}) end
    local prerequisites = table.deepcopy(config.prerequisites[definition.science])
    table.insert(prerequisites, level == 1 and "railway" or train_speed.technology_name(level - 1))
    data:extend({{
      type = "technology",
      name = train_speed.technology_name(level),
      icons = table.deepcopy(icons),
      effects = {{type = "nothing", icons = table.deepcopy(icons),
        effect_description = {"duo-stars.locomotive-speed-effect", tostring(math.floor(definition.bonus * 100 + 0.5))}}},
      prerequisites = prerequisites,
      upgrade = true,
      unit = {count = definition.count, time = science.time, ingredients = ingredients},
    }})
  end
end

--- Every locomotive gets the top speed of the last level; every wagon is made
--- at least as fast, so that no wagon holds a fully researched train back.
--- The Maglev keeps its own speed (lib/maglev.lua).
function train_speed.raise_top_speeds()
  local factor = train_speed.max_factor()
  local fastest = 0
  for name, locomotive in pairs(data.raw.locomotive) do
    if not maglev.IS_VEHICLE[name] then
      locomotive.max_speed = locomotive.max_speed * factor
      fastest = math.max(fastest, locomotive.max_speed)
    end
  end
  -- Fuels like nuclear fuel raise the top speed of the locomotive burning them.
  local fuel_factor = 1
  for _, item_type in ipairs({"item", "tool", "ammo", "capsule", "module"}) do
    for _, item in pairs(data.raw[item_type] or {}) do
      fuel_factor = math.max(fuel_factor, item.fuel_top_speed_multiplier or 1)
    end
  end
  local wagon_speed = fastest * fuel_factor
  for _, wagon_type in ipairs({"cargo-wagon", "fluid-wagon", "artillery-wagon", "infinity-cargo-wagon"}) do
    for name, wagon in pairs(data.raw[wagon_type] or {}) do
      if not maglev.IS_VEHICLE[name] then wagon.max_speed = math.max(wagon.max_speed or 0, wagon_speed) end
    end
  end
end

return train_speed
