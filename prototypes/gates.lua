-- Gates open fast enough for the Maglev.
--
-- The game opens a gate once the train is within its braking distance, not at
-- a fixed distance. The Maglev brakes so hard that this left only a few
-- ticks when it departs near a gate or runs at a moderate speed, above all with
-- the Braking force researches; the base gate takes 15 to open, and was rammed.
-- At top speed there was always time. Every gate follows, other mods' too.

local maglev = require("lib.maglev")

for _, gate in pairs(data.raw.gate) do
  gate.opening_speed = math.max(gate.opening_speed, 1 / maglev.gate_ticks)
end
