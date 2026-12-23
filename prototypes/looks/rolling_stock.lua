-- Helpers of the rolling stock looks (locomotive, cargo, fluid and artillery
-- wagons; tools/models/families/trains): the frame sets of the renders as
-- RotatedSprite layers and RollingStockRotatedSlopedGraphics.
--
-- A set `name` of the sheet is split in parts name1, name2... (32 or 20
-- frames each, 4 per row): one file each, listed as `filenames`.

local looks = require("prototypes.looks.kit")

local stock = {}

local SUFFIX = {color = "", shadow = "-shadow", glow = "-glow"}

--- The parts of the set `name`, in order.
local function parts(sheet, name)
  local out = {}
  local k = 1
  while sheet.parts[name .. k] do
    out[k] = sheet.parts[name .. k]
    k = k + 1
  end
  return out
end
stock.parts = parts

--- The set `name` of `sheet` (family `key`) as one RotatedSprite layer.
--- `extra` adds fields (flags, apply_runtime_tint, back_equals_front...).
function stock.layer(key, sheet, name, extra)
  local list = parts(sheet, name)
  local first = list[1]
  assert(first, "rolling stock sheet without the set " .. name)
  local pass = first.passes[1]
  local filenames, count = {}, 0
  for k, part in ipairs(list) do
    filenames[k] = looks.file(key, 1, "-" .. name .. k .. SUFFIX[pass])
    count = count + part.frame_count
  end
  local layer = {
    filenames = filenames, width = first.width, height = first.height, shift = first.shift,
    line_length = first.line_length, lines_per_file = math.ceil(first.frame_count / first.line_length),
    direction_count = count, scale = 0.5, priority = "very-low", usage = "train",
    allow_low_quality_rotation = true, apply_projection = false,
  }
  if pass == "shadow" then
    layer.draw_as_shadow = true
    layer.flags = {"shadow"}
  elseif pass == "glow" then
    layer.draw_as_light = true
    layer.blend_mode = "additive"
  end
  return looks.merge(layer, extra)
end

--- The mask layer: tinted with the vehicle colour (overlay), as vanilla.
function stock.mask(key, sheet, name, extra)
  return stock.layer(key, sheet, name, looks.merge({flags = {"mask"}, apply_runtime_tint = true,
    tint_as_overlay = true}, extra))
end

--- Body of a set prefix ("r" or "s"): colour, tinted mask, shadow.
function stock.body(key, sheet, prefix, extra)
  return {layers = {
    stock.layer(key, sheet, prefix, looks.merge({dice = 4}, extra)),
    stock.mask(key, sheet, prefix .. "mask", looks.merge({dice = 4}, extra)),
    stock.layer(key, sheet, prefix .. "shadow", looks.merge({dice = 4}, extra)),
  }}
end

--- The same with its lights (the set <prefix>light), for a vehicle that shines by itself.
function stock.lit_body(key, sheet, prefix, extra)
  local body = stock.body(key, sheet, prefix, extra)
  table.insert(body.layers, stock.layer(key, sheet, prefix .. "light", looks.merge({dice = 4}, extra)))
  return body
end

-- Sloped sprites do not accept allow_low_quality_rotation (rotated ones do).
local function sloped(graphics)
  for _, layer in ipairs(graphics.layers or {graphics}) do layer.allow_low_quality_rotation = nil end
  return graphics
end

--- RollingStockRotatedSlopedGraphics of the sets "r" (rotated) and "s" (sloped).
--- `layers(prefix)` gives the RotatedSprite of a set prefix.
function stock.graphics(layers, back_equals_front)
  return {
    rotated = layers("r"),
    sloped = sloped(layers("s")),
    slope_angle_between_frames = 1.25,
    slope_back_equals_front = back_equals_front or nil,
  }
end

--- The wheels (bogie) of every rolling stock, rendered with the locomotive.
function stock.wheels()
  local sheet = require("prototypes.looks.sheets.locomotive")[1]
  return {
    rotated = stock.layer("locomotive", sheet, "wheelsr", {allow_low_quality_rotation = true}),
    sloped = sloped(stock.layer("locomotive", sheet, "wheelss")),
    slope_angle_between_frames = 1.25,
  }
end

--- Minimap pictures (made by tools/models/families/trains/minimap.py).
function stock.minimap(proto, key)
  proto.minimap_representation = {filename = looks.file(key, 1, "-minimap"), flags = {"icon"},
    size = {20, 40}, scale = 0.5}
  proto.selected_minimap_representation = {filename = looks.file(key, 1, "-minimap-selected"),
    flags = {"icon"}, size = {20, 40}, scale = 0.5}
end

--- Fields every rolling stock look sets.
function stock.common(proto, key)
  proto.wheels = stock.wheels()
  stock.minimap(proto, key)
  proto.water_reflection = nil
end

return stock
