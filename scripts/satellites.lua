-- Satellites are small worlds: their map is limited so that a visit stays
-- short. What is made on a satellite stays there: exclusive items are too
-- heavy for rockets (lib/satellite-economy.lua), and a player who leaves
-- drops them at the silo.

local satellites = {}

local MAP_SIZE = 2048 -- tiles, square

-- item name -> satellite name, from the data stage.
local function exclusives()
  local data = prototypes.mod_data["duo-stars-exclusive-items"]
  return data and data.data or {}
end

local function satellite_of(surface)
  return surface and surface.planet and surface.planet.name
end

-- Every inventory a player carries items in.
local function carried(player, character)
  local list = {}
  if character and character.valid then
    for _, index in pairs({defines.inventory.character_main, defines.inventory.character_trash}) do
      local inventory = character.get_inventory(index)
      if inventory then table.insert(list, inventory) end
    end
  end
  return list
end

--- Takes from `player` every exclusive item that does not belong to
--- `here` (a satellite name, or nil). Calls `drop(stack)` for each stack and
--- returns the number of items taken.
local function strip(player, character, here, drop)
  local items = exclusives()
  local taken = 0
  local function check(stack)
    if stack and stack.valid_for_read and items[stack.name] and items[stack.name] ~= here then
      taken = taken + stack.count
      drop(stack)
      stack.clear()
    end
  end
  check(player and player.cursor_stack)
  for _, inventory in pairs(carried(player, character)) do
    for i = 1, #inventory do check(inventory[i]) end
  end
  return taken
end

local function limit_map(surface)
  if not (surface and surface.planet and string.find(surface.planet.name, "^duo%-stars%-")) then return end
  local settings = surface.map_gen_settings
  if settings.width == MAP_SIZE and settings.height == MAP_SIZE then return end
  settings.width = MAP_SIZE
  settings.height = MAP_SIZE
  surface.map_gen_settings = settings
end

-- Satellites visited before the map grew (1024 tiles) get the new size: the
-- chunks already generated stay as they are, the new ones are richer.
function satellites.on_configuration_changed()
  for _, surface in pairs(game.surfaces) do limit_map(surface) end
end

satellites.events = {
  [defines.events.on_surface_created] = function(event)
    limit_map(game.get_surface(event.surface_index))
  end,

  -- Leaving a satellite in a rocket: its materials stay at the silo.
  -- (on_cargo_pod_started_ascending is not raised for a pod on a rocket.)
  [defines.events.on_rocket_launch_ordered] = function(event)
    local pod = event.rocket.valid and event.rocket.attached_cargo_pod
    local passenger = pod and pod.valid and pod.get_passenger()
    if not passenger then return end
    local player = event.player_index and game.get_player(event.player_index)
    local surface = event.rocket_silo.surface
    local here = satellite_of(surface)
    local position = event.rocket_silo.position
    local taken = strip(player, passenger, nil, function(stack)
      if here and exclusives()[stack.name] == here then
        surface.spill_item_stack{position = position, stack = stack, enable_looted = true, allow_belts = false}
      end
    end)
    if player and taken > 0 then player.print({"duo-stars.exclusive-left", {"space-location-name." .. (here or "nauvis")}}) end
  end,

  -- Any other way off a satellite: what does not belong here fades away.
  -- The physical surface: looking at Nauvis from a satellite takes nothing.
  [defines.events.on_player_changed_surface] = function(event)
    local player = game.get_player(event.player_index)
    if not (player and player.character) then return end
    local taken = strip(player, player.character, satellite_of(player.physical_surface), function() end)
    if taken > 0 then player.print({"duo-stars.exclusive-faded"}) end
  end,
}

return satellites
