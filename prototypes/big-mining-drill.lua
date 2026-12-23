-- Big mining drill: config.big_mining_drill. Before its look (prototypes/looks),
-- which keeps the pace of its moving parts: they speed up less than the work,
-- as in prototypes/tiers/lines.lua, or they would only blur.
local balance = require("prototypes.tiers.config").big_mining_drill

local drill = data.raw["mining-drill"]["big-mining-drill"]
if drill then
  local set = drill.graphics_set
  if set then set.animation_progress = (set.animation_progress or 1) * (drill.mining_speed / balance.speed) ^ 0.5 end
  drill.mining_speed = balance.speed
  drill.energy_usage = balance.power
end
