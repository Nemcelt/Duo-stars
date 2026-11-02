local events = require("lib.events")
local difficulty = require("lib.difficulty")
local actions = require("scripts.duo.actions")
local repair_turret = require("scripts.repair-turret")
local missions = require("scripts.missions.init")
local enemy_quality = require("scripts.enemy-quality")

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
  require("scripts.duo.extras"),
  require("scripts.duo.roles-gui"),
  require("scripts.duo.powers"),
  missions,
})

-- For other mods and for tools/selftest.
remote.add_interface("duo-stars", {
  --- Runs a combined action's effect on `target` (an entity) without using charges.
  run_action = function(name, target)
    return actions.run_effect(name, target, target and target.force)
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
})
