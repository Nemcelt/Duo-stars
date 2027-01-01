-- The rivers of magma on a Cendre already explored (prototypes/satellite-economy/
-- cendre-river.lua): gold is poured with magma now. They go around what stands
-- there: nothing built, no ore and nobody is ever covered. Its ground, rocks and
-- scenery are those of cendre-ground.lua too; the floors laid by players stay.
local planet = game.planets["duo-stars-cendre"]
local surface = planet and planet.surface
if not surface then return end

local MAGMA, RIVER = "duo-stars-magma", "duo_stars_cendre_magma"
local MARGIN = 3 -- tiles left free around a building, an ore or a player

local settings = surface.map_gen_settings
settings.autoplace_controls["rocks"] = nil
settings.autoplace_settings = planet.prototype.map_gen_settings.autoplace_settings
surface.map_gen_settings = settings

-- The edge of the map, half made and never seen, is made again from scratch.
for chunk in surface.get_chunks() do
  if not surface.is_chunk_generated(chunk) and surface.count_entities_filtered{area = chunk.area, force = "neutral", invert = true, limit = 1} == 0 then
    surface.delete_chunk(chunk)
  end
end

-- Chunks first: a river runs over several, and its edges are set right once.
local tiles, taken = {}, {}
local function key(x, y) return x .. "," .. y end
local function keep(box)
  for x = math.floor(box.left_top.x) - MARGIN, math.ceil(box.right_bottom.x) + MARGIN - 1 do
    for y = math.floor(box.left_top.y) - MARGIN, math.ceil(box.right_bottom.y) + MARGIN - 1 do taken[key(x, y)] = true end
  end
end
for chunk in surface.get_chunks() do
  if surface.is_chunk_generated(chunk) then
    local positions = {}
    for x = 0, 31 do
      for y = 0, 31 do positions[#positions + 1] = {chunk.x * 32 + x, chunk.y * 32 + y} end
    end
    local flows = surface.calculate_tile_properties({RIVER}, positions)[RIVER]
    local wet = false
    for index, flow in ipairs(flows) do
      if flow > 0 then
        wet = true
        tiles[#tiles + 1] = {name = MAGMA, position = {x = positions[index][1], y = positions[index][2]}}
      end
    end
    if wet then
      local around = {{chunk.area.left_top.x - 8, chunk.area.left_top.y - 8}, {chunk.area.right_bottom.x + 8, chunk.area.right_bottom.y + 8}}
      for _, entity in pairs(surface.find_entities_filtered{area = around}) do
        -- Only the rocks and the traces of nobody give way.
        if entity.force.name ~= "neutral" or entity.type == "resource" or entity.type == "item-entity" then keep(entity.bounding_box) end
      end
    end
  end
end

local wet, flooded = {}, {}
for _, tile in ipairs(tiles) do
  local placed = surface.get_tile(tile.position.x, tile.position.y)
  -- A floor laid by the players stays too.
  if not taken[key(tile.position.x, tile.position.y)] and not placed.prototype.mineable_properties.minable then
    wet[#wet + 1] = tile
    flooded[key(tile.position.x, tile.position.y)] = true
  end
end

-- The ground: the likeliest of the four kinds, as the map generator does.
local KINDS = {"duo-stars-cendre-crust", "duo-stars-cendre-ember", "duo-stars-cendre-ropes", "duo-stars-cendre-ash"}
local PROPERTIES = {}
for index, name in ipairs(KINDS) do PROPERTIES[index] = "tile:" .. name .. ":probability" end
for chunk in surface.get_chunks() do
  if surface.is_chunk_generated(chunk) then
    local positions, ground = {}, {}
    for x = 0, 31 do
      for y = 0, 31 do positions[#positions + 1] = {chunk.x * 32 + x, chunk.y * 32 + y} end
    end
    local likely = surface.calculate_tile_properties(PROPERTIES, positions)
    for index, position in ipairs(positions) do
      local best, kind = -math.huge, nil
      for number, property in ipairs(PROPERTIES) do
        if likely[property][index] > best then best, kind = likely[property][index], KINDS[number] end
      end
      local placed = surface.get_tile(position[1], position[2])
      if string.find(placed.name, "^volcanic%-") then
        if not flooded[key(position[1], position[2])] then ground[#ground + 1] = {name = kind, position = position} end
      elseif placed.hidden_tile and string.find(placed.hidden_tile, "^volcanic%-") then
        surface.set_hidden_tile(position, kind)
      end
    end
    surface.set_tiles(ground, false)
  end
end
surface.set_tiles(wet)

for _, rock in pairs(surface.find_entities_filtered{name = {"duo-stars-cendre-rock", "huge-volcanic-rock", "big-volcanic-rock", "big-rock", "big-sand-rock"}}) do rock.destroy() end
surface.regenerate_entity({"duo-stars-basalt-columns", "duo-stars-magma-vent", "duo-stars-obsidian-blades", "duo-stars-cendre-rock"})
surface.destroy_decoratives{}
surface.regenerate_decorative({"duo-stars-cendre-pebbles", "duo-stars-cendre-fissure"})
