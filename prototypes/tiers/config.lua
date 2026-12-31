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

-- Generic parts of tier N (on top of one tier N-1 building), {item, amount}.
-- Amounts are per "small" building; medium and large multiply them, rounded
-- up (0.75: 1 for small, 3 for medium, 8 for large). A line without a trade
-- (labs, roboports, equipment) takes both, or the one its
-- `generic` field names (robots: the frame).
config.materials = {}
for tier = 2, config.max_tier do
  config.materials[tier] = {
    frame = {"duo-stars-frame-" .. tier, 0.75},
    board = {"duo-stars-board-" .. tier, 1},
  }
end

-- A line with a `trade` (prototypes/tiers/lines.lua, prototypes/trade-parts.lua)
-- takes the part of its trade, scaled by size class like the materials, and a
-- single generic part: the frame for what moves, flows or heats, the board for
-- what is electric or aims. Its small buildings (inserters, poles, pumps, heat
-- pipes), laid by the hundred, take the trade part alone.
local function trade(prefix, amount)
  local by_tier = {}
  for tier = 2, 6 do by_tier[tier] = {prefix .. "-" .. tier, amount} end
  return by_tier
end
config.trade_parts = {
  mechanics = trade("duo-stars-bearing", 2),
  fluids    = trade("duo-stars-valve-block", 2),
  electric  = trade("duo-stars-stator", 2),
  heat      = trade("duo-stars-refractory", 2),
  defense   = trade("duo-stars-sight", 2),
}
config.trade_generic = {
  mechanics = "frame", fluids = "frame", heat = "frame",
  electric = "board", defense = "board",
}

-- Belts are laid by the thousand: no frame nor board, only the metals of their
-- tier. Tiers 2 to 4 are vanilla recipes (prototypes/logistics.lua); these are
-- the generated tiers, for one building each. Loaders follow at about half of
-- the splitter of their tier.
config.belt_materials = {
  ["transport-belt"] = {
    [5] = {{"duo-stars-argenfer", 5}, {"duo-stars-mutanium-rod", 4}},
    [6] = {{"duo-stars-cryolithe", 3}},
  },
  ["underground-belt"] = {
    [5] = {{"duo-stars-argenfer", 15}, {"duo-stars-mutanium-rod", 12}},
    [6] = {{"duo-stars-cryolithe", 10}},
  },
  splitter = {
    [5] = {{"duo-stars-argenfer", 15}, {"duo-stars-mutanium-rod", 12}, {"processing-unit", 2}},
    [6] = {{"duo-stars-cryolithe", 10}, {"processing-unit", 2}},
  },
  loader = {
    [1] = {{"transport-belt", 4}, {"iron-gear-wheel", 4}},
    [2] = {{"duo-stars-bronze-gear-wheel", 5}, {"electronic-circuit", 5}},
    [3] = {{"steel-plate", 3}, {"advanced-circuit", 5}},
    [4] = {{"duo-stars-titanium-gear-wheel", 3}, {"duo-stars-titacier", 3}, {"processing-unit", 1}},
    [5] = {{"duo-stars-argenfer", 8}, {"duo-stars-mutanium-rod", 6}, {"processing-unit", 1}},
    [6] = {{"duo-stars-cryolithe", 5}, {"processing-unit", 1}},
  },
}

