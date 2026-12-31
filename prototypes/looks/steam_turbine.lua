-- Steam turbine (tools/models/families/steam_turbine.py): vertical (north)
-- and horizontal (east); the fan and the blades turn, the steam leaves by the
-- mouths of the two stacks.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

-- Thin white puffs, gone before they hide the fan behind the stacks: the base
-- game's turbine smoke covered the whole machine.
local STEAM = "duo-stars-turbine-steam"

local function steam()
  if data.raw["trivial-smoke"][STEAM] then return end
  local smoke = table.deepcopy(data.raw["trivial-smoke"]["turbine-smoke"])
  smoke.name = STEAM
  smoke.color = {r = 0.6, g = 0.6, b = 0.6, a = 0.35}
  smoke.start_scale, smoke.end_scale = 0.22, 0.6
  smoke.duration, smoke.spread_duration = 55, 50
  smoke.fade_in_duration, smoke.fade_away_duration = 1, 40
  data:extend({smoke})
end

return {
  line = "steam-turbine",
  apply = function(proto, tier, sheet, key)
    local pictures = {}
    for _, d in ipairs({"north", "east"}) do
      local frames = sheet.parts["fans-" .. d].frame_count
      pictures[d] = {animation = {layers = {
        power.still(key, tier, sheet, "body-" .. d, nil, frames),
        power.still(key, tier, sheet, "shadow-" .. d, "shadow", frames),
        looks.part(key, tier, sheet, "fans-" .. d),
        power.still(key, tier, sheet, "lights-" .. d, "glow", frames),
      }}}
    end
    proto.pictures = pictures  -- no frozen patches: the base game's would not fit
    if proto.fluid_box then proto.fluid_box.pipe_covers_frozen = nil end
    local puff = proto.smoke and proto.smoke[1]
    if puff then
      steam()
      proto.smoke = {}
      for i = 1, 2 do
        local smoke = table.deepcopy(puff)
        smoke.name, smoke.starting_vertical_speed, smoke.frequency = STEAM, 0.035, 8 / 32
        for d, opposite in pairs({north = "south", east = "west"}) do
          local mouth = sheet.points[d]["vent-" .. i]
          local vent = {mouth[1], mouth[2] + 0.35}  -- a puff only shows once it has risen that much
          smoke[d .. "_position"], smoke[opposite .. "_position"] = vent, vent
        end
        proto.smoke[i] = smoke
      end
    end
  end,
}
