-- Prototypes behind the two roles (docs/DUO.md, scripts/duo/roles.lua and
-- bonuses.lua): the pilot's character, the pilot's equipment variants, the
-- role badges and the ability keys.

local energy = require("lib.energy")
local graphics = require("lib.graphics")
local config = require("prototypes.tiers.config")

local pilot_settings = config.duo.pilot

-- Pilot, Battering ram: a character that is immune to train and vehicle impacts.
local pilot = table.deepcopy(data.raw.character.character)
pilot.name = "duo-stars-character-pilot"
pilot.localised_name = {"entity-name.character"}
pilot.hidden_in_factoriopedia = true
pilot.resistances = pilot.resistances or {}
for i = #pilot.resistances, 1, -1 do
  if pilot.resistances[i].type == "impact" then table.remove(pilot.resistances, i) end
end
table.insert(pilot.resistances, {type = "impact", percent = 100})
data:extend({pilot})

-- Pilot equipment variants, swapped in the armour grid by scripts/duo/bonuses.lua
-- (VARIANTS there): Swift robots (stage 2) for personal roboports, Charged
-- shields (stage 3) for energy shields. Each variant gives back the original
-- item when taken out of the armour, so players only ever handle vanilla items.
local function variants(type, prefix, change)
  local list = {}
  for name, equipment in pairs(data.raw[type] or {}) do
    if not equipment.hidden then
      local variant = table.deepcopy(equipment)
      variant.name = prefix .. name
      variant.localised_name = equipment.localised_name or {"equipment-name." .. name}
      variant.hidden = true
      variant.take_result = equipment.take_result or name
      change(variant, equipment)
      table.insert(list, variant)
    end
  end
  data:extend(list)
end

variants("roboport-equipment", "duo-stars-swift-", function(variant, equipment)
  local roboport = pilot_settings.roboport
  variant.construction_radius = equipment.construction_radius * roboport.radius
  variant.charging_energy = energy.scale(equipment.charging_energy, roboport.charging)
  -- the armour must feed the chargers as fast: the first roboport was already at its limit
  local source = variant.energy_source
  if source.input_flow_limit then source.input_flow_limit = energy.scale(source.input_flow_limit, roboport.charging) end
  if equipment.robot_limit then variant.robot_limit = math.floor(equipment.robot_limit * roboport.robots + 0.5) end
end)

variants("energy-shield-equipment", "duo-stars-charged-", function(variant, equipment)
  variant.max_shield_value = equipment.max_shield_value * (1 + pilot_settings.shields)
end)

-- Role badges (tools/make-graphics.py).
for _, role in pairs(config.duo.roles) do
  data:extend({{
    type = "sprite",
    name = "duo-stars-role-" .. role,
    filename = graphics.path("gui/role-" .. role .. ".png"),
    size = 128,
    flags = {"gui-icon"},
  }})
end

-- Ability keys (scripts/duo/powers.lua).
data:extend({
  {type = "custom-input", name = "duo-stars-power-role", key_sequence = "F1", consuming = "game-only"},
  {type = "custom-input", name = "duo-stars-power-beacon", key_sequence = "F2", consuming = "game-only"},
  {type = "custom-input", name = "duo-stars-power-beacon-place", key_sequence = "SHIFT + F2",
    consuming = "game-only"},
  {type = "custom-input", name = "duo-stars-power-sprint", key_sequence = "F3", consuming = "game-only"},
})
