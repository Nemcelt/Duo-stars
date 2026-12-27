-- Twin turret: fires 2.5 times harder while both players stand within 20
-- tiles of it. The script swaps it with its boosted twin (same look, same
-- ammo) when the situation changes.

local twin_turret = {}

local NORMAL = "duo-stars-twin-turret"
local BOOSTED = "duo-stars-twin-turret-boosted"
local RADIUS = 20

local function register(entity)
  if entity and entity.valid and (entity.name == NORMAL or entity.name == BOOSTED) then
    storage.twin_turrets = storage.twin_turrets or {}
    storage.twin_turrets[entity.unit_number] = entity
  end
end

local function both_near(turret)
  local count = 0
  for _, player in pairs(turret.force.connected_players) do
    local character = player.character
    if character and character.surface == turret.surface then
      local dx, dy = character.position.x - turret.position.x, character.position.y - turret.position.y
      if dx * dx + dy * dy <= RADIUS * RADIUS then count = count + 1 end
    end
  end
  return count >= 2
end

local function swap(turret, name)
  local replacement = turret.surface.create_entity{
    name = name, position = turret.position, direction = turret.direction, force = turret.force,
    fast_replace = true, spill = false, create_build_effect_smoke = false,
  }
  if replacement then register(replacement) end
end

local function on_built(event)
  register(event.entity or event.destination)
end

twin_turret.events = {
  [defines.events.on_built_entity] = on_built,
  [defines.events.on_robot_built_entity] = on_built,
  [defines.events.script_raised_built] = on_built,
  [defines.events.script_raised_revive] = on_built,
}

-- Build events are not raised in every case, so surfaces are also scanned
-- once a minute.
local function rescan()
  for _, surface in pairs(game.surfaces) do
    for _, entity in pairs(surface.find_entities_filtered{name = {NORMAL, BOOSTED}}) do register(entity) end
  end
end

twin_turret.on_nth_tick = {
  [120] = function(event)
    if event.tick % 3600 == 120 or not storage.twin_turrets then rescan() end
    local turrets = storage.twin_turrets
    if not turrets then return end
    -- swap() registers the new turret in this same table: swap after the loop.
    local swaps = {}
    for unit_number, turret in pairs(turrets) do
      if not turret.valid then
        turrets[unit_number] = nil
      else
        local want = both_near(turret) and BOOSTED or NORMAL
        if turret.name ~= want then
          turrets[unit_number] = nil
          table.insert(swaps, {turret = turret, want = want})
        end
      end
    end
    for _, s in ipairs(swaps) do swap(s.turret, s.want) end
  end,
}

return twin_turret
