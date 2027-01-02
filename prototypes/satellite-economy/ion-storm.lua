-- The storms of Ion. Its bolts are those of Fulgora, but they prefer a crater of
-- glass to any machine within 16 tiles, and the crater lights up. Lightning rods
-- and collectors still come first, so the power they give is unchanged.
-- Measured on a base of 72 machines without any rod, ten minutes of night: 10
-- bolts on them instead of 232, 70 left standing instead of 24. Far flashes light the clouds by day and by night.

local look = require("prototypes.satellite-economy.ion-look")
local kit = require("prototypes.satellite-economy.look-kit")

local ION, CRATER, STRIKE, FLASH = "duo-stars-ion", "duo-stars-ion-crater", "duo-stars-ion-strike", "duo-stars-ion-flash"
local BOLT = "duo-stars-ion-lightning"
local REACH = 16 -- tiles
local BONUS = 900 -- a rod has 1000, a collector 10000, a machine next to nothing
local SOFTER = 0.7 -- the clap of a bolt, against that of Fulgora
local PAUSE = 14 -- seconds between two far flashes, on average

data:extend({{type = "trigger-target-type", name = CRATER}})
local crater = data.raw["simple-entity"][CRATER]
crater.trigger_target_mask, crater.max_health = {"common", CRATER}, 1000
crater.count_as_rock_for_filtered_deconstruction = nil -- lightning never falls on a rock

for name, fields in pairs({[STRIKE] = look.strike(), [FLASH] = look.flash()}) do
  data:extend({kit.dress({type = "explosion", name = name, flags = {"not-on-map", "placeable-off-grid"}, hidden = true}, fields)})
end

local bolt = table.deepcopy(data.raw.lightning.lightning)
bolt.name = BOLT
for _, variation in pairs(bolt.sound.variations) do -- a little too loud (owner, 2027-01-02)
  variation.min_volume, variation.max_volume = variation.min_volume * SOFTER, variation.max_volume * SOFTER
end
bolt.graphics_set.explosion = nil -- a brown burst that hid the glass
bolt.strike_effect = {bolt.strike_effect, {
  type = "area", radius = 0.9, trigger_target_mask = {CRATER}, ignore_collision_condition = true,
  action_delivery = {type = "instant", target_effects = {{type = "create-entity", entity_name = STRIKE}}},
}}
data:extend({bolt})

local planet = data.raw.planet[ION]
local storm = planet.lightning_properties
storm.lightning_types, storm.search_radius = {BOLT}, REACH
table.insert(storm.priority_rules, {type = "id", string = CRATER, priority_bonus = BONUS})

---------------------------------------------------------------- what the wind carries, and the far flashes
local EVERY = 3 -- ticks between two effects around a player
local smokes, air = look.driven_dust()
data:extend(smokes)
planet.player_effects, planet.ticks_between_player_effects = {air, {
  type = "direct", probability = EVERY / (PAUSE * 60),
  action_delivery = {type = "instant", source_effects = {{
    type = "create-explosion", entity_name = FLASH, offset_deviation = {{-60, -35}, {60, 35}},
  }}},
}}, EVERY
