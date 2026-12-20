-- Adjustable inserters: a panel next to the inserter GUI, as Bob's adjustable
-- inserters had. A 7x7 grid sets the pickup tile, another the drop tile, and
-- a 3x3 grid the drop point inside its tile (on a belt: the near or far lane).
-- Research widens what may be set (prototypes/inserters.lua): at start only
-- the inserter's own line at 1 tile, then the four sides, 2 tiles, the drop
-- point, diagonals and 3 tiles; the panel shows only what is open. A setting
-- made before (or by a blueprint) is kept even when it goes past the
-- research; only new clicks follow it.
-- Markers: the game's look, a bar for the pickup and an arrow for the drop
-- (tools/make-inserter-markers.py).

local adjustable_inserter = {}

local PANEL = "duo_stars_inserter"
local REACH = 3
local DROP = 0.2  -- base game: the drop point sits 0.2 tiles past the tile centre
local TECH = "duo-stars-inserter-"
local CELL, OFFSET_CELL = 28, 32

-- ---------------------------------------------------------------- model

local function researched(force, key)
  local technology = force.technologies[TECH .. key]
  return technology == nil or technology.researched
end

local function sign(v) return v > 0 and 1 or (v < 0 and -1 or 0) end
local function round(v) return math.floor(v + 0.5) end

--- True when the inserter `entity` may reach the tile (dx, dy) now; else
--- false and the research that would open it.
function adjustable_inserter.allowed(entity, dx, dy)
  local reach = math.max(math.abs(dx), math.abs(dy))
  if reach == 0 or reach > REACH then return false end
  local force = entity.force
  local diagonal = dx ~= 0 and dy ~= 0
  local vertical = entity.direction == defines.direction.north or entity.direction == defines.direction.south
  local on_line = (vertical and dx == 0) or (not vertical and dy == 0)
  if not on_line and not researched(force, "sides") then return false, "sides" end
  if reach >= 2 and not researched(force, "reach-1") then return false, "reach-1" end
  if diagonal and not researched(force, "diagonal") then return false, "diagonal" end
  if reach >= 3 and not researched(force, "reach-2") then return false, "reach-2" end
  return true
end

--- The base game's drop point for a drop tile: past the centre, on the far side.
local function default_offset(dx, dy) return sign(dx), sign(dy) end

--- Current settings: pickup and drop tiles relative to the inserter, and the
--- drop point inside its tile (-1, 0 or 1 on each axis).
function adjustable_inserter.read(entity)
  local x, y = entity.position.x, entity.position.y
  local pickup, drop = entity.pickup_position, entity.drop_position
  local dx, dy = round(drop.x - x), round(drop.y - y)
  local function cell(v) return v > DROP / 2 and 1 or (v < -DROP / 2 and -1 or 0) end
  return {
    pickup = {dx = round(pickup.x - x), dy = round(pickup.y - y)},
    drop = {dx = dx, dy = dy},
    offset = {ox = cell(drop.x - x - dx), oy = cell(drop.y - y - dy)},
  }
end

local function place_drop(entity, dx, dy, ox, oy)
  entity.drop_position = {entity.position.x + dx + ox * DROP, entity.position.y + dy + oy * DROP}
end

--- Sets the pickup ("pickup") or drop ("drop") tile to (a, b) = (dx, dy), or
--- the drop point ("offset", (a, b) = (ox, oy) in -1..1). Returns true when
--- set; else false and the reason: "locked" (and the research) or "same"
--- (pickup and drop on one tile).
function adjustable_inserter.set(entity, kind, a, b)
  local now = adjustable_inserter.read(entity)
  if kind == "offset" then
    local dox, doy = default_offset(now.drop.dx, now.drop.dy)
    if not researched(entity.force, "offset") and not (a == dox and b == doy) then return false, "locked", "offset" end
    place_drop(entity, now.drop.dx, now.drop.dy, a, b)
    return true
  end
  local ok, needs = adjustable_inserter.allowed(entity, a, b)
  if not ok then return false, "locked", needs end
  local other = kind == "pickup" and now.drop or now.pickup
  if other.dx == a and other.dy == b then return false, "same" end
  if kind == "pickup" then
    entity.pickup_position = {entity.position.x + a, entity.position.y + b}
  else
    local ox, oy = now.offset.ox, now.offset.oy
    if not researched(entity.force, "offset") then ox, oy = default_offset(a, b) end
    place_drop(entity, a, b, ox, oy)
  end
  return true
