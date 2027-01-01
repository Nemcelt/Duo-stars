-- The quality item won in a hard mission: one reward for the whole team. Each
-- connected player chooses an item and its quality, the higher the fewer; when
-- the choices differ, one of them is drawn (owner's choice, 2027-01-01). It
-- waits as long as needed. Kept in storage.missions.choices, oldest first:
--   {votes = {[player index] = {item, quality}}}
-- The window is in scripts/missions/choice-gui.lua.

local state = require("scripts.missions.state")
local catalog = require("scripts.missions.catalog")

local choice = {}

-- How many of each quality.
choice.RANKS = {{quality = "rare", count = 10}, {quality = "epic", count = 3}, {quality = "legendary", count = 1}}

choice.items = catalog.items

--- The quality items won and not given yet.
function choice.waiting()
  local root = state.root()
  root.choices = root.choices or {}
  return root.choices
end

--- Run as the reward of a mission.
function choice.add(_, force)
  table.insert(choice.waiting(), {votes = {}})
  force.print({"duo-stars-mission.choice-waiting"})
end

function choice.count(quality)
  for _, rank in pairs(choice.RANKS) do
    if rank.quality == quality then return rank.count end
  end
end

--- Notes the choice of a player; false when it cannot be had.
function choice.choose(index, item, quality)
  local current = choice.waiting()[1]
  if not (current and choice.count(quality)) then return false end
  for _, entry in pairs(choice.items()) do
    if entry.name == item then
      current.votes[index] = {item = item, quality = quality}
      return true
    end
  end
  return false
end

--- Gives the oldest quality item, drawn among the choices made; returns what
--- was given. Each player counts once: two who agree weigh twice.
function choice.give()
  local current = choice.waiting()[1]
  local voters, same, first = {}, true, nil
  for index, vote in pairs(current and current.votes or {}) do
    if prototypes.item[vote.item] then
      first = first or vote
      same = same and vote.item == first.item and vote.quality == first.quality
      table.insert(voters, index)
    end
  end
  if #voters == 0 then return nil end
  table.sort(voters)
  local index = voters[state.rng()(1, #voters)]
  local vote = current.votes[index]
  table.remove(choice.waiting(), 1)
  local stack = {name = vote.item, quality = vote.quality, count = choice.count(vote.quality)}
  catalog.give(stack, index)
  local player = game.get_player(index)
  state.force().print({same and "duo-stars-mission.choice-given" or "duo-stars-mission.choice-drawn",
    "[item=" .. vote.item .. ",quality=" .. vote.quality .. "]", prototypes.item[vote.item].localised_name,
    prototypes.quality[vote.quality].localised_name, stack.count, player and player.name or ""})
  return stack
end

--- Gives it once every connected player has chosen; true if it was given.
function choice.settle()
  local current, voters = choice.waiting()[1], state.voters()
  if not current or #voters == 0 then return false end
  for _, player in pairs(voters) do
    if not current.votes[player.index] then return false end
  end
  -- Someone who chose and left does not count any more.
  local connected = {}
  for _, player in pairs(voters) do connected[player.index] = current.votes[player.index] end
  current.votes = connected
  return choice.give() ~= nil
end

return choice
