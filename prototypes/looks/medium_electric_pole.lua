-- Medium electric pole (tools/models/families/medium_electric_pole.py): the
-- pole in its 4 orientations (the head turns 45 degrees per frame) with its
-- shadow and, from tier 3, its lamps; the wires end on the rendered
-- insulators (connection points computed from the model). Shared by the
-- big pole, the substation and the small pole (`apply`).

local looks = require("prototypes.looks.kit")

local function layer(key, tier, sheet, name, pass, extra)
  local part = sheet.parts[name]
  return looks.merge({
    filename = looks.file(key, tier, "-" .. name .. (pass and ("-" .. pass) or "")),
    priority = "extra-high", width = part.width, height = part.height, direction_count = 4,
    line_length = 4, shift = part.shift, scale = 0.5,
  }, extra)
end

local function apply(proto, tier, sheet, key)
  local layers = {
    layer(key, tier, sheet, "body"),
    layer(key, tier, sheet, "shadow", "shadow", {draw_as_shadow = true}),
  }
  for _, pass in ipairs(sheet.parts.body.passes) do
    if pass == "glow" then
      table.insert(layers, layer(key, tier, sheet, "body", "glow", {draw_as_glow = true, blend_mode = "additive"}))
    end
  end
  proto.pictures = {layers = layers}
  local points = {}
  for i, p in ipairs(sheet.connection_points) do
    points[i] = {
      wire = {copper = p.wire.copper, red = p.wire.red, green = p.wire.green},
      shadow = {copper = p.shadow.copper, red = p.shadow.red, green = p.shadow.green},
    }
  end
  proto.connection_points = points
  proto.active_picture = nil
end

return {line = "medium-electric-pole", apply = apply}
