-- Combined actions: a temporary boost that only triggers when both players
-- press the same action within 10 seconds. They share a pool of charges that
-- refills over time. Playing solo, an action triggers at once for double cost.
--
-- At a distance (Link 1): a machine action cast on another planet, through
-- remote view, is a gift when the partner stands on that planet: it triggers
-- at once, at its normal cost, without the partner pressing.
--
-- Machine actions are offered in a panel next to the machine's window; the
-- others (Rally cry, Combined strike, Synchro) are in the Duo window.

local state = require("scripts.duo.state")
local projects = require("lib.projects")

local actions = {}

local WINDOW_SECONDS = 10
local PANEL = "duo_stars_actions"

-- name -> definition. `targets`: entity types the action applies to.
-- `together`: both players must stand within 30 tiles. `link`: unlocked by
-- that Link level instead of its own research. `reach`: how far it works,
-- shown in the Duo window ("remote": also on the partner's planet through
-- remote view, "anywhere": from anywhere, "together", "local": near you).
local DEFINITIONS = {
  overdrive = {cost = 1, reach = "remote", targets = {["assembling-machine"] = true, furnace = true}},
  ["tandem-drilling"] = {cost = 1, reach = "remote", targets = {["mining-drill"] = true}},
  eureka = {cost = 2, reach = "remote", targets = {lab = true}},
  ["twin-shield"] = {cost = 2, reach = "remote", targets = {["ammo-turret"] = true, ["electric-turret"] = true, ["fluid-turret"] = true}},
  ["synced-reactor"] = {cost = 1, reach = "remote", targets = {boiler = true, reactor = true, generator = true, ["burner-generator"] = true}},
  ["rally-cry"] = {cost = 1, reach = "together", together = true},
  ["combined-strike"] = {cost = 3, reach = "local"},
  synchro = {cost = 2, reach = "anywhere", link = 3},
}
actions.DEFINITIONS = DEFINITIONS
actions.ORDER = {"overdrive", "tandem-drilling", "eureka", "twin-shield", "synced-reactor", "rally-cry", "combined-strike", "synchro"}

-- Synchro: both bases (one force) mine and research faster for a while.
local SYNCHRO = {seconds = 180, mining_productivity = 0.5, lab_speed = 0.5}
actions.SYNCHRO = SYNCHRO

local DAMAGE_CATEGORIES = {"bullet", "shotgun-shell", "cannon-shell", "rocket", "flamethrower", "laser", "electric", "duo-stars-plasma"}

---------------------------------------------------------------- charges

local function energy_level(force)
  return state.level(force, "duo-stars-duo-energy", 3)
end

--- 3, +1 per Duo energy level, + the Duo lighthouse's charges once it is built.
function actions.max_charges(force)
  local lighthouse = state.researched(force, projects.bonus("duo-lighthouse")) and projects.LIGHTHOUSE.charges or 0
  return 3 + energy_level(force) + lighthouse
end

local function recharge_ticks(force)
  return ({15, 11, 8, 5})[energy_level(force) + 1] * 3600
end

local function pool(force)
  local root = state.root()
  root.energy = root.energy or {}
  local entry = root.energy[force.index]
  if not entry then
    entry = {charges = actions.max_charges(force), tick = game.tick}
    root.energy[force.index] = entry
  end
  -- Refill lazily: one charge per elapsed recharge period.
  local period = recharge_ticks(force)
  local max = actions.max_charges(force)
  if entry.charges >= max then
    entry.tick = game.tick
  else
    local gained = math.floor((game.tick - entry.tick) / period)
    if gained > 0 then
      entry.charges = math.min(max, entry.charges + gained)
      entry.tick = entry.tick + gained * period
    end
  end
  return entry
end

function actions.charges(force)
  return pool(force).charges
end

--- Takes `cost` charges if the pool has them. Prints a message otherwise.
function actions.spend(force, cost)
  local entry = pool(force)
  if entry.charges < cost then
    force.print({"duo-stars-gui.action-no-charge"})
    return false
  end
  entry.charges = entry.charges - cost
  return true
end

