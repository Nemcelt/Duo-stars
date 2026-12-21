-- Merged chests (prototypes/merge-chests.lua, lib/merge-chests.lua). The merge
-- tool (shortcut bar): select chests to merge every rectangle of identical
-- chests into one (largest first, then the rest); select with shift to split
-- merged chests back into chests. Items, the red bar, circuit wires, logistic
-- requests and the storage filter follow; the merged chest has the lowest
-- quality of its chests. Ghosts merge and split too. Mechanics after the
-- Merging Chests mod by Atria (MIT, see CREDITS.md).

local merge = require("lib.merge-chests")

local module = {}

local CHEST = defines.inventory.chest

-- Chests of one name, force and quality state by tile: grid[x][y] = entity.
local function grid_of(entities)
  local grid = {count = 0}
  for _, entity in ipairs(entities) do
    local x, y = math.floor(entity.position.x), math.floor(entity.position.y)
    grid[x] = grid[x] or {}
    grid[x][y] = entity
    grid.count = grid.count + 1
    grid.x0 = math.min(grid.x0 or x, x)
    grid.y0 = math.min(grid.y0 or y, y)
    grid.x1 = math.max(grid.x1 or x, x)
    grid.y1 = math.max(grid.y1 or y, y)
  end
  return grid
end

local function filled(grid, x, y, w, h)
  for dx = 0, w - 1 do
    local column = grid[x + dx]
    if not column then return false end
    for dy = 0, h - 1 do
      if not column[y + dy] then return false end
    end
  end
  return true
end

-- The largest rectangle of the grid that can merge: {x, y, w, h} or nil.
-- Bigger area first, then the wider one, then the top-left one.
local function largest(grid)
  local best
  for x = grid.x0, grid.x1 do
    for y = grid.y0, grid.y1 do
      if grid[x] and grid[x][y] then
        for w = 1, merge.MAX do
          if not filled(grid, x, y, w, 1) then break end
          for h = 1, merge.MAX do
            if not filled(grid, x, y, w, h) then break end
            local area = w * h
            if area >= 2 and (not best or area > best.w * best.h or (area == best.w * best.h and w > best.w)) then
              best = {x = x, y = y, w = w, h = h}
            end
          end
        end
      end
    end
  end
  return best
end

-- Moves every stack of `sources` into `targets` (inventories), in order.
-- Returns false, moving nothing, if they would not fit.
local function move_items(sources, targets)
  local used, room = 0, 0
  for _, inventory in ipairs(sources) do
    for i = 1, #inventory do
      if inventory[i].valid_for_read then used = used + 1 end
    end
  end
  for _, inventory in ipairs(targets) do room = room + #inventory end
  if used > room then return false end
  local t, slot = 1, 1
  for _, inventory in ipairs(sources) do
    for i = 1, #inventory do
      local stack = inventory[i]
      if stack.valid_for_read then
        while slot > #targets[t] do t, slot = t + 1, 1 end
        targets[t][slot].transfer_stack(stack)
        slot = slot + 1
      end
    end
  end
  return true
end

-- Slots open to inserters (the red bar) of the inventories together.
local function open_slots(inventories)
  local total = 0
  for _, inventory in ipairs(inventories) do
    if inventory.supports_bar() then total = total + inventory.get_bar() - 1 else total = total + #inventory end
  end
  return total
end

