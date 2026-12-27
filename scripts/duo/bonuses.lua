-- The role bonuses (docs/DUO.md, section 1) and the Duo tick: once a second
-- the aura (scripts/duo/aura.lua), the character speeds, the pilot's body,
-- equipment and vehicle; every 2 seconds the role zones (scripts/duo/zones.lua).
-- Everything is derived from the current situation, never accumulated.
--
--   valkyrie  Nimble hands (crafting), Lumberjack (trees and rocks in one hit,
--             more wood and stone), Thrift (hand crafts may refund)
--   pilot     Battering ram (impact immunity, also the driven vehicle), Pedal
--             to the metal (car and tank speed), Swift robots and Charged
--             shields (equipment variants), Armour plating and Mechanic (the
--             driven vehicle)
-- Research is also faster while the two players are on different planets.

local force_bonuses = require("lib.force-bonuses")
local state = require("scripts.duo.state")
local roles = require("scripts.duo.roles")
local aura = require("scripts.duo.aura")
local zones = require("scripts.duo.zones")

local bonuses = {}

local DUO = state.DUO
local PILOT_CHARACTER = "duo-stars-character-pilot"
local VEHICLES = {car = true, ["spider-vehicle"] = true, locomotive = true}

-- Equipment variants (prototypes/roles.lua): swapped in while the bonus is on.
local VARIANTS = {
  {prefix = "duo-stars-swift-", type = "roboport-equipment", bonus = "pilot-robots"},
  {prefix = "duo-stars-charged-", type = "energy-shield-equipment", bonus = "pilot-shields"},
}

--- Character speeds of an actor: {crafting, running}.
function bonuses.compute(actor)
  local record = state.player(actor.key)
  local stage = roles.actor_stage(actor)
  local crafting, running = 0, 0
  if roles.has(actor, "valkyrie-crafting", stage) then crafting = crafting + DUO.valkyrie.crafting end
  if record.aura_on then
    local link = state.link(actor.force)
    crafting = crafting + link.crafting
    running = running + link.running
  end
  if (record.atelier_until or 0) > game.tick then
    crafting = (1 + crafting) * DUO.powers.atelier.factor - 1
  end
  if (record.sprint_until or 0) > game.tick then
    running = (1 + running) * DUO.powers.sprint.factor - 1
  end
  return {crafting = crafting, running = running, stage = stage}
end

---------------------------------------------------------------- pilot character

local function copy_requests(old, new)
  local source = old.get_requester_point()
  local target = new.get_requester_point()
  if not (source and target) then return end
  target.enabled = source.enabled
  target.trash_not_requested = source.trash_not_requested
  for i = target.sections_count, 1, -1 do target.remove_section(i) end
  for _, section in pairs(source.sections) do
    local copy = target.add_section(section.group ~= "" and section.group or nil)
    if copy then
      if section.group == "" then
        for slot, filter in pairs(section.filters) do copy.set_slot(slot, filter) end
      end
      copy.active = section.active
      copy.multiplier = section.multiplier
    end
  end
end

