-- One reach for everything a character does by hand (owner's rule, 2026-12-27):
-- building, opening machines, mining ore and dropping items all go as far. The
-- base game mines ore at 2.7 tiles and does the rest at 10. Anything that
-- extends the reach must extend all four by the same amount.

local KEYS = {"build_distance", "reach_distance", "reach_resource_distance", "drop_item_distance"}

for _, character in pairs(data.raw.character) do
  local reach = 0
  for _, key in pairs(KEYS) do reach = math.max(reach, character[key] or 0) end
  for _, key in pairs(KEYS) do character[key] = reach end
end