function actions.unlocked(force, name)
  local definition = DEFINITIONS[name]
  if definition and definition.link then
    return state.level(force, "duo-stars-link", 5) >= definition.link
  end
  return state.researched(force, "duo-stars-action-" .. name)
end

---------------------------------------------------------------- effects

local function add_timed(entry)
  local root = state.root()
  root.timed = root.timed or {}
  table.insert(root.timed, entry)
end

local function boost(machine, module, seconds)
  local beacon = machine.surface.create_entity{name = "duo-stars-boost-beacon", position = machine.position, force = machine.force}
  if not beacon then return false end
  beacon.get_module_inventory().insert{name = module}
  add_timed({kind = "entity", entity = beacon, ends = game.tick + seconds * 60})
  return true
end

local EFFECTS = {}

EFFECTS.overdrive = function(target) return boost(target, "duo-stars-boost-x2", 300) end

EFFECTS["tandem-drilling"] = function(target) return boost(target, "duo-stars-boost-x3", 600) end

EFFECTS.eureka = function(target)
  local force = target.force
  if not force.current_research then return false end
  force.research_progress = math.min(0.999, force.research_progress + 0.1)
  return true
end

-- `target` only needs surface, position and force: a turret, or a spot
-- given by Watch ({surface = ..., position = ..., force = ...}).
EFFECTS["twin-shield"] = function(target)
  local protected = {}
  for _, entity in pairs(target.surface.find_entities_filtered{position = target.position, radius = 20, force = target.force}) do
    if entity.destructible and entity.type ~= "character" then
      entity.destructible = false
      table.insert(protected, entity)
    end
  end
  add_timed({kind = "shield", entities = protected, ends = game.tick + 60 * 60})
  return true
end

EFFECTS["synced-reactor"] = function(target)
  local pole = target.surface.find_entities_filtered{position = target.position, radius = 30, type = "electric-pole", force = target.force, limit = 1}[1]
  if not pole then return false end
  local prototype = target.prototype
  local watts
  if target.type == "generator" or target.type == "burner-generator" then
    watts = prototype.get_max_energy_production(target.quality) * 60
  else
    watts = prototype.get_max_energy_usage(target.quality) * 60
  end
  local generator = target.surface.create_entity{name = "duo-stars-sync-generator", position = pole.position, force = target.force}
  if not generator then return false end
  generator.power_production = watts / 60
  generator.electric_buffer_size = watts
  add_timed({kind = "entity", entity = generator, ends = game.tick + 600 * 60})
  return true
end

EFFECTS["rally-cry"] = function(_, force)
  for _, category in pairs(DAMAGE_CATEGORIES) do
    if prototypes.ammo_category[category] then
      force.set_ammo_damage_modifier(category, force.get_ammo_damage_modifier(category) + 0.5)
    end
  end
  add_timed({kind = "rally", force = force, ends = game.tick + 30 * 60})
  return true
end

