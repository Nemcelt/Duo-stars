-- Inserter (tools/models/families/inserter.py): the platform in 4 directions
-- with its shadow and lamps, and the arm parts seen from above, which the
-- engine turns and stretches between the platform and the hand. Shared by
-- the bulk, burner and long-handed inserters (`apply`).

local looks = require("prototypes.looks.kit")

local function sprite(key, tier, sheet, name, pass, scale, extra)
  local part = sheet.parts[name]
  return looks.merge({
    filename = looks.file(key, tier, "-" .. name .. (pass and ("-" .. pass) or "")),
    priority = "extra-high", width = part.width, height = part.height, shift = part.shift, scale = scale,
  }, extra)
end

local function apply(proto, tier, sheet, key)
  proto.platform_picture = {sheets = {
    sprite(key, tier, sheet, "platform", nil, 0.5),
    sprite(key, tier, sheet, "platform_shadow", "shadow", 0.5, {draw_as_shadow = true}),
    sprite(key, tier, sheet, "platform", "glow", 0.5, {draw_as_glow = true, blend_mode = "additive"}),
  }}
  -- the arm: shoulder at the bottom of the base, claw at the top of the hand
  proto.hand_base_picture = sprite(key, tier, sheet, "hand_base", nil, 0.25)
  proto.hand_closed_picture = sprite(key, tier, sheet, "hand_closed", nil, 0.25)
  proto.hand_open_picture = sprite(key, tier, sheet, "hand_open", nil, 0.25)
  proto.hand_base_shadow = sprite(key, tier, sheet, "hand_base", "shadow", 0.25)
  proto.hand_closed_shadow = sprite(key, tier, sheet, "hand_closed", "shadow", 0.25)
  proto.hand_open_shadow = sprite(key, tier, sheet, "hand_open", "shadow", 0.25)
  -- no frozen look of our own: the vanilla ice would not fit the new shapes
  proto.platform_frozen = nil
  proto.hand_base_frozen = nil
  proto.hand_closed_frozen = nil
  proto.hand_open_frozen = nil
end

return {line = "inserter", apply = apply}
