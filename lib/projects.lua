-- Nauvis projects (docs/NAUVIS.md, part D): the balance table, read by the
-- data stage (prototypes/projects.lua) and the control stage
-- (scripts/projects.lua).
--
-- A project is a 7x7 building placed once, on Nauvis only, fed by stages like
-- a rocket silo. Each stage is a large permanent order: `crafts` times its
-- recipe (`time` seconds at speed 1, `ingredients`), with no timer. When the
-- last stage is done, the bonus research is completed by the script: its
-- effects work for the whole force, on every planet.
--   unlock    the research that unlocks the building (and shows its stages)
--   building  what the building itself costs (the empty site)
--   bonus     effects of the bonus research; "nothing" lines describe what
--             a script does (scripts/projects.lua, scripts/defense.lua,
--             scripts/duo)

local maglev = require("lib.maglev")

local projects = {}

local RED, GREEN, BLUE, SPACE = "automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack"

projects.ORDER = {"rail-network", "planetary-rampart", "orbital-springboard", "computing-center", "duo-lighthouse"}

projects.LIST = {
  -- Act II: the Maglev train (lib/maglev.lua), three times faster than a standard one.
  ["rail-network"] = {
    unlock = {prerequisites = {"automated-rail-transportation", "concrete", "duo-stars-tier-3-components"},
      packs = {RED, GREEN, BLUE}, count = 300, time = 30},
    building = {{"concrete", 200}, {"steel-plate", 100}, {"advanced-circuit", 20}, {"rail", 50}},
    stages = {
      {crafts = 20, time = 30, ingredients = {{"concrete", 50}, {"steel-plate", 10}}},                    -- ballast
      {crafts = 20, time = 30, ingredients = {{"rail", 25}, {"steel-plate", 5}}},                          -- tracks
      {crafts = 20, time = 30, ingredients = {{"rail-signal", 10}, {"rail-chain-signal", 5}, {"advanced-circuit", 5}}},
      {crafts = 10, time = 60, ingredients = {{"locomotive", 1}, {"cargo-wagon", 2}, {"duo-stars-bearing-3", 4}}},
    },
    bonus = {
      {type = "unlock-recipe", recipe = maglev.LOCOMOTIVE},
      {type = "unlock-recipe", recipe = maglev.CARGO_WAGON},
      {type = "unlock-recipe", recipe = maglev.FLUID_WAGON},
      {type = "unlock-recipe", recipe = maglev.CHARGER},
      {type = "unlock-recipe", recipe = maglev.EMPTY_BATTERY},
      {type = "unlock-recipe", recipe = maglev.CHARGE_RECIPE},
    },
  },

  -- Act II, before leaving: walls and turrets repair themselves, artillery
  -- reaches further, and an alert when Nauvis is attacked while nobody is there.
  ["planetary-rampart"] = {
    unlock = {prerequisites = {"gate", "laser-turret", "duo-stars-repair-turret", "duo-stars-tier-3-components"},
      packs = {RED, GREEN, "military-science-pack", BLUE}, count = 400, time = 30},
    building = {{"stone-wall", 100}, {"concrete", 100}, {"steel-plate", 100}, {"advanced-circuit", 20}},
    stages = {
      {crafts = 20, time = 30, ingredients = {{"stone-wall", 40}, {"concrete", 20}}},                     -- walls
      {crafts = 20, time = 30, ingredients = {{"gate", 5}, {"gun-turret", 4}, {"duo-stars-sight-3", 1}}},  -- towers
      {crafts = 20, time = 30, ingredients = {{"laser-turret", 3}, {"duo-stars-sight-3", 2}}},             -- turrets, keep
      {crafts = 10, time = 60, ingredients = {{"radar", 4}, {"repair-pack", 50}, {"processing-unit", 10}}}, -- spire
    },
    bonus = {
      {type = "artillery-range", modifier = 0.3},
      {type = "nothing", effect_description = {"duo-stars-effect.project-self-repair"}},
      {type = "nothing", effect_description = {"duo-stars-effect.project-alert"}},
    },
  },

  -- Act II bis, while the other player is on Lumen: cheaper Nauvis rockets, a
  -- second cargo landing pad on every planet (the game allows one).
  ["orbital-springboard"] = {
    unlock = {prerequisites = {"duo-stars-lumen-discovery", "rocket-silo"},
      packs = {RED, GREEN, BLUE, SPACE}, count = 500, time = 60},
    building = {{"refined-concrete", 200}, {"steel-plate", 200}, {"processing-unit", 20}, {"low-density-structure", 20}},
    stages = {
      {crafts = 20, time = 30, ingredients = {{"refined-concrete", 50}, {"steel-plate", 20}}},            -- pad
      {crafts = 20, time = 30, ingredients = {{"low-density-structure", 10}, {"duo-stars-valve-block-3", 2}}}, -- tower
      {crafts = 20, time = 30, ingredients = {{"rocket-fuel", 20}, {"duo-stars-pvc", 10}}},                -- fuel
      {crafts = 10, time = 60, ingredients = {{"processing-unit", 20}, {"duo-stars-stator-3", 4}, {"radar", 2}}}, -- rocket
    },
    bonus = {
      {type = "change-recipe-productivity", recipe = "rocket-part", change = 0.5},
      {type = "cargo-landing-pad-count", modifier = 1},
    },
  },

  -- Act IV, after the three inner satellites: more productive research, and
  -- beacons that transmit more (the engine multiplies their efficiency, that of
  -- the hidden beacons of the role zones and the Forge included).
  ["computing-center"] = {
    unlock = {prerequisites = {"duo-stars-cendre-survey", "duo-stars-ion-survey", "duo-stars-muta-survey",
      "duo-stars-tier-4-components"}, packs = {RED, GREEN, BLUE, SPACE}, count = 1000, time = 60},
    building = {{"refined-concrete", 200}, {"processing-unit", 50}, {"duo-stars-titanium-plate", 50}, {"lab", 4}},
    stages = {
      {crafts = 20, time = 30, ingredients = {{"refined-concrete", 40}, {"duo-stars-titanium-plate", 10}}}, -- hall
      {crafts = 20, time = 30, ingredients = {{"processing-unit", 10}, {"duo-stars-gold-wire", 20}, {"duo-stars-silver-paste", 4}}},
      {crafts = 20, time = 30, ingredients = {{"duo-stars-valve-block-4", 2}, {"duo-stars-titanium-pipe", 10}}}, -- cooling
      {crafts = 10, time = 60, ingredients = {{"lab", 2}, {"duo-stars-board-4", 2}, {"processing-unit", 20}}}, -- roof
    },
    bonus = {
      {type = "laboratory-productivity", modifier = 0.2},
      {type = "beacon-distribution", modifier = 0.25},
    },
  },

  -- Act V, after Givre: faster abilities, the Duo aura between two planets.
  ["duo-lighthouse"] = {
    unlock = {prerequisites = {"duo-stars-givre-survey", "duo-stars-goldanium", "duo-stars-duo-alloy", "duo-stars-link-3"},
      packs = {RED, GREEN, BLUE, SPACE}, count = 1500, time = 60},
    building = {{"refined-concrete", 200}, {"duo-stars-titacier", 50}, {"processing-unit", 50}},
    stages = {
      {crafts = 20, time = 30, ingredients = {{"refined-concrete", 50}, {"duo-stars-titacier", 10}}},     -- plinth
      {crafts = 20, time = 30, ingredients = {{"duo-stars-argenfer", 10}, {"steel-plate", 20}}},          -- lower tower
      {crafts = 20, time = 30, ingredients = {{"duo-stars-goldanium", 5}, {"duo-stars-cryolithe", 5}}},   -- upper tower
      {crafts = 10, time = 60, ingredients = {{"duo-stars-cryonite-lens", 10}, {"duo-stars-duo-alloy", 5}, {"processing-unit", 20}}},
    },
    bonus = {
      {type = "nothing", effect_description = {"duo-stars-effect.project-power-cooldown"}},
      {type = "nothing", effect_description = {"duo-stars-effect.project-duo-aura"}},
    },
  },
}

-- Phare du duo (scripts/duo): ability cooldowns divided by `cooldown_divisor`;
-- the aura also works between two planets (aura.between).
projects.LIGHTHOUSE = {cooldown_divisor = 2}

-- Rampart (scripts/projects.lua): walls, gates and turrets of the force heal
-- this share of their health per second, `delay` seconds after their last
-- hit; the alert repeats at most every `alert_seconds`.
projects.RAMPART = {heal_share = 0.02, delay = 5, alert_seconds = 60,
  types = {"wall", "gate", "ammo-turret", "electric-turret", "fluid-turret", "artillery-turret"}}

function projects.entity(name) return "duo-stars-" .. name end
function projects.unlock(name) return "duo-stars-" .. name end
function projects.bonus(name) return "duo-stars-" .. name .. "-bonus" end
function projects.stage_recipe(name, stage) return "duo-stars-" .. name .. "-stage-" .. stage end
function projects.category(name) return "duo-stars-" .. name end
projects.WORK = "duo-stars-project-work"

--- The project a building name belongs to, or nil.
function projects.of_entity(entity_name)
  local name = string.match(entity_name or "", "^duo%-stars%-(.+)$")
  return name and projects.LIST[name] and name or nil
end

return projects
