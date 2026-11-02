-- Test-only checks run when tools/test-load.ps1 creates a map. Results are
-- written to script-output/duo-stars-selftest.txt; lines starting with
-- "FAIL" make the test script fail.

local lines = {}
local function report(ok, text) table.insert(lines, (ok and "OK   " or "FAIL ") .. text) end

local function count(surface, names)
  local found = {}
  for _, name in pairs(names) do
    found[name] = surface.count_entities_filtered{name = name}
  end
  return found
end

script.on_init(function()
  local nauvis = game.surfaces.nauvis
  nauvis.request_to_generate_chunks({0, 0}, 16)
  nauvis.force_generate_chunk_requests()

  local resources = {"duo-stars-lead-ore", "duo-stars-tin-ore", "duo-stars-quartz",
    "duo-stars-natural-gas-well", "duo-stars-brine-well"}
  for name, amount in pairs(count(nauvis, resources)) do
    report(amount > 0, "Nauvis has " .. name .. " (" .. amount .. " tiles)")
  end

  -- Every Duo Stars recipe must be reachable through a technology or enabled at start.
  local unlocked = {}
  for _, technology in pairs(prototypes.technology) do
    for _, effect in pairs(technology.effects) do
      if effect.type == "unlock-recipe" then unlocked[effect.recipe] = true end
    end
  end
  local orphans = {}
  for name, recipe in pairs(prototypes.recipe) do
    if string.find(name, "^duo%-stars%-") and not recipe.hidden and not string.find(name, "%-recycling$")
      and not unlocked[name] and not game.forces.player.recipes[name].enabled then
      table.insert(orphans, name)
    end
  end
  report(#orphans == 0, "every Duo Stars recipe is unlockable" .. (#orphans > 0 and (": " .. table.concat(orphans, ", ")) or ""))

  helpers.write_file("duo-stars-selftest.txt", table.concat(lines, "\n") .. "\n", false)
end)
