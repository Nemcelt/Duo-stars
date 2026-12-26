-- Transport belt (tools/models/families/transport_belt.py): the 20 pieces of
-- the belt animation set (straights, curves, starting and ending caps; one
-- row each, in the order of the sheet's `rows`), scrolling with the items, and their
-- frost patch: 16 frames per piece, one layer (glowing parts baked in).
-- belt.animation_set is shared by the underground belts, splitters (and,
-- through the belt prototype, the loaders) of the same tier.
-- The tread keeps pace with the items up to tier 2; faster belts scroll at the
-- pace of tier 2 (MAX_PACE), so that their chevrons never flicker.
-- The belt reader and the circuit connector sprites stay vanilla.

local looks = require("prototypes.looks.kit")

local KEY = "transport-belt"
local PIECES = 20
local FRAMES_PER_TILE = 32
local MAX_PACE = 30 / 480  -- tiles per tick (the speed of tier 2)

local belt = {line = "transport-belt"}

--- belt_animation_set of tier `tier`, or nil when that tier is not rendered.
--- `reader`: the belt reader sprites to keep (transport belts only).
function belt.animation_set(tier, reader)
  local ok, sheets = pcall(require, "prototypes.looks.sheets.transport_belt")
  local sheet = ok and type(sheets) == "table" and sheets[tier]
  if not sheet then return nil end
  local part = sheet.parts.belt
  local frames = part.line_length  -- frames per piece (frame_count is the whole sheet)
  local frozen = sheet.parts.frozen
  local set = {
    -- one layer per piece (thousands of tiles): glowing parts are baked in
    animation_set = {
      filename = looks.file(KEY, tier, "-belt"), priority = "extra-high",
      width = part.width, height = part.height, scale = 0.5,
      frame_count = frames, line_length = frames, direction_count = PIECES,
    },
    frozen_patch = {
      filename = looks.file(KEY, tier, "-frozen"), priority = "extra-high",
      width = frozen.width, height = frozen.height, scale = 0.5, line_length = 1, direction_count = PIECES,
    },
    belt_reader = reader,
  }
  -- the sheet's own row order (its curves are not in Factorio's default order)
  for index, name in ipairs(sheet.rows) do
    set[name .. "_index"] = index
    set[name .. "_index_frozen"] = index
  end
  return set
end

--- Gives `proto` (belt, underground belt or splitter, its speed already set)
--- the belt of tier `tier` and the pace of its tread.
function belt.dress(proto, tier, reader)
  local set = belt.animation_set(tier, reader)
  if not set then return end
  proto.belt_animation_set = set
  proto.animation_speed_coefficient = FRAMES_PER_TILE * math.min(1, MAX_PACE / proto.speed)
end

function belt.apply(proto, tier, sheet, key)
  local old = proto.belt_animation_set
  belt.dress(proto, tier, old and old.belt_reader)
end

return belt
