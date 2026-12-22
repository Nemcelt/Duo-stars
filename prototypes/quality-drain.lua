-- Better mining drills spare the deposits: config.quality_drain, the share of
-- the ore each quality takes. Applies to every mining drill.
local config = require("prototypes.tiers.config")

for name, share in pairs(config.quality_drain) do
  local quality = data.raw.quality[name]
  if quality then quality.mining_drill_resource_drain_multiplier = share end
end
