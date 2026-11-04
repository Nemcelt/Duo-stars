-- Prototypes behind the duo roles (see scripts/roles.lua).

local energy = require("lib.energy")
local graphics = require("lib.graphics")

-- Pilot: a character that is immune to train and vehicle impacts.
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

-- Engineer: stronger personal roboports. Each variant gives back the original
-- item when taken out of the armor, so players only ever handle vanilla items.
local variants = {}
for name, equipment in pairs(data.raw["roboport-equipment"]) do
  if not string.find(name, "^duo%-stars%-") then
    local variant = table.deepcopy(equipment)
    variant.name = "duo-stars-engineer-" .. name
    variant.localised_name = {"equipment-name." .. name}
    variant.hidden = true
    variant.take_result = name
    variant.construction_radius = equipment.construction_radius * 1.5
    variant.charging_energy = energy.scale(equipment.charging_energy, 2)
    table.insert(variants, variant)
  end
end
data:extend(variants)

-- Role badges shown in the role window and chat (tools/make-graphics.py).
for _, role in pairs({"engineer", "logistician", "pilot"}) do
  data:extend({{
    type = "sprite",
    name = "duo-stars-role-" .. role,
    filename = graphics.path("gui/role-" .. role .. ".png"),
    size = 128,
    flags = {"gui-icon"},
  }})
end

data:extend({
  {
    type = "technology",
    name = "duo-stars-retraining",
    icon = graphics.path("technology/duo-stars-retraining.png"),
    icon_size = 256,
    effects = {{type = "nothing", effect_description = {"duo-stars.retraining-effect"}}},
    prerequisites = {"logistic-science-pack"},
    unit = {
      count = 100,
      time = 15,
      ingredients = {{"automation-science-pack", 1}, {"logistic-science-pack", 1}},
    },
  },
  {
    type = "custom-input",
    name = "duo-stars-recall",
    key_sequence = "CONTROL + ALT + V",
    consuming = "game-only",
  },
  -- Duo at a distance (scripts/duo/distance.lua).
  {
    type = "custom-input",
    name = "duo-stars-parcel",
    key_sequence = "CONTROL + ALT + P",
    consuming = "game-only",
  },
  {
    type = "custom-input",
    name = "duo-stars-eye",
    key_sequence = "CONTROL + ALT + O",
    consuming = "game-only",
  },
})
