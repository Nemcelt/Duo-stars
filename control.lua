local events = require("lib.events")
local difficulty = require("lib.difficulty")
local duo_state = require("scripts.duo.state")
local roles = require("scripts.duo.roles")
local aura = require("scripts.duo.aura")
local zones = require("scripts.duo.zones")
local bonuses = require("scripts.duo.bonuses")
local powers = require("scripts.duo.powers")
local repair_turret = require("scripts.repair-turret")
local missions = require("scripts.missions.init")
local enemy_quality = require("scripts.enemy-quality")
local projects = require("scripts.projects")
local defense = require("scripts.defense")
local train_cargo = require("scripts.train-cargo")
local train_speed = require("scripts.train-speed")
local maglev = require("scripts.maglev")
local role_armor = require("scripts.role-armor")
local abilities = require("scripts.duo.abilities")
local adjustable_inserter = require("scripts.adjustable-inserter")
local merge_chests = require("scripts.merge-chests")

local welcome = {
  events = {
    [defines.events.on_player_created] = function(event)
      local player = game.get_player(event.player_index)
      player.print({"duo-stars.welcome", {"string-mod-setting.duo-stars-difficulty-" .. difficulty.get().name}})
    end,
  },
}

events.register({
  welcome,
  require("scripts.starter-kit"),
  require("scripts.enemies"),
  enemy_quality,
  require("scripts.satellites"),
  repair_turret,
  require("scripts.twin-turret"),
  adjustable_inserter,
  bonuses,
  zones,
  require("scripts.duo.hud"),
  require("scripts.duo.role-choice"),
  role_armor,
  powers,
  missions,
  projects,
  defense,
  train_cargo,
  train_speed,
  maglev,
  merge_chests,
})

-- For other mods and for tools/selftest.
remote.add_interface("duo-stars", {
  --- Merged chests (scripts/merge-chests.lua): merges the chests among
  --- `entities` as the merge tool does (returns how many merged chests were
  --- made); splits a merged chest (returns its chests).
  merge_chests = function(entities) return merge_chests.merge(entities) end,
  split_chest = function(entity) return merge_chests.split(entity) end,
  --- Adjustable inserters (scripts/adjustable-inserter.lua): the tiles of an
  --- inserter, and setting one as the panel does (returns ok, reason, research).
  inserter_read = function(entity) return adjustable_inserter.read(entity) end,
  inserter_set = function(entity, kind, a, b) return adjustable_inserter.set(entity, kind, a, b) end,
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
  --- True while the Duo aura of the player (index, or a test actor key) is shown.
  duo_aura_shown = function(key)
    return abilities.aura_shown(key)
  end,
  --- The Duo, for tools/selftest (no players there): "test actors" are
  --- characters that play a role like a player (scripts/duo/state.lua).
  --- Registers `character` as test actor `key` (a string), partnered with
  --- the test actor `partner` (or nil); a nil character removes it.
  duo_test_actor = function(key, character, partner)
    duo_state.set_test_actor(key, character, partner)
  end,
  --- Chooses the role of a player (index) or test actor (key): true if set,
  --- false when a role is already chosen (final) or unknown.
  duo_choose_role = function(key, role)
    local player = type(key) == "number" and game.get_player(key)
    if player then return roles.choose(player, role) end
    return roles.choose_key(key, role)
  end,
  --- Runs the Duo tick now (aura, bonuses; the role zones when `with_zones`:
  --- returns the number of buildings in a zone).
  duo_tick = function(with_zones) return bonuses.tick(with_zones) end,
  --- An actor's state: {role, stage, aura, shield, shield_max, distance,
  --- crafting, running} (crafting and running: its character's modifiers).
  duo_actor = function(key)
    local actor = duo_state.actor(key)
    if not actor then return nil end
    local record = duo_state.player(key)
    local active, _, distance = aura.of(actor)
    return {role = actor.role, stage = roles.actor_stage(actor), aura = active, distance = distance,
      shield = record.shield or 0, shield_max = duo_state.link(actor.force).shield,
      crafting = actor.character.character_crafting_speed_modifier,
      running = actor.character.character_running_speed_modifier}
  end,
  --- The Lien values of a force: {lien, radius, zone, crafting, running, regen, shield}.
  duo_link = function(force)
    if type(force) == "string" or type(force) == "number" then force = game.forces[force] end
    return duo_state.link(force)
  end,
  --- True if the building has its role zone bonus now.
  duo_zone_boosted = function(entity) return zones.boosted(entity) end,
  --- Casts an ability ("forge", "atelier", "beacon", "sprint") for a player or
  --- test actor; opts.place = true places the beacon. True if cast.
  duo_cast = function(key, id, opts)
    local actor = duo_state.actor(key)
    if not actor then return false end
    return (powers.cast_actor(actor, id, opts))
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
  --- Maglev: one round of charging from every charging post now.
  maglev_charge = maglev.charge,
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
