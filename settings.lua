-- Most Duo Stars settings are startup settings: they are fixed once a game
-- starts, because changing costs or the kit mid-game would break factories.

data:extend({
  {
    type = "string-setting",
    name = "duo-stars-difficulty",
    setting_type = "startup",
    default_value = "normal",
    allowed_values = {"normal", "hard", "extreme", "custom"},
    order = "a"
  },
  {
    type = "int-setting",
    name = "duo-stars-stack-size",
    setting_type = "startup",
    default_value = 2000,
    minimum_value = 0,
    maximum_value = 10000,
    order = "b"
  },

  -- Only read when the difficulty is "custom".
  {
    type = "double-setting",
    name = "duo-stars-custom-cost",
    setting_type = "startup",
    default_value = 1,
    minimum_value = 0.5,
    maximum_value = 5,
    order = "c-a"
  },
  {
    type = "string-setting",
    name = "duo-stars-custom-aggression",
    setting_type = "startup",
    default_value = "low",
    allowed_values = {"low", "medium", "high", "relentless"},
    order = "c-b"
  },
  {
    type = "string-setting",
    name = "duo-stars-custom-kit",
    setting_type = "startup",
    default_value = "full",
    allowed_values = {"full", "reduced", "minimal", "none"},
    order = "c-c"
  },

  -- Missions are map settings: the host can change them during a game, since
  -- they never touch the factory itself.
  {
    type = "bool-setting",
    name = "duo-stars-missions",
    setting_type = "runtime-global",
    default_value = true,
    order = "m-a"
  },
  {
    type = "int-setting",
    name = "duo-stars-missions-wait-min",
    setting_type = "runtime-global",
    default_value = 60,
    minimum_value = 15,
    maximum_value = 600,
    order = "m-b"
  },
  {
    type = "int-setting",
    name = "duo-stars-missions-wait-max",
    setting_type = "runtime-global",
    default_value = 180,
    minimum_value = 15,
    maximum_value = 600,
    order = "m-c"
  },
  {
    type = "int-setting",
    name = "duo-stars-missions-first",
    setting_type = "runtime-global",
    default_value = 60,
    minimum_value = 0,
    maximum_value = 600,
    order = "m-d"
  },
  {
    type = "bool-setting",
    name = "duo-stars-missions-defense",
    setting_type = "runtime-global",
    default_value = false,
    order = "m-e"
  },
  {
    type = "bool-setting",
    name = "duo-stars-missions-boss",
    setting_type = "runtime-global",
    default_value = true,
    order = "m-f"
  },
  -- Enemies: map setting, so it can be turned off during a game.
  {
    type = "bool-setting",
    name = "duo-stars-enemy-quality",
    setting_type = "runtime-global",
    default_value = true,
    order = "e-a"
  },
  -- Automated defense of Nauvis (scripts/defense.lua): attacks that grow with
  -- the base, and Titan raids on isolated outposts.
  {
    type = "bool-setting",
    name = "duo-stars-defense-waves",
    setting_type = "runtime-global",
    default_value = true,
    order = "e-b"
  },
  {
    type = "int-setting",
    name = "duo-stars-defense-wave-minutes",
    setting_type = "runtime-global",
    default_value = 30,
    minimum_value = 5,
    maximum_value = 240,
    order = "e-c"
  },
  {
    type = "double-setting",
    name = "duo-stars-defense-strength",
    setting_type = "runtime-global",
    default_value = 1,
    minimum_value = 0.1,
    maximum_value = 5,
    order = "e-d"
  },
  {
    type = "bool-setting",
    name = "duo-stars-defense-titan-raids",
    setting_type = "runtime-global",
    default_value = true,
    order = "e-e"
  },
  {
    type = "int-setting",
    name = "duo-stars-defense-raid-minutes",
    setting_type = "runtime-global",
    default_value = 60,
    minimum_value = 10,
    maximum_value = 480,
    order = "e-f"
  },
  -- Trains (scripts/train-cargo.lua): wagons show their main cargo.
  {
    type = "bool-setting",
    name = "duo-stars-train-cargo-color",
    setting_type = "runtime-global",
    default_value = true,
    order = "t-a"
  },
  {
    type = "bool-setting",
    name = "duo-stars-train-cargo-icon",
    setting_type = "runtime-global",
    default_value = true,
    order = "t-b"
  },

  -- Per player: a splitter placed over a belt takes the belt's direction.
  {
    type = "bool-setting",
    name = "duo-stars-splitter-follows-belt",
    setting_type = "runtime-per-user",
    default_value = true,
    order = "u-a"
  }
})
