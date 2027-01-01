-- The ground of Cendre and what stands on it: basalt cracked by the heat along
-- the rivers, ropes of cooled lava, drifts of ash; columns, vents, obsidian. Its
-- look is in cendre-look.lua, its rivers in cendre-river.lua.
-- prototypes/satellites.lua names all of it; a Cendre already explored gets it
-- from migrations/0.27.0.lua.

local look = require("prototypes.satellite-economy.cendre-look")
local kit = require("prototypes.satellite-economy.look-kit")
local MAGMA, RIVER = "duo-stars-magma", "duo_stars_cendre_river"

---------------------------------------------------------------- ground
-- The likeliest of the four wins. The river is 0.055 wide on the noise it follows.
local PROBABILITY = {
  crust = "1",
  ember = "1 + 4 * (" .. look.HEAT .. " - 0.35)",
  ropes = "1 + 1.5 * (" .. kit.patches(7322, 30) .. " - 0.32) - " .. look.HEAT,
  ash = "1 + 1.5 * (" .. kit.patches(7323, 38) .. " - 0.22) - 1.5 * " .. look.HEAT,
}
data:extend({{
  type = "noise-expression", name = look.HEAT,
  expression = "clamp(max(1 - (abs(" .. RIVER .. ") - 0.055) / 0.09 + 0.35 * " .. kit.patches(7320, 9)
    .. ", 2 * (" .. kit.patches(7321, 34) .. " - 0.62)), 0, 1)",
}})
for kind, ground in pairs(look.GROUND) do
  ground.probability = PROBABILITY[kind]
  local tile = kit.ground("cendre", kind, ground)
  -- The rocky banks of the game, along our magma too.
  for _, transition in pairs(tile.transitions) do
    for _, other in pairs(transition.to_tiles) do
      if other == "lava-hot" then table.insert(transition.to_tiles, MAGMA) break end
    end
  end
end

---------------------------------------------------------------- scenery
kit.stands("duo-stars-basalt-columns", look.columns(), {stone = {20, 32}}, 2)
kit.stands("duo-stars-magma-vent", look.vent(), {stone = {4, 8}, ["duo-stars-ember-ash"] = {10, 16}}, 2)
kit.stands("duo-stars-obsidian-blades", look.blades(), {stone = {6, 10}, ["duo-stars-ember-ash"] = {2, 4}}, 1)

kit.lies("duo-stars-cendre-pebbles", look.pebbles(), "duo-stars-cendre-rock")
kit.lies("duo-stars-cendre-fissure", look.fissures(), "duo-stars-magma-vent")

---------------------------------------------------------------- sky
local flakes, falling = look.falling_ash()
data:extend(flakes)
local planet = data.raw.planet["duo-stars-cendre"]
planet.surface_render_parameters = look.sky()
planet.player_effects, planet.ticks_between_player_effects = falling, 2
