-- Each satellite's own economy: reached with an empty inventory, left again
-- with a rocket built from what is found there (lib/satellite-economy.lua).

local graphics = require("lib.graphics")

data:extend({{
  type = "item-group",
  name = "duo-stars-satellites",
  order = "e-ds",
  icons = {{icon = graphics.path("planets/starmap-duo-stars-lumen.png"), icon_size = 512}},
}})

require("prototypes.satellite-economy.lumen")

require("lib.satellite-economy").finish()
