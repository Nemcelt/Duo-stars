-- The arteries of Muta: pieces that each cross a cell of 8 tiles from side to
-- side. Shared by prototypes/satellite-economy/muta-ground.lua and scripts/arteries.lua.

local arteries = {}

arteries.CELL = 8
-- Straight on, or round a corner: the two sides each piece joins.
arteries.KINDS = {"h", "v", "ne", "nw", "se", "sw"}

--- forward: the blood runs the way the pictures do.
function arteries.name(kind, forward)
  return "duo-stars-artery-" .. kind .. (forward and "" or "-back")
end

return arteries
