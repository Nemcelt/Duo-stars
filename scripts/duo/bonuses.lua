-- Computes and applies each player's bonuses: role, second role, absence
-- relay, synergy and pair bonuses. Recomputed every second, so the result is
-- always derived from the current situation rather than accumulated.

local state = require("scripts.duo.state")
local abilities = require("scripts.duo.abilities")

local bonuses = {}

local PILOT_CHARACTER = "duo-stars-character-pilot"
local ENGINEER_PREFIX = "duo-stars-engineer-"

local function is_engineer_variant(name)
  return string.sub(name, 1, #ENGINEER_PREFIX) == ENGINEER_PREFIX
end

local function add_role(total, role, factor)
  local bonus = role and state.ROLE_BONUS[role]
  if not bonus then return end
  total.crafting = total.crafting + (bonus.crafting or 0) * factor
  total.running = total.running + (bonus.running or 0) * factor
  total.inventory = total.inventory + (bonus.inventory or 0) * factor
end

local function together(a, b)
  if not (a.connected and b.connected and a.character and b.character) then return false end
  if state.link_everywhere(a.force) then return true end
  -- Bodies, not remote views: looking at the partner's planet is not being there.
  if state.physical_surface(a) ~= state.physical_surface(b) then return false end
  local pa, pb = state.physical_position(a), state.physical_position(b)
  local dx, dy = pa.x - pb.x, pa.y - pb.y
  local radius = state.link_radius(a.force)
  return dx * dx + dy * dy <= radius * radius
end

--- @return table {crafting, running, mining, inventory, magnet, pilot, engineer, vehicle_repair}
function bonuses.compute(player)
  local record = state.player(player.index)
  local force = player.force
  local mastery = state.mastery_multiplier(force)
  local total = {crafting = 0, running = 0, mining = 0, inventory = 0}

  local partner = state.partner(player)
  local partner_record = partner and state.player(partner.index)
  local is_together = partner and together(player, partner)
  local same_role = is_together and partner_record.role ~= nil and partner_record.role == record.role

  -- Main role, boosted by mastery and by sharing the same role while together.
  add_role(total, record.role, mastery * (same_role and 1.5 or 1))

  -- Second role (Double competence): 50 %, or 100 % with mastery III.
  if record.second_role then
    add_role(total, record.second_role, state.level(force, "duo-stars-mastery", 3) >= 3 and 1 or 0.5)
  end

  if not partner then
    -- Solo: the support role chosen in the role window counts for 50 %.
    add_role(total, record.support_role, 0.5)
  elseif not partner.connected then
    -- Absence relay: half of the absent partner's role bonus.
    add_role(total, partner_record.role, 0.5)
  end

  local result = {
    magnet = state.has_role(player.index, "logistician"),
    pilot = state.has_role(player.index, "pilot"),
    engineer = state.has_role(player.index, "engineer"),
    vehicle_repair = false,
    together = is_together and true or false,
  }

  if is_together then
    local link = state.link_bonus(force)
    total.crafting = total.crafting + link
    total.mining = total.mining + link
    total.running = total.running + link

    local roles = {[record.role or ""] = true, [partner_record.role or ""] = true}
    if roles.engineer and roles.logistician then
      -- Both craft at the engineer's speed and run at the logistician's.
      total.crafting = math.max(total.crafting, state.ROLE_BONUS.engineer.crafting * mastery + link)
      total.running = math.max(total.running, state.ROLE_BONUS.logistician.running * mastery + link)
    end
    if roles.engineer and roles.pilot then
      result.vehicle_repair = true
    end
    if roles.logistician and roles.pilot then
      result.magnet = true
      total.running = math.max(total.running, state.ROLE_BONUS.logistician.running * mastery + link)
    end
  end

  result.crafting = total.crafting
  result.running = total.running
  result.mining = total.mining
  result.inventory = math.floor(total.inventory + 0.5)
  return result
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

local function update_character(player, wants_pilot)
  local character = player.character
  if not (character and character.valid) then return end
  if player.controller_type ~= defines.controllers.character or character.vehicle then return end
  local desired = wants_pilot and PILOT_CHARACTER or "character"
  if character.name ~= desired and (character.name == "character" or character.name == PILOT_CHARACTER) then
    swap_character(player, desired)
  end
end

---------------------------------------------------------------- engineer roboports

local function update_roboports(character, wants_engineer)
  local grid = character.grid
  if not grid then return end
  for _, equipment in pairs(grid.equipment) do
    local name = equipment.name
    local target
    if wants_engineer and equipment.type == "roboport-equipment" and not is_engineer_variant(name)
      and prototypes.equipment[ENGINEER_PREFIX .. name] then
      target = ENGINEER_PREFIX .. name
    elseif not wants_engineer and is_engineer_variant(name) then
      target = string.sub(name, #ENGINEER_PREFIX + 1)
    end
    if target then
      local position, quality, stored = equipment.position, equipment.quality, equipment.energy
      grid.take{equipment = equipment}
      local placed = grid.put{name = target, position = position, quality = quality}
      if placed then placed.energy = math.min(stored, placed.max_energy) end
    end
  end
end

---------------------------------------------------------------- apply

function bonuses.apply(player)
  if not player.connected then return end
  local result = bonuses.compute(player)
  update_character(player, result.pilot)
  abilities.aura(player, result.together)

  local character = player.character
  if not (character and character.valid) then return end
  character.character_crafting_speed_modifier = result.crafting
  character.character_running_speed_modifier = result.running
  character.character_mining_speed_modifier = result.mining
  character.character_inventory_slots_bonus = result.inventory
  update_roboports(character, result.engineer)

  storage.duo.effects = storage.duo.effects or {}
  storage.duo.effects[player.index] = result
end

--- Research is 20 % faster for a force whose two players work on different
--- planets at the same time.
local function update_lab_bonus(force)
  local root = state.root()
  local players = force.connected_players
  local apart = #players >= 2 and state.physical_surface(players[1]) ~= state.physical_surface(players[2])
  local applied = root.lab_bonus[force.index] or false
  if apart ~= applied then
    force.laboratory_speed_modifier = force.laboratory_speed_modifier + (apart and 0.2 or -0.2)
    root.lab_bonus[force.index] = apart
  end
end

bonuses.on_nth_tick = {
  [60] = function()
    for _, player in pairs(game.connected_players) do bonuses.apply(player) end
    for _, force in pairs(game.forces) do
      if #force.players > 0 then update_lab_bonus(force) end
    end
  end,
}

bonuses.events = {
  [defines.events.on_player_respawned] = function(event)
    bonuses.apply(game.get_player(event.player_index))
  end,
  [defines.events.on_player_left_game] = function(event)
    abilities.aura(game.get_player(event.player_index), false)
  end,
}

return bonuses
