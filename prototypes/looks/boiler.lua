-- Boiler (tools/models/families/boiler.py): 4 directions, flames behind the
-- fire door grate, the chimney's smoke at its top.
-- Also the helpers shared by the power families (`power`, below).

local looks = require("prototypes.looks.kit")

local power = {}

--- Frame `index` (0 based) of the part sheet `name` as one sprite. `pass`:
--- nil, "shadow" or "glow" (drawn as glow, additive).
function power.frame(key, tier, sheet, name, pass, index, extra)
  local part = sheet.parts[name]
  index = index or 0
  local layer = {
    filename = looks.file(key, tier, "-" .. name .. (pass and ("-" .. pass) or "")),
    width = part.width, height = part.height, shift = part.shift, scale = 0.5,
    x = (index % part.line_length) * part.width, y = math.floor(index / part.line_length) * part.height,
  }
  if pass == "shadow" then layer.draw_as_shadow = true end
  if pass == "glow" then layer.draw_as_glow = true; layer.blend_mode = "additive" end
  return looks.merge(layer, extra)
end

--- A still part shown during an animation of `frames` frames.
function power.still(key, tier, sheet, name, pass, frames, extra)
  return power.frame(key, tier, sheet, name, pass, 0,
    looks.merge({frame_count = 1, repeat_count = frames}, extra))
end

--- The heat glow of a "-glow" frame (a heat picture: shown by temperature),
--- like the base game's heated pipes: a tinted picture and a light.
function power.heat(key, tier, sheet, name, index)
  local base = power.frame(key, tier, sheet, name, "glow", index)
  base.draw_as_glow, base.blend_mode = nil, nil
  local picture = table.deepcopy(base)
  picture.tint = {0.75, 0.65, 0.5, 0.6}  -- brighter than the base game's: a hot line must read by day
  local light = table.deepcopy(base)
  light.draw_as_light = true
  light.tint = {1, 1, 1, 1}
  return {layers = {picture, light}}
end

--- Sets the smoke positions of `smokes` from the sheet points named `point`.
function power.smoke(smokes, sheet, point)
  for _, smoke in pairs(smokes or {}) do
    for dir, points in pairs(sheet.points or {}) do
      if points[point] then smoke[dir .. "_position"] = points[point] end
    end
  end
end

return {
  line = "boiler",
  power = power,
  apply = function(proto, tier, sheet, key)
    local pictures = {}
    for _, d in ipairs(looks.DIRECTIONS) do
      pictures[d] = {
        structure = {layers = {
          power.frame(key, tier, sheet, "body-" .. d),
          power.frame(key, tier, sheet, "shadow-" .. d, "shadow"),
        }},
        fire = looks.part(key, tier, sheet, "fire-" .. d, "glow", {animation_speed = 0.5}),
        fire_glow = power.frame(key, tier, sheet, "body-" .. d, "glow"),
      }
    end
    proto.pictures = pictures
    power.smoke(proto.energy_source and proto.energy_source.smoke, sheet, "smoke")
  end,
}
