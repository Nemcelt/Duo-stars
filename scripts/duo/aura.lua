-- The Duo aura (docs/DUO.md, section 3): when the two players stand close (same
-- planet, within the aura's reach), the aura lights up on both and gives
-- crafting and running speed (scripts/duo/bonuses.lua applies them),
-- regeneration, the Duo shield, and spreads each role zone around the other
-- (scripts/duo/zones.lua). Reach and values grow with the Lien research.
--
-- The Duo shield: points that absorb the damage the character takes before
-- its health, while the aura is on; they recharge 10 % per second while it is on.
--
--   aura.status(player) for the HUD.

local state = require("scripts.duo.state")
local abilities = require("scripts.duo.abilities")

local aura = {}

--- The aura between two actors: active (bool), distance (same surface) or
--- nil (other surface: only the Duo lighthouse keeps it on there).
function aura.between(actor, other)
  if not (actor and other) then return false, nil end
  local a, b = actor.character, other.character
  if not (state.valid_character(a) and state.valid_character(b)) then return false, nil end
  if a.surface ~= b.surface then return state.link(actor.force).everywhere, nil end
  local dx, dy = a.position.x - b.position.x, a.position.y - b.position.y
  local distance = math.sqrt(dx * dx + dy * dy)
  return distance <= state.link(actor.force).radius, distance
end

--- Aura of an actor now: active, partner actor, distance.
function aura.of(actor)
  local partner = actor.partner_key and state.actor(actor.partner_key)
  local active, distance = aura.between(actor, partner)
  return active, partner, distance
end

--- True while the actor `key`'s aura was on at the last update.
function aura.active(key)
  return state.player(key).aura_on == true
end

---------------------------------------------------------------- update

--- Once per second: aura on or off, regeneration, shield recharge, the ring.
function aura.update(actors)
  local recharge = state.DUO.shield_recharge
  for _, actor in pairs(actors) do
    local record = state.player(actor.key)
    local active = aura.of(actor)
    record.aura_on = active
    local link = state.link(actor.force)
    record.shield = math.min(record.shield or 0, link.shield)
    if active then
      local character = actor.character
      if character.health < character.max_health then
        character.health = math.min(character.max_health, character.health + link.regen)
      end
      record.shield = math.min(link.shield, record.shield + link.shield * recharge)
    end
    abilities.aura(actor.key, actor.character, active)
  end
end

--- Clears the aura of an actor that left (or lost its character).
function aura.clear(key)
  local record = state.player(key)
  record.aura_on = false
  abilities.aura(key, nil, false)
end

---------------------------------------------------------------- shield

--- Damage on a character: the Duo shield takes it first.
function aura.on_damaged(event)
  local character = event.entity
  if not (character and character.valid and character.type == "character") then return end
  local amount = event.final_damage_amount
  if amount <= 0 then return end
  local actor = state.actor_of_character(character)
  if not actor then return end
  local record = state.player(actor.key)
  if not record.aura_on or (record.shield or 0) <= 0 then return end
  local absorbed = math.min(record.shield, amount)
  record.shield = record.shield - absorbed
  character.health = math.min(character.max_health, character.health + absorbed)
end

---------------------------------------------------------------- status

--- What the HUD shows: {solo, active, partner, distance, surface_name, lien,
--- radius, zone, crafting, running, regen, shield, shield_max}.
function aura.status(player)
  local partner = state.partner(player)
  local link = state.link(player.force)
  local result = {
    solo = partner == nil,
    active = false,
    partner = partner,
    lien = link.lien,
    radius = link.radius,
    everywhere = link.everywhere,
    zone = link.zone,
    crafting = link.crafting,
    running = link.running,
    regen = link.regen,
    shield = math.min(state.player(player.index).shield or 0, link.shield),
    shield_max = link.shield,
  }
  if partner and partner.connected then
    local a, b = state.physical_surface(player), state.physical_surface(partner)
    if a ~= b then
      result.surface_name = b.name
    else
      local pa, pb = state.physical_position(player), state.physical_position(partner)
      local dx, dy = pa.x - pb.x, pa.y - pb.y
      result.distance = math.sqrt(dx * dx + dy * dy)
    end
    local actor = state.actor_of_player(player)
    result.active = actor ~= nil and aura.of(actor) == true
  end
  return result
end

return aura
