-- Electromagnetic plant (tools/models/families/electromagnetic_plant.py):
-- the electrode rotor turns round the coil and arcs jump from the holmium
-- crown to the corner posts while it works. The base game's warm-up / rotate
-- / cool-down states go with its sprites; the four nozzles are in the model,
-- so the fluid boxes draw no pipe pictures.

local machine_graphics = require("prototypes.looks.chemical_plant").machine_graphics

return {
  line = "electromagnetic-plant",
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = machine_graphics(key, tier, sheet, {
      speed = 0.3,
      flicker = {arcs = true},
      light = {point = "light", color = {r = 0.85, g = 0.6, b = 1}, size = 7, intensity = 0.45, flicker = true},
    })
    proto.graphics_set_flipped = nil
    proto.drawing_box_vertical_extension = 1  -- the coil crown
    for _, box in pairs(proto.fluid_boxes or {}) do
      box.pipe_picture, box.pipe_picture_frozen = nil, nil
    end
    -- The vanilla sounds follow the vanilla working visualisations (warm-up,
    -- rotate...), gone with its sprites: they play while working instead.
    local sound = proto.working_sound
    if sound then
      for _, main in pairs(sound.main_sounds or {}) do main.play_for_working_visualisations = nil end
      local accents = {}
      for _, accent in pairs(sound.sound_accents or {}) do
        if not accent.play_for_working_visualisation then table.insert(accents, accent) end
      end
      sound.sound_accents = accents
    end
  end,
}
