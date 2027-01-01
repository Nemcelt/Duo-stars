-- The ground of Cendre and what stands on it: basalt cracked by the heat along
-- the rivers, ropes of cooled lava, drifts of ash; columns, vents, obsidian. Its
-- look is in cendre-look.lua, its rivers in cendre-river.lua.
-- prototypes/satellites.lua names all of it; a Cendre already explored gets it
-- from migrations/0.27.0.lua.

local look = require("prototypes.satellite-economy.cendre-look")
local kit = require("prototypes.satellite-economy.look-kit")
local graphics = require("lib.graphics")
local MAGMA, RIVER = "duo-stars-magma", "duo_stars_cendre_river"

-- Patches about `size` tiles wide with ragged edges; 0 on average, on every map.
local function patches(seed, size)
  local sum = {}
  for index, octave in ipairs({{1, 1}, {0.45, 0.4}, {0.3, 0.12}}) do
    sum[index] = string.format("%g * basis_noise{x = x, y = y, seed0 = map_seed, seed1 = %d, input_scale = 1/%g}",
      octave[1], seed + 10 * index, size * octave[2])
  end
  return "(" .. table.concat(sum, " + ") .. ")"
end

---------------------------------------------------------------- ground
-- The likeliest of the four wins. The river is 0.055 wide on the noise it follows.
local PROBABILITY = {
  crust = "1",
  ember = "1 + 4 * (" .. look.HEAT .. " - 0.35)",
  ropes = "1 + 1.5 * (" .. patches(7322, 30) .. " - 0.32) - " .. look.HEAT,
  ash = "1 + 1.5 * (" .. patches(7323, 38) .. " - 0.22) - 1.5 * " .. look.HEAT,
}
data:extend({{
  type = "noise-expression", name = look.HEAT,
  expression = "clamp(max(1 - (abs(" .. RIVER .. ") - 0.055) / 0.09 + 0.35 * " .. patches(7320, 9)
    .. ", 2 * (" .. patches(7321, 34) .. " - 0.62)), 0, 1)",
}})
for kind, ground in pairs(look.GROUND) do
  local tile = table.deepcopy(data.raw.tile[ground[1]])
  tile.name = "duo-stars-cendre-" .. kind
  tile.variants = look.ground(kind)
  tile.map_color = ground[2]
  tile.autoplace = {probability_expression = PROBABILITY[kind]}
  for _, field in pairs({"tint", "subgroup", "factoriopedia_alternative", "sprite_usage_surface"}) do tile[field] = nil end
  -- The rocky banks of the game, along our magma too.
  for _, transition in pairs(tile.transitions) do
    for _, other in pairs(transition.to_tiles) do
      if other == "lava-hot" then table.insert(transition.to_tiles, MAGMA) break end
    end
  end
  data:extend({tile})
end

---------------------------------------------------------------- scenery
local function stands(name, fields, results, time)
  local entity = kit.dress(table.deepcopy(data.raw["simple-entity"]["huge-volcanic-rock"]), fields)
  entity.name = name
  entity.lower_pictures, entity.created_effect, entity.factoriopedia_simulation = nil, nil, nil
  entity.minable = {mining_particle = "stone-particle", mining_time = time, results = {}}
  for item, amount in pairs(results) do
    table.insert(entity.minable.results, {type = "item", name = item, amount_min = amount[1], amount_max = amount[2]})
  end
  data:extend({entity})
end
stands("duo-stars-basalt-columns", look.columns(), {stone = {20, 32}}, 2)
stands("duo-stars-magma-vent", look.vent(), {stone = {4, 8}, ["duo-stars-ember-ash"] = {10, 16}}, 2)
stands("duo-stars-obsidian-blades", look.blades(), {stone = {6, 10}, ["duo-stars-ember-ash"] = {2, 4}}, 1)

local function lies(name, fields, icon)
  local decorative = kit.dress(table.deepcopy(data.raw["optimized-decorative"]["small-volcanic-rock"]), fields)
  decorative.name, decorative.icons = name, graphics.icon(icon)
  decorative.trigger_effect, decorative.walking_sound = nil, nil
  data:extend({decorative})
end
lies("duo-stars-cendre-pebbles", look.pebbles(), "duo-stars-cendre-rock")
lies("duo-stars-cendre-fissure", look.fissures(), "duo-stars-magma-vent")

---------------------------------------------------------------- sky
local flakes, falling = look.falling_ash()
data:extend(flakes)
local planet = data.raw.planet["duo-stars-cendre"]
planet.surface_render_parameters = look.sky()
planet.player_effects, planet.ticks_between_player_effects = falling, 2
