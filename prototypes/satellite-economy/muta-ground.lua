-- The ground of Muta and what lives on it: flesh in folds, coils of gut, rot
-- where bile shines, skin with its pores; boils, mouths, eyes, tentacles, ribs,
-- and arteries that beat. Its look is in muta-look.lua; the arteries are laid by
-- scripts/arteries.lua.
-- prototypes/satellites.lua names all of it; a Muta already explored gets it
-- from migrations/0.27.0.lua.

local look = require("prototypes.satellite-economy.muta-look")
local kit = require("prototypes.satellite-economy.look-kit")
local BIOMASS = "duo-stars-biomass"

---------------------------------------------------------------- ground
-- The likeliest of the four wins.
local PROBABILITY = {
  flesh = "1",
  gut = "1 + 1.5 * (" .. kit.patches(7422, 48) .. " - 0.30)",
  rot = "1 + 4 * (" .. look.ROT .. " - 0.35)",
  skin = "1 + 1.5 * (" .. kit.patches(7423, 62) .. " - 0.28) - 1.5 * " .. look.ROT,
}
data:extend({{
  type = "noise-expression", name = look.ROT,
  expression = "clamp(2 * (" .. kit.patches(7421, 50) .. " - 0.22), 0, 1)",
}})
for kind, ground in pairs(look.GROUND) do
  ground.probability = PROBABILITY[kind]
  kit.ground("muta", kind, ground)
end

---------------------------------------------------------------- what lives there
kit.stands("duo-stars-muta-boil", look.boil(), {[BIOMASS] = {10, 16}}, 1.5)
kit.stands("duo-stars-muta-maw", look.maw(), {stone = {6, 10}, [BIOMASS] = {6, 10}}, 2)
kit.stands("duo-stars-muta-eye", look.eye(), {[BIOMASS] = {3, 6}}, 0.8)
kit.stands("duo-stars-muta-tentacle", look.tentacle(), {[BIOMASS] = {6, 10}}, 1)
kit.stands("duo-stars-muta-ribs", look.ribs(), {stone = {24, 36}}, 2)

kit.lies("duo-stars-muta-pustules", look.pustules(), "duo-stars-muta-boil")
kit.lies("duo-stars-muta-villi", look.villi(), "duo-stars-muta-tentacle")
kit.lies("duo-stars-muta-veins", look.veins(), "duo-stars-muta-artery")
kit.lies("duo-stars-muta-puddle", look.puddles(), "duo-stars-muta-boil")

-- Pictures that beat, no more: they stop neither feet nor buildings, and cannot be mined.
for name, fields in pairs(look.arteries()) do
  data:extend({{
    type = "simple-entity", name = name, localised_name = {"entity-name.duo-stars-artery"}, icons = fields.icons,
    animations = fields.animations, flags = {"placeable-neutral", "placeable-off-grid", "not-on-map", "not-blueprintable", "not-deconstructable"},
    hidden_in_factoriopedia = true, render_layer = "ground-layer-4",
    collision_box = {{-3.9, -3.9}, {3.9, 3.9}}, collision_mask = {layers = {}}, max_health = 1000, destructible = false,
    remove_decoratives = "false",
  }})
end

---------------------------------------------------------------- sky
local smokes, floating = look.floating_spores()
data:extend(smokes)
local planet = data.raw.planet["duo-stars-muta"]
planet.surface_render_parameters = look.sky()
planet.player_effects, planet.ticks_between_player_effects = floating, 3
