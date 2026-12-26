-- New prototypes are created in data.lua so that the recycler mod, which runs
-- its data-updates after us, generates their recycling recipes.
-- Materials come before the tier generator: tier technologies look up which
-- technology unlocks each ingredient.

-- Planet add-ons declare themselves through DuoStars.register_world (docs/ADDONS.md).
require("lib.worlds")
-- Add-ons find Duo Stars' images through DuoStars.graphics.path.
DuoStars.graphics = require("lib.graphics")

require("prototypes.nauvis-resources")
require("prototypes.materials")
require("prototypes.vanilla-recipes")
require("prototypes.satellites")
require("prototypes.survey-probes")
require("prototypes.satellite-economy.init")
require("prototypes.satellite-materials")
require("prototypes.pipes")
require("prototypes.logistics")
require("prototypes.turrets")
require("prototypes.petrochemistry.init")
require("prototypes.trade-parts")
require("prototypes.tiers.generator").generate(require("prototypes.tiers.lines"))
require("prototypes.quality-drain")
require("prototypes.big-mining-drill")
require("prototypes.maglev")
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
