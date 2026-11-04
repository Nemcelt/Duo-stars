-- Enemy quality: nests cannot spawn units of a quality themselves, so a few
-- freshly spawned units (and newly built nests and worms) are swapped for the
-- same entity at a higher quality. Quality gives more health (+30 % per level)
-- and more range for worms and spitters (+10 % per level, legendary +50 %).
--
-- The chances come from the aggression level (lib/aggression.lua) and grow
-- with the progress of the game, since evolution alone stops at 1:
--   progress = evolution / 2 + planets discovered / 8   (0 to 1)
--   chance   = level chance * (progress - 0.25) / 0.75
-- Map setting "duo-stars-enemy-quality" turns it off.

local aggression = require("lib.aggression")

local enemy_quality = {}

local ORDER = {"legendary", "epic", "rare", "uncommon"}
local PLANETS = {"vulcanus", "fulgora", "gleba", "aquilo"}
local START = 0.25

local function planets_discovered()
  local force = game.forces.player
  local count = 0
  for _, planet in pairs(PLANETS) do
    local technology = force and force.technologies["planet-discovery-" .. planet]
    if technology and technology.researched then count = count + 1 end
  end
  return count
end

--- 0 to 1: how far the game is, for `surface`.
function enemy_quality.progress(surface)
  local evolution = game.forces.enemy.get_evolution_factor(surface)
  return math.min(1, evolution / 2 + planets_discovered() / (2 * #PLANETS))
end

--- The quality name to give a new enemy on `surface`, or nil for normal.
function enemy_quality.roll(surface, progress)
  if not settings.global["duo-stars-enemy-quality"].value then return nil end
  progress = progress or enemy_quality.progress(surface)
  local scale = (progress - START) / (1 - START)
  if scale <= 0 then return nil end
  local chances = aggression.get().quality
  local roll = math.random()
  local total = 0
  for _, name in pairs(ORDER) do
    total = total + (chances[name] or 0) * scale
    if roll < total and prototypes.quality[name] then return name end
  end
end

--- Replaces `entity` by the same entity at `quality`; returns the new one.
local function upgrade(entity, quality)
  local surface, name, position, force = entity.surface, entity.name, entity.position, entity.force
  local direction = entity.direction
  entity.destroy()
  return surface.create_entity{name = name, position = position, force = force, quality = quality,
    direction = direction, raise_built = false}
end

local function maybe_upgrade(entity)
  if not (entity and entity.valid and entity.force.name == "enemy") then return end
  if entity.quality.name ~= "normal" then return end
  local quality = enemy_quality.roll(entity.surface)
  if quality then upgrade(entity, quality) end
end

enemy_quality.events = {
  [defines.events.on_entity_spawned] = function(event) maybe_upgrade(event.entity) end,
  [defines.events.on_biter_base_built] = function(event) maybe_upgrade(event.entity) end,
}

return enemy_quality
