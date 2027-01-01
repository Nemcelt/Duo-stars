-- The ground of Ion and what stands on it: blue sand in ripples, drifts of dust,
-- slates, sand that melted into glass; craters, trees of glass, arches, balls of
-- lightning. Its look is in ion-look.lua, its storms in ion-storm.lua.
-- prototypes/satellites.lua names all of it; an Ion already explored gets it
-- from migrations/0.27.0.lua.

local look = require("prototypes.satellite-economy.ion-look")
local kit = require("prototypes.satellite-economy.look-kit")
local CRYSTAL = "duo-stars-ion-crystal"

---------------------------------------------------------------- ground
-- The likeliest of the four wins.
local PROBABILITY = {
  sand = "1",
  drift = "1 + 1.5 * (" .. kit.patches(7522, 52) .. " - 0.28)",
  slate = "1 + 1.5 * (" .. kit.patches(7523, 46) .. " - 0.30)",
  glass = "1 + 4 * (" .. look.MELTED .. " - 0.35)",
}
data:extend({{
  type = "noise-expression", name = look.MELTED,
  expression = "clamp(2 * (" .. kit.patches(7521, 44) .. " - 0.26), 0, 1)",
}})
for kind, ground in pairs(look.GROUND) do
  ground.probability = PROBABILITY[kind]
  kit.ground("ion", kind, ground)
end

---------------------------------------------------------------- what stands there
kit.stands("duo-stars-ion-crater", look.crater(), {stone = {20, 30}, [CRYSTAL] = {10, 16}}, 3)
kit.stands("duo-stars-ion-tree", look.tree(), {stone = {4, 8}, [CRYSTAL] = {5, 9}}, 1)
kit.stands("duo-stars-ion-arch", look.arch(), {stone = {16, 24}, [CRYSTAL] = {4, 8}}, 2)
kit.stands("duo-stars-ion-orb", look.orb(), {stone = {4, 8}, [CRYSTAL] = {8, 14}}, 1.5)

kit.lies("duo-stars-ion-pebbles", look.pebbles(), "duo-stars-ion-rock")
kit.lies("duo-stars-ion-splinters", look.splinters(), "duo-stars-ion-crater")
kit.lies("duo-stars-ion-figure", look.figures(), "duo-stars-ion-tree")
kit.lies("duo-stars-ion-scorch", look.scorches(), "duo-stars-ion-crater")

data.raw.planet["duo-stars-ion"].surface_render_parameters = look.sky()