end

-- ---------------------------------------------------------------- panel

--- Marker orientation 0..7 (0 = north, clockwise by 45 degrees) for a tile
--- offset (y grows to the south).
local function orientation(dx, dy)
  local angle
  if dx == 0 then
    angle = dy < 0 and 0 or math.pi
  else
    angle = math.atan(-dy / dx)  -- from east, counter-clockwise
    if dx < 0 then angle = angle + math.pi end
    angle = math.pi / 2 - angle  -- from north, clockwise
  end
  return round(angle / (math.pi / 4)) % 8
end

local function marker(kind, dx, dy, ghost)
  return "duo-stars-inserter-" .. kind .. "-" .. orientation(dx, dy) .. (ghost and "-ghost" or "")
end

local function header(parent, sprite, caption)
  local flow = parent.add{type = "flow", direction = "horizontal"}
  flow.style.vertical_align = "center"
  if sprite then
    local icon = flow.add{type = "sprite", sprite = sprite}
    icon.style.size = 20
    icon.style.stretch_image_to_widget_size = true
  end
  flow.add{type = "label", caption = caption, style = "caption_label"}
end

local function box(parent)
  local frame = parent.add{type = "frame", direction = "vertical", style = "inside_shallow_frame_with_padding"}
  frame.style.top_margin = 4
  return frame
end

--- How far the grid reaches: the farthest tile open to `entity`, or set on it.
local function grid_reach(entity, state)
  local reach = 1
  for _, at in pairs({state.pickup, state.drop}) do
    reach = math.max(reach, math.abs(at.dx), math.abs(at.dy))
  end
  for r = reach + 1, REACH do
    if adjustable_inserter.allowed(entity, r, 0) or adjustable_inserter.allowed(entity, 0, r) then reach = r end
  end
  return math.min(reach, REACH)
end

-- Only the tiles open to research are shown; the others are blank gaps, so the
-- grid keeps its shape (a line, a cross, then the full square).
local function tile_grid(parent, entity, kind, state)
  local frame = box(parent)
  -- header: a bar for the pickup, an arrow pointing down for the drop
  header(frame, kind == "pickup" and "duo-stars-inserter-pickup-0" or "duo-stars-inserter-drop-4",
         {"duo-stars-gui.inserter-" .. kind})
  local reach = grid_reach(entity, state)
  local grid = frame.add{type = "table", column_count = 2 * reach + 1, style = "slot_table"}
  local mine = kind == "pickup" and state.pickup or state.drop
  local other_kind = kind == "pickup" and "drop" or "pickup"
  local other = kind == "pickup" and state.drop or state.pickup
  for dy = -reach, reach do
    for dx = -reach, reach do
      local cell
      if dx == 0 and dy == 0 then
        cell = grid.add{type = "sprite-button", style = "slot_button", sprite = "entity/" .. entity.name,
                        tooltip = entity.localised_name}
        cell.enabled = false
      else
        local ok = adjustable_inserter.allowed(entity, dx, dy)
        local is_mine = mine.dx == dx and mine.dy == dy
        local is_other = other.dx == dx and other.dy == dy
        if ok or is_mine or is_other then
          -- a tile set before the research (or by a blueprint) still shows its marker
          local params = {type = "sprite-button", style = "slot_button",
                          tags = {duo_stars_inserter = true, kind = kind, a = dx, b = dy}}
          if is_mine then
            params.sprite = marker(kind, dx, dy)
            params.style = "yellow_slot_button"
          elseif is_other then
            params.sprite = marker(other_kind, dx, dy, true)
          end
          cell = grid.add(params)
          if not ok then cell.enabled = false end
        else
          cell = grid.add{type = "empty-widget"}
        end
      end
      cell.style.size = CELL
    end
  end
