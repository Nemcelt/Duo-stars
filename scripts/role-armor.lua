-- Role armor: every player with a role wears duo-stars-armor-<role>-<level>,
-- where the level is 1 + the Role armor research of the force. The armor is
-- never crafted and stays in the armor slot:
--   * picking a role gives it; changing role (Retraining) or researching a
--     level swaps it for the new one, moving the equipment of the grid;
--   * taken off by hand, it goes straight back into the slot;
--   * on death the corpse keeps the worn armor and its equipment; the player
--     respawns with a new, empty one. A role armor that reaches a player's
--     inventory (looted from a corpse) is dismantled: its equipment goes into
--     the worn armor where it fits, otherwise into the inventory as items;
--   * legacy armors (vanilla, old Duo Stars armors 5 and 6) worn by a player
--     with a role become the role armor, equipment included; elsewhere they
--     are refunded: equipment as items, the armor as its recipe ingredients.
-- Players without a role get no armor (a legacy armor already worn stays on
-- until they choose one). Items that no longer fit after a swap shrinks the
-- inventory are spilled on the ground next to the player.

local config = require("prototypes.tiers.config")
local state = require("scripts.duo.state")

local settings = config.role_armor
local role_armor = {}

local ROLE_ARMOR = {}   -- name -> {role, level}
for level = 1, settings.max_level do
  for _, role in pairs(settings.roles) do
    ROLE_ARMOR[config.role_armor_name(role, level)] = {role = role, level = level}
  end
end
local LEGACY = settings.legacy

local busy = {}  -- player index -> true while the script moves armors (its own inventory events)

function role_armor.name(role, level)
  return config.role_armor_name(role, level)
end

function role_armor.is_role_armor(name)
  return ROLE_ARMOR[name] ~= nil
end

--- Role armor level of a force: 1, plus each Role armor research done in order.
function role_armor.level(force)
  local level = 1
  for next_level = 2, settings.max_level do
    local technology = force.technologies["duo-stars-role-armor-" .. next_level]
    if technology and technology.researched then level = next_level else break end
  end
  return level
end

--- Armor the player should wear, nil without a role.
function role_armor.desired(player)
  local role = state.player(player.index).role
  if not role then return nil end
  return config.role_armor_name(role, role_armor.level(player.force))
end

---------------------------------------------------------------- moving items

--- Puts `spec` (a LuaItemStack or {name, count, quality}) into `inventory`,
--- or into the entity's inventories, and spills what is left at the entity.
local function give(entity, spec, inventory)
  local count = spec.count or 1
  if count <= 0 then return end
  local inserted
  if inventory then inserted = inventory.insert(spec) else inserted = entity.insert(spec) end
  if inserted >= count then return end
  local rest = spec
  if type(spec) == "table" and not spec.object_name then
    rest = {name = spec.name, count = count - inserted, quality = spec.quality}
  else
    spec.count = count - inserted
  end
  entity.surface.spill_item_stack{position = entity.position, stack = rest, enable_looted = true,
    force = entity.force, allow_belts = false, drop_full_stack = true}
end

local function quality_name(quality)
  if type(quality) == "string" then return quality end
  return quality and quality.name or "normal"
end

--- Moves every equipment of `from` into `to` (same position when free,
--- elsewhere otherwise, or nil `to`), keeping energy and shield. Equipment
--- that does not fit is added to `leftovers` as items.
local function move_equipment(from, to, leftovers)
  for _, equipment in pairs(from.equipment) do
    local ghost = equipment.type == "equipment-ghost"
    local name = ghost and equipment.ghost_name or equipment.name
    local quality = quality_name(equipment.quality)
    local placed
    if to then
      placed = to.put{name = name, quality = quality, position = equipment.position, ghost = ghost}
        or to.put{name = name, quality = quality, ghost = ghost}
    end
    if placed and not ghost then
      if equipment.max_energy > 0 then placed.energy = math.min(equipment.energy, placed.max_energy) end
      if equipment.max_shield > 0 then placed.shield = math.min(equipment.shield, placed.max_shield) end
    elseif not placed and not ghost then
      local item = equipment.prototype.take_result
      if item then table.insert(leftovers, {name = item.name, count = 1, quality = quality}) end
    end
  end
  from.clear()
end

