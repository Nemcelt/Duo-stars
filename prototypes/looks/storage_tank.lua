-- Storage tank (tools/models/families/storage_tank.py): two rendered
-- directions (south and west repeat them). The level gauge of the model sits
-- on the prototype's window_bounding_box in both, and its glass is the
-- window_background; the fluid textures drawn in the window (fluid
-- background, flow and gas flow) stay the vanilla ones.

local looks = require("prototypes.looks.kit")

return {
  line = "storage-tank",
  apply = function(proto, tier, sheet, key)
    local old = proto.pictures or {}
    local picture = {}
    for i, direction in ipairs(looks.DIRECTIONS) do
      local dir, column = looks.rendered(sheet, i)
      picture[direction] = {layers = {
        looks.still(key, tier, "", sheet.body, column, dir),
        looks.still(key, tier, "-shadow", sheet.shadow, column, dir, {draw_as_shadow = true}),
      }}
    end
    local window = sheet.anims.window
    proto.pictures = {
      picture = picture,
      window_background = {filename = looks.file(key, tier, "-window-north"), width = window.width,
        height = window.height, scale = 0.5},
      fluid_background = old.fluid_background,
      flow_sprite = old.flow_sprite,
      gas_flow = old.gas_flow,
    }
  end,
}
