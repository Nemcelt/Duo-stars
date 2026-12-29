-- Gate (tools/models/families/gate.py): the wall's barrier in hazard
-- stripes, sinking into its sill as it opens (16 frames), in both
-- orientations; on rails the same without the sill, over the posts' pads; and
-- the wall from a vertical gate down to the wall below. No tiers: the vanilla
-- gate gets this look (looks.apply_singles).
-- A track is two tiles wide: the game draws "left" for the gate on its first
-- tile, "right" for the one on its second, and the rail base once, centred
-- between them.

local looks = require("prototypes.looks.kit")

return {
  entity = {type = "gate", name = "gate"},
  apply = function(proto, tier, sheet, key)
    local frames = sheet.frames
    -- the frames of a part (colour, glow if lit) and its shadow; a single
    -- frame is repeated over the animation
    local function animation(name)
      local part = sheet.parts[name]
      local extra = part.frame_count == 1 and {repeat_count = frames} or nil
      local layers = {looks.part(key, tier, sheet, name, nil, extra)}
      for _, pass in ipairs(part.passes) do
        if pass == "glow" then table.insert(layers, looks.part(key, tier, sheet, name, "glow", extra)) end
      end
      table.insert(layers, looks.part(key, tier, sheet, name .. "-shade", "shadow", extra))
      return {layers = layers}
    end
    -- the pads of one gate, under each of the two gates of the track
    local function rail_base(name, x, y)
      local layers = {}
      for _, side in ipairs({-0.5, 0.5}) do
        for _, layer in ipairs(animation(name).layers) do
          layer.shift = {layer.shift[1] + side * x, layer.shift[2] + side * y}
          table.insert(layers, layer)
        end
      end
      return {layers = layers}
    end
    proto.horizontal_animation = animation("horizontal")
    proto.vertical_animation = animation("vertical")
    proto.horizontal_rail_animation_left = animation("horizontal-rail")
    proto.horizontal_rail_animation_right = animation("horizontal-rail")
    proto.vertical_rail_animation_left = animation("vertical-rail")
    proto.vertical_rail_animation_right = animation("vertical-rail")
    proto.horizontal_rail_base = rail_base("horizontal-rail-base", 1, 0)
    proto.vertical_rail_base = rail_base("vertical-rail-base", 0, 1)
    proto.wall_patch = animation("wall-patch")
  end,
}
