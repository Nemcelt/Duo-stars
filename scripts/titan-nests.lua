-- Titans only come out of nests of their own (owner's choice). The map cannot
-- place those: it only fills areas nobody has explored yet, and titans come
-- late in the game. So once evolution lets titans in, some nests of the base
-- game turn into Titan nests, on old maps as on new ones.
--
-- Which ones: every nest has a lot between 0 and 1, computed from its place
-- and the map seed, and turns once the share of Titan nests (lib/aggression.lua,
-- growing with evolution) passes it. Nothing to store, and the share holds
-- whatever the expansions build.
-- When: a few chunks picked at random every second. Not when a nest spawns a
-- unit: a full nest spawns nothing, and would only turn under attack.
-- Where: never near a player or anything they built, nor a nest that a
-- mission asks to destroy.
--
-- Tried on a map of 11,656 chunks and 2,991 nests: 0.04 ms per chunk.

local aggression = require("lib.aggression")
local titans = require("lib.titans")
local missions = require("scripts.missions.init")

local titan_nests = {}

local CHUNKS = 5     -- looked at every second, on each surface where titans live
local GUARD = 100    -- tiles without any player nor building of theirs
local LOTS = 1000003 -- a prime

-- Seed of each surface: constant, and slow to read (it comes with every map setting).
local seeds = {}

local function seed(surface)
  local index = surface.index
  seeds[index] = seeds[index] or surface.map_gen_settings.seed % 65536
  return seeds[index]
end

--- The lot of a nest at `position`, from 0 to 1: always the same at one place.
function titan_nests.lot(surface, position)
  local mix = (math.floor(position.x * 2) * 374761 + math.floor(position.y * 2) * 668265 + seed(surface)) % LOTS
  return (mix * 48271 + 11) % LOTS / LOTS
end

--- Share of the nests of `surface` that are Titan nests, at its evolution.
function titan_nests.share(surface)
  local level = aggression.get()
  return level.titan.nests * titans.progress(level, game.forces.enemy.get_evolution_factor(surface))
end

local function wanted_by_mission(nest)
  local mission = missions.current()
  for _, target in pairs(mission and mission.targets or {}) do
    if target == nest then return true end
  end
  return false
end

--- Turns `nest` into its Titan nest; the units around it stay.
function titan_nests.turn(nest)
  local surface, name = nest.surface, titans.NESTS[nest.name]
  local position, force, quality = nest.position, nest.force, nest.quality
  nest.destroy()
  local turned = surface.create_entity{name = name, position = position, force = force, quality = quality}
  if turned then turned.spawn_decorations() end
  return turned
end

--- Looks at the nests of `area` on `surface`; returns how many turned.
function titan_nests.check(surface, area, share)
  local turned = 0
  for _, nest in pairs(surface.find_entities_filtered{area = area, type = "unit-spawner", force = "enemy"}) do
    if nest.valid and titans.NESTS[nest.name] and titan_nests.lot(surface, nest.position) < share
      and surface.count_entities_filtered{position = nest.position, radius = GUARD, force = "player", limit = 1} == 0
      and not wanted_by_mission(nest) then
      if titan_nests.turn(nest) then turned = turned + 1 end
    end
  end
  return turned
end

local function sweep()
  for _, surface in pairs(game.surfaces) do
    if not surface.platform then
      local share = titan_nests.share(surface)
      for _ = 1, share > 0 and CHUNKS or 0 do
        local chunk = surface.get_random_chunk()
        local x, y = chunk.x * 32, chunk.y * 32
        titan_nests.check(surface, {{x, y}, {x + 32, y + 32}}, share)
      end
    end
  end
end

titan_nests.on_nth_tick = {[60] = sweep}

return titan_nests
