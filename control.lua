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
  require("scripts.duo.roles-gui"),
  require("scripts.duo.powers"),
  missions,
  projects,
  defense,
  require("scripts.tier-badges"),
})

-- For other mods and for tools/selftest.
remote.add_interface("duo-stars", {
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
  --- Tier badges: the badge sprite drawn on `entity` (nil: none).
  tier_badge = function(entity)
    local id = entity and entity.valid and storage.tier_badges and storage.tier_badges[entity.unit_number]
    local object = id and rendering.get_object_by_id(id)
    return object and object.valid and object.sprite or nil
  end,
})
