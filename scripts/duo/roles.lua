-- The two roles (docs/DUO.md, section 1): chosen once, final. A role grows
-- with its armour: stage 1 at role armour levels 1-2, stage 2 at 3-4, stage 3
-- at 5-6. The choice screen is the GUI's (scripts/duo/role-choice.lua).
--
--   roles.LIST, roles.get(player), roles.choose(player, role),
--   roles.stage(player), roles.bonuses(role), roles.on_chosen (event id,
--   raised with {player_index, role}).

local state = require("scripts.duo.state")
local config = require("prototypes.tiers.config")

local roles = {}

roles.LIST = {"valkyrie", "pilot"}
roles.on_chosen = script.generate_event_name()

local KNOWN = {}
for _, role in pairs(roles.LIST) do KNOWN[role] = true end

-- Role armour name -> level.
local ARMOR_LEVEL = {}
for level = 1, config.role_armor.max_level do
  for _, role in pairs(roles.LIST) do ARMOR_LEVEL[config.role_armor_name(role, level)] = level end
end

--- Role of an actor key, nil before the choice.
function roles.of(key)
  return state.player(key).role
end

function roles.get(player)
  return roles.of(player.index)
end

--- Sets the role of an actor key once. True if set.
function roles.choose_key(key, role)
  if not KNOWN[role] then return false end
  local record = state.player(key)
  if record.role then return false end
  record.role = role
  return true
end

local armor = require("scripts.role-armor")
local function role_armor() return armor end

function roles.choose(player, role)
  if not roles.choose_key(player.index, role) then return false end
  role_armor().sync(player)
  player.force.print({"duo-stars.role-chosen", player.name, {"duo-stars-role." .. role}})
  script.raise_event(roles.on_chosen, {player_index = player.index, role = role})
  return true
end

--- Stage of a role armour level (1 to 3).
function roles.stage_of_level(level)
  return config.duo.stages[level] or 1
end

--- Stage of a character playing a role: from the role armour it wears, else
--- from the force's Role armor research.
function roles.stage_of(character, force)
  if character and character.valid then
    local inventory = character.get_inventory(defines.inventory.character_armor)
    local slot = inventory and inventory[1]
    local level = slot and slot.valid_for_read and ARMOR_LEVEL[slot.name]
    if level then return roles.stage_of_level(level) end
  end
  return roles.stage_of_level(role_armor().level(force))
end

--- Stage of an actor: 0 without a role.
function roles.actor_stage(actor)
  if not actor.role then return 0 end
  return roles.stage_of(actor.character, actor.force)
end

function roles.stage(player)
  if not roles.get(player) then return 0 end
  return roles.stage_of(player.character, player.force)
end

--- The bonuses of a role with the stage that unlocks each, in order.
function roles.bonuses(role)
  local list = {}
  for _, entry in ipairs(config.duo.bonuses[role] or {}) do
    table.insert(list, {stage = entry.stage, key = entry.key})
  end
  return list
end

--- True when the actor has the bonus `key` at its current stage.
function roles.has(actor, key, stage)
  if not actor.role then return false end
  stage = stage or roles.actor_stage(actor)
  for _, entry in ipairs(config.duo.bonuses[actor.role] or {}) do
    if entry.key == key then return stage >= entry.stage end
  end
  return false
end

return roles
