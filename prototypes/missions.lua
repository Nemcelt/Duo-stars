-- Sprites and GUI styles of the mission window and HUD (scripts/missions).
-- The art comes from tools/make-graphics.py; 9-slice sheets hold one square
-- of 2 * corner + 1 pixels per state, side by side.

local graphics = require("lib.graphics")

local BUTTONS = graphics.path("gui/mission-buttons.png")
local PANELS = graphics.path("gui/mission-panels.png")
local BUTTON_CORNER = 16
local PANEL_CORNER = 12

local function slice(file, index, corner)
  return {base = {filename = file, position = {index * (corner * 2 + 1), 0}, corner_size = corner}}
end

local function sprite(name, file, size, flags, x)
  return {type = "sprite", name = name, filename = graphics.path(file), size = size, x = x, flags = flags or {"gui-icon"}}
end

local sprites = {
  sprite("duo-stars-mission-emblem", "gui/mission-emblem.png", 128),
  sprite("duo-stars-mission-emblem-alert", "gui/mission-emblem-alert.png", 128),
  sprite("duo-stars-mission-banner", "gui/mission-banner.png", {480, 112}, {"gui"}),
  sprite("duo-stars-mission-clock", "gui/mission-clock.png", 64),
  sprite("duo-stars-reward-deposit", "gui/reward-deposit.png", 128),
  sprite("duo-stars-reward-production", "gui/reward-production.png", 128),
  sprite("duo-stars-reward-power", "gui/reward-power.png", 128),
  sprite("duo-stars-reward-turret", "gui/reward-turret.png", 128),
  sprite("duo-stars-vote-ready", "gui/vote-ready.png", 32),
  sprite("duo-stars-vote-waiting", "gui/vote-waiting.png", 32),
  sprite("duo-stars-vote-ignore", "gui/vote-ignore.png", 32),
}
for i = 1, 8 do
  table.insert(sprites, sprite("duo-stars-mission-orbit-" .. i, "gui/mission-orbit.png", 64, nil, (i - 1) * 64))
end
data:extend(sprites)

local styles = data.raw["gui-style"].default

-- Big drawn buttons: first index = default, then hovered, clicked, disabled.
-- A vote already cast shows as pressed (the button is toggled).
local function vote_button(first, minimal_width)
  return {
    type = "button_style",
    parent = "button",
    font = "default-large-bold",
    default_font_color = {1, 1, 1},
    hovered_font_color = {1, 1, 1},
    clicked_font_color = {0.92, 0.92, 0.92},
    selected_font_color = {1, 1, 1},
    selected_hovered_font_color = {1, 1, 1},
    selected_clicked_font_color = {1, 1, 1},
    disabled_font_color = {0.62, 0.62, 0.62},
    height = 40,
    minimal_width = minimal_width,
    horizontal_align = "center",
    default_graphical_set = slice(BUTTONS, first, BUTTON_CORNER),
    hovered_graphical_set = slice(BUTTONS, first + 1, BUTTON_CORNER),
    clicked_graphical_set = slice(BUTTONS, first + 2, BUTTON_CORNER),
    disabled_graphical_set = slice(BUTTONS, first + 3, BUTTON_CORNER),
    selected_graphical_set = slice(BUTTONS, first + 2, BUTTON_CORNER),
    selected_hovered_graphical_set = slice(BUTTONS, first + 2, BUTTON_CORNER),
    selected_clicked_graphical_set = slice(BUTTONS, first + 2, BUTTON_CORNER),
  }
end
styles.duo_stars_mission_ready_button = vote_button(0, 180)
styles.duo_stars_mission_ignore_button = vote_button(4, 140)

local function panel(index, padding)
  return {type = "frame_style", parent = "frame", padding = padding, graphical_set = slice(PANELS, index, PANEL_CORNER)}
end
styles.duo_stars_mission_slot_frame = panel(0, 8)   -- gold inset around the goal item
styles.duo_stars_mission_reward_frame = panel(1, 10) -- glowing violet card
styles.duo_stars_mission_hud_frame = panel(2, 8)    -- the HUD while a mission runs

local function bar(color)
  return {type = "progressbar_style", parent = "progressbar", color = color, bar_width = 12, horizontally_stretchable = "on"}
end
styles.duo_stars_mission_goal_bar = bar({r = 0.93, g = 0.74, b = 0.32})
styles.duo_stars_mission_time_bar = bar({r = 0.42, g = 0.70, b = 1.00})

local function label(font, color)
  return {type = "label_style", parent = "label", font = font, font_color = color}
end
styles.duo_stars_mission_goal_label = label("heading-1", {1, 0.9, 0.62})
styles.duo_stars_mission_timer_label = label("default-large-bold", {0.62, 0.82, 1})
styles.duo_stars_mission_reward_label = label("default-large-bold", {0.86, 0.76, 1})
styles.duo_stars_mission_text_label = {type = "label_style", parent = "label", single_line = false, font_color = {0.86, 0.88, 0.94}}

styles.duo_stars_mission_top_button = {
  type = "button_style",
  parent = "slot_button",
  size = 40,
  padding = 2,
}

-- Delivery missions: a golden steel chest placed by the script near the spawn.
local chest = table.deepcopy(data.raw.container["steel-chest"])
chest.name = "duo-stars-mission-chest"
chest.icons = graphics.base_icons(chest)
chest.icon = nil
for _, icon in pairs(chest.icons) do icon.tint = {r = 1, g = 0.82, b = 0.4} end
chest.flags = {"placeable-neutral", "player-creation", "not-blueprintable", "not-deconstructable", "not-upgradable"}
chest.hidden_in_factoriopedia = true
chest.minable = nil
chest.next_upgrade = nil
chest.fast_replaceable_group = nil
graphics.tint_sprites(chest.picture, {r = 1, g = 0.82, b = 0.4})
data:extend({chest})
