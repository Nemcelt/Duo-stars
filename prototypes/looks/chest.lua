-- Chests (tools/models/families/*_chest.py): the model of the item icon, so a
-- chest on the ground looks like its icon. One still picture and its shadow;
-- the logistic chests lose the vanilla robot door (robot_door, drawn over
-- the picture in 2.1; robots still use them the same way).

local looks = require("prototypes.looks.kit")

local chest = {}

function chest.apply(proto, tier, sheet, key)
  proto.picture = {layers = {
    looks.still(key, tier, "", sheet.body, 0, "north"),
    looks.still(key, tier, "-shadow", sheet.shadow, 0, "north", {draw_as_shadow = true}),
  }}
  if proto.type == "logistic-container" then  -- the lamp in the chest colour, lit at night
    table.insert(proto.picture.layers,
      looks.still(key, tier, "-glow", sheet.body, 0, "north", {draw_as_glow = true, blend_mode = "additive"}))
  end
  proto.animation = nil
  proto.robot_door = nil
end

--- The looks module of the chest `name` of type `type`.
function chest.of(type, name)
  return {entity = {type = type, name = name}, apply = chest.apply}
end

return chest
