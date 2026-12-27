-- Missions come more often: 20 to 40 minutes between two instead of 60 to 180.
-- A save that kept the old waits takes the new ones, for its next mission too.
local MINUTE = 60 * 60
local low, high = "duo-stars-missions-wait-min", "duo-stars-missions-wait-max"

if settings.global[low].value == 60 and settings.global[high].value == 180 then
  settings.global[low] = {value = 20}
  settings.global[high] = {value = 40}
  local missions = storage.missions
  if missions and missions.phase == "waiting" and missions.next_tick then
    missions.next_tick = math.min(missions.next_tick, game.tick + 40 * MINUTE)
  end
end
