-- Cargo bay (tools/models/families/cargo_bay.py): a cargo store whose roof
-- hatch cover slides open for the pods; the same look on planets and on
-- platforms. Also the connection tileset (the rim wall the game lays around
-- bays and their hub or pad), shared by the cargo stations: `connections`.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

local KEY = "cargo-bay"
local LAYERS = {"lower-object-above-shadow", "lower-object-overlay", "object-under", "object"}

--- One connection piece (sheet frame `frame`), laid out like the vanilla
--- pieces: three render layers, then the wall top with its glow and shadow.
local function variation(sheet, frame)
  local function cell(name, pass)
    return power.frame(KEY, 1, sheet, name, pass, frame - 1)
  end
  local result = {}
  for k = 1, 3 do
    result[k] = looks.merge(cell("conn-" .. (k - 1)), {render_layer = LAYERS[k]})
  end
  result[4] = {render_layer = LAYERS[4], layers = {cell("conn-3"), cell("conn-3", "glow"), cell("conn-shadow", "shadow")}}
  return result
end

--- The connection set from the cargo bay sheet (pieces numbered like the
--- vanilla connections.lua), keeping the prototype's tileset_mapping.
local function connections(sheet, mapping)
  local function v(frame) return variation(sheet, frame) end
  local function pair(a, b, c, d) return {{v(a), v(b)}, {v(c), v(d)}} end
  return {
    tileset = {
      pair(5, 7, 6, 8),      -- top wall
      pair(1, 3, 2, 4),      -- right wall
      pair(9, 11, 10, 12),   -- bottom wall
      pair(13, 15, 14, 16),  -- left wall
      {{v(19), v(20)}},      -- top-left outer corner
      {{v(17), v(18)}},      -- top-right outer corner
      {{v(23), v(24)}},      -- bottom-left outer corner
      {{v(21), v(22)}},      -- bottom-right outer corner
      {{v(27), v(28)}},      -- top-left inner corner
      {{v(25), v(26)}},      -- top-right inner corner
      {{v(31), v(32)}},      -- bottom-left inner corner
      {{v(29), v(30)}},      -- bottom-right inner corner
    },
    tileset_mapping = mapping,
    bridge_horizontal_narrow = {v(38)},
    bridge_vertical_narrow = {v(33)},
    bridge_horizontal_wide = {v(34), v(35)},
    bridge_vertical_wide = {v(36), v(37)},
    bridge_crossing = {v(39), v(40)},
  }
end

--- Moves a layer rendered around the entity centre to be drawn at `offset`
--- (hatch graphics are drawn at their hatch).
local function at(layer, offset)
  local x, y = offset[1] or offset.x, offset[2] or offset.y
  layer.shift = {layer.shift[1] - x, layer.shift[2] - y}
  return layer
end

local function apply(proto, tier, sheet, key)
  local function set(gs)
    gs.picture = {
      {render_layer = "lower-object-above-shadow", layers = {power.frame(key, tier, sheet, "floor")}},
      {render_layer = "object", layers = {
        power.frame(key, tier, sheet, "body"),
        power.frame(key, tier, sheet, "shadow", "shadow"),
        power.frame(key, tier, sheet, "body", "glow"),
      }},
      {render_layer = "cargo-hatch", layers = {power.frame(key, tier, sheet, "lip")}},
    }
    gs.connections = connections(sheet, gs.connections and gs.connections.tileset_mapping)
    gs.water_reflection = nil
  end
  if proto.graphics_set then set(proto.graphics_set) end
  if proto.platform_graphics_set then set(proto.platform_graphics_set) end
  for _, hatch in pairs(proto.hatch_definitions or {}) do
    local extra = {run_mode = "forward-then-backward"}
    hatch.hatch_graphics = {layers = {
      at(looks.part(key, tier, sheet, "hatch", nil, looks.merge({animation_speed = 0.5}, extra)), hatch.offset),
      at(looks.part(key, tier, sheet, "hatch-shadow", "shadow", extra), hatch.offset),
      at(looks.part(key, tier, sheet, "hatch", "glow", extra), hatch.offset),
    }}
  end
end

return {
  entity = {type = "cargo-bay", name = "cargo-bay"},
  apply = apply,
  connections = connections,
  at = at,
}
