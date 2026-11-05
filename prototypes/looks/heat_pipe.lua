-- Heat pipe (tools/models/families/heat_pipe.py): every connection variant
-- is a frame of the pipes, pipe-shadows and heat sheets (sheet.variants
-- lists them in order: {connection kind, variation}).

local power = require("prototypes.looks.boiler").power

return {
  line = "heat-pipe",
  apply = function(proto, tier, sheet, key)
    local sprites, glows = {}, {}
    for i, variant in ipairs(sheet.variants) do
      local kind, index = variant[1], i - 1
      sprites[kind] = sprites[kind] or {}
      glows[kind] = glows[kind] or {}
      table.insert(sprites[kind], {layers = {
        power.frame(key, tier, sheet, "pipes", nil, index),
        power.frame(key, tier, sheet, "pipe-shadows", "shadow", index),
      }})
      table.insert(glows[kind], power.heat(key, tier, sheet, "heat", index))
    end
    proto.connection_sprites = sprites
    proto.heat_glow_sprites = glows
  end,
}
