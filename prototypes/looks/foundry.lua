-- Foundry (tools/models/families/foundry.py): the ladle tilts and pours into
-- the glowing moulds while it works; the fluid stubs are drawn only while a
-- fluid recipe runs (the base game's "input-pipe" / "output-pipe"
-- visualisations, enabled by the fluid boxes).

local looks = require("prototypes.looks.kit")
local machine_graphics = require("prototypes.looks.chemical_plant").machine_graphics

local SPEED = 0.05
local STUBS = {pipes_in = "input-pipe", pipes_out = "output-pipe"}
local VANILLA_FRAMES = 128  -- frames of the base game's animation, which the sound accents count

--- Every sheet entry but the stubs (drawn by their own visualisations).
local function without_stubs(sheet)
  local copy = {}
  for k, v in pairs(sheet) do copy[k] = v end
  copy.anims = {}
  for name, anim in pairs(sheet.anims) do
    if not STUBS[name] then copy.anims[name] = anim end
  end
  return copy
end

--- Sound accents follow the animation frames: our loop is shorter.
local function rescale_accents(proto, frames)
  local accents = proto.working_sound and proto.working_sound.sound_accents
  if not accents then return end
  local highest = 0
  for _, accent in pairs(accents) do highest = math.max(highest, accent.frame or 0) end
  if highest < frames then return end  -- already done (a generated tier copies its source)
  for _, accent in pairs(accents) do
    if accent.frame then accent.frame = math.floor(accent.frame * frames / VANILLA_FRAMES) end
  end
end

return {
  line = "foundry",
  without_stubs = without_stubs,
  apply = function(proto, tier, sheet, key)
    local set = machine_graphics(key, tier, without_stubs(sheet), {
      speed = SPEED,
      effect = "flicker",
      light = {point = "light", color = {r = 1, g = 0.55, b = 0.2}, size = 8, intensity = 0.5, flicker = true},
    })
    for name, visualisation_name in pairs(STUBS) do
      local anim = sheet.anims[name]
      if anim then
        local v = {always_draw = true, name = visualisation_name, enabled_by_name = true}
        for i, direction in ipairs(looks.DIRECTIONS) do
          local dir = looks.rendered(sheet, i)
          v[direction .. "_animation"] = looks.moving(key, tier, name, anim, dir, SPEED)
        end
        table.insert(set.working_visualisations, 1, v)
      end
    end
    set.frozen_patch = nil
    set.reset_animation_when_frozen = (proto.graphics_set or {}).reset_animation_when_frozen
    proto.graphics_set = set
    proto.graphics_set_flipped = nil
    proto.drawing_box_vertical_extension = 2.3  -- the chimneys stand higher than the base game's
    for _, box in pairs(proto.fluid_boxes or {}) do
      box.pipe_picture, box.pipe_picture_frozen = nil, nil
    end
    local frames = sheet.anims.ladle and sheet.anims.ladle.frames
    if frames then rescale_accents(proto, frames) end
  end,
}
