-- The Colossus walks through forests like a bulldozer: it collides only with
-- its own layer (prototypes/boss.lua), added here to everything a unit would
-- bump into except trees, rocks, cliffs and the other enemies, and a second
-- layer added to the tiles units cannot cross. Two layers, so that buildings
-- do not collide with water through the boss layer (offshore pumps must
-- stand half on water). Trains get a third one: with the boss layer they
-- would hit everything else that has it and stands on their way, first of all
-- the ramps of elevated rails. The path of the Colossus then goes straight through the trees,
-- which its mission knocks down as it passes (scripts/missions/types.lua).
-- Runs in data-final-fixes so the buildings of other mods block it too.

local collision_mask_util = require("collision-mask-util")
local defaults = require("collision-mask-defaults")

local LAYER = "duo-stars-boss"
local TILE_LAYER = "duo-stars-boss-tile"
local TRAIN_LAYER = "duo-stars-boss-train"
local ROLLING_STOCK = {locomotive = true, ["cargo-wagon"] = true, ["fluid-wagon"] = true, ["artillery-wagon"] = true,
  ["infinity-cargo-wagon"] = true}
local UNIT = collision_mask_util.get_default_mask("unit")
-- tiles get TILE_LAYER below, never LAYER
local THROUGH = {tree = true, ["simple-entity"] = true, cliff = true, unit = true, tile = true}

for kind in pairs(defaults) do
  if not THROUGH[kind] then
    local layer = ROLLING_STOCK[kind] and TRAIN_LAYER or LAYER
    for _, entity in pairs(data.raw[kind] or {}) do
      if entity.name ~= LAYER then
        local mask = collision_mask_util.get_mask(entity)
        if collision_mask_util.masks_collide(mask, UNIT) and not mask.layers[layer] then
          mask.layers[layer] = true
          entity.collision_mask = mask
        end
      end
    end
  end
end

for _, tile in pairs(data.raw.tile) do
  local mask = tile.collision_mask
  if mask and mask.layers and mask.layers.player then
    mask.layers[TILE_LAYER] = true
  end
end
