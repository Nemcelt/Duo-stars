-- Duo Stars showcase, video part: animated scenes filmed as numbered frames
-- (script-output/showcase/video/<clip>/0001.png...), one every 2 ticks (30 fps).
-- tools/showcase.ps1 copies them out, tools/make-trailer.py makes the video.

local video = {}

local OUT = "showcase/video/"
local RES = {1280, 720}
local STEP = 2 -- ticks between frames

-- A single line of medium poles along y, between two rows of machines
-- (wired one to the next), and an energy interface at its west end.
local function power(surface, y, x1, x2)
  local previous
  for x = x1, x2, 6 do
    local spot = surface.find_non_colliding_position("medium-electric-pole", {x, y}, 1.5, 0.5, true)
    local pole = spot and surface.create_entity{name = "medium-electric-pole", position = spot, force = "player"}
    if pole then
      if previous then
        pcall(function()
          pole.get_wire_connector(defines.wire_connector_id.pole_copper, true)
            .connect_to(previous.get_wire_connector(defines.wire_connector_id.pole_copper, true))
        end)
      end
      previous = pole
    end
  end
  local source = surface.create_entity{name = "electric-energy-interface", position = {x1 - 3, y}, force = "player"}
  if source then
    source.electric_buffer_size = 1e12
    source.power_production = 1e10
    source.energy = 1e12
  end
end

--- Builds the animated scenes (called from on_init, after the stills).
--- `h` gives the helpers of control.lua: clear, floor, place, tier_names.
function video.build(surface, h)
  local clips = {}

  -- 1. Assemblers and furnaces of every tier, at work; the camera pans.
  local c = {x = -900, y = -600}
  h.clear(surface, c, 44, 26); h.floor(surface, c, 44, 26)
  local rows = {h.tier_names({"assembling-machine-1", "assembling-machine-2", "assembling-machine-3"}, "assembling-machine"),
                h.tier_names({"electric-furnace"}, "electric-furnace")}
  for r, names in ipairs(rows) do
    for i, name in ipairs(names) do
      h.place(surface, name, {c.x + (i - 3.5) * 6, c.y + (r - 1.5) * 7})
    end
  end
  power(surface, c.y, c.x - 18, c.x + 18)
  table.insert(clips, {name = "tiers", surface = surface.name, frames = 150,
    from = {x = c.x - 6, y = c.y, zoom = 1.5}, to = {x = c.x + 6, y = c.y, zoom = 1.5}})

  -- 2. Petrochemistry at work; the camera slowly moves in.
  c = {x = -900, y = -500}
  h.clear(surface, c, 50, 30); h.floor(surface, c, 50, 30)
  local names = {"duo-stars-gas-plant", "duo-stars-steam-cracker", "duo-stars-chlor-alkali-cell", "duo-stars-air-separator",
                 "duo-stars-arc-furnace", "duo-stars-oxygen-converter", "duo-stars-cooling-tower", "duo-stars-alloy-furnace"}
  for i, name in ipairs(names) do
    local col, row = (i - 1) % 4, math.floor((i - 1) / 4)
    h.place(surface, name, {c.x + (col - 1.5) * 9, c.y + (row - 0.5) * 9})
  end
  power(surface, c.y, c.x - 18, c.x + 18)
  table.insert(clips, {name = "petrochemistry", surface = surface.name, frames = 150,
    from = {x = c.x, y = c.y, zoom = 1.0}, to = {x = c.x, y = c.y, zoom = 1.15}})

  -- 3. The Duo (the stills scene), close up.
  local duo = storage.duo
  if duo and duo.a and duo.a.valid then
    local at = {x = (duo.a.position.x + duo.b.position.x) / 2, y = duo.a.position.y - 1}
    table.insert(clips, {name = "duo", surface = surface.name, frames = 120,
      from = {x = at.x, y = at.y, zoom = 3.2}, to = {x = at.x, y = at.y + 0.6, zoom = 3.8}})
  end

  -- 4. A train rolling east, the camera following it.
  c = {x = -900, y = -400}
  h.clear(surface, c, 220, 36)
  for x = c.x - 110, c.x + 110, 2 do
    surface.create_entity{name = "straight-rail", position = {x, c.y + 1}, direction = defines.direction.east, force = "player"}
  end
  local function stock(name, x)
    return surface.create_entity{name = name, position = {x, c.y + 1}, direction = defines.direction.east,
      force = "player", raise_built = true}
  end
  local loco = stock("locomotive", c.x - 50)
  for i, item in ipairs({"iron-ore", "copper-ore", "stone", "coal"}) do
    local wagon = stock("cargo-wagon", c.x - 50 - i * 7)
    if wagon then wagon.insert{name = item, count = 2000} end
  end
  local fluid = stock("fluid-wagon", c.x - 50 - 5 * 7)
  if fluid then pcall(fluid.insert_fluid, {name = "water", amount = 25000}) end
  if loco then
    loco.get_inventory(defines.inventory.fuel).insert{name = "coal", count = 50}
    storage.video_train = loco
    table.insert(clips, {name = "train", surface = surface.name, frames = 150, follow = "train", zoom = 1.1})
  end

  -- 5. Titans and the Colossus marching (the stills scene).
  table.insert(clips, {name = "enemies", surface = surface.name, frames = 150, march = true, follow = "boss", zoom = 1.1})

  storage.clips = clips
