-- Gate (tools/models/families/gate.py): the wall's barrier in hazard
-- stripes, sinking into its sill as it opens (16 frames), in both
-- orientations; on rails the same without the sill (one half: the other is
-- empty) over the posts' pads; and the wall from a vertical gate down to the
-- wall below. No tiers: the vanilla gate gets this look (looks.apply_singles).

local looks = require("prototypes.looks.kit")

local function empty_animation(frames)
  return {filename = "__core__/graphics/empty.png", priority = "extra-high", width = 1, height = 1,
          repeat_count = frames}
end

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
    proto.horizontal_animation = animation("horizontal")
    proto.vertical_animation = animation("vertical")
    proto.horizontal_rail_animation_left = animation("horizontal-rail")
    proto.horizontal_rail_animation_right = empty_animation(frames)
    proto.vertical_rail_animation_left = animation("vertical-rail")
    proto.vertical_rail_animation_right = empty_animation(frames)
    proto.horizontal_rail_base = animation("horizontal-rail-base")
    proto.vertical_rail_base = animation("vertical-rail-base")
    proto.wall_patch = animation("wall-patch")
  end,
}
