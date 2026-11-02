-- Adjustable inserters: a small panel next to the inserter GUI sets how far
-- the inserter picks up and drops (1, 2 or 3 tiles), independently.

local adjustable_inserter = {}

local PANEL = "duo_stars_inserter"
local DISTANCES = {1, 2, 3}
-- Vanilla drop positions sit 0.2 tiles into the target tile.
local DROP_OFFSET = 0.2

local function axis(vector)
  -- Unit vector along the dominant component of `vector`.
  if math.abs(vector.x) >= math.abs(vector.y) then
    return {x = vector.x >= 0 and 1 or -1, y = 0}
  end
  return {x = 0, y = vector.y >= 0 and 1 or -1}
end

local function current_distance(entity, position, offset)
  local vector = {x = position.x - entity.position.x, y = position.y - entity.position.y}
  return math.floor(math.max(math.abs(vector.x), math.abs(vector.y)) - offset + 0.5)
end

local function set_vector(entity, kind, distance)
  local position = kind == "pickup" and entity.pickup_position or entity.drop_position
  local offset = kind == "pickup" and 0 or DROP_OFFSET
  local dir = axis({x = position.x - entity.position.x, y = position.y - entity.position.y})
  local target = {
    x = entity.position.x + dir.x * (distance + offset),
    y = entity.position.y + dir.y * (distance + offset),
  }
  if kind == "pickup" then entity.pickup_position = target else entity.drop_position = target end
end

local function build_panel(player, entity)
  local relative = player.gui.relative
  if relative[PANEL] then relative[PANEL].destroy() end

  local frame = relative.add{
    type = "frame",
    name = PANEL,
    direction = "vertical",
    caption = {"duo-stars-gui.inserter-title"},
    anchor = {gui = defines.relative_gui_type.inserter_gui, position = defines.relative_gui_position.right},
  }

  for _, kind in pairs({"pickup", "drop"}) do
    local position = kind == "pickup" and entity.pickup_position or entity.drop_position
    local current = current_distance(entity, position, kind == "pickup" and 0 or DROP_OFFSET)
    frame.add{type = "label", caption = {"duo-stars-gui.inserter-" .. kind}}
    local row = frame.add{type = "flow", direction = "horizontal"}
    for _, distance in pairs(DISTANCES) do
      row.add{
        type = "button",
        name = "duo_stars_inserter_" .. kind .. "_" .. distance,
        caption = distance == current and ("[ " .. distance .. " ]") or tostring(distance),
        style = "mini_button",
        tags = {duo_stars_inserter = true, kind = kind, distance = distance},
      }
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
    set_vector(entity, element.tags.kind, element.tags.distance)
    build_panel(game.get_player(event.player_index), entity)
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
