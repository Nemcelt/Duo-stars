-- Sounds of the Maglev and its charging post (sound/maglev, made by
-- tools/make-sounds.py). Used by prototypes/maglev.lua; the arc of a train
-- being charged is played by scripts/maglev.lua.
--
-- The game turns the activity of a vehicle into a volume or a speed with
-- (activity - offset) * multiplier, or (offset - activity) * multiplier when
-- inverted. Measured in game: the activity of a locomotive is 1 plus its speed
-- in tiles per tick (that of a wagon, the speed alone).

local maglev = require("lib.maglev")

local sounds = {}

-- The game cuts the working sound of an entity some 40 tiles away, which the
-- train crosses in a quarter of a second at full speed. So a locomotive above
-- `speed` (tiles per tick) also leaves a gust every `step` tiles on its track,
-- heard by whoever stands within `reach` tiles: together they sweep past.
local RUSH = {speed = 1.5, step = 30, reach = 60, volume = 0.2, count = 4}

local function file(name)
  return "__duo-stars__/sound/maglev/" .. name .. ".ogg"
end

local function sound(name, volume, driving, extra)
  local result = {filename = file(name), volume = volume, modifiers = {{type = "driving", volume_multiplier = driving or 1}}}
  for key, value in pairs(extra or {}) do result[key] = value end
  return result
end

-- The motor: `rest` of its volume when standing, all of it above `full` tiles
-- per tick, and `high` times faster at top speed (never slower than the file: a
-- persistent sound cannot be).
local DRIVE = {volume = 0.36, rest = 0.2, full = 1.25, high = 1.55}

--- Soft on purpose, about half as loud as a standard train, with no sound of
--- its own when it leaves or stops (owner's choice). The wagons are silent.
---
--- `persistent` gives all the locomotives one sound between them. With one
--- each, the game lost it by turns at high speed for whoever had stood still a
--- few seconds before going aboard.
function sounds.locomotive(proto)
  local pitch = (DRIVE.high - 1) / maglev.speed
  proto.working_sound = {
    persistent = true,
    main_sounds = {{
      sound = sound("drive", DRIVE.volume),
      match_volume_to_activity = true,
      activity_to_volume_modifiers = {multiplier = 1 / DRIVE.full, offset = 1, minimum = DRIVE.rest, maximum = 1},
      match_speed_to_activity = true,
      activity_to_speed_modifiers = {multiplier = pitch, offset = 1 - 1 / pitch, minimum = 1, maximum = DRIVE.high},
      volume_smoothing_window_size = 45, -- ticks: hides what is left of these gaps
    }},
  }
  local gust = {
    type = "play-sound",
    max_distance = RUSH.reach,
    sound = {
      category = "environment",
      variations = {sound("rush-1", RUSH.volume, 0), sound("rush-2", RUSH.volume, 0), sound("rush-3", RUSH.volume, 0)},
      audible_distance_modifier = 2,
      aggregation = {max_count = RUSH.count, remove = true, count_already_playing = true},
    },
  }
  proto.tie_distance = RUSH.step
  proto.drive_over_tie_trigger_minimal_speed = RUSH.speed
  proto.drive_over_tie_trigger = gust
  proto.drive_over_elevated_tie_trigger = gust
end

function sounds.charger(proto)
  proto.working_sound = {
    sound = sound("charger", 0.5, 1, {audible_distance_modifier = 0.5}),
    max_sounds_per_prototype = 3,
    fade_in_ticks = 10,
    fade_out_ticks = 30,
  }
end

data:extend({{
  type = "sound",
  name = maglev.ARC_SOUND,
  category = "environment",
  variations = {sound("arc-1", 0.5), sound("arc-2", 0.5), sound("arc-3", 0.5)},
  audible_distance_modifier = 0.6,
  aggregation = {max_count = 2, remove = true, count_already_playing = true},
}})

return sounds