-- Lamps (prototypes/lamps.lua), in the order of their research; the base
-- game's small lamp (size 40, 5 kW) comes first.
--   size: of the light, as in the base game; energy: while lit;
--   research: the science it takes, the science pack that opens it last.
config.lamps = {
  {name = "duo-stars-large-lamp", size = 80, energy = "20kW", health = 150,
    ingredients = {{"small-lamp", 2}, {"duo-stars-glass", 2}, {"iron-plate", 4}},
    research = {count = 50, time = 15, packs = {"automation-science-pack", "logistic-science-pack"}}},
  {name = "duo-stars-street-lamp", size = 160, energy = "60kW", health = 200,
    ingredients = {{"duo-stars-large-lamp", 2}, {"steel-plate", 5}, {"advanced-circuit", 1}, {"stone-brick", 5}},
    research = {count = 100, time = 30, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack"}}},
}

-- Walls and gates, tiers 2 to 6 (tier 1 stays the base game's): concrete instead of the
-- frame, board and trade part, as walls are laid by the hundred.
--   materials: added to one wall (or gate) of the tier below; from tier 4, the alloy of
--     the tier on top of refined concrete.
--   resistances: {decrease, percent} by damage type; the types not listed keep
--     the base game's values. The tooltip shows them with the gain on the tier
--     below (prototypes/wall-tooltips.lua).
config.wall = {
  materials = {
    [2] = {{"concrete", 5}},
    [3] = {{"refined-concrete", 3}},
    [4] = {{"refined-concrete", 3}, {"duo-stars-titacier", 1}},
    [5] = {{"refined-concrete", 3}, {"duo-stars-argenfer", 1}},
    [6] = {{"refined-concrete", 3}, {"duo-stars-cryolithe", 1}},
  },
  health = {[2] = 500, [3] = 700, [4] = 900, [5] = 1100, [6] = 1300},
  resistances = {
    [2] = {physical = {6, 30}, explosion = {10, 40}, acid = {0, 82}},
    [3] = {physical = {10, 40}, explosion = {15, 50}, acid = {0, 85}},
    [4] = {physical = {15, 50}, explosion = {20, 60}, acid = {0, 88}},
    [5] = {physical = {20, 60}, explosion = {25, 70}, acid = {0, 91}},
    [6] = {physical = {30, 70}, explosion = {30, 80}, acid = {0, 95}},
  },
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
config.groups = {"logistics", "steam-power", "green-power", "nuclear-power",
  "oil-processing", "fluid-handling", "gas-processing", "petrochemistry", "artillery"}

-- Deep deposits (lib/resources.lua, docs/NAUVIS.md part D): from this tier,
-- the lines below also mine these resource categories, once the Deep mining
-- research is done (prototypes/deep-mining.lua, scripts/deep-mining.lua): with
-- the yellow and space sciences (owner's choice). Read in the control stage too:
-- plain data only.
config.deep_mining = {
  min_tier = 3,
  technology = "duo-stars-deep-mining",
  research = {count = 500, time = 30, packs = {"automation-science-pack", "logistic-science-pack",
    "chemical-science-pack", "utility-science-pack", "space-science-pack"}},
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

-- Ore washing yield (prototypes/petrochemistry/init.lua): each level adds
-- `bonus` to the concentrate of the four washing recipes. With the five levels
-- one ore gives 2.25 plates instead of 1.5, as much as a foundry without
-- modules (owner's choice).
config.ore_washing_yield = {
  {bonus = 0.1, count = 200, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack"}},
  {bonus = 0.1, count = 400, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack"}},
  {bonus = 0.1, count = 600, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "space-science-pack"}},
  {bonus = 0.1, count = 800, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "space-science-pack"}},
  {bonus = 0.1, count = 1000, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "space-science-pack", "production-science-pack"}},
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
  -- (the equipment researches of old saves are renamed by migrations/0.20.6.json)
  legacy_technologies = {
    ["heavy-armor"] = 1, ["modular-armor"] = 2, ["power-armor"] = 3, ["power-armor-mk2"] = 4,
    ["mech-armor"] = 5, ["duo-stars-tier-5-exoskeleton-equipment"] = 5,
    ["duo-stars-tier-6-exoskeleton-equipment"] = 6,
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
    roboport = {radius = 3, charging = 3, robots = 1.5},  -- Swift robots (owner's choice, 2026-12-30)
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

-- Energy of construction and logistic robots, by tier, times the base robot:
-- size of the battery, and energy spent to fly. Tier 6 hardly ever charges
-- (owner's request, 2026-12-29). A robot goes back in without charging above
-- 95 % of its battery. The researches of robot speed also enlarge it
-- (prototypes/robot-battery.lua).
config.robots = {
  battery = {1, 2, 4, 6, 8, 10},
  usage   = {1, 0.7, 0.45, 0.25, 0.1, 0.02},
}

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

-- Fluid held by a storage tank, by tier: 25,000 more each time (owner's
-- choice, 2026-12-26; doubling at each tier was refused).
config.storage_tank = {25000, 50000, 75000, 100000, 125000, 150000}

-- Fluid in a barrel, for every fluid (prototypes/barrels.lua; base game: 50).
-- A full barrel still weighs 10 kg: 50,000 of fluid per rocket (owner's choice,
-- 2026-12-26; 100 kg was refused).
config.barrel_fluid = 500

-- Electric poles, by tier. wire: reach in tiles (64 is the most the game
-- allows); area: side of the powered square. The wire of a pole always spans
-- its square, so a grid of them leaves no gap.
config.poles = {
  ["medium-electric-pole"] = {wire = {9, 12, 15, 18, 21, 24}, area = {7, 9, 11, 13, 15, 17}},
  ["big-electric-pole"] = {wire = {32, 40, 46, 52, 58, 64}, area = {4, 6, 8, 10, 12, 14}},
  substation = {wire = {18, 24, 30, 36, 42, 48}, area = {18, 24, 30, 36, 42, 48}},
}

-- Accumulators, by tier: stored energy, and power in and out. The flow grows
-- with the storage (100 s at full power), or a night would never empty them.
config.accumulator = {
  capacity = {"40MJ", "60MJ", "90MJ", "120MJ", "160MJ", "200MJ"},
  flow = {"400kW", "600kW", "900kW", "1.2MW", "1.6MW", "2MW"},
}

return config
