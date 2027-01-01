-- Lays the arteries of Muta as its map is made: the game cannot place pieces
-- that must join. They follow a level line of a noise over cells of 8 tiles: such
-- a line never ends, and the high side is always on the left of the blood, so that
-- it runs the same way all along. Each cell only depends on the seed of the map.
--
-- Nothing stops on them: one walks and builds over (prototypes/satellite-economy/muta-ground.lua).

local pieces = require("lib.arteries")

local arteries = {}

local MUTA, CELL = "duo-stars-muta", pieces.CELL

local function hash(i, j, seed)
  local v = (i * 374761393 + j * 668265263 + seed * 1442695) % 4294967296
  v = bit32.bxor(v, bit32.rshift(v, 13))
  v = v * 1274126177 % 4294967296
  v = bit32.bxor(v, bit32.rshift(v, 16))
  return v / 4294967296 * 2 - 1
end

local function smooth(x, y, seed)
  local i, j = math.floor(x), math.floor(y)
  local u, v = x - i, y - j
  u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
  return (hash(i, j, seed) * (1 - u) + hash(i + 1, j, seed) * u) * (1 - v)
    + (hash(i, j + 1, seed) * (1 - u) + hash(i + 1, j + 1, seed) * u) * v
end

local function level(i, j, seed)
  return smooth(i / 5.3 + 90.4, j / 5.3 + 31.7, seed) + 0.45 * smooth(i / 2.3, j / 2.3, seed + 1)
end

-- How far to shift the noise, in cells, for its level line 0 to pass just beside the
-- landing site. Line 0, and not the level of that place: on some maps it was so high
-- that nothing else on the moon reached it.
local shifts = {}
local function shift(seed)
  local by = shifts[seed]
  if not by then
    by = 0
    while (level(by + 2, 0, seed) > 0) == (level(by + 2, 1, seed) > 0) do by = by + 1 end
    shifts[seed] = by
  end
  return by
end

--- The pieces of an area, whose corners are on the cells: {kind, x, y, forward} each (centre of the cell).
function arteries.plan(area, seed)
  local by = shift(seed)
  local function up(i, j) return level(i + by, j, seed) > 0 end
  local made = {}
  for cx = math.floor(area.left_top.x / CELL), math.floor(area.right_bottom.x / CELL) - 1 do
    for cy = math.floor(area.left_top.y / CELL), math.floor(area.right_bottom.y / CELL) - 1 do
      local nw, ne, sw, se = up(cx, cy), up(cx + 1, cy), up(cx, cy + 1), up(cx + 1, cy + 1)
      local side = {} -- where the blood comes in and goes out
      if ne ~= se then side.e = ne and "out" or "in" end
      if nw ~= ne then side.n = nw and "out" or "in" end
      if sw ~= nw then side.w = sw and "out" or "in" end
      if se ~= sw then side.s = se and "out" or "in" end
      local function put(kind, start)
        made[#made + 1] = {kind = kind, x = (cx + 0.5) * CELL, y = (cy + 0.5) * CELL, forward = start == "in"}
      end
      if side.e and side.n and side.w and side.s then
        put("ne", side.e)
        put("sw", side.w)
      elseif side.e and side.w then put("h", side.w)
      elseif side.n and side.s then put("v", side.s)
      elseif side.e and side.n then put("ne", side.e)
      elseif side.w and side.n then put("nw", side.w)
      elseif side.e and side.s then put("se", side.e)
      elseif side.w and side.s then put("sw", side.w)
      end
    end
  end
  return made
end

local ALL = {}
for _, kind in pairs(pieces.KINDS) do
  for _, forward in pairs({true, false}) do ALL[#ALL + 1] = pieces.name(kind, forward) end
end

-- Once: the game may tell of a chunk after the pass over the whole map.
local function lay(surface, area)
  if surface.count_entities_filtered{name = ALL, area = area, limit = 1} > 0 then return end
  for _, piece in pairs(arteries.plan(area, surface.map_gen_settings.seed)) do
    surface.create_entity{name = pieces.name(piece.kind, piece.forward), position = {piece.x, piece.y}, force = "neutral"}
  end
end

-- A Muta explored before 0.27.0 gets its arteries too.
local function lay_everywhere()
  if storage.arteries_laid then return end
  storage.arteries_laid = true
  local planet = game.planets[MUTA]
  local surface = planet and planet.surface
  if not surface then return end
  for chunk in surface.get_chunks() do
    if surface.is_chunk_generated(chunk) then lay(surface, chunk.area) end
  end
end

function arteries.on_init() storage.arteries_laid = true end
arteries.on_configuration_changed = lay_everywhere

arteries.events = {
  [defines.events.on_chunk_generated] = function(event)
    -- Until the map has its arteries, the pass over the whole of it does the work.
    if event.surface.name == MUTA and storage.arteries_laid then lay(event.surface, event.area) end
  end,
}

return arteries
