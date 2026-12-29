-- The modules of the invisible beacons (scripts/duo/zones.lua) were renamed, so
-- that the ones inserters had stolen disappear everywhere: the beacons in place
-- take the new ones, the emptied beacons too.
local MODULES = {
  ["duo-stars-zone-beacon"] = "duo-stars-zone-module",
  ["duo-stars-forge-beacon"] = "duo-stars-forge-module",
}

for _, surface in pairs(game.surfaces) do
  for beacon_name, module in pairs(MODULES) do
    for _, beacon in pairs(surface.find_entities_filtered{name = beacon_name}) do
      local modules = beacon.get_module_inventory()
      if modules and modules.is_empty() then modules.insert{name = module} end
    end
  end
end