EFFECTS["combined-strike"] = function(_, force, player)
  local character = player.character
  if not character then return false end
  local spawner = character.surface.find_entities_filtered{position = character.position, radius = 300,
    type = "unit-spawner", force = "enemy", limit = 1}[1]
  if not spawner then return false end
  local targets = character.surface.find_entities_filtered{position = spawner.position, radius = 20,
    type = {"unit-spawner", "turret"}, force = "enemy", limit = 12}
  for _, target in pairs(targets) do
    character.surface.create_entity{name = "artillery-projectile", position = target.position, target = target.position,
      force = force, speed = 1}
  end
  force.print({"duo-stars-gui.strike-launched", #targets})
  return true
end

EFFECTS.synchro = function(_, force)
  force.mining_drill_productivity_bonus = force.mining_drill_productivity_bonus + SYNCHRO.mining_productivity
  force.laboratory_speed_modifier = force.laboratory_speed_modifier + SYNCHRO.lab_speed
  add_timed({kind = "synchro", force = force, ends = game.tick + SYNCHRO.seconds * 60})
  return true
end

local function end_timed(entry)
  if entry.kind == "entity" then
    if entry.entity.valid then entry.entity.destroy() end
  elseif entry.kind == "shield" then
    for _, entity in pairs(entry.entities) do
      if entity.valid then entity.destructible = true end
    end
  elseif entry.kind == "rally" and entry.force.valid then
    for _, category in pairs(DAMAGE_CATEGORIES) do
      if prototypes.ammo_category[category] then
        entry.force.set_ammo_damage_modifier(category, entry.force.get_ammo_damage_modifier(category) - 0.5)
      end
    end
  elseif entry.kind == "synchro" and entry.force.valid then
    local force = entry.force
    force.mining_drill_productivity_bonus = math.max(0, force.mining_drill_productivity_bonus - SYNCHRO.mining_productivity)
    force.laboratory_speed_modifier = force.laboratory_speed_modifier - SYNCHRO.lab_speed
    force.print({"duo-stars-gui.synchro-ended"})
  end
end

---------------------------------------------------------------- triggering

local function execute(name, target, force, player, cost)
  if pool(force).charges < cost then
    force.print({"duo-stars-gui.action-no-charge"})
    return false
  end
  if not EFFECTS[name](target, force, player) then
    player.print({"duo-stars-gui.action-failed", {"duo-stars-action." .. name}})
    return false
  end
  actions.spend(force, cost)
  force.print({"duo-stars-gui.action-done", {"duo-stars-action." .. name}, pool(force).charges})
  return true
end

--- True if `target` is on another surface than the player's body (cast
--- through remote view).
function actions.is_remote(player, target)
  return target ~= nil and target.surface ~= state.physical_surface(player)
end

--- A gift: `player` casts `name` on `target` for the partner, from afar, at
--- the normal cost and without the partner pressing. Used by machine actions
--- at a distance and by Watch.
function actions.gift(player, partner, name, target)
  local force = player.force
  if not execute(name, target, force, player, DEFINITIONS[name].cost) then return false end
  force.print({"duo-stars-gui.action-gift", player.name, {"duo-stars-action." .. name}, partner.name,
    state.gps(target.position, target.surface)})
  return true
end

--- Called when a player presses an action button. `target` is the machine
--- for machine actions, nil otherwise.
function actions.press(player, name, target)
  local definition = DEFINITIONS[name]
  local force = player.force
  if not (definition and actions.unlocked(force, name)) then return end

  local remote = actions.is_remote(player, target)
  if remote and not state.distance_unlocked(force, "remote_actions") then
    player.print({"duo-stars-gui.remote-locked"})
    return
  end

  local partner = state.partner(player)
  if not (partner and partner.connected) then
    -- Solo, or partner away: trigger now at double cost.
    execute(name, target, force, player, definition.cost * 2)
    return
  end

  -- From another planet onto the partner's: a gift, no need to wait.
  if remote and state.physical_surface(partner) == target.surface then
    actions.gift(player, partner, name, target)
    return
  end

  if definition.together then
    local a, b = state.physical_position(player), state.physical_position(partner)
    if not (state.physical_surface(player) == state.physical_surface(partner)
      and (a.x - b.x) ^ 2 + (a.y - b.y) ^ 2 <= 900) then
      player.print({"duo-stars-gui.action-together"})
      return
    end
  end

  local root = state.root()
  root.requests = root.requests or {}
  local key = name .. ":" .. (target and target.valid and target.unit_number or 0)
  local request = root.requests[key]
  if request and request.player ~= player.index and game.tick - request.tick <= WINDOW_SECONDS * 60 then
    root.requests[key] = nil
    execute(name, target, force, player, definition.cost)
  else
    root.requests[key] = {player = player.index, tick = game.tick}
    partner.print({"duo-stars-gui.action-waiting", player.name, {"duo-stars-action." .. name}, WINDOW_SECONDS})
    player.print({"duo-stars-gui.action-requested", {"duo-stars-action." .. name}, WINDOW_SECONDS})
  end
end

--- Test and mod hook: runs an action's effect directly, without charges.
function actions.run_effect(name, target, force, player)
  return EFFECTS[name](target, force or (target and target.force), player)
end

---------------------------------------------------------------- machine panel

-- Relative GUI to attach the panel to, per entity type (first one that exists).
local ANCHORS = {
  ["assembling-machine"] = {"assembling_machine_gui"},
  furnace = {"furnace_gui"},
  ["mining-drill"] = {"mining_drill_gui"},
  lab = {"lab_gui"},
  ["ammo-turret"] = {"turret_gui"},
  ["electric-turret"] = {"turret_gui"},
  ["fluid-turret"] = {"turret_gui"},
  boiler = {"boiler_gui", "entity_with_energy_source_gui"},
  reactor = {"reactor_gui"},
  generator = {"generator_gui", "entity_with_energy_source_gui"},
  ["burner-generator"] = {"entity_with_energy_source_gui"},
}

local function anchor_for(entity_type)
  for _, key in pairs(ANCHORS[entity_type] or {}) do
    if defines.relative_gui_type[key] then return defines.relative_gui_type[key] end
  end
end

--- One line for the panel when the machine is on another planet.
local function remote_note(player, entity)
  if not state.distance_unlocked(player.force, "remote_actions") then return {"duo-stars-gui.remote-locked"} end
  local partner = state.partner(player)
  if partner and partner.connected and state.physical_surface(partner) == entity.surface then
    return {"duo-stars-gui.panel-gift", partner.name}
  end
  return {"duo-stars-gui.panel-remote"}
end

local function build_panel(player, entity)
  local relative = player.gui.relative
  if relative[PANEL] then relative[PANEL].destroy() end

  -- Project buildings take neither modules nor beacons: no machine action.
  if projects.of_entity(entity.name) then return end
  local available = {}
  for _, name in pairs(actions.ORDER) do
    local definition = DEFINITIONS[name]
    if definition.targets and definition.targets[entity.type] and actions.unlocked(player.force, name) then
      table.insert(available, name)
    end
  end
  if #available == 0 then return end

  local anchor_gui = anchor_for(entity.type)
  if not anchor_gui then return end
  local frame = relative.add{
    type = "frame", name = PANEL, direction = "vertical", caption = {"duo-stars-gui.actions-title"},
    anchor = {gui = anchor_gui, position = defines.relative_gui_position.right},
  }
  frame.add{type = "label", caption = {"duo-stars-gui.charges", actions.charges(player.force), actions.max_charges(player.force)}}
  if actions.is_remote(player, entity) then
    local note = frame.add{type = "label", caption = remote_note(player, entity)}
    note.style.single_line = false
    note.style.maximal_width = 220
  end
  for _, name in pairs(available) do
    frame.add{
      type = "button",
      caption = {"duo-stars-gui.action-button", {"duo-stars-action." .. name}, DEFINITIONS[name].cost},
      tooltip = {"", {"duo-stars-action-description." .. name}, "\n", {"duo-stars-gui.reach-" .. DEFINITIONS[name].reach}},
      tags = {duo_stars_action = name, on_entity = true},
    }
  end
end

actions.events = {
  [defines.events.on_gui_opened] = function(event)
    local entity = event.entity
    if not (entity and entity.valid) then return end
    storage.action_target = storage.action_target or {}
    storage.action_target[event.player_index] = entity
    pcall(build_panel, game.get_player(event.player_index), entity)
  end,

  [defines.events.on_gui_closed] = function(event)
    local player = game.get_player(event.player_index)
    if player.gui.relative[PANEL] then player.gui.relative[PANEL].destroy() end
  end,

  [defines.events.on_gui_click] = function(event)
    local element = event.element
    if not (element and element.valid and element.tags.duo_stars_action) then return end
    local player = game.get_player(event.player_index)
    local target = element.tags.on_entity and storage.action_target and storage.action_target[event.player_index]
    if element.tags.on_entity and not (target and target.valid) then return end
    actions.press(player, element.tags.duo_stars_action, target)
    if target then pcall(build_panel, player, target) end
  end,
}

actions.on_nth_tick = {
  [60] = function()
    local root = storage.duo
    if not (root and root.timed) then return end
    for i = #root.timed, 1, -1 do
      local entry = root.timed[i]
      if game.tick >= entry.ends then
        end_timed(entry)
        table.remove(root.timed, i)
      end
    end
  end,
}

return actions
