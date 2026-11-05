-- Transport belt (tools/models/families/transport_belt.py): the 20 pieces of
-- the belt animation set (straights, curves, starting and ending caps; one
-- row each, Factorio's default order), scrolling with the items, and their
-- frost patch. belt.animation_set is shared by the underground belts,
-- splitters (and, through the belt prototype, the loaders) of the same tier.
-- The belt reader and the circuit connector sprites stay vanilla.

local looks = require("prototypes.looks.kit")

local KEY = "transport-belt"
local PIECES = 20

local belt = {line = "transport-belt"}

local function has(list, value)
  for _, v in ipairs(list or {}) do
    if v == value then return true end
  end
  return false
end

--- belt_animation_set of tier `tier`, or nil when that tier is not rendered.
--- `reader`: the belt reader sprites to keep (transport belts only).
function belt.animation_set(tier, reader)
  local ok, sheets = pcall(require, "prototypes.looks.sheets.transport_belt")
  local sheet = ok and type(sheets) == "table" and sheets[tier]
  if not sheet then return nil end
  local part = sheet.parts.belt
  local frames = part.line_length  -- frames per piece (frame_count is the whole sheet)
  local function layer(pass, extra)
    return looks.merge({
      filename = looks.file(KEY, tier, "-belt" .. (pass and ("-" .. pass) or "")),
      priority = "extra-high", width = part.width, height = part.height, scale = 0.5,
      frame_count = frames, line_length = frames, direction_count = PIECES,
    }, extra)
  end
  local layers = {layer()}
  if has(part.passes, "glow") then
    table.insert(layers, layer("glow", {draw_as_glow = true, blend_mode = "additive"}))
  end
  local frozen = sheet.parts.frozen
  return {
    animation_set = {layers = layers},
    frozen_patch = {
      filename = looks.file(KEY, tier, "-frozen"), priority = "extra-high",
      width = frozen.width, height = frozen.height, scale = 0.5, line_length = 1, direction_count = PIECES,
    },
    belt_reader = reader,
  }
end

function belt.apply(proto, tier, sheet, key)
  local old = proto.belt_animation_set
  local set = belt.animation_set(tier, old and old.belt_reader)
  if set then proto.belt_animation_set = set end
end

return belt
