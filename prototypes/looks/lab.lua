-- Lab (tools/models/families/lab.py): 4x4 instead of 3x3, and researching
-- 16/9 faster (its area), set on the vanilla lab (tier 1); tiers 2 to 6 are
-- copied from it and scale its speed. While researching the vial carousel
-- and the armillary turn and the reagent and vials glow.

local looks = require("prototypes.looks.kit")

local SPEED = 1 / 3

--- Moves the circuit connector (sprites and wire points) by (dx, dy).
local function shift_connector(connector, dx, dy)
  local function move(v)
    if v then
      local x, y = v[1] or v.x, v[2] or v.y
      return {x + dx, y + dy}
    end
  end
  for _, sprite in pairs(connector.sprites or {}) do
    if type(sprite) == "table" and sprite.shift then sprite.shift = move(sprite.shift) end
  end
  local points = connector.points
  if points then
    for _, kind in ipairs({"wire", "shadow"}) do
      if points[kind] then
        for colour, v in pairs(points[kind]) do points[kind][colour] = move(v) end
      end
    end
  end
end

return {
  line = "lab",
  apply = function(proto, tier, sheet, key)
    proto.collision_box = {{-1.9, -1.9}, {1.9, 1.9}}
    proto.selection_box = {{-2, -2}, {2, 2}}
    if tier == 1 then
      proto.researching_speed = (proto.researching_speed or 1) * 16 / 9
      -- from the 3x3 corner to the 4x4 corner (tiers 2 to 6 copy it moved)
      if proto.circuit_connector then shift_connector(proto.circuit_connector, 0.5, 0.5) end
    end
    proto.icons_positioning = {
      {inventory_index = 3, shift = {0, 1.35}},  -- modules
      {inventory_index = 2, shift = {0, 0}, max_icons_per_row = 6, separation_multiplier = 1},  -- science packs
    }

    local anims = sheet.anims
    local frames = anims.rotor.frames
    local hold = {frame_count = 1, repeat_count = frames, animation_speed = SPEED}
    local glow = {draw_as_glow = true, blend_mode = "additive"}
    local function moving(name, extra)
      return looks.moving(key, tier, name, anims[name], "north", SPEED, extra)
    end
    local function still(suffix, part, extra)
      return looks.still(key, tier, suffix, part, 0, "north", extra)
    end

    local on = {
      still("", sheet.body, looks.merge({}, hold)),
      still("-shadow", sheet.shadow, looks.merge({draw_as_shadow = true}, hold)),
      moving("rotor"),
      moving("rings"),
      still("-glow", sheet.body, looks.merge(looks.merge({}, glow), hold)),
      moving("vials", glow),
    }
    if anims.core then table.insert(on, moving("core", glow)) end
    proto.on_animation = {layers = on}
    proto.off_animation = {layers = {
      still("", sheet.body),
      still("-shadow", sheet.shadow, {draw_as_shadow = true}),
      moving("rotor", {frame_count = 1}),
      moving("rings", {frame_count = 1}),
    }}
    proto.frozen_patch = nil
  end,
}
