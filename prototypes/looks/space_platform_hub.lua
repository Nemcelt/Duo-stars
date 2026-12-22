-- Space platform hub (tools/models/families/space_platform_hub.py): the
-- receiving silo and the sending pit open their sliding doors (the giga
-- hatches), the bridge windows blink; the connection rim is the cargo bay's.
-- Also `station`, shared with the cargo landing pad.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power
local bay = require("prototypes.looks.cargo_bay")

-- Our openings stand elsewhere than the base game's (UPPER and LOWER in the
-- model): the pods' hatches move with them, in tiles. Keep in step with it.
local HATCH_SHIFT = {upper = {0.15, 1.35}, lower = {-0.2, 0.65}}

--- Moves the pod hatches a giga hatch covers onto our opening.
local function move_hatches(parameters, giga_hatch, shift)
  for _, covered in pairs(giga_hatch.covered_hatches or {}) do  -- counted from 0
    local hatch = parameters.hatch_definitions[covered + 1]
    local offset = hatch and hatch.offset
    if offset then
      hatch.offset = {(offset.x or offset[1]) + shift[1], (offset.y or offset[2]) + shift[2]}
    end
  end
end

--- Pictures, connections and giga hatches of a cargo station.
--- hatches: {[giga hatch index] = "upper" | "lower"}
local function station(proto, tier, sheet, key, hatches)
  local gs = proto.graphics_set
  local parts = sheet.parts
  local picture = {
    {render_layer = "lower-object-above-shadow", layers = {power.frame(key, tier, sheet, "floor")}},
    {render_layer = "object", layers = {
      power.frame(key, tier, sheet, "body"),
      power.frame(key, tier, sheet, "shadow", "shadow"),
      power.frame(key, tier, sheet, "body", "glow"),
    }},
  }
  if parts["lower-lip"] then  -- over the pods rising from the pit
    table.insert(picture, {render_layer = "cargo-hatch", layers = {power.frame(key, tier, sheet, "lower-lip")}})
  end
  table.insert(picture, {render_layer = "above-inserters", layers = {power.frame(key, tier, sheet, "upper-lip")}})
  gs.picture = picture
  local ok, bay_sheets = pcall(require, "prototypes.looks.sheets.cargo_bay")
  if ok and bay_sheets[1] and gs.connections then
    gs.connections = bay.connections(bay_sheets[1], gs.connections.tileset_mapping)
  end
  gs.water_reflection = nil
  local giga = proto.cargo_station_parameters and proto.cargo_station_parameters.giga_hatch_definitions or {}
  for index, name in pairs(hatches) do
    local hatch = giga[index]
    if hatch and parts[name .. "-doors"] then
      move_hatches(proto.cargo_station_parameters, hatch, HATCH_SHIFT[name])
      local frames = parts[name .. "-doors"].frame_count
      hatch.hatch_graphics_back = {layers = {
        looks.part(key, tier, sheet, name .. "-doors", nil, {run_mode = "forward"}),
        looks.part(key, tier, sheet, name .. "-doors", "glow", {run_mode = "forward"}),
      }}
      hatch.hatch_graphics_front = power.still(key, tier, sheet, name .. "-lip", nil, frames, {run_mode = "forward"})
    end
  end
end

return {
  entity = {type = "space-platform-hub", name = "space-platform-hub"},
  station = station,
  apply = function(proto, tier, sheet, key)
    station(proto, tier, sheet, key, {"upper", "lower"})
    proto.graphics_set.animation = looks.part(key, tier, sheet, "cockpit", "glow", {animation_speed = 0.1})
  end,
}
