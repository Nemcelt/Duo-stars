-- Parses and scales Factorio energy strings such as "150kW" or "5MJ".

local energy = {}

local prefixes = {[""] = 1, k = 1e3, K = 1e3, M = 1e6, G = 1e9, T = 1e12, P = 1e15}

--- @return number value, string unit  ("W" or "J")
function energy.parse(text)
  local number, prefix, unit = string.match(text, "^([%d%.]+)%s*([kKMGTP]?)([WJ])$")
  if not number then error("Duo Stars: cannot parse energy '" .. tostring(text) .. "'") end
  return tonumber(number) * prefixes[prefix], unit
end

function energy.format(value, unit)
  if value >= 1e9 then return string.format("%.4gG%s", value / 1e9, unit) end
  if value >= 1e6 then return string.format("%.4gM%s", value / 1e6, unit) end
  if value >= 1e3 then return string.format("%.4gk%s", value / 1e3, unit) end
  return string.format("%.4g%s", value, unit)
end

--- Multiplies an energy string; returns nil unchanged.
function energy.scale(text, factor)
  if not text then return nil end
  local value, unit = energy.parse(text)
  return energy.format(value * factor, unit)
end

return energy
