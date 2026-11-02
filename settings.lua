-- All Duo Stars settings are startup settings: they are fixed once a game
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
  }
})
