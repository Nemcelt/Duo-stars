-- Biolab (tools/models/families/biolab.py): while researching the sample
-- carousel turns, the culture breathes in its jar and its veins pulse with
-- light. Science packs show over the jar, modules on the front.

local looks = require("prototypes.looks.kit")

local SPEED = 0.25

return {
  entity = {type = "lab", name = "biolab"},
  apply = function(proto, tier, sheet, key)
    proto.icons_positioning = {
      {inventory_index = 3, shift = {0, 1.6}},  -- modules
      {inventory_index = 2, shift = {0, 0.2}, max_icons_per_row = 6, separation_multiplier = 1 / 1.1},  -- packs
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
      moving("culture"),
      still("-glow", sheet.body, looks.merge(looks.merge({}, glow), hold)),
      moving("glow", glow),
    }
    if anims.core then table.insert(on, moving("core", glow)) end
    proto.on_animation = {layers = on}
    proto.off_animation = {layers = {
      still("", sheet.body),
      still("-shadow", sheet.shadow, {draw_as_shadow = true}),
      moving("rotor", {frame_count = 1}),
      moving("culture", {frame_count = 1}),
    }}
    proto.frozen_patch = nil
  end,
}