local function transfer(old, new, inventory_id)
  local source = old.get_inventory(inventory_id)
  local target = new.get_inventory(inventory_id)
  if not (source and target) then return end
  for i = 1, math.min(#source, #target) do
    if source[i].valid_for_read then target[i].set_stack(source[i]) end
  end
end

--- Replaces the player's character with one of another prototype, keeping
--- inventories, armor, health and logistic requests.
local function swap_character(player, name)
  local old = player.character
  player.clear_cursor()
  while old.crafting_queue_size > 0 do
    old.cancel_crafting{index = 1, count = old.crafting_queue[1].count}
  end

  local new = old.surface.create_entity{name = name, position = old.position, force = old.force, direction = old.direction}
  if not new then return end

  transfer(old, new, defines.inventory.character_armor)
  new.character_inventory_slots_bonus = old.character_inventory_slots_bonus
  for _, id in pairs({defines.inventory.character_main, defines.inventory.character_guns,
    defines.inventory.character_ammo, defines.inventory.character_trash}) do
    transfer(old, new, id)
  end
  new.selected_gun_index = old.selected_gun_index
  new.health = old.health
  pcall(copy_requests, old, new)

  player.set_controller{type = defines.controllers.character, character = new}
  old.destroy()
end

--- Pilots get the impact-immune character (Battering ram), others the normal one.
local function update_character(player)
  local character = player.character
  if not (character and character.valid) then return end
  if player.controller_type ~= defines.controllers.character or character.vehicle then return end
  local desired = state.player(player.index).role == "pilot" and PILOT_CHARACTER or "character"
  if character.name ~= desired and (character.name == "character" or character.name == PILOT_CHARACTER) then
    swap_character(player, desired)
  end
end

---------------------------------------------------------------- equipment

local function swap_equipment(grid, equipment, target)
  local position, quality = equipment.position, equipment.quality
  local stored, shield = equipment.energy, equipment.shield
  grid.take{equipment = equipment}
  local placed = grid.put{name = target, position = position, quality = quality}
  if placed then
    if placed.max_energy > 0 then placed.energy = math.min(stored, placed.max_energy) end
    if placed.max_shield > 0 then placed.shield = math.min(shield, placed.max_shield) end
  end
end

local function update_equipment(actor, stage)
  local grid = actor.character.grid
  if not grid then return end
  for _, variant in pairs(VARIANTS) do
    local wanted = roles.has(actor, variant.bonus, stage)
    for _, equipment in pairs(grid.equipment) do
      if equipment.type == variant.type then
        local name = equipment.name
        local is_variant = string.sub(name, 1, #variant.prefix) == variant.prefix
        if wanted and not is_variant and prototypes.equipment[variant.prefix .. name] then
          swap_equipment(grid, equipment, variant.prefix .. name)
        elseif not wanted and is_variant then
          swap_equipment(grid, equipment, string.sub(name, #variant.prefix + 1))
        end
      end
    end
  end
end

---------------------------------------------------------------- vehicle

--- The vehicle an actor drives (not as a passenger), or nil.
local function driven(actor)
  local vehicle = actor.character.vehicle
  if not (vehicle and vehicle.valid) then return nil end
  local driver = vehicle.get_driver()
  if not driver then return nil end
  if driver == actor.character or (actor.player and driver == actor.player) then return vehicle end
  return nil
end

local function reset_fast(record)
  local vehicle = record.fast_vehicle
  if vehicle and vehicle.valid and vehicle.type == "car" then vehicle.effectivity_modifier = 1 end
  record.fast_vehicle = nil
end

local function update_vehicle(actor, stage)
  local record = state.player(actor.key)
  local vehicle = actor.role == "pilot" and driven(actor) or nil
  local fast = vehicle and vehicle.type == "car" and roles.has(actor, "pilot-speed", stage)
  if record.fast_vehicle and record.fast_vehicle ~= (fast and vehicle or nil) then reset_fast(record) end
  if fast then
    vehicle.effectivity_modifier = 1 + DUO.pilot.vehicle_speed
    record.fast_vehicle = vehicle
  end
  if vehicle and roles.has(actor, "pilot-mechanic", stage) and vehicle.health and vehicle.max_health
    and vehicle.health < vehicle.max_health then
    vehicle.health = math.min(vehicle.max_health, vehicle.health + vehicle.max_health * DUO.pilot.vehicle_repair)
  end
end

--- The actor driving `vehicle`, nil if none.
local function driver_actor(vehicle)
  local driver = vehicle.get_driver()
  if not driver then return nil end
  if driver.object_name == "LuaPlayer" then return state.actor_of_player(driver) end
  return state.actor_of_character(driver)
end

local function on_vehicle_damaged(event)
  local vehicle = event.entity
  local amount = event.final_damage_amount
  if amount <= 0 or not (vehicle.health and vehicle.max_health) then return end
  local actor = driver_actor(vehicle)
  if not (actor and actor.role == "pilot") then return end
  local stage = roles.actor_stage(actor)
  local back = 0
  if event.damage_type.name == "impact" and roles.has(actor, "pilot-ram", stage) then
    back = amount
  elseif roles.has(actor, "pilot-armor", stage) then
    back = amount * DUO.pilot.vehicle_damage
  end
  if back > 0 then vehicle.health = math.min(vehicle.max_health, vehicle.health + back) end
end

---------------------------------------------------------------- apply

--- Applies an actor's bonuses now (also called by the powers).
function bonuses.apply_actor(actor)
  local character = actor.character
  if not (character and character.valid) then return end
  local result = bonuses.compute(actor)
  character.character_crafting_speed_modifier = result.crafting
  character.character_running_speed_modifier = result.running
  update_equipment(actor, result.stage)
  update_vehicle(actor, result.stage)
end

--- Research is faster for a force whose two players work on different
--- planets at the same time.
local function update_lab_bonus(force)
  local root = state.root()
  local players = force.connected_players
  local apart = #players >= 2 and state.physical_surface(players[1]) ~= state.physical_surface(players[2])
  local applied = root.lab_bonus[force.index] or false
  if apart ~= applied then
    local bonus = DUO.remote_research
    force.laboratory_speed_modifier = force.laboratory_speed_modifier + (apart and bonus or -bonus)
    root.lab_bonus[force.index] = apart
  end
  if apart then
    root.lab_seen[force.index] = root.lab_seen[force.index] or {}
    force_bonuses.remember(root.lab_seen[force.index], force, {"laboratory_speed_modifier"})
  end
end

--- The Duo tick (every second; zones every other second). Returns the
--- number of buildings in a zone when it updates them.
function bonuses.tick(with_zones)
  for _, player in pairs(game.connected_players) do update_character(player) end
  local actors = state.actors()
  aura.update(actors)
  for _, actor in pairs(actors) do bonuses.apply_actor(actor) end
  local count
  if with_zones then count = zones.update(actors) end
  for _, force in pairs(game.forces) do
    if #force.players > 0 then update_lab_bonus(force) end
  end
  return count
end

---------------------------------------------------------------- valkyrie

local function is_rock(entity)
  return entity.type == "simple-entity" and entity.prototype.count_as_rock_for_filtered_deconstruction
end

local function lumber_target(entity)
  return entity and entity.valid and (entity.type == "tree" or is_rock(entity))
end

--- Lumberjack: a tree or rock being mined by hand falls at once.
local function lumberjack()
  for _, player in pairs(game.connected_players) do
    if state.player(player.index).role == "valkyrie" and player.controller_type == defines.controllers.character then
      local selected = player.selected
      if lumber_target(selected) and player.mining_state.mining and player.can_reach_entity(selected) then
        player.mine_entity(selected)
      end
    end
  end
end

local LUMBER_ITEMS = {wood = true, stone = true}

local function on_mined(event)
  local entity = event.entity
  if not lumber_target(entity) then return end
  if state.player(event.player_index).role ~= "valkyrie" then return end
  local buffer = event.buffer
  local rng = state.rng()
  for _, item in pairs(buffer.get_contents()) do
    if LUMBER_ITEMS[item.name] then
      local extra = item.count * DUO.valkyrie.lumberjack
      local count = math.floor(extra)
      if rng() < extra - count then count = count + 1 end
      if count > 0 then buffer.insert{name = item.name, count = count, quality = item.quality} end
    end
  end
end

local function on_crafted(event)
  local actor = state.actor(event.player_index)
  if not (actor and roles.has(actor, "valkyrie-economy")) then return end
  if state.rng()() >= DUO.valkyrie.economy then return end
  local player = game.get_player(event.player_index)
  for _, ingredient in pairs(event.recipe.ingredients) do
    if ingredient.type == "item" then player.insert{name = ingredient.name, count = ingredient.amount} end
  end
end

---------------------------------------------------------------- events

bonuses.on_nth_tick = {
  [60] = function(event) bonuses.tick(event.tick % 120 == 0) end,
  [6] = lumberjack,
}

bonuses.event_filters = {
  [defines.events.on_entity_damaged] = {
    {filter = "type", type = "car"},
    {filter = "type", type = "spider-vehicle"},
    {filter = "type", type = "locomotive"},
    {filter = "type", type = "character"},
  },
}

local function forget(player_index)
  local record = state.player(player_index)
  reset_fast(record)
  aura.clear(player_index)
end

-- A force reset wipes the research bonus: apply it again on the next tick.
local function forget_lab_bonus(event)
  local root = state.root()
  if root.lab_bonus and event.force then root.lab_bonus[event.force.index] = nil end
end

--- A change of mods may wipe it too, without an event.
function bonuses.on_configuration_changed()
  local root = state.root()
  for index, values in pairs(root.lab_seen) do
    local force = game.forces[index]
    if force and force_bonuses.wiped(values, force, "laboratory_speed_modifier") then forget_lab_bonus{force = force} end
  end
end

bonuses.events = {
  [defines.events.on_force_reset] = forget_lab_bonus,
  [defines.events.on_technology_effects_reset] = forget_lab_bonus,
  [defines.events.on_entity_damaged] = function(event)
    local entity = event.entity
    if not (entity and entity.valid) then return end
    -- Other modules may widen the damage filters (lib/events.lua): check the type.
    if entity.type == "character" then
      aura.on_damaged(event)
    elseif VEHICLES[entity.type] then
      on_vehicle_damaged(event)
    end
  end,
  [defines.events.on_player_mined_entity] = on_mined,
  [defines.events.on_player_crafted_item] = on_crafted,
  [defines.events.on_player_driving_changed_state] = function(event)
    local player = game.get_player(event.player_index)
    local actor = state.actor_of_player(player)
    if actor then bonuses.apply_actor(actor) else reset_fast(state.player(player.index)) end
  end,
  [defines.events.on_player_respawned] = function(event)
    local actor = state.actor(event.player_index)
    if actor then bonuses.apply_actor(actor) end
  end,
  [defines.events.on_player_left_game] = function(event) forget(event.player_index) end,
  [defines.events.on_player_died] = function(event) forget(event.player_index) end,
}

return bonuses
