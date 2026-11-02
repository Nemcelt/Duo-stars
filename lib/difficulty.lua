-- Resolves the difficulty settings into one table of parameters.
-- Usable from the data stage and the control stage (both read startup settings).

local presets = {
  normal  = {cost = 1,   aggression = "low",        kit = "full"},
  hard    = {cost = 1.5, aggression = "high",       kit = "reduced"},
  extreme = {cost = 3,   aggression = "relentless", kit = "minimal"},
}

local difficulty = {}

--- @return {name: string, cost: number, aggression: string, kit: string}
function difficulty.get()
  local startup = settings.startup
  local name = startup["duo-stars-difficulty"].value

  local preset = presets[name]
  if preset then
    return {name = name, cost = preset.cost, aggression = preset.aggression, kit = preset.kit}
  end

  return {
    name = "custom",
    cost = startup["duo-stars-custom-cost"].value,
    aggression = startup["duo-stars-custom-aggression"].value,
    kit = startup["duo-stars-custom-kit"].value,
  }
end

return difficulty
