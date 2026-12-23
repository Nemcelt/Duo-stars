-- Central balance table for building tiers. Rebalancing a tier means changing
-- numbers here, not in the generator.

local config = {}

-- Highest tier generated. Raised as new materials become available.
config.max_tier = 6

-- Size classes scale material amounts and crafting time of tier recipes.
config.size_class = {
  small  = {amount = 1,  time = 0.5},
  medium = {amount = 4,  time = 5},
  large  = {amount = 10, time = 10},
}

-- Materials added to every tier N recipe (on top of one tier N-1 building).
-- Amounts are per "small" building; medium and large multiply them, rounded
-- up (0.75: 1 for small, 3 for medium, 8 for large). The trade part (below)
-- takes a quarter of the frame's place; the board stays whole.
config.materials = {
  [2] = {{"duo-stars-frame-2", 0.75}, {"duo-stars-board-2", 1}},
  [3] = {{"duo-stars-frame-3", 0.75}, {"duo-stars-board-3", 1}},
  [4] = {{"duo-stars-frame-4", 0.75}, {"duo-stars-board-4", 1}},
  [5] = {{"duo-stars-frame-5", 0.75}, {"duo-stars-board-5", 1}},
  [6] = {{"duo-stars-frame-6", 0.75}, {"duo-stars-board-6", 1}},
}

-- Trade part added to every tier N recipe of a line with a `trade`
-- (prototypes/tiers/lines.lua, prototypes/trade-parts.lua), scaled by size
-- class like the materials. Lines without a trade (belts, labs, robots,
-- roboports, equipment) only take the frame and the board.
local function trade(prefix, amount)
  local by_tier = {}
  for tier = 2, 6 do by_tier[tier] = {prefix .. "-" .. tier, amount} end
  return by_tier
end
config.trade_parts = {
  mechanics = trade("duo-stars-bearing", 1),
  fluids    = trade("duo-stars-valve-block", 1),
  electric  = trade("duo-stars-stator", 1),
  heat      = trade("duo-stars-refractory", 1),
  defense   = trade("duo-stars-sight", 1),
}

-- Science for the technology that unlocks tier N. From tier 4, the data of
-- the satellites that tier is made from.
config.science = {
  [1] = {count = 50, time = 10, packs = {"automation-science-pack"}},
  [2] = {count = 100, time = 15, packs = {"automation-science-pack", "logistic-science-pack"}},
  [3] = {count = 250, time = 30, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack"}},
  [4] = {count = 500, time = 30, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "utility-science-pack", "space-science-pack", "duo-stars-lumen-data"}},
  [5] = {count = 750, time = 45, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "utility-science-pack", "space-science-pack",
    "metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack",
    "duo-stars-cendre-data", "duo-stars-ion-data", "duo-stars-muta-data"}},
  [6] = {count = 1000, time = 60, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "utility-science-pack", "space-science-pack",
    "metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack",
    "cryogenic-science-pack", "duo-stars-givre-data"}},
}

-- Vanilla technologies a tier N technology always depends on.
config.prerequisites = {
  [1] = {"logistics"},
  [2] = {"logistic-science-pack"},
  [3] = {"chemical-science-pack"},
  [4] = {"space-science-pack"},
  [5] = {"metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack"},
  [6] = {"cryogenic-science-pack"},
}

-- Technology groups: one technology per group and tier. Each line is its own
-- group (its "group" in lines.lua is its id) except these shared ones.
config.groups = {"logistics", "equipment", "steam-power", "green-power", "nuclear-power",
  "oil-processing", "fluid-handling", "gas-processing", "petrochemistry", "artillery"}

-- Deep deposits (lib/resources.lua, docs/NAUVIS.md part D): from this tier,
-- the lines below also mine these resource categories.
config.deep_mining = {
  min_tier = 3,
  lines = {
    ["electric-mining-drill"] = "duo-stars-deep",
    pumpjack = "duo-stars-deep-fluid",
  },
}

-- Locomotive speed research (prototypes/train-speed.lua, scripts/train-speed.lua):
-- one level per science tier from green science. `bonus` is the top speed each
-- level adds, relative to the vanilla locomotive (+10 % each, +50 % in all);
-- `science` names the config.science entry whose packs and time it costs.
-- Read in the control stage too: plain numbers only.
config.locomotive_speed = {
  {bonus = 0.1, science = 2, count = 200},
  {bonus = 0.1, science = 3, count = 400},
  {bonus = 0.1, science = 4, count = 600},
  {bonus = 0.1, science = 5, count = 800},
  {bonus = 0.1, science = 6, count = 1000},
}

