-- Enemy aggression levels, shared by the data stage (attack thresholds,
-- demolisher health, titans) and the control stage (evolution, expansion,
-- group size).

local difficulty = require("lib.difficulty")

local levels = {
  -- join: pollution per attacker; storm: Fulgora lightning frequency
  -- titan: evolution where titans start to appear; nests: share of the nests
  -- that are Titan nests at evolution 1 (scripts/titan-nests.lua), measured to
  -- give about as many titans as when they came out of every nest; wave: share
  -- of titans in the attack waves at evolution 1 (scripts/defense.lua)
  -- worm_range: worm range multiplier (Normal can reach big and behemoth
  -- worms with tier 4-5 turrets; Extreme keeps the vanilla ranges)
  -- quality: chance of each enemy quality once the game is far enough
  -- (scripts/enemy-quality.lua scales it down earlier on)
  low        = {join = 1.0,  evolution = 1.0,  expansion = 1.0, group = 1.0,  health = 1.0,  storm = 1.0,  worm_range = 0.8,
                titan = {start = 0.9,  nests = 0.17, wave = 0.1},
                quality = {uncommon = 0.2, rare = 0.05, epic = 0.01, legendary = 0.003}},
  medium     = {join = 0.75, evolution = 1.25, expansion = 1.5, group = 1.25, health = 1.15, storm = 1.5,  worm_range = 0.85,
                titan = {start = 0.88, nests = 0.25, wave = 0.15},
                quality = {uncommon = 0.25, rare = 0.08, epic = 0.02, legendary = 0.005}},
  high       = {join = 0.5,  evolution = 1.5,  expansion = 2.0, group = 1.5,  health = 1.3,  storm = 2.0,  worm_range = 0.9,
                titan = {start = 0.85, nests = 0.33, wave = 0.2},
                quality = {uncommon = 0.3, rare = 0.12, epic = 0.03, legendary = 0.01}},
  relentless = {join = 0.3,  evolution = 2.0,  expansion = 3.0, group = 2.0,  health = 1.6,  storm = 3.0,  worm_range = 1.0,
                titan = {start = 0.8,  nests = 0.55, wave = 0.35},
                quality = {uncommon = 0.35, rare = 0.2, epic = 0.08, legendary = 0.02}},
}

local aggression = {}

function aggression.get()
  return levels[difficulty.get().aggression] or levels.low
end

return aggression
