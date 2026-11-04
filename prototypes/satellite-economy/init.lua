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
require("prototypes.satellite-economy.cendre")
require("prototypes.satellite-economy.ion")
require("prototypes.satellite-economy.muta")
require("prototypes.satellite-economy.givre")
require("prototypes.satellite-economy.tips")

require("lib.satellite-economy").finish()