--- Ingredients the legacy armor `name` was made from, old armors in them
--- refunded in turn (mech armor gives back the power armor MK2's).
local function refund(name, quality, out, depth)
  local recipe = prototypes.recipe[name]
  if not recipe or depth > 8 then return end
  for _, ingredient in pairs(recipe.ingredients) do
    if ingredient.type == "item" then
      if LEGACY[ingredient.name] then
        for _ = 1, ingredient.amount do refund(ingredient.name, quality, out, depth + 1) end
      else
        table.insert(out, {name = ingredient.name, count = ingredient.amount, quality = quality})
      end
    end
  end
end

--- Turns an armor stack that should not be there into what it holds: its
--- equipment goes into `worn_grid` where it fits, the rest into `inventory`
--- (or the entity), spilled if full. A legacy armor also gives back its
--- ingredients; a role armor gives nothing more (it is the role's).
local function dismantle(stack, entity, inventory, worn_grid)
  local name, quality = stack.name, quality_name(stack.quality)
  local leftovers = {}
  if stack.grid then move_equipment(stack.grid, worn_grid, leftovers) end
  if LEGACY[name] then refund(name, quality, leftovers, 0) end
  stack.clear()
  for _, spec in pairs(leftovers) do give(entity, spec, inventory) end
end

---------------------------------------------------------------- wearing

--- Makes `character` wear `name`, moving the equipment and the quality of the
--- armor it wears now. When the new armor has a smaller inventory bonus, the
--- stacks of the slots that disappear are put back elsewhere or spilled.
function role_armor.wear(character, name)
  local slot = character.get_inventory(defines.inventory.character_armor)[1]
  local main = character.get_inventory(defines.inventory.character_main)
  local quality = slot.valid_for_read and quality_name(slot.quality) or "normal"
  local old_bonus = slot.valid_for_read and slot.prototype.get_inventory_size_bonus(slot.quality) or 0
  local new_bonus = prototypes.item[name].get_inventory_size_bonus(quality)

  local held
  local lost = old_bonus - new_bonus
  if lost > 0 and main and #main > 0 then
    lost = math.min(lost, #main)
    held = game.create_inventory(lost)
    for i = 1, lost do
      local stack = main[#main - lost + i]
      if stack.valid_for_read then held[i].swap_stack(stack) end
    end
  end

  local temp = game.create_inventory(1)
  temp.insert{name = name, count = 1, quality = quality}
  local new = temp[1]
  local leftovers = {}
  if slot.valid_for_read and slot.grid then
    local grid = new.grid or (new.prototype.equipment_grid and new.create_grid())
    move_equipment(slot.grid, grid, leftovers)
  end
  slot.swap_stack(new)
  temp.destroy()

  if held then
    for i = 1, #held do
      if held[i].valid_for_read then give(character, held[i], main) end
    end
    held.destroy()
  end
  for _, spec in pairs(leftovers) do give(character, spec, main) end
end

--- Takes a role armor off a character that should not wear one (no role):
--- its equipment becomes items in the inventory.
local function take_off(character)
  local slot = character.get_inventory(defines.inventory.character_armor)[1]
  local leftovers = {}
  if slot.grid then move_equipment(slot.grid, nil, leftovers) end
  slot.clear()
  for _, spec in pairs(leftovers) do give(character, spec) end
end

local function carried_inventories(player, character)
  local list = {}
  local main = character.get_inventory(defines.inventory.character_main)
  if main then table.insert(list, main) end
  local trash = character.get_inventory(defines.inventory.character_trash)
  if trash then table.insert(list, trash) end
  return list
end

--- First role armor stack the player carries (cursor, inventory, trash).
local function find_carried(player, character)
  local cursor = player.cursor_stack
  if cursor and cursor.valid_for_read and ROLE_ARMOR[cursor.name] then return cursor end
  for _, inventory in pairs(carried_inventories(player, character)) do
    for _, item in pairs(inventory.get_contents()) do
      if ROLE_ARMOR[item.name] then
        return inventory.find_item_stack({name = item.name, quality = item.quality})
      end
    end
  end
end

--- Dismantles the role armors and legacy armors the player carries.
local function tidy(player, character)
  local worn = character.get_inventory(defines.inventory.character_armor)[1]
  local worn_grid = worn.valid_for_read and ROLE_ARMOR[worn.name] and worn.grid or nil
  local main = character.get_inventory(defines.inventory.character_main)
  local cursor = player.cursor_stack
  if cursor and cursor.valid_for_read and (ROLE_ARMOR[cursor.name] or LEGACY[cursor.name]) then
    dismantle(cursor, character, main, worn_grid)
  end
  for _, inventory in pairs(carried_inventories(player, character)) do
    for _, item in pairs(inventory.get_contents()) do
      if ROLE_ARMOR[item.name] or LEGACY[item.name] then
        for _ = 1, item.count do
          local stack = inventory.find_item_stack({name = item.name, quality = item.quality})
          if not stack then break end
          dismantle(stack, character, main, worn_grid)
        end
      end
    end
  end
end

--- Brings the player's armor in line with their role and research.
function role_armor.sync(player)
  if busy[player.index] then return end
  local character = player.character
  if not (character and character.valid) then return end
  busy[player.index] = true

  local desired = role_armor.desired(player)
  local slot = character.get_inventory(defines.inventory.character_armor)[1]
  if desired then
    -- Taken off by hand: back into the slot (what was put there goes where it was).
    if not (slot.valid_for_read and ROLE_ARMOR[slot.name]) then
      local carried = find_carried(player, character)
      if carried then slot.swap_stack(carried) end
    end
    if not slot.valid_for_read or slot.name ~= desired then role_armor.wear(character, desired) end
  elseif slot.valid_for_read and ROLE_ARMOR[slot.name] then
    take_off(character)
  end
  tidy(player, character)

  busy[player.index] = nil
end

local function sync_force(force)
  for _, player in pairs(force.players) do role_armor.sync(player) end
end

local function sync_all()
  for _, player in pairs(game.players) do role_armor.sync(player) end
end

---------------------------------------------------------------- migration

-- Entity types whose inventories may hold legacy armors in an old save.
-- Characters are left out: players' bodies are synced, and spare bodies an
-- add-on keeps are converted when a player takes them.
local STORAGE_TYPES = {"container", "logistic-container", "linked-container", "infinity-container",
  "cargo-wagon", "car", "spider-vehicle", "character-corpse", "cargo-landing-pad", "space-platform-hub"}

--- Dismantles the legacy and role armors stored in an entity's inventories
--- (equipment and refunds stay in that inventory, spilled if full). Returns
--- the number of armors removed. Characters are left to sync.
function role_armor.convert_entity(entity)
  if entity.type == "character" then return 0 end
  local removed = 0
  for index = 1, entity.get_max_inventory_index() do
    local inventory = entity.get_inventory(index)
    if inventory and inventory.valid then
      for _, item in pairs(inventory.get_contents()) do
        if ROLE_ARMOR[item.name] or LEGACY[item.name] then
          for _ = 1, item.count do
            local stack = inventory.find_item_stack({name = item.name, quality = item.quality})
            if not stack then break end
            dismantle(stack, entity, inventory, nil)
            removed = removed + 1
          end
        end
      end
    end
  end
  return removed
end

--- Old saves: each force keeps the armor level it had reached (old armor
--- researches, armors its players wear), and legacy armors stored anywhere
--- are refunded.
local function migrate()
  for _, force in pairs(game.forces) do
    local level = 1
    for name, tech_level in pairs(settings.legacy_technologies) do
      local technology = force.technologies[name]
      if technology and technology.researched then level = math.max(level, tech_level) end
    end
    for _, player in pairs(force.players) do
      local character = player.character
      local slot = character and character.valid and character.get_inventory(defines.inventory.character_armor)[1]
      if slot and slot.valid_for_read and LEGACY[slot.name] then level = math.max(level, LEGACY[slot.name]) end
    end
    for next_level = 2, level do
      local technology = force.technologies["duo-stars-role-armor-" .. next_level]
      if technology then technology.researched = true end
    end
  end
  local removed = 0
  for _, surface in pairs(game.surfaces) do
    for _, entity in pairs(surface.find_entities_filtered{type = STORAGE_TYPES}) do
      removed = removed + role_armor.convert_entity(entity)
    end
  end
  if removed > 0 then log("Duo Stars: " .. removed .. " stored armors refunded (role armor)") end
end

local function disable_legacy_recipes()
  for _, force in pairs(game.forces) do
    for name in pairs(LEGACY) do
      local recipe = force.recipes[name]
      if recipe then recipe.enabled = false end
    end
  end
end

---------------------------------------------------------------- events

local function sync_event(event)
  local player = game.get_player(event.player_index)
  if player then role_armor.sync(player) end
end

local function research_event(event)
  local name = event.research.name
  if string.sub(name, 1, 21) == "duo-stars-role-armor-" then sync_force(event.research.force) end
end

role_armor.on_init = function()
  storage.role_armor = storage.role_armor or {}
end

role_armor.on_configuration_changed = function()
  storage.role_armor = storage.role_armor or {}
  disable_legacy_recipes()
  -- Set by migrations/0.12.0.lua: convert the save once.
  if storage.role_armor.migrate then
    storage.role_armor.migrate = nil
    migrate()
  end
  sync_all()
end

role_armor.events = {
  [defines.events.on_player_armor_inventory_changed] = sync_event,
  [defines.events.on_player_main_inventory_changed] = sync_event,
  [defines.events.on_player_trash_inventory_changed] = sync_event,
  [defines.events.on_player_respawned] = sync_event,
  [defines.events.on_player_joined_game] = sync_event,
  [defines.events.on_player_changed_force] = sync_event,
  [defines.events.on_player_cursor_stack_changed] = function(event)
    local player = game.get_player(event.player_index)
    local cursor = player and player.cursor_stack
    if cursor and cursor.valid_for_read and (ROLE_ARMOR[cursor.name] or LEGACY[cursor.name]) then
      role_armor.sync(player)
    end
  end,
  [defines.events.on_research_finished] = research_event,
  [defines.events.on_research_reversed] = research_event,
  [defines.events.on_force_reset] = function(event) sync_force(event.force) end,
}

-- Safety net for bodies changed by other scripts (pilot character, space travel).
role_armor.on_nth_tick = {
  [600] = function()
    for _, player in pairs(game.connected_players) do role_armor.sync(player) end
  end,
}

return role_armor
