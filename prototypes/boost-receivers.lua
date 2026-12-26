-- The base game's first machines (assembling machine 1, stone and steel
-- furnaces) ignore every beacon. The Forge and the role zones are invisible
-- beacons (prototypes/duo.lua), so they did nothing on an early factory.
-- These machines now accept them, and only them: their module category keeps
-- the players' own beacons without effect, as in the base game. Machines that
-- take no speed effect at all (Nauvis projects, Maglev charger) stay as they are.
for _, type_name in pairs({"assembling-machine", "furnace"}) do
  for _, machine in pairs(data.raw[type_name] or {}) do
    local receiver = machine.effect_receiver
    if receiver and receiver.uses_beacon_effects == false then
      local effects = machine.allowed_effects
      if type(effects) == "string" then effects = {effects} end
      for _, effect in pairs(effects or {}) do
        if effect == "speed" then
          receiver.uses_beacon_effects = true
          machine.allowed_module_categories = {"duo-stars-boost"}
          break
        end
      end
    end
  end
end