-- Role armor (prototypes/role-armor.lua, scripts/role-armor.lua): each role
-- wears its own armor, never crafted, upgraded for the whole force by the
-- "Role armor" research. Read in the control stage too: plain data only.
--   levels: stats of each level, after the vanilla armors (`base` is the
--     armor copied for sounds and the interim look; grid = {width, height},
--     nil for no grid; resistances = {type = {decrease, percent}}).
--   flavour: what each role adds on top (valkyrie: inventory slots; pilot:
--     resistance percent, capped at 95, and flat physical decrease).
--   research: cost of the technology that brings level N (none for level 1:
--     the armor comes with the role), following the old armor researches.
--   legacy: old armors and the role armor level they become; legacy
--     technologies: old researches and the level a force keeps from them.
local auto, logistic, chemical = "automation-science-pack", "logistic-science-pack", "chemical-science-pack"
local military, utility, space = "military-science-pack", "utility-science-pack", "space-science-pack"
config.role_armor = {
  max_level = 6,
  roles = {"valkyrie", "pilot"},
  levels = {
    {base = "heavy-armor", inventory = 0,
      resistances = {physical = {6, 30}, explosion = {20, 30}, acid = {0, 40}, fire = {0, 30}}},
    {base = "modular-armor", grid = {5, 5}, inventory = 10,
      resistances = {physical = {6, 30}, acid = {0, 50}, explosion = {30, 35}, fire = {0, 40}}},
    {base = "power-armor", grid = {6, 8}, inventory = 20,
      resistances = {physical = {8, 30}, acid = {0, 60}, explosion = {40, 40}, fire = {0, 60}}},
    {base = "power-armor-mk2", grid = {10, 10}, inventory = 30,
      resistances = {physical = {10, 40}, acid = {0, 70}, explosion = {60, 50}, fire = {0, 70}}},
    -- Mech armor (flight) with the grid of the old Duo Stars armor 5, so no old armor shrinks.
    {base = "mech-armor", grid = {12, 14}, inventory = 60, flight = true,
      resistances = {physical = {10, 55}, acid = {0, 75}, explosion = {60, 55}, fire = {10, 75}}},
    {base = "mech-armor", grid = {14, 16}, inventory = 70, flight = true,
      resistances = {physical = {10, 60}, acid = {0, 80}, explosion = {60, 60}, fire = {10, 80}}},
  },
  flavour = {
    valkyrie = {inventory = 10},
    pilot = {resistance_percent = 10, physical_decrease = 2},
  },
  research = {
    [2] = {count = 100, time = 30, packs = {auto, logistic}, prerequisites = {"advanced-circuit", "military"}},
    [3] = {count = 200, time = 30, packs = {auto, logistic, chemical},
      prerequisites = {"electric-engine", "processing-unit"}},
    [4] = {count = 400, time = 30, packs = {auto, logistic, chemical, military, utility},
      prerequisites = {"military-4", "speed-module", "efficiency-module"}},
    [5] = {count = 5000, time = 60, packs = {auto, logistic, chemical, military, utility, space,
      "electromagnetic-science-pack"}, prerequisites = {"electromagnetic-science-pack"}},
    [6] = {count = 6000, time = 60, packs = {auto, logistic, chemical, military, utility, space,
      "metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack",
      "cryogenic-science-pack", "duo-stars-givre-data"}, prerequisites = {"cryogenic-science-pack"}},
  },
  legacy = {
    ["light-armor"] = 1, ["heavy-armor"] = 1, ["modular-armor"] = 2, ["power-armor"] = 3,
    ["power-armor-mk2"] = 4, ["mech-armor"] = 5, ["duo-stars-armor-5"] = 5, ["duo-stars-armor-6"] = 6,
  },
  legacy_technologies = {
    ["heavy-armor"] = 1, ["modular-armor"] = 2, ["power-armor"] = 3, ["power-armor-mk2"] = 4,
    ["mech-armor"] = 5, ["duo-stars-tier-5-equipment"] = 5, ["duo-stars-tier-6-equipment"] = 6,
  },
}

--- Name of a role armor: duo-stars-armor-<role>-<level>.
function config.role_armor_name(role, level)
  return "duo-stars-armor-" .. role .. "-" .. level
end

-- The Duo (docs/DUO.md; scripts/duo, prototypes/duo.lua). Read in the control
-- stage too: plain data only.
--   link: the Duo aura and what it gives, without Lien (1) then Lien 1 to 3
--     (2 to 4). radius: aura reach, zone: role zone radius, in tiles (false:
--     the whole planet); crafting and running: speed bonus; regen: health per
--     second; shield: Duo shield points.
--   link_research: cost of each Lien level.
--   stages: role armour level -> role stage.
--   valkyrie / pilot: the role bonuses (scripts/duo/bonuses.lua, zones.lua).
--   bonuses: the bonus list of each role, in order, for the tooltips
--     (locale duo-stars-bonus.<key>).
--   powers: cooldowns and durations in seconds.
local auto_pack, logistic_pack, chemical_pack, space_pack =
  "automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack"
