-- Role ability effects and the Duo aura, drawn on the player's character.
--
-- The effects (prototypes/abilities.lua) are only visuals: abilities wire
-- their gameplay elsewhere and call
--   abilities.play(player, "engineer-aegis", {seconds = 8})
-- (also remote.call("duo-stars", "play_ability", player_index, name, opts)).
-- One-shot effects play once; looping ones play for `seconds`, or until
-- abilities.stop(handle) when no time is given.
--
-- The Duo aura: a discreet ring under a player while the Duo bonus (being
-- together, see scripts/duo/bonuses.lua) is active. Refreshed every second.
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

local function draw(character, animation, info, under, ttl, tint)
  local speed = info.speed
  return rendering.draw_animation{
    animation = animation,
    target = character,
    surface = character.surface,
    render_layer = under and "lower-object-above-shadow" or "higher-object-under",
    animation_speed = speed,
    -- start on the first frame
    animation_offset = -(game.tick * speed) % info.frame_count,
    time_to_live = ttl,
    tint = tint,
  }
end

--- Plays the effect `name` on `target` (a player or a character).
--- opts: seconds (looping effects), tint.
--- @return table|nil handle for abilities.stop, nil if nothing was drawn
function abilities.play(target, name, opts)
  opts = opts or {}
  local character = target and target.valid and (target.object_name == "LuaPlayer" and target.character or target)
  local info = list()[name]
  if not (character and character.valid and info) then return nil end
  local ttl
  if not info.loop then
    ttl = math.ceil(info.frame_count / info.speed)
  elseif opts.seconds then
    ttl = math.ceil(opts.seconds * 60)
  end
  local handle = {}
  if info.under then table.insert(handle, draw(character, info.under, info, true, ttl, opts.tint)) end
  if info.over then table.insert(handle, draw(character, info.over, info, false, ttl, opts.tint)) end
  return handle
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

--- Shows or hides the Duo aura of `player`.
function abilities.aura(player, active)
  local all = auras()
  local current = all[player.index]
  local character = player.character
  local wanted = active and character and character.valid and not character.vehicle and list()["duo-aura"]
  if current then
    local alive = current.character and current.character.valid and current.character == character
    for _, object in pairs(current.objects) do alive = alive and object.valid end
    if wanted and alive then return end
    abilities.stop(current.objects)
    all[player.index] = nil
  end
  if wanted then
    all[player.index] = {character = character, objects = abilities.play(character, "duo-aura")}
  end
end

--- True while the Duo aura of `player` is drawn.
function abilities.aura_shown(player)
  local current = auras()[player.index]
  return current ~= nil and current.objects[1] ~= nil and current.objects[1].valid
end

---------------------------------------------------------------- test command

commands.add_command("duo-ability", {"duo-stars.ability-command-help"}, function(command)
  local player = game.get_player(command.player_index)
  if not player then return end
  local name, seconds = string.match(command.parameter or "", "^%s*(%S+)%s*(%S*)")
  if not name then
    player.print(table.concat(abilities.names(), ", "))
    return
  end
  if not abilities.play(player, name, {seconds = tonumber(seconds) or 5}) then
    player.print({"duo-stars.ability-unknown", name, table.concat(abilities.names(), ", ")})
  end
end)

return abilities
