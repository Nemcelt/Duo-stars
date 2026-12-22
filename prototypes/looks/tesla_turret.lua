-- Tesla turret (tools/models/families/tesla_turret.py): a transformer base
-- and a Tesla coil in 64 directions, rising out of the base in 4. Glow-only
-- arcs: between the insulators while folded, on the crown while deployed, a
-- discharge flash after each shot (ending attack), and the charge indicator.

local looks = require("prototypes.looks.kit")
local gun = require("prototypes.looks.gun_turret")

local function has(list, value)
  for _, v in ipairs(list or {}) do
    if v == value then return true end
  end
  return false
end

-- Colour, glow (if rendered) and shadow layers of the head sheets, `extra` in each.
local function head_layers(key, tier, sheet, extra)
  local list = {looks.part(key, tier, sheet, "head", nil, looks.merge({}, extra))}
  if has(sheet.parts.head.passes, "glow") then
    table.insert(list, looks.part(key, tier, sheet, "head", "glow", looks.merge({}, extra)))
  end
  table.insert(list, looks.part(key, tier, sheet, "head-shade", "shadow", looks.merge({}, extra)))
  return list
end

local function arcs(key, tier, sheet, name, extra)
  return looks.part(key, tier, sheet, name, "glow", looks.merge({animation_speed = 0.4}, extra))
end

return {
  line = "tesla-turret",
  apply = function(proto, tier, sheet, key)
    gun.turret_graphics(proto, tier, sheet, key)  -- base, head, rising and folding
    gun.beam_height(proto.attack_parameters.ammo_type, 1.08)
    local base = proto.graphics_set.base_visualisation
    proto.graphics_set = {base_visualisation = {
      base,
      {
        enabled_states = {"folded", "preparing", "rotate-for-folding", "folding"},
        draw_when_no_energy = false,
        draw_when_frozen = false,
        animation = arcs(key, tier, sheet, "idle", {animation_speed = 0.33}),
      },
      {
        enabled_states = {"prepared", "starting-attack", "attacking", "ending-attack"},
        draw_when_no_energy = false,
        draw_when_frozen = false,
        animation = arcs(key, tier, sheet, "crown"),
      },
    }}
    -- the discharge flash over the head after each shot (30 frames, clocked to the beam)
    local flash = sheet.parts.flash.frame_count
    local repeats = math.floor(30 / flash + 0.5)
    local ending = head_layers(key, tier, sheet, {direction_count = 64, frame_count = 1, line_length = 8,
      repeat_count = flash * repeats})
    table.insert(ending, arcs(key, tier, sheet, "flash", {direction_count = 1, duplicate_first_direction = true,
      repeat_count = repeats}))
    proto.ending_attack_animation = {layers = ending}
    -- charge indicator: frame 0 dark, then 1 to 4 bars
    proto.resource_indicator_animation = {layers = {
      looks.part(key, tier, sheet, "led", "glow", {direction_count = 1, duplicate_first_direction = true}),
    }}
  end,
}
