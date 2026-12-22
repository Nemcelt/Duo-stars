-- Sprites and styles of the Duo HUD and the role choice screen
-- (scripts/duo/hud.lua, scripts/duo/role-choice.lua). Sprites are drawn by
-- tools/make-duo-hud.py into graphics/duo-hud/.

local graphics = require("lib.graphics")

local function sprite(name, file, width, height)
  return {
    type = "sprite",
    name = "duo-stars-hud-" .. name,
    filename = graphics.path("duo-hud/" .. file .. ".png"),
    width = width,
    height = height or width,
    flags = {"gui-icon"},
  }
end

local sprites = {
  sprite("role-valkyrie", "role-valkyrie", 128),
  sprite("role-pilot", "role-pilot", 128),
  sprite("role-none", "role-none", 128),
  sprite("aura", "aura", 32),
  sprite("shield", "shield", 32),
}
for _, power in pairs({"forge", "atelier", "beacon", "sprint"}) do
  table.insert(sprites, sprite("power-" .. power, "power-" .. power, 64))
end
for stage = 0, 3 do
  table.insert(sprites, sprite("stage-" .. stage, "stage-" .. stage, 60, 16))
end
for direction = 0, 7 do
  table.insert(sprites, sprite("arrow-" .. direction, "arrow-" .. direction, 32))
end
data:extend(sprites)

local styles = data.raw["gui-style"].default

-- HUD: a slim frame at the top left, slot buttons like the quickbar.
styles.duo_stars_hud_frame = {
  type = "frame_style",
  parent = "frame",
  padding = 6,
  use_header_filler = false,
}
styles.duo_stars_hud_badge = {
  type = "button_style",
  parent = "slot_button",
  size = 48,
  padding = 2,
}
styles.duo_stars_hud_power = {
  type = "button_style",
  parent = "slot_button",
  size = 40,
  padding = 2,
}
styles.duo_stars_hud_power_active = {
  type = "button_style",
  parent = "yellow_slot_button",
  size = 40,
  padding = 2,
}
styles.duo_stars_hud_bar = {
  type = "progressbar_style",
  parent = "progressbar",
  bar_width = 4,
  width = 40,
  minimal_width = 40,
  natural_width = 40,
}
styles.duo_stars_hud_shield_bar = {
  type = "progressbar_style",
  parent = "progressbar",
  bar_width = 6,
  color = {r = 0.43, g = 0.71, b = 1},
  horizontally_stretchable = "on",
  minimal_width = 60,
  natural_width = 120,
}
styles.duo_stars_hud_key_label = {
  type = "label_style",
  parent = "label",
  font = "default-small-semibold",
  font_color = {0.72, 0.72, 0.76},
  horizontal_align = "center",
  width = 52,
}
styles.duo_stars_hud_status_label = {
  type = "label_style",
  parent = "label",
  font = "default-semibold",
}

-- Role choice: two cards in the native inner panels.
styles.duo_stars_role_stage_label = {
  type = "label_style",
  parent = "caption_label",
  top_padding = 6,
}
styles.duo_stars_role_tagline_label = {
  type = "label_style",
  parent = "label",
  font_color = {0.78, 0.78, 0.8},
  single_line = false,
}
