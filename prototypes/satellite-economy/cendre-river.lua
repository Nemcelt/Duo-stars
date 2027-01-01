-- The rivers of magma of Cendre: a lava of our own, pumped from the bank.
-- A river follows a line of equal height of a noise. Counted from its value at
-- NEAR, one always passes there, close to the landing site, whatever the map.
-- Fords cut the rivers, so that nobody is ever shut in (tried on 8 maps: the
-- nearest magma is 17 to 37 tiles away, 97.5 % of the ground is reached on foot).
-- A Cendre explored before 0.27.0 gets them from migrations/0.27.0.lua.

local graphics = require("lib.graphics")
local economy = require("lib.satellite-economy")

local MAGMA = "duo-stars-magma"
local NEAR, AROUND = {x = 42, y = 6}, 18 -- tiles; no ford close to it
local RIVER, FORD = "duo_stars_cendre_river", "duo_stars_cendre_ford"

economy.fluid(MAGMA, "cendre]-[1", {r = 1, g = 0.40, b = 0.10, a = 1}, 1300, {draw_as_glow = true})

local function height(x, y)
  return "multioctave_noise{x = " .. x .. ", y = " .. y
    .. ", persistence = 0.5, seed0 = map_seed, seed1 = 991, octaves = 3, input_scale = 1/70}"
    .. " + 0.018 * basis_noise{x = " .. x .. ", y = " .. y .. ", seed0 = map_seed, seed1 = 993, input_scale = 1/13}" -- uneven banks
end
data:extend({
  {type = "noise-expression", name = RIVER, expression = height("x", "y") .. " - (" .. height(NEAR.x, NEAR.y) .. ")"},
  {type = "noise-expression", name = FORD, expression = "basis_noise{x = x, y = y, seed0 = map_seed, seed1 = 992, input_scale = 1/24}"},
  -- 1 where magma flows, 0 elsewhere.
  {type = "noise-expression", name = "duo_stars_cendre_magma", expression = "(abs(" .. RIVER .. ") < 0.055) * (distance > 20 + 5 * basis_noise{x = x, y = y, seed0 = map_seed, seed1 = 994, input_scale = 1/7}) * (("
    .. FORD .. " - 1.6 * max(0, 1 - sqrt((x - " .. NEAR.x .. ") ^ 2 + (y - " .. NEAR.y .. ") ^ 2) / " .. AROUND .. ")) < 0.28)"},
})

local effect = table.deepcopy(data.raw["tile-effect"]["lava-2"])
effect.name = MAGMA
effect.water.image_textures = {{filename = graphics.path("terrain/cendre/magma.png")}}

local tile = table.deepcopy(data.raw.tile["lava"])
tile.name = MAGMA
tile.fluid = MAGMA
tile.effect = MAGMA
tile.map_color = {1, 0.4, 0}
tile.autoplace = {probability_expression = "1000 * duo_stars_cendre_magma"}
tile.allowed_neighbors = nil
tile.sprite_usage_surface = nil
data:extend({effect, tile})

data.raw.planet["duo-stars-cendre"].map_gen_settings.autoplace_settings.tile.settings[MAGMA] = {}
