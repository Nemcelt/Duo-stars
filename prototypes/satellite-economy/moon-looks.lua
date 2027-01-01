-- The look of the buildings of Cendre, Ion, Muta and Givre: their graphics_set,
-- and the pictures of Givre's braziers. Sprites
-- made by `python tools/moons-art.py`, which knows the same frame sizes: change
-- both together. The light of the work is an additive sheet over a still body:
-- gold that runs, arcs that leap, bubbles that rise, flames. No `effect` on it: it
-- follows the heat of a burner and stays off (see lumen-look.lua).

local graphics = require("lib.graphics")

local moon_looks = {}

local FRAMES, COLUMNS = 16, 4
local SPEED = { -- pictures of the sheet a tick
  ["ash-crucible"] = 0.15, ["ember-hearth"] = 0.25, ["spore-burner"] = 0.25, ["ion-coil"] = 0.25, ["ion-dynamo"] = 0.25, ["mutation-vat"] = 0.15, ["cryo-forge"] = 0.2,
  ["methane-brazier"] = 0.3, ["gas-brazier"] = 0.3,
}

local function sprite(key, file, width, height, more)
  local result = {
    filename = graphics.path("entity/" .. key .. "/" .. file .. ".png"), width = width, height = height, scale = 0.5,
  }
  for field, value in pairs(more or {}) do result[field] = value end
  return result
end

local ALIVE = {["mutation-vat"] = true} -- its body moves as its light does: a heart that beats at work

local function still(key)
  if ALIVE[key] then
    return {layers = {
      sprite(key, key .. "-shadow", 320, 256, {shift = {0.5, 0}, draw_as_shadow = true, repeat_count = FRAMES, animation_speed = SPEED[key]}),
      sprite(key, key, 256, 256, {frame_count = FRAMES, line_length = COLUMNS, animation_speed = SPEED[key]}),
    }}
  end
  return {layers = {
    sprite(key, key .. "-shadow", 320, 256, {shift = {0.5, 0}, draw_as_shadow = true}),
    sprite(key, key, 256, 256),
  }}
end

local function light_of_work(key)
  return sprite(key, key .. "-glow", 320, 320, {
    frame_count = FRAMES, line_length = COLUMNS, animation_speed = SPEED[key], draw_as_glow = true, blend_mode = "additive",
  })
end

local function key_of(name) return (string.gsub(name, "^duo%-stars%-", "")) end

--- graphics_set of a 3x3 building of a moon; `light` is thrown on the ground.
function moon_looks.graphics_set(name, light)
  local key = key_of(name)
  return {
    animation = still(key),
    working_visualisations = {
      {fadeout = true, animation = light_of_work(key)},
      {fadeout = true, light = {intensity = 0.6, size = 9, color = light}},
    },
  }
end

--- {idle, working}: a generator that burns, drawn as the buildings are.
function moon_looks.generator(name)
  local key = key_of(name)
  local function repeated()  -- the still body under the pictures of light
    local layers = still(key).layers
    for _, layer in pairs(layers) do layer.repeat_count, layer.animation_speed = FRAMES, SPEED[key] end
    return layers
  end
  local working = repeated()
  table.insert(working, light_of_work(key))
  return {idle = {layers = repeated()}, working = {layers = working}}
end

--- Gives a brazier (a copy of the heating tower) its pictures: the flames while it
--- burns, what reddens with the heat, and its four heat connections (N, E, S, W).
function moon_looks.brazier(proto)
  local key = key_of(proto.name)
  -- Shown by temperature, as power.heat does for the other hot lines (prototypes/looks/boiler.lua).
  local function heated(file, width, height, more)
    local picture, light = sprite(key, file, width, height, more), sprite(key, file, width, height, more)
    picture.tint = {0.75, 0.65, 0.5, 0.6}
    light.draw_as_light = true
    return {layers = {picture, light}}
  end
  local side = {shift = {0, -0.1875}, variation_count = 4, line_length = 4}
  proto.icon, proto.icons = nil, graphics.icon(proto.name)
  proto.corpse = "medium-remnants"
  proto.drawing_box_vertical_extension = nil
  proto.water_reflection = nil
  -- The flicker of the burner sets how bright the flames are drawn; its own light
  -- reaches twenty tiles, so it is black and the reactor's light is used instead.
  proto.energy_source.light_flicker = {color = {0, 0, 0}, minimum_intensity = 0.85, maximum_intensity = 1}
  proto.light = {intensity = 0.6, size = 9, color = {r = 1, g = 0.6, b = 0.25}}
  proto.picture = still(key)
  proto.working_light_picture = light_of_work(key)
  proto.heat_buffer.heat_picture = heated(key .. "-heat", 256, 256)
  proto.connection_patches_connected = {sheet = sprite(key, key .. "-on", 64, 96, side)}
  proto.connection_patches_disconnected = nil
  proto.heat_connection_patches_connected = {sheet = heated(key .. "-on-heat", 64, 96, side)}
  proto.heat_connection_patches_disconnected = nil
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
