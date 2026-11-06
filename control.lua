local util = require("util")
local events = require("lib.events")
local difficulty = require("lib.difficulty")
local actions = require("scripts.duo.actions")
local distance = require("scripts.duo.distance")
local duo_state = require("scripts.duo.state")
local repair_turret = require("scripts.repair-turret")
local missions = require("scripts.missions.init")
local enemy_quality = require("scripts.enemy-quality")
local projects = require("scripts.projects")
local defense = require("scripts.defense")
local train_cargo = require("scripts.train-cargo")
local train_speed = require("scripts.train-speed")
local role_armor = require("scripts.role-armor")
local abilities = require("scripts.duo.abilities")

local welcome = {
  events = {
    [defines.events.on_player_created] = function(event)
      local player = game.get_player(event.player_index)
      player.print({"duo-stars.welcome", {"string-mod-setting.duo-stars-difficulty-" .. difficulty.get().name}})
    end,
  },
}

-- Modules handling the same GUI click run in this order: actions must run
-- before the role window, which rebuilds itself (and its buttons) on click.
events.register({
  welcome,
  require("scripts.starter-kit"),
  require("scripts.enemies"),
  enemy_quality,
  require("scripts.satellites"),
  repair_turret,
  require("scripts.twin-turret"),
  require("scripts.adjustable-inserter"),
  require("scripts.duo.bonuses"),
  actions,
  distance,
  require("scripts.duo.extras"),
  require("scripts.duo.hud"),
  require("scripts.duo.role-choice"),
  role_armor,
  require("scripts.duo.powers"),
  missions,
  projects,
  defense,
  train_cargo,
  train_speed,
})

-- For other mods and for tools/selftest.
remote.add_interface("duo-stars", {
  --- Plays the role ability effect `name` on a player (by index) or a character
  --- (see scripts/duo/abilities.lua). Returns true if it was drawn.
  play_ability = function(target, name, opts)
    if type(target) == "number" then target = game.get_player(target) end
    return abilities.play(target, name, opts) ~= nil
  end,
  --- Names of the role ability effects.
  ability_names = function()
    return abilities.names()
  end,
  --- True while the Duo aura of the player is shown.
  duo_aura_shown = function(player_index)
    return abilities.aura_shown(game.get_player(player_index))
  end,
  --- Runs a combined action's effect on `target` (an entity) without using charges.
  run_action = function(name, target)
    return actions.run_effect(name, target, target and target.force)
  end,
  --- Duo at a distance: the powers with their Link level, cost and cooldown,
  --- and the reach of each combined action ("remote", "anywhere", "together", "local").
  distance_powers = function()
    local reach = {}
    for name, definition in pairs(actions.DEFINITIONS) do reach[name] = definition.reach end
    return {powers = util.table.deepcopy(duo_state.DISTANCE), reach = reach}
  end,
  --- Duo at a distance: Twin shield at `position` on `surface` for `force`, as
  --- Watch casts it, without charges. Returns the number of shielded entities.
  run_shield_at = function(surface, position, force)
    -- Surface and force by name, index or object.
    if type(surface) == "string" or type(surface) == "number" then surface = game.get_surface(surface) end
    if type(force) == "string" or type(force) == "number" then force = game.forces[force] end
    local spot = {surface = surface, position = position, force = force}
    if not actions.run_effect("twin-shield", spot, spot.force) then return 0 end
    local count = 0
    for _, entity in pairs(spot.surface.find_entities_filtered{position = position, radius = 20, force = spot.force}) do
      if not entity.destructible then count = count + 1 end
    end
    return count
  end,
  --- Duo at a distance: true if the player is a remote caster for `target`
  --- (on another surface than the player's body).
  is_remote = function(player_index, target)
    return actions.is_remote(game.get_player(player_index), target)
  end,
  --- Number of repair and twin turrets the scripts are tracking.
  rescan_turrets = function()
    repair_turret.rescan()
  end,
  tracked_turrets = function()
    return table_size(storage.repair_turrets or {}), table_size(storage.twin_turrets or {})
  end,
  --- Missions: announce one now (returns it), start it, complete it (returns the phase).
  mission_announce = missions.force_announce,
  mission_start = missions.force_start,
  mission_succeed = missions.force_succeed,
  --- Missions: grant a reward now, end all bonuses (both return the active bonus count),
  --- list the missions the base could get now.
  mission_reward = missions.force_reward,
  mission_end_bonuses = missions.force_end_bonuses,
  mission_options = missions.options,
  --- Missions: Binary turrets given and not destroyed since.
  mission_binaries = missions.binaries,
  --- Missions: the current mission, its progress recounted now, abandon it.
  mission_current = missions.current,
  mission_progress = missions.progress,
  mission_fail = missions.force_fail,
  mission_update = missions.force_update,
  --- Enemy quality: game progress (0 to 1) on `surface`, and a quality rolled at `progress`.
  enemy_progress = enemy_quality.progress,
  enemy_quality_roll = enemy_quality.roll,
  --- Nauvis projects: may `name`'s building stand on `surface`; run the stage
  --- collection now; {stage, crafts, done, buildings} of a project for a force.
  project_allowed = function(name, surface)
    if type(surface) == "string" or type(surface) == "number" then surface = game.get_surface(surface) end
    return projects.allowed(name, surface)
  end,
  project_update = projects.update,
  project_state = projects.state,
  --- Defense: send a wave at the Nauvis base now (at least `min_units`), a
  --- Titan raid at an outpost now (`forced`: before titans spawn); both return
  --- the units sent (the raid: {units, outpost}). The size the next wave would have.
  defense_wave = function(min_units) return #defense.wave(min_units) end,
  defense_raid = function(forced)
    local units, outpost = defense.raid(forced)
    return {units = #units, outpost = outpost and outpost.name}
  end,
  defense_wave_size = function() return defense.wave_size() end,
  --- Trains: update a wagon's cargo display now and return what it shows
  --- ({cargo, color, painted, manual, icon, map_icon}, nil for other entities).
  train_cargo_refresh = function(wagon)
    train_cargo.refresh(wagon)
    return train_cargo.info(wagon)
  end,
  --- Trains: top speed of a force's trains relative to vanilla (1 to 1.5),
  --- after re-reading its research; cap every moving train now.
  train_speed_factor = function(force)
    if type(force) == "string" or type(force) == "number" then force = game.forces[force] end
    train_speed.refresh(force)
    return train_speed.factor(force)
  end,
  train_speed_cap = function() train_speed.cap_all() end,
  --- Trains: what a wagon shows now, without updating it.
  train_cargo_info = function(wagon) return train_cargo.info(wagon) end,
  --- Role armor: the armor name of a role and level, the level of a force.
  role_armor_name = function(role, level) return role_armor.name(role, level) end,
  role_armor_level = function(force)
    if type(force) == "string" or type(force) == "number" then force = game.forces[force] end
    return role_armor.level(force)
  end,
  --- Role armor: make a character wear the role armor of `role` at `level`
  --- (equipment moved, inventory kept); returns the armor it wears.
  role_armor_wear = function(character, role, level)
    role_armor.wear(character, role_armor.name(role, level))
    local slot = character.get_inventory(defines.inventory.character_armor)[1]
    return slot.valid_for_read and slot.name or nil
  end,
  --- Role armor: bring a player's armor in line with role and research now.
  role_armor_sync = function(player_index) role_armor.sync(game.get_player(player_index)) end,
  --- Role armor: refund the legacy armors stored in an entity; returns how many.
  role_armor_convert = function(entity) return role_armor.convert_entity(entity) end,
})
