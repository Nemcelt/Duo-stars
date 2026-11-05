-- Role powers: Engineer's Economy, Logistician's Magnet, Pilot's vehicle
-- protection, fuel saving and Recall.

local state = require("scripts.duo.state")

local powers = {}

local ECONOMY_CHANCE = 0.2
local MAGNET_RADIUS = 10
local VEHICLE_DAMAGE_REDUCTION = 0.5
local FUEL_SAVING = 0.3
local RECALL_TYPES = {car = true, ["spider-vehicle"] = true}

local function effects(index)
  return storage.duo and storage.duo.effects and storage.duo.effects[index] or {}
end

local function driver_player(vehicle)
  local driver = vehicle.get_driver()
  if not driver then return nil end
  if driver.object_name == "LuaPlayer" then return driver end
  return driver.player
end

local function magnet(player)
  local character = player.character
  if not (character and character.valid) then return end
  local items = character.surface.find_entities_filtered{position = character.position, radius = MAGNET_RADIUS, type = "item-entity"}
  for _, item in pairs(items) do
    if item.valid and item.stack.valid_for_read then
      local stack = item.stack
      local inserted = character.insert(stack)
      if inserted >= stack.count then item.destroy() elseif inserted > 0 then stack.count = stack.count - inserted end
    end
  end
end

local function pilot_vehicle(player, repair)
  local vehicle = player.character and player.character.vehicle
  if not (vehicle and vehicle.valid) then return end

  if repair and vehicle.health and vehicle.max_health then
    vehicle.health = math.min(vehicle.max_health, vehicle.health + vehicle.max_health * 0.01)
  end

  -- Fuel saving: give back part of the energy burnt while driving.
  local burner = vehicle.burner
  if burner and vehicle.speed ~= 0 and burner.currently_burning then
    pcall(function()
      local fuel = prototypes.item[burner.currently_burning.name.name or burner.currently_burning.name]
      local refund = vehicle.prototype.get_max_energy_usage(vehicle.quality) * 60 * FUEL_SAVING
      burner.remaining_burning_fuel = math.min(fuel.fuel_value, burner.remaining_burning_fuel + refund)
    end)
  end
end

powers.on_nth_tick = {
  [30] = function()
    for _, player in pairs(game.connected_players) do
      if effects(player.index).magnet then magnet(player) end
    end
  end,
  [60] = function()
    for _, player in pairs(game.connected_players) do
      local current = effects(player.index)
      if current.pilot then pilot_vehicle(player, current.vehicle_repair) end
    end
  end,
}

local DAMAGED_VEHICLES = {car = true, ["spider-vehicle"] = true, locomotive = true}

powers.event_filters = {
  [defines.events.on_entity_damaged] = {
    {filter = "type", type = "car"},
    {filter = "type", type = "spider-vehicle"},
    {filter = "type", type = "locomotive"},
  },
}

powers.events = {
  [defines.events.on_player_crafted_item] = function(event)
    if not state.has_role(event.player_index, "engineer") then return end
    if state.rng()() >= ECONOMY_CHANCE then return end
    local player = game.get_player(event.player_index)
    for _, ingredient in pairs(event.recipe.ingredients) do
      if ingredient.type == "item" then
        player.insert{name = ingredient.name, count = ingredient.amount}
      end
    end
  end,

  [defines.events.on_entity_damaged] = function(event)
    local vehicle = event.entity
    if not (vehicle and vehicle.valid and vehicle.health and vehicle.health > 0) then return end
    -- Other modules widen the damage filters (scripts/projects.lua): vehicles only here.
    if not DAMAGED_VEHICLES[vehicle.type] then return end
    local player = driver_player(vehicle)
    if player and state.has_role(player.index, "pilot") then
      vehicle.health = vehicle.health + event.final_damage_amount * VEHICLE_DAMAGE_REDUCTION
    end
  end,

  [defines.events.on_player_driving_changed_state] = function(event)
    if event.entity and event.entity.valid and RECALL_TYPES[event.entity.type] then
      state.player(event.player_index).last_vehicle = event.entity
    end
  end,

  ["duo-stars-recall"] = function(event)
    local player = game.get_player(event.player_index)
    if not state.has_role(player.index, "pilot") then return end
    local record = state.player(player.index)
    local character = player.character
    local vehicle = record.last_vehicle
    if not (character and vehicle and vehicle.valid) then
      player.create_local_flying_text{text = {"duo-stars-gui.recall-none"}, create_at_cursor = true}
      return
    end
    local wait = (record.recall_tick or -math.huge) + state.RECALL_COOLDOWN - game.tick
    if wait > 0 then
      player.create_local_flying_text{text = {"duo-stars-gui.recall-cooldown", math.ceil(wait / 60)}, create_at_cursor = true}
      return
    end
    if vehicle.surface ~= character.surface or vehicle.get_driver() then
      player.create_local_flying_text{text = {"duo-stars-gui.recall-none"}, create_at_cursor = true}
      return
    end
    local position = character.surface.find_non_colliding_position(vehicle.name, character.position, 20, 0.5)
    if position and vehicle.teleport(position) then
      record.recall_tick = game.tick
    end
  end,
}

return powers
