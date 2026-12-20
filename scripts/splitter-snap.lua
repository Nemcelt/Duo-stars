-- Splitters follow the belt: when a player builds a splitter (or a lane
-- splitter) from the cursor over a transport belt, it takes the belt's
-- direction instead of the cursor's, so it no longer has to be turned by hand.
--
-- The game builds the splitter first, with the cursor's direction, replacing
-- the belts under it. on_pre_build reads those belts beforehand; on_built_entity
-- then rebuilds the splitter (a built splitter cannot simply be turned):
--   * belt facing the other way: on the same tiles;
--   * belt across the splitter: on the belt tile under the cursor and one tile
--     beside it, and the other belt the game had replaced is put back.
-- Only a splitter item built from the cursor is touched: blueprints, robots,
-- copy-paste and ghosts (shift-click) keep their own directions. Works for every
-- prototype of type splitter or lane-splitter, from any mod.
-- Per-player setting: duo-stars-splitter-follows-belt.

local splitter_snap = {}

local SETTING = "duo-stars-splitter-follows-belt"
local SPLITTER_TYPES = {["splitter"] = true, ["lane-splitter"] = true}

-- Filled by on_pre_build and read by the on_built_entity of the same tick (no
-- save can happen in between, so it needs no storage).
local pending = {}

local function is_vertical(direction)
  return direction == defines.direction.north or direction == defines.direction.south
end

-- Tile centers a splitter of `prototype` covers at `position` facing `direction`.
local function footprint(prototype, position, direction)
  if prototype.type == "lane-splitter" then return {{x = position.x, y = position.y}} end
  if is_vertical(direction) then
    return {{x = position.x - 0.5, y = position.y}, {x = position.x + 0.5, y = position.y}}
  end
  return {{x = position.x, y = position.y - 0.5}, {x = position.x, y = position.y + 0.5}}
end

local function belt_at(surface, tile)
  return surface.find_entities_filtered{position = tile, type = "transport-belt", limit = 1}[1]
end

-- The entity prototype placed by what the player holds, if it is a splitter.
local function held_splitter(player)
  local stack = player.cursor_stack
  if not (stack and stack.valid_for_read) then return nil end
  if stack.is_blueprint or stack.is_blueprint_book or stack.is_deconstruction_item or stack.is_upgrade_item then
    return nil
  end
  local result = stack.prototype.place_result
  if result and SPLITTER_TYPES[result.type] then return result end
  return nil
end

-- What on_pre_build learns: the belts under a splitter of `prototype` about to
-- be built at `position` facing `direction`, and the one it should follow (the
-- belt `selected` under the cursor when it is one of them, else the first).
-- Nil when there is nothing to fix.
function splitter_snap.plan(surface, prototype, position, direction, selected)
  local tiles = footprint(prototype, position, direction)
  local belts = {}
  for i, tile in ipairs(tiles) do
    local belt = belt_at(surface, tile)
    if belt then
      belts[i] = {name = belt.name, quality = belt.quality.name, direction = belt.direction,
        position = belt.position, force = belt.force}
    end
  end

  local anchor
  for i in ipairs(tiles) do
    local belt = belts[i]
    if belt and selected and selected.valid and selected.type == "transport-belt"
        and selected.position.x == belt.position.x and selected.position.y == belt.position.y then
      anchor = i
    end
  end
  if not anchor then
    for i in ipairs(tiles) do
      if belts[i] then anchor = i break end
    end
  end
  if not anchor or belts[anchor].direction == direction then return nil end
  return {position = position, direction = direction, tiles = tiles, belts = belts, anchor = anchor}
end

local function on_pre_build(event)
  pending[event.player_index] = nil
  if event.flip_horizontal ~= nil then return end -- a blueprint
  if event.build_mode ~= defines.build_mode.normal then return end -- a ghost
  local player = game.get_player(event.player_index)
  if not (player and settings.get_player_settings(player)[SETTING].value) then return end
  local prototype = held_splitter(player)
  if not prototype then return end
  local info = splitter_snap.plan(player.surface, prototype, event.position, event.direction, player.selected)
  if info then
    info.tick = event.tick
    pending[event.player_index] = info
  end
end

-- Takes one item back from the player (the belt the game had picked up).
local function take_back(player, name, quality)
  local inventory = player and player.get_main_inventory()
  if inventory then inventory.remove{name = name, quality = quality, count = 1} end
end

-- Moves what the splitter carries to the player (or the ground without one).
local function empty_lines(player, entity)
  for i = 1, entity.get_max_transport_line_index() do
    local line = entity.get_transport_line(i)
    for _, item in pairs(line.get_contents()) do
      local inserted = player and player.insert(item) or 0
      if inserted < item.count then
        entity.surface.spill_item_stack{position = entity.position,
          stack = {name = item.name, quality = item.quality, count = item.count - inserted}}
      end
    end
    line.clear()
  end
