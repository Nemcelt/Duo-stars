-- Enemy aggression, control side: set once when the game starts, on top of
-- the map settings chosen in the new game screen.

local aggression = require("lib.aggression")

local enemies = {}

function enemies.on_init()
  local level = aggression.get()
  local settings = game.map_settings

  local evolution = settings.enemy_evolution
  evolution.time_factor = evolution.time_factor * level.evolution
  evolution.pollution_factor = evolution.pollution_factor * level.evolution
  evolution.destroy_factor = evolution.destroy_factor * level.evolution

  local expansion = settings.enemy_expansion
  expansion.min_expansion_cooldown = math.max(60, math.floor(expansion.min_expansion_cooldown / level.expansion))
  expansion.max_expansion_cooldown = math.max(expansion.min_expansion_cooldown,
    math.floor(expansion.max_expansion_cooldown / level.expansion))

  local groups = settings.unit_group
  groups.max_unit_group_size = math.floor(groups.max_unit_group_size * level.group)
end

return enemies
