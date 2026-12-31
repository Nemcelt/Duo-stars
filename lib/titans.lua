-- Names shared by the data stage (prototypes/titans.lua) and the control stage
-- (scripts/titan-nests.lua, scripts/defense.lua).

local titans = {}

titans.UNITS = {"duo-stars-titan-biter", "duo-stars-titan-spitter"}

--- The Titan nest each nest of the base game may turn into.
titans.NESTS = {
  ["biter-spawner"] = "duo-stars-titan-biter-nest",
  ["spitter-spawner"] = "duo-stars-titan-spitter-nest",
}

--- True for the name of a Titan nest.
function titans.is_nest(name)
  for _, nest in pairs(titans.NESTS) do
    if nest == name then return true end
  end
  return false
end

--- From 0 when titans appear to 1 at full evolution (`level`: lib/aggression.lua).
function titans.progress(level, evolution)
  local start = level.titan.start
  return math.max(0, math.min(1, (evolution - start) / (1 - start)))
end

return titans
