-- Runs last in the data stage, so it also catches items, recipes and
-- technologies added by other mods.

-- Planet add-ons first, so their keys are scaled by the difficulty like the rest.
require("lib.worlds").apply_all()
require("prototypes.tiers.sync")
require("prototypes.turret-research")
-- Armor only comes from the role: vanilla armor recipes and researches retire.
-- Role armour looks (prototypes/looks/character.lua) first: finalize() only
-- gives the vanilla looks to role armours that no animation set lists.
require("prototypes.looks.character").apply()
require("prototypes.role-armor").finalize()
require("lib.satellite").add_packs_to_labs()
-- No research shows as ready before its packs.
require("lib.recipes").require_packs()
require("prototypes.stack-size")
require("prototypes.reach")
-- Locomotives get the top speed of the last Locomotive speed level (scripts/train-speed.lua caps it).
require("prototypes.train-speed").raise_top_speeds()
-- Gates open before the Maglev reaches them.
require("prototypes.gates")
require("prototypes.enemies")
require("prototypes.boss-collision")
require("prototypes.barrels")
-- Researches of robot speed also enlarge the battery.
require("prototypes.robot-battery")
require("prototypes.costs")
-- Pipe covers of every fluid building take the remodelled pipe (prototypes/looks/pipe.lua).
require("prototypes.looks.pipe").replace_covers()
-- And every building a socket at pipe size, up to the tile edge.
require("prototypes.looks.pipe").add_sockets()
require("prototypes.looks.pipe").lift_arrows()
-- Early machines accept the Forge and the role zones, add-on machines included.
require("prototypes.boost-receivers")
-- Walls show their health and resistances, and what each tier adds.
require("prototypes.wall-tooltips")
-- Crafting-menu rows of the modules (prototypes/menu-rows.lua).
require("prototypes.menu-rows")
