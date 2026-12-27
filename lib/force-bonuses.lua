-- Bonuses that scripts add to a force (reach, lab speed...) live in the same
-- fields as those of the research. When mods change, the game computes these
-- fields again from the research alone and raises no event: a module keeps the
-- values it saw last, and finds in on_configuration_changed what was wiped.
-- (LuaForce.reset_technology_effects wipes them too, but raises an event.)

local force_bonuses = {}

local EPSILON = 1e-6

--- Notes the current values in `seen` (a table kept in storage).
function force_bonuses.remember(seen, force, fields)
  for _, field in pairs(fields) do seen[field] = force[field] end
end

--- True when the field lost something since it was last seen.
function force_bonuses.wiped(seen, force, field)
  return seen[field] ~= nil and force[field] < seen[field] - EPSILON
end

return force_bonuses
