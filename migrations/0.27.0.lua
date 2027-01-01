-- Cendre, Ion and Muta have a ground, rocks and scenery of their own (prototypes/
-- satellite-economy/<moon>-ground.lua): a moon already explored gets them too. The
-- floors laid by players stay. On Cendre, gold is poured with magma: its rivers
-- are laid around what stands there, so nothing built, no ore and nobody is ever
-- covered. The arteries of Muta are laid by scripts/arteries.lua.

local MOONS = {
  {
    name = "duo-stars-cendre",
    grounds = {"duo-stars-cendre-crust", "duo-stars-cendre-ember", "duo-stars-cendre-ropes", "duo-stars-cendre-ash"},
    before = {"^volcanic%-"}, -- the tiles it had
    rocks = {"duo-stars-cendre-rock", "huge-volcanic-rock", "big-volcanic-rock", "big-rock", "big-sand-rock"},
    magma = true,
  },
  {
    name = "duo-stars-muta",
    grounds = {"duo-stars-muta-flesh", "duo-stars-muta-gut", "duo-stars-muta-rot", "duo-stars-muta-skin"},
    before = {"^midland%-", "^highland%-", "^lowland%-"},
    rocks = {"duo-stars-muta-rock", "iron-stromatolite", "copper-stromatolite", "big-rock", "huge-rock", "big-sand-rock"},
  },
  {
    name = "duo-stars-ion",
    grounds = {"duo-stars-ion-sand", "duo-stars-ion-drift", "duo-stars-ion-slate", "duo-stars-ion-glass"},
    before = {"^fulgoran%-"},
    rocks = {"duo-stars-ion-rock", "fulgurite", "fulgurite-small", "big-fulgora-rock", "big-rock", "huge-rock", "big-sand-rock"},
  },
}

local MAGMA, RIVER = "duo-stars-magma", "duo_stars_cendre_magma"
local MARGIN = 3 -- tiles left free around a building, an ore or a player

local function key(x, y) return x .. "," .. y end

local function each_chunk(surface, visit)
  for chunk in surface.get_chunks() do
    if surface.is_chunk_generated(chunk) then
      local positions = {}
      for x = 0, 31 do
        for y = 0, 31 do positions[#positions + 1] = {chunk.x * 32 + x, chunk.y * 32 + y} end
      end
      visit(chunk, positions)
    end
  end
end

-- New chunks follow the new settings. The edge of the map, half made and never
-- seen, is made again from scratch.
local function renew(surface, prototype)
  local settings = surface.map_gen_settings
  settings.autoplace_controls["rocks"] = nil
  settings.autoplace_settings = prototype.map_gen_settings.autoplace_settings
  surface.map_gen_settings = settings
  for chunk in surface.get_chunks() do
    if not surface.is_chunk_generated(chunk) and surface.count_entities_filtered{area = chunk.area, force = "neutral", invert = true, limit = 1} == 0 then
      surface.delete_chunk(chunk)
    end
  end
end

-- Where the magma goes: the tiles to lay, and the same by place.
local function rivers(surface)
  -- All the chunks first: a river runs over several, and its edges are set right once.
  local tiles, taken = {}, {}
  local function keep(box)
    for x = math.floor(box.left_top.x) - MARGIN, math.ceil(box.right_bottom.x) + MARGIN - 1 do
      for y = math.floor(box.left_top.y) - MARGIN, math.ceil(box.right_bottom.y) + MARGIN - 1 do taken[key(x, y)] = true end
    end
  end
  each_chunk(surface, function(chunk, positions)
    local wet = false
    for index, flow in ipairs(surface.calculate_tile_properties({RIVER}, positions)[RIVER]) do
      if flow > 0 then
        wet = true
        tiles[#tiles + 1] = {name = MAGMA, position = {x = positions[index][1], y = positions[index][2]}}
      end
    end
    if not wet then return end
    local around = {{chunk.area.left_top.x - 8, chunk.area.left_top.y - 8}, {chunk.area.right_bottom.x + 8, chunk.area.right_bottom.y + 8}}
    for _, entity in pairs(surface.find_entities_filtered{area = around}) do
      -- Only the rocks and the traces of nobody give way.
      if entity.force.name ~= "neutral" or entity.type == "resource" or entity.type == "item-entity" then keep(entity.bounding_box) end
    end
  end)
  local wet, flooded = {}, {}
  for _, tile in ipairs(tiles) do
    local x, y = tile.position.x, tile.position.y
    -- A floor laid by the players stays too.
    if not taken[key(x, y)] and not surface.get_tile(x, y).prototype.mineable_properties.minable then
      wet[#wet + 1] = tile
      flooded[key(x, y)] = true
    end
  end
  return wet, flooded
end

-- The likeliest of the moon's grounds everywhere, as the map generator does.
local function lay_ground(surface, moon, flooded)
  local function natural(tile)
    for _, pattern in pairs(moon.before) do
      if tile and string.find(tile, pattern) then return true end
    end
    return false
  end
  local properties = {}
  for index, name in ipairs(moon.grounds) do properties[index] = "tile:" .. name .. ":probability" end
  each_chunk(surface, function(_, positions)
    local ground = {}
    local likely = surface.calculate_tile_properties(properties, positions)
    for index, position in ipairs(positions) do
      local best, kind = -math.huge, nil
      for number, property in ipairs(properties) do
        if likely[property][index] > best then best, kind = likely[property][index], moon.grounds[number] end
      end
      local placed = surface.get_tile(position[1], position[2])
      if natural(placed.name) then
        if not flooded[key(position[1], position[2])] then ground[#ground + 1] = {name = kind, position = position} end
      elseif natural(placed.hidden_tile) then
        surface.set_hidden_tile(position, kind)
      end
    end
    surface.set_tiles(ground, false)
  end)
end

for _, moon in ipairs(MOONS) do
  local planet = game.planets[moon.name]
  local surface = planet and planet.surface
  if surface then
    renew(surface, planet.prototype)
    local wet, flooded = {}, {}
    if moon.magma then wet, flooded = rivers(surface) end
    lay_ground(surface, moon, flooded)
    surface.set_tiles(wet)
    for _, rock in pairs(surface.find_entities_filtered{name = moon.rocks}) do rock.destroy() end
    local function named(kind)
      local names = {}
      for name in pairs(planet.prototype.map_gen_settings.autoplace_settings[kind].settings) do
        -- Never the deposits: they would be full again.
        local entity = kind == "entity" and prototypes.entity[name]
        if not entity or entity.type == "simple-entity" then names[#names + 1] = name end
      end
      return names
    end
    surface.regenerate_entity(named("entity"))
    surface.destroy_decoratives{}
    surface.regenerate_decorative(named("decorative"))
  end
end
