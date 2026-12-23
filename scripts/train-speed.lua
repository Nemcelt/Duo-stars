-- Locomotive speed research (prototypes/train-speed.lua): holds each force's
-- moving trains to the top speed its research allows.
--
-- Factorio cannot change a locomotive's max_speed during a game, so every
-- locomotive prototype carries the top speed of the last level (x1.5) and
-- this script caps the speed of moving trains to
--     the train's own top speed (prototype and fuel) x (1 + researched bonus) / 1.5
-- which is exactly the vanilla speed before any research.
--
-- Why a cap and not one hidden locomotive prototype per level swapped in place:
--   * correctness: a swap destroys and recreates every locomotive of every
--     train, which breaks the train (new train id, schedule, interrupts and
--     group to copy back, a trip cut short, coupling order, fuel and burner
--     state, equipment grid, colour, name, health, quality, passengers,
--     other mods holding the entity) and must wait until the train stops.
--     Lowering the speed only makes the train's own plans safer: it computes
--     its braking distance and its block reservations from its current
--     speed, and a slower train needs less of both. Schedules, couplings,
--     fuel and other mods never notice.
--   * performance: the cap reads only moving trains, every CHECK_TICKS ticks,
--     and nothing at all for a force that has every level (the usual late
--     game). A swap would need its own tracking of every locomotive anyway.
--   * simplicity: one prototype, one setting of LuaTrain::speed.
-- The costs: between two checks a train may pass the cap by what it gains in
-- CHECK_TICKS ticks (a few km/h near top speed), and the locomotive tooltip
-- shows the fully researched top speed.

local config = require("prototypes.tiers.config")
local maglev = require("lib.maglev")

local train_speed = {}

local CHECK_TICKS = 10
local PREFIX = "duo-stars-locomotive-speed-"

local MAX_FACTOR = 1
for _, level in ipairs(config.locomotive_speed) do MAX_FACTOR = MAX_FACTOR + level.bonus end

--- Top speed of `force`'s trains relative to vanilla (1 to MAX_FACTOR).
local function factor_of(force)
  local factor = 1
  for level, definition in ipairs(config.locomotive_speed) do
    local technology = force.technologies[PREFIX .. level]
    if technology and technology.researched then factor = factor + definition.bonus end
  end
  return factor
end

-- storage.train_speed_caps[force index] = share of the prototype top speed
-- the force's trains may reach, only for forces below the last level.
local function refresh(force)
  storage.train_speed_caps = storage.train_speed_caps or {}
  local share = factor_of(force) / MAX_FACTOR
  storage.train_speed_caps[force.index] = share < 0.9999 and share or nil
end

local function refresh_all()
  storage.train_speed_caps = {}
  for _, force in pairs(game.forces) do refresh(force) end
end

train_speed.refresh = refresh

--- Top speed of `force`'s trains relative to the vanilla locomotive (1.5 = +50 %).
function train_speed.factor(force)
  local share = storage.train_speed_caps and storage.train_speed_caps[force.index]
  return (share or 1) * MAX_FACTOR
end

-- The Maglev has its full speed from the start: no research changes it.
local function is_maglev(train)
  local movers = train.locomotives
  for _, side in pairs({movers.front_movers, movers.back_movers}) do
    for _, locomotive in pairs(side) do
      if locomotive.name == maglev.LOCOMOTIVE then return true end
    end
  end
  return false
end

--- Caps one train to `share` of its own top speed.
local function cap(train, share)
  local speed = train.speed
  if speed > 0 then
    local limit = train.max_forward_speed * share
    if speed > limit and limit > 0 and not is_maglev(train) then train.speed = limit end
  elseif speed < 0 then
    local limit = train.max_backward_speed * share
    if -speed > limit and limit > 0 and not is_maglev(train) then train.speed = -limit end
  end
end

--- Caps every moving train now (also used by tools/selftest).
function train_speed.cap_all()
  for index, share in pairs(storage.train_speed_caps or {}) do
    local force = game.forces[index]
    if force and force.valid then
      for _, train in pairs(game.train_manager.get_trains{force = force, is_moving = true}) do
        cap(train, share)
      end
    end
  end
end

train_speed.on_init = refresh_all
train_speed.on_configuration_changed = refresh_all

local function on_research(event)
  if string.sub(event.research.name, 1, #PREFIX) == PREFIX then refresh(event.research.force) end
end

train_speed.events = {
  [defines.events.on_research_finished] = on_research,
  [defines.events.on_research_reversed] = on_research,
  [defines.events.on_technology_effects_reset] = function(event) refresh(event.force) end,
  [defines.events.on_force_created] = function(event) refresh(event.force) end,
  [defines.events.on_forces_merged] = function() refresh_all() end,
  [defines.events.on_force_reset] = function(event) refresh(event.force) end,
}

train_speed.on_nth_tick = {
  [CHECK_TICKS] = function()
    if next(storage.train_speed_caps or {}) then train_speed.cap_all() end
  end,
  -- Research changed by a command or another mod without an event.
  [3600] = refresh_all,
}

return train_speed
