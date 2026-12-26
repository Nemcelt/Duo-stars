-- Role ability effects and the Duo aura, drawn on the player's character.
--
-- The effects (prototypes/abilities.lua) are only visuals: abilities wire
-- their gameplay elsewhere (scripts/duo/powers.lua) and call
--   abilities.play(player, "valkyrie-forge", {seconds = 8})
--   abilities.play({surface = surface, position = position}, "pilot-boost")
-- (also remote.call("duo-stars", "play_ability", player_index, name, opts)).
-- The target is a player, a character (the effect follows it) or a spot.
-- One-shot effects play once; looping ones play for `seconds`, or until
-- abilities.stop(handle) when no time is given. A missing effect draws
-- nothing and returns nil.
--
-- The Duo aura: a discreet ring under a character while its Duo aura is on
-- (scripts/duo/aura.lua). Refreshed every second.
--
-- Test in game: /duo-ability <name> [seconds] (no name: the list).

local abilities = {}

local function list()
  local entry = prototypes.mod_data["duo-stars-abilities"]
  return entry and entry.data or {}
end

--- Names of the available effects, sorted.
function abilities.names()
  local names = {}
  for name in pairs(list()) do
    if name ~= "duo-aura" then table.insert(names, name) end
  end
  table.sort(names)
  return names
end

local function draw(target, surface, animation, info, under, ttl, tint)
  local speed = info.speed
  return rendering.draw_animation{
    animation = animation,
    target = target,
    surface = surface,
    render_layer = under and "lower-object-above-shadow" or "higher-object-under",
    animation_speed = speed,
    -- start on the first frame
    animation_offset = -(game.tick * speed) % info.frame_count,
    time_to_live = ttl,
    tint = tint,
  }
end

--- What to draw on: {target, surface} of a player, a character or a spot.
local function resolve(target)
  -- LuaPlayer and LuaEntity are userdata; a spot is a plain table
  if type(target) ~= "table" and type(target) ~= "userdata" then return nil end
  if type(target) == "userdata" or target.object_name then
    if not target.valid then return nil end
    local character = target.object_name == "LuaPlayer" and target.character or target
    if character and character.valid then return character, character.surface end
    return nil
  end
  local surface = target.surface
  if type(surface) == "string" or type(surface) == "number" then surface = game.get_surface(surface) end
  if not (surface and surface.valid and target.position) then return nil end
  return target.position, surface
end

--- Plays the effect `name` on `target` (a player, a character, or
--- {surface = LuaSurface|name, position = MapPosition}).
--- opts: seconds (looping effects), tint.
--- @return table|nil handle for abilities.stop, nil if nothing was drawn
function abilities.play(target, name, opts)
  opts = opts or {}
  local info = list()[name]
  if not info then return nil end
  local anchor, surface = resolve(target)
  if not anchor then return nil end
  local ttl
  if not info.loop then
    ttl = math.ceil(info.frame_count / info.speed)
  elseif opts.seconds then
    ttl = math.ceil(opts.seconds * 60)
  end
  local handle = {}
  if info.under then table.insert(handle, draw(anchor, surface, info.under, info, true, ttl, opts.tint)) end
  if info.over then table.insert(handle, draw(anchor, surface, info.over, info, false, ttl, opts.tint)) end
  return handle
end

--- Keeps the ground part of the effect `name` still on its frame `frame`
--- (from 0) for `seconds`. Same target and handle as abilities.play.
function abilities.hold(target, name, frame, seconds)
  local info = list()[name]
  if not (info and info.under) then return nil end
  local anchor, surface = resolve(target)
  if not anchor then return nil end
  return {rendering.draw_animation{
    animation = info.under,
    target = anchor,
    surface = surface,
    render_layer = "lower-object-above-shadow",
    animation_speed = 0,
    animation_offset = frame,
    time_to_live = math.ceil(seconds * 60),
  }}
end

--- Stops an effect started by abilities.play.
function abilities.stop(handle)
  for _, object in pairs(handle or {}) do
    if object.valid then object.destroy() end
  end
end

---------------------------------------------------------------- Duo aura

local function auras()
  storage.duo = storage.duo or {}
  storage.duo.auras = storage.duo.auras or {}
  return storage.duo.auras
end

--- Shows or hides the Duo aura of the actor `key` (a player index or a
--- test actor key) on its character.
function abilities.aura(key, character, active)
  local all = auras()
  local current = all[key]
  local wanted = active and character and character.valid and not character.vehicle and list()["duo-aura"]
  if current then
    local alive = current.character and current.character.valid and current.character == character
    for _, object in pairs(current.objects) do alive = alive and object.valid end
    if wanted and alive then return end
    abilities.stop(current.objects)
    all[key] = nil
  end
  if wanted then
    local objects = abilities.play(character, "duo-aura")
    if objects then all[key] = {character = character, objects = objects} end
  end
end

--- True while the Duo aura of the actor `key` is drawn.
function abilities.aura_shown(key)
  local current = auras()[key]
  return current ~= nil and current.objects[1] ~= nil and current.objects[1].valid
end

return abilities
