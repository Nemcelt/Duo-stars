-- The look of the buildings of Cendre, Ion and Muta: their graphics_set. Sprites
-- made by `python tools/moons-art.py`, which knows the same frame sizes: change
-- both together. The light of the work is an additive sheet over a still body:
-- gold that runs, arcs that leap, bubbles that rise. No `effect` on it: it
-- follows the heat of a burner and stays off (see lumen-look.lua).

local graphics = require("lib.graphics")

local moon_looks = {}

local FRAMES, COLUMNS = 16, 4
local SPEED = { -- pictures of the sheet a tick
  ["ash-crucible"] = 0.15, ["ion-coil"] = 0.25, ["mutation-vat"] = 0.15,
}

--- graphics_set of a 3x3 building of a moon; `light` is thrown on the ground.
function moon_looks.graphics_set(name, light)
  local key = string.gsub(name, "^duo%-stars%-", "")
  local function sprite(file, width, height, more)
    local result = {
      filename = graphics.path("entity/" .. key .. "/" .. file .. ".png"), width = width, height = height, scale = 0.5,
    }
    for field, value in pairs(more or {}) do result[field] = value end
    return result
  end
  return {
    animation = {layers = {
      sprite(key .. "-shadow", 320, 256, {shift = {0.5, 0}, draw_as_shadow = true}),
      sprite(key, 256, 256),
    }},
    working_visualisations = {
      {fadeout = true, animation = sprite(key .. "-glow", 320, 320, {
        frame_count = FRAMES, line_length = COLUMNS, animation_speed = SPEED[key], draw_as_glow = true, blend_mode = "additive",
      })},
      {fadeout = true, light = {intensity = 0.6, size = 9, color = light}},
    },
  }
end

--- Pictures of an item that shines on belts, by night too.
function moon_looks.shining(name)
  local function layer(more)
    local result = {filename = graphics.path("icons/" .. name .. ".png"), size = 64, scale = 0.5, mipmap_count = 4}
    for field, value in pairs(more or {}) do result[field] = value end
    return result
  end
  return {layers = {layer(), layer{draw_as_light = true, blend_mode = "additive", tint = {r = 0.35, g = 0.35, b = 0.35, a = 0.35}}}}
end

return moon_looks