config.duo = {
  roles = {"valkyrie", "pilot"},
  link = {
    {radius = 20, zone = 24, crafting = 0.15, running = 0.15, regen = 1, shield = 50},
    {radius = 40, zone = 36, crafting = 0.25, running = 0.25, regen = 2, shield = 100},
    {radius = 80, zone = 50, crafting = 0.35, running = 0.35, regen = 3, shield = 200},
    {radius = false, zone = false, crafting = 0.5, running = 0.5, regen = 5, shield = 400},
  },
  link_research = {
    {count = 100, time = 30, packs = {auto_pack}, prerequisites = {"automation-science-pack"}},
    {count = 300, time = 30, packs = {auto_pack, logistic_pack, chemical_pack}, prerequisites = {"chemical-science-pack"}},
    {count = 1000, time = 30, packs = {auto_pack, logistic_pack, chemical_pack, space_pack},
      prerequisites = {"space-science-pack"}},
  },
  shield_recharge = 0.1,   -- share of the Duo shield recharged per second while the aura is on
  remote_research = 0.2,   -- research speed while the two players are on different planets
  stages = {1, 1, 2, 2, 3, 3},
  valkyrie = {
    crafting = 0.3,        -- Nimble hands
    lumberjack = 0.5,      -- Lumberjack: extra wood and stone
    machines = 0.25,       -- Foreman: zone speed of assemblers and furnaces
    labs = 0.25,           -- Researcher: zone speed of labs
    economy = 0.2,         -- Thrift: chance to get a hand craft's ingredients back
  },
  pilot = {
    drills = 0.25,         -- Site manager: zone speed of mining drills
    vehicle_speed = 0.3,   -- Pedal to the metal: car and tank
    roboport = {radius = 1.5, charging = 2, robots = 1.5},  -- Swift robots
    vehicle_damage = 0.4,  -- Armour plating: damage taken by the driven vehicle
    vehicle_repair = 0.01, -- Mechanic: share of health repaired per second
    shields = 0.5,         -- Charged shields
  },
  bonuses = {
    valkyrie = {
      {stage = 1, key = "valkyrie-crafting"}, {stage = 1, key = "valkyrie-lumberjack"},
      {stage = 2, key = "valkyrie-machines"},
      {stage = 3, key = "valkyrie-labs"}, {stage = 3, key = "valkyrie-economy"},
    },
    pilot = {
      {stage = 1, key = "pilot-drills"}, {stage = 1, key = "pilot-ram"},
      {stage = 2, key = "pilot-speed"}, {stage = 2, key = "pilot-robots"},
      {stage = 3, key = "pilot-armor"}, {stage = 3, key = "pilot-mechanic"}, {stage = 3, key = "pilot-shields"},
    },
  },
  powers = {
    forge = {cooldown = 90, duration = 30, radius = 8, speed = 1.0},
    atelier = {cooldown = 180, duration = 30, factor = 10},
    beacon = {cooldown = 120},
    sprint = {cooldown = 60, duration = 10, factor = 3},
  },
}

-- Generic stat multiplier relative to the line's vanilla tier 1.
config.multiplier = {1, 1.5, 2, 2.5, 3, 3.75}

-- Lines that started at half speed in the base game and stayed behind the
-- others: their own speeds, by tier. `power`: energy of each tier, relative to
-- tier 1, about 40 % more each time and always less per item made.
config.fast_lines = {
  ["assembling-machine"] = {1, 1.5, 2.5, 4, 6, 8},
  ["electric-mining-drill"] = {1, 1.5, 2.5, 4, 6, 8},
  ["recycler"] = {0.5, 1, 1.5, 2, 2.75, 3.5},
  -- 24 to 38 furnaces of iron plates per belt of their tier (it grew to 64).
  ["electric-furnace"] = {2, 3, 5, 8, 11, 14},
  power = {1, 1.4, 2, 2.8, 3.8, 4.8},
}

-- Big mining drill of Vulcanus, without tiers: as fast as the tier 6 electric
-- drill (base game: 2.5 and 300 kW, slower than our tier 4). The only one that
-- mines tungsten.
config.big_mining_drill = {speed = 8, power = "600kW"}

-- Machines made on the satellites (Prism, ash crucible...), without tiers:
-- they never leave their satellite (lib/satellite-economy.lua).
config.satellite_machine = {speed = 2, power = "300kW"}

-- Share of the ore a mining drill takes from the deposit, by quality (base
-- game: 0.83, 0.67, 0.5, 0.17). Only quality spares deposits, never the tier
-- (owner's choice, 2026-12-22).
config.quality_drain = {uncommon = 0.75, rare = 0.55, epic = 0.35, legendary = 0.1}

-- Accumulators, by tier: stored energy, and power in and out. The flow grows
-- with the storage (100 s at full power), or a night would never empty them.
config.accumulator = {
  capacity = {"40MJ", "60MJ", "90MJ", "120MJ", "160MJ", "200MJ"},
  flow = {"400kW", "600kW", "900kW", "1.2MW", "1.6MW", "2MW"},
}

return config
