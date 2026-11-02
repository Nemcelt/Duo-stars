-- Enemy aggression levels, shared by the data stage (attack thresholds,
-- demolisher health) and the control stage (evolution, expansion, group size).

local difficulty = require("lib.difficulty")

local levels = {
  --            pollution per attacker   evolution  expansion  group size  demolisher health
  low        = {join = 1.0,              evolution = 1.0, expansion = 1.0, group = 1.0, health = 1.0},
  medium     = {join = 0.75,             evolution = 1.25, expansion = 1.5, group = 1.25, health = 1.15},
  high       = {join = 0.5,              evolution = 1.5, expansion = 2.0, group = 1.5, health = 1.3},
  relentless = {join = 0.3,              evolution = 2.0, expansion = 3.0, group = 2.0, health = 1.6},
}

local aggression = {}

function aggression.get()
  return levels[difficulty.get().aggression] or levels.low
end

return aggression
