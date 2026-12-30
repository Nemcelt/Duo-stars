-- Stone wall (tools/models/families/stone_wall.py): every connection picture
-- with its variations, the filling, the patches toward water and gates, and
-- the circuit diodes. The diode lights keep their vanilla positions (the
-- rendered lamps sit on them).

local looks = require("prototypes.looks.kit")

local function has(list, value)
  for _, v in ipairs(list or {}) do
    if v == value then return true end
  end
  return false
end

return {
  line = "stone-wall",
  apply = function(proto, tier, sheet, key)
    local parts = sheet.parts
    local function sprite(name, pass, extra)
      local part = parts[name]
      local layer = {
        filename = looks.file(key, tier, "-" .. name .. (pass and ("-" .. pass) or "")),
        width = part.width, height = part.height, shift = part.shift, scale = 0.5, priority = "extra-high",
      }
      if pass == "shadow" then layer.draw_as_shadow = true end
      if pass == "glow" then layer.draw_as_glow = true; layer.blend_mode = "additive" end
      return looks.merge(layer, extra)
    end
    -- a connection picture: its variations, their glow, one shadow repeated
    local function picture(name)
      local n = parts[name].frame_count
      local variations = {variation_count = n, line_length = n}
      local layers = {sprite(name, nil, variations)}
      if has(parts[name].passes, "glow") then table.insert(layers, sprite(name, "glow", variations)) end
      table.insert(layers, sprite(name .. "-shade", "shadow", {repeat_count = n}))
      return {layers = layers}
    end
    -- a patch in 4 directions (one sheet of N, E, S, W frames per pass)
    local function patch(name)
      local sheets = {sprite(name)}
      if has(parts[name].passes, "glow") then table.insert(sheets, sprite(name, "glow")) end
      table.insert(sheets, sprite(name .. "-shade", "shadow"))
      return {sheets = sheets}
    end
    local pictures = {}
    for name in pairs(sheet.pictures) do pictures[name] = picture(name) end
    -- The game hangs the filling of a 2x2 block between its two upper walls, half a
    -- tile above the centre of the block it is rendered at (seen in game).
    local shift = parts.filling.shift
    pictures.filling = sprite("filling", nil, {variation_count = parts.filling.frame_count,
      line_length = parts.filling.frame_count, shift = {shift[1], shift[2] + 0.5}})
    pictures.water_connection_patch = patch("water")
    pictures.gate_connection_patch = patch("gate")
    proto.pictures = pictures
    proto.wall_diode_green = {sheet = sprite("diode-green", "glow", {blend_mode = "normal"})}
    proto.wall_diode_red = {sheet = sprite("diode-red", "glow", {blend_mode = "normal"})}
  end,
}