end

-- Shown once Precise drop is researched; before, the drop point is the base game's.
local function offset_grid(parent, entity, state)
  if not researched(entity.force, "offset") then return end
  local frame = box(parent)
  header(frame, nil, {"duo-stars-gui.inserter-offset"})
  local grid = frame.add{type = "table", column_count = 3, style = "slot_table"}
  for oy = -1, 1 do
    for ox = -1, 1 do
      local params = {type = "sprite-button", style = "slot_button",
                      tags = {duo_stars_inserter = true, kind = "offset", a = ox, b = oy}}
      if state.offset.ox == ox and state.offset.oy == oy then
        params.sprite = "duo-stars-inserter-drop-4"
        params.style = "yellow_slot_button"
      end
      local button = grid.add(params)
      button.style.size = OFFSET_CELL
    end
  end
  local hint = frame.add{type = "label", caption = {"duo-stars-gui.inserter-offset-hint"}}
  hint.style.single_line = false
  hint.style.maximal_width = (2 * REACH + 1) * CELL
  hint.style.font_color = {0.7, 0.7, 0.7}
end

local function build_panel(player, entity, message)
  local relative = player.gui.relative
  if relative[PANEL] then relative[PANEL].destroy() end
  local frame = relative.add{
    type = "frame",
    name = PANEL,
    direction = "vertical",
    caption = {"duo-stars-gui.inserter-title"},
    anchor = {gui = defines.relative_gui_type.inserter_gui, position = defines.relative_gui_position.right},
  }
  local state = adjustable_inserter.read(entity)
  tile_grid(frame, entity, "pickup", state)
  tile_grid(frame, entity, "drop", state)
  offset_grid(frame, entity, state)
  if message then
    local label = frame.add{type = "label", caption = message}
    label.style.single_line = false
    label.style.maximal_width = (2 * REACH + 1) * CELL + 24
    label.style.font_color = {1, 0.6, 0.4}
  end
end

local function refresh_viewers(entity, except)
  for index, viewed in pairs(storage.inserter_panel or {}) do
    if index ~= except and viewed.valid and viewed == entity then
      local player = game.get_player(index)
      if player then build_panel(player, entity) end
    end
  end
end

adjustable_inserter.events = {
  [defines.events.on_gui_opened] = function(event)
    local entity = event.entity
    if not (entity and entity.valid and entity.type == "inserter") then return end
    local player = game.get_player(event.player_index)
    storage.inserter_panel = storage.inserter_panel or {}
    storage.inserter_panel[event.player_index] = entity
    build_panel(player, entity)
  end,

  [defines.events.on_gui_click] = function(event)
    local element = event.element
    if not (element and element.valid and element.tags and element.tags.duo_stars_inserter) then return end
    local entity = storage.inserter_panel and storage.inserter_panel[event.player_index]
    if not (entity and entity.valid) then return end
    local tags = element.tags
    local ok, reason = adjustable_inserter.set(entity, tags.kind, tags.a, tags.b)
    local message = (not ok and reason == "same") and {"duo-stars-gui.inserter-same"} or nil
    build_panel(game.get_player(event.player_index), entity, message)
    if ok then refresh_viewers(entity, event.player_index) end
  end,

  [defines.events.on_player_rotated_entity] = function(event)
    -- the game turns the vectors with the inserter: show the new tiles
    if event.entity and event.entity.valid and event.entity.type == "inserter" then refresh_viewers(event.entity) end
  end,

  [defines.events.on_gui_closed] = function(event)
    if event.entity and event.entity.type == "inserter" then
      local player = game.get_player(event.player_index)
      if player.gui.relative[PANEL] then player.gui.relative[PANEL].destroy() end
      if storage.inserter_panel then storage.inserter_panel[event.player_index] = nil end
    end
  end,
}

return adjustable_inserter