end

local function lerp(a, b, t) return a + (b - a) * t end

local function start_clip(clip)
  if clip.march then
    local surface = game.surfaces[clip.surface]
    for _, unit in pairs(surface.find_entities_filtered{area = {{-625, -200}, {-575, -160}}, force = "enemy"}) do
      if unit.name == "duo-stars-boss" then storage.video_boss = unit end
      pcall(function()
        unit.commandable.set_command{type = defines.command.go_to_location, destination = {unit.position.x, unit.position.y + 30},
                                     distraction = defines.distraction.none}
      end)
    end
  end
end

--- Called every tick once the stills are taken; returns true when done.
function video.tick(tick)
  local clips = storage.clips
  if not clips then return true end
  storage.clip = storage.clip or 1
  local clip = clips[storage.clip]
  if not clip then return true end
  if not clip.started then
    clip.started, clip.frame, clip.next_tick = true, 0, tick + 30
    start_clip(clip)
  end
  local train = storage.video_train
  if clip.follow == "train" and train and train.valid then
    train.train.manual_mode = true
    train.train.speed = 0.4
  end
  if tick < clip.next_tick then return false end
  clip.frame = clip.frame + 1
  local t = clip.frame / clip.frames
  local position, zoom
  local boss = storage.video_boss
  if clip.follow == "train" and train and train.valid then
    position, zoom = {x = train.position.x - 12, y = train.position.y}, clip.zoom
  elseif clip.follow == "boss" and boss and boss.valid then
    -- follow smoothly: the camera moves a tenth of the way each frame
    local cam = storage.video_cam or {x = boss.position.x, y = boss.position.y + 2}
    cam = {x = cam.x + (boss.position.x - cam.x) * 0.1, y = cam.y + (boss.position.y + 2 - cam.y) * 0.1}
    storage.video_cam = cam
    position, zoom = cam, clip.zoom
  else
    position = {x = lerp(clip.from.x, clip.to.x, t), y = lerp(clip.from.y, clip.to.y, t)}
    zoom = lerp(clip.from.zoom, clip.to.zoom, t)
  end
  game.take_screenshot{surface = clip.surface, position = position, resolution = RES, zoom = zoom, daytime = 0.0,
                       path = string.format("%s%s/%04d.png", OUT, clip.name, clip.frame),
                       show_entity_info = false, anti_alias = true}
  clip.next_tick = tick + STEP
  if clip.frame >= clip.frames then storage.clip = storage.clip + 1 end
  return false
end

return video