local function set_open_slots(inventories, total)
  for _, inventory in ipairs(inventories) do
    if inventory.supports_bar() then
      local here = math.min(total, #inventory)
      inventory.set_bar(here + 1)
      total = total - here
    end
  end
end

-- Circuit wires of `from` (entities) that lead outside them go to `to` (the
-- entity whose connector is nearest the old end, for a split).
local function rewire(from, to)
  local inside = {}
  for _, entity in ipairs(from) do inside[entity] = true end
  for _, entity in ipairs(from) do
    for id, connector in pairs(entity.get_wire_connectors(false)) do
      for _, connection in ipairs(connector.connections) do
        local other = connection.target.owner
        if not inside[other] and other.valid then
          local nearest, distance
          for _, target in ipairs(to) do
            local d = (target.position.x - other.position.x) ^ 2 + (target.position.y - other.position.y) ^ 2
            if not distance or d < distance then nearest, distance = target, d end
          end
          local target_connector = nearest and nearest.get_wire_connector(id, true)
          if target_connector then target_connector.connect_to(connection.target, false, connection.origin) end
        end
      end
    end
  end
end

-- Logistic requests (requester, buffer) and the storage filter of `from` copied to `to`.
local function copy_logistics(from, to)
  if from.type ~= "logistic-container" then return end
  if from.prototype.logistic_mode == "storage" then
    pcall(function() to.storage_filter = from.storage_filter end)
  end
  local ok, sections = pcall(function() return from.get_logistic_sections() end)
  local ok_to, target = pcall(function() return to.get_logistic_sections() end)
  if not (ok and sections and ok_to and target) then return end
  pcall(function() to.request_from_buffers = from.request_from_buffers end)
  for index = 1, sections.sections_count do
    local section = sections.get_section(index)
    if section.is_manual then
      local copy = target.sections_count >= index and target.get_section(index) or target.add_section(section.group)
      if copy and copy.is_manual then
        copy.group = section.group
        copy.active = section.active
        copy.multiplier = section.multiplier
        for slot, filter in pairs(section.filters) do
          if filter.value then pcall(function() copy.set_slot(slot, filter) end) end
        end
      end
    end
  end
end

local function lowest_quality(entities)
  local lowest
  for _, entity in ipairs(entities) do
    if not lowest or entity.quality.level < lowest.level then lowest = entity.quality end
  end
  return lowest
end

local function name_of(entity)
  return entity.type == "entity-ghost" and entity.ghost_name or entity.name
end

local function inventories(entities)
  local out = {}
  for _, entity in ipairs(entities) do table.insert(out, entity.get_inventory(CHEST)) end
  return out
end

-- Merges one rectangle of `grid` (chests of name `chest`); true if done.
local function merge_rectangle(grid, rect, chest, ghost, player)
  local entities = {}
  for dx = 0, rect.w - 1 do
    for dy = 0, rect.h - 1 do table.insert(entities, grid[rect.x + dx][rect.y + dy]) end
  end
  local name, direction = merge.for_rectangle(chest, rect.w, rect.h)
  if not (name and prototypes.entity[name]) then return false end
  local first = entities[1]
  local surface, force = first.surface, first.force
  local position = {rect.x + rect.w / 2, rect.y + rect.h / 2}
  local spec = {position = position, direction = direction, force = force, quality = lowest_quality(entities),
    raise_built = true, player = player}
  if ghost then
    spec.name, spec.inner_name = "entity-ghost", name
  else
    spec.name = name
  end
  local merged = surface.create_entity(spec)
  if not merged then return false end
  if not ghost then
    local sources = inventories(entities)
    local bar = open_slots(sources)
    local target = merged.get_inventory(CHEST)
    if not move_items(sources, {target}) then
      merged.destroy()
      return false
    end
    set_open_slots({target}, bar)
    copy_logistics(first, merged)
    if player then merged.last_user = player end
  end
  rewire(entities, {merged})
  for _, entity in ipairs(entities) do entity.destroy({raise_destroy = true}) end
  for dx = 0, rect.w - 1 do
    for dy = 0, rect.h - 1 do grid[rect.x + dx][rect.y + dy] = nil end
  end
  return true
end

--- Merges the chests among `entities`: every rectangle of identical chests
--- (same name, force and ghost state), largest first. Returns the merged chests.
function module.merge(entities, player)
  local groups = {}
  for _, entity in ipairs(entities) do
    if entity.valid and merge.is_chest(name_of(entity)) then
      local ghost = entity.type == "entity-ghost"
      local key = name_of(entity) .. "|" .. entity.force.name .. "|" .. tostring(ghost)
      groups[key] = groups[key] or {chest = name_of(entity), ghost = ghost, entities = {}}
      table.insert(groups[key].entities, entity)
    end
  end
  local made = {}
  for _, group in pairs(groups) do
    local grid = grid_of(group.entities)
    for _ = 1, 500 do
      local rect = largest(grid)
      if not rect then break end
      if merge_rectangle(grid, rect, group.chest, group.ghost, player) then
        table.insert(made, true)
      else
        -- could not merge it (the items would not fit): leave those chests
        for dx = 0, rect.w - 1 do
          for dy = 0, rect.h - 1 do grid[rect.x + dx][rect.y + dy] = nil end
        end
        if player then player.create_local_flying_text({text = {"duo-stars-merge.failed"}, position = {rect.x, rect.y}}) end
      end
    end
  end
  return #made
end

--- Splits a merged chest back into chests. Returns the chests, or nil.
function module.split(entity, player)
  if not entity.valid then return nil end
  local ghost = entity.type == "entity-ghost"
  local chest, a, b = merge.parse(name_of(entity))
  if not chest then return nil end
  local width, height = a, b
  if entity.direction == defines.direction.east or entity.direction == defines.direction.west then
    width, height = b, a
  end
  local surface, force, quality = entity.surface, entity.force, entity.quality
  local x0, y0 = entity.position.x - width / 2 + 0.5, entity.position.y - height / 2 + 0.5
  local chests = {}
  local source = not ghost and entity.get_inventory(CHEST) or nil
  local bar = source and open_slots({source})
  -- take the items out first: the chests are created on the merged chest's tiles
  local buffer
  if source then
    buffer = game.create_inventory(#source)
    move_items({source}, {buffer})
  end
  for dy = 0, height - 1 do
    for dx = 0, width - 1 do
      local spec = {position = {x0 + dx, y0 + dy}, force = force, quality = quality, raise_built = true, player = player}
      if ghost then spec.name, spec.inner_name = "entity-ghost", chest else spec.name = chest end
      local made = surface.create_entity(spec)
      if made then table.insert(chests, made) end
    end
  end
  if not ghost then
    local targets = inventories(chests)
    move_items({buffer}, targets)
    if not buffer.is_empty() then  -- never lose items: whatever is left goes back on the ground
      for i = 1, #buffer do
        if buffer[i].valid_for_read then surface.spill_item_stack({position = entity.position, stack = buffer[i], force = force}) end
      end
    end
    buffer.destroy()
    set_open_slots(targets, bar)
    for _, made in ipairs(chests) do
      copy_logistics(entity, made)
      if player then made.last_user = player end
    end
  end
  rewire({entity}, chests)
  entity.destroy({raise_destroy = true})
  return chests
end

module.events = {
  [defines.events.on_player_selected_area] = function(event)
    if event.item ~= merge.TOOL then return end
    module.merge(event.entities, game.get_player(event.player_index))
  end,
  [defines.events.on_player_alt_selected_area] = function(event)
    if event.item ~= merge.TOOL then return end
    local player = game.get_player(event.player_index)
    for _, entity in ipairs(event.entities) do module.split(entity, player) end
  end,
}

return module