end

local function same_tile(a, b)
  return a.x == b.x and a.y == b.y
end

-- Removes the belts on `tiles`, as the game's fast replace would: into the
-- player's inventory, or simply gone without a player. Returns what to put
-- back if the splitter does not fit after all, or nil when a belt going
-- another way is in the way (it is never removed).
local function clear_belts(surface, tiles, direction, player)
  local found = {}
  for _, tile in ipairs(tiles) do
    local belt = belt_at(surface, tile)
    if belt then
      if belt.direction ~= direction then return nil end
      table.insert(found, belt)
    end
  end
  local removed = {}
  for _, belt in ipairs(found) do
    table.insert(removed, {name = belt.name, quality = belt.quality.name, direction = belt.direction,
      position = belt.position, force = belt.force})
    if not (player and player.mine_entity(belt, true)) then belt.destroy{raise_destroy = true} end
  end
  return removed
end

local function put_back(surface, belts, player)
  for _, belt in ipairs(belts) do
    if surface.create_entity{name = belt.name, quality = belt.quality, position = belt.position,
        direction = belt.direction, force = belt.force, player = player, raise_built = true,
        create_build_effect_smoke = false} then
      take_back(player, belt.name, belt.quality)
    end
  end
end

-- Rebuilds `entity` facing `direction`: on the same tiles when the belt runs
-- along the splitter's axis, else on the belt tile under the cursor and a tile
-- beside it (the side with a belt going the same way first, so two belts side
-- by side share it, then the right-hand side, then the left). The other belt
-- the game had replaced is put back. With no room, the splitter stays as built.
local function rebuild(player, entity, info, direction)
  local surface = entity.surface
  local prototype = entity.prototype
  local force = entity.force
  local quality = entity.quality.name
  local spec = {name = entity.name, force = force, quality = quality, player = player, raise_built = true,
    create_build_effect_smoke = false}

  local candidates = {}
  if prototype.type == "lane-splitter" or is_vertical(direction) == is_vertical(entity.direction) then
    candidates[1] = entity.position
  else
    local anchor = info.tiles[info.anchor]
    for _, side in ipairs({1, -1}) do
      local tile
      if is_vertical(direction) then
        tile = {x = anchor.x + ((direction == defines.direction.north) and side or -side), y = anchor.y}
      else
        tile = {x = anchor.x, y = anchor.y + ((direction == defines.direction.east) and side or -side)}
      end
      local position = {x = (anchor.x + tile.x) / 2, y = (anchor.y + tile.y) / 2}
      local belt = belt_at(surface, tile)
      if belt and belt.direction == direction then
        table.insert(candidates, 1, position)
      else
        table.insert(candidates, position)
      end
    end
  end

  local original = {position = entity.position, direction = entity.direction}
  empty_lines(player, entity)
  entity.destroy{raise_destroy = true}

  for _, position in ipairs(candidates) do
    local tiles = footprint(prototype, position, direction)
    local removed = clear_belts(surface, tiles, direction, player)
    if removed then
      if surface.can_place_entity{name = spec.name, position = position, direction = direction, force = force,
          build_check_type = defines.build_check_type.manual} then
        local back = {}
        for _, belt in pairs(info.belts) do
          local covered = false
          for _, tile in ipairs(tiles) do covered = covered or same_tile(tile, belt.position) end
          if not covered then table.insert(back, belt) end
        end
        put_back(surface, back, player)
        spec.position, spec.direction = position, direction
        return surface.create_entity(spec)
      end
      put_back(surface, removed, player)
    end
  end
  spec.position, spec.direction = original.position, original.direction
  return surface.create_entity(spec)
end

-- Turns `entity` (a splitter just built as `info` says) to follow the belt.
-- `player` (optional) gets back what the game gave.
function splitter_snap.fix(entity, info, player)
  return rebuild(player, entity, info, info.belts[info.anchor].direction)
end

local function on_built(event)
  local info = pending[event.player_index]
  pending[event.player_index] = nil
  local entity = event.entity
  if not (info and info.tick == event.tick and entity and entity.valid) then return end
  if not SPLITTER_TYPES[entity.type] then return end
  if entity.position.x ~= info.position.x or entity.position.y ~= info.position.y then return end
  splitter_snap.fix(entity, info, game.get_player(event.player_index))
end

splitter_snap.events = {
  [defines.events.on_pre_build] = on_pre_build,
  [defines.events.on_built_entity] = on_built,
}

return splitter_snap
