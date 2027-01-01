-- New prototypes are created in data.lua so that the recycler mod, which runs
-- its data-updates after us, generates their recycling recipes.
-- Materials come before the tier generator: tier technologies look up which
-- technology unlocks each ingredient.

-- Planet add-ons declare themselves through DuoStars.register_world (docs/ADDONS.md).
require("lib.worlds")
-- Add-ons find Duo Stars' images through DuoStars.graphics.path.
DuoStars.graphics = require("lib.graphics")
-- Add-ons make lines of tiers like Duo Stars' own (prototypes/tiers/lines.lua),
-- with DuoStars.generate_tiers(lines) in their data.lua.
DuoStars.tier_stats = require("prototypes.tiers.stats")
DuoStars.added_lines = {}
-- Required here: a require run from an add-on would search the add-on.
local generator = require("prototypes.tiers.generator")
function DuoStars.generate_tiers(lines)
  for _, line in pairs(lines) do table.insert(DuoStars.added_lines, line) end
  return generator.generate(lines)
end

require("prototypes.nauvis-resources")
require("prototypes.materials")
require("prototypes.vanilla-recipes")
require("prototypes.satellites")
require("prototypes.survey-probes")
require("prototypes.satellite-economy.init")
require("prototypes.titanium")
require("prototypes.gold")
require("prototypes.silver")
require("prototypes.mutanium")
require("prototypes.cryonite")
require("prototypes.satellite-materials")
require("prototypes.pipes")
require("prototypes.logistics")
require("prototypes.turrets")
require("prototypes.petrochemistry.init")
require("prototypes.trade-parts")
require("prototypes.tiers.generator").generate(require("prototypes.tiers.lines"))
require("prototypes.deep-mining")
require("prototypes.quality-drain")
require("prototypes.big-mining-drill")
require("prototypes.maglev")
require("prototypes.lamps")
require("prototypes.looks.init").apply_singles()
require("prototypes.roles")
-- Role armors: vanilla armor icons and looks until the art gives them their own.
require("prototypes.role-armor").create()
require("prototypes.abilities")
require("prototypes.duo")
require("prototypes.duo-tips")
require("prototypes.infinite")
require("prototypes.rocket-cost")
require("prototypes.train-speed").technologies()
require("prototypes.missions")
require("prototypes.projects")
require("prototypes.binary-turret")
require("prototypes.titans")
require("prototypes.boss")
require("prototypes.looks.init").apply_technologies()
