-- Enemy aggression levels, shared by the data stage (attack thresholds,
-- demolisher health, titans) and the control stage (evolution, expansion,
-- group size).

local difficulty = require("lib.difficulty")

local levels = {
  -- join: pollution per attacker; storm: Fulgora lightning frequency
  -- titan: evolution where titans start to spawn, and their spawn weight at
  -- evolution 1 (vanilla units weigh 0.8 there in total, so 0.09 is ~10 %)
  low        = {join = 1.0,  evolution = 1.0,  expansion = 1.0, group = 1.0,  health = 1.0,  storm = 1.0,
                titan = {start = 0.95, weight = 0.09}},
  medium     = {join = 0.75, evolution = 1.25, expansion = 1.5, group = 1.25, health = 1.15, storm = 1.5,
                titan = {start = 0.92, weight = 0.14}},
  high       = {join = 0.5,  evolution = 1.5,  expansion = 2.0, group = 1.5,  health = 1.3,  storm = 2.0,
                titan = {start = 0.9,  weight = 0.2}},
  relentless = {join = 0.3,  evolution = 2.0,  expansion = 3.0, group = 2.0,  health = 1.6,  storm = 3.0,
                titan = {start = 0.85, weight = 0.43}},
}

local aggression = {}

function aggression.get()
  return levels[difficulty.get().aggression] or levels.low
end

return aggression
