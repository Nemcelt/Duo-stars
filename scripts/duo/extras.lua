-- Duo research effects: Relief (respawn next to your partner with your
-- inventory) and Shared satchel (20 slots both players can reach anywhere).

local state = require("scripts.duo.state")

local extras = {}

local SATCHEL_SIZE = 20

function extras.satchel(force)
  local root = state.root()
  root.satchels = root.satchels or {}
  local satchel = root.satchels[force.index]
  if not (satchel and satchel.valid) then
    satchel = game.create_inventory(SATCHEL_SIZE, {"duo-stars-gui.satchel"})
    root.satchels[force.index] = satchel
  end
  return satchel
end

function extras.open_satchel(player)
  if not state.researched(player.force, "duo-stars-shared-satchel") then return end
  player.opened = extras.satchel(player.force)
end

extras.events = {
  [defines.events.on_pre_player_died] = function(event)
    local player = game.get_player(event.player_index)
    if not (player.character and state.researched(player.force, "duo-stars-relief")) then return end
    state.player(player.index).death = {surface = state.physical_surface(player).index,
      position = state.physical_position(player), tick = game.tick}
  end,

  [defines.events.on_player_respawned] = function(event)
    local player = game.get_player(event.player_index)
    local record = state.player(player.index)
    local death = record.death
    record.death = nil
    if not (death and player.character and state.researched(player.force, "duo-stars-relief")) then return end

    -- Get the inventory back from the corpse.
    local surface = game.get_surface(death.surface)
    if surface then
      local corpses = surface.find_entities_filtered{position = death.position, radius = 3, type = "character-corpse"}
      for _, corpse in pairs(corpses) do
        if corpse.character_corpse_player_index == player.index then
          local inventory = corpse.get_inventory(defines.inventory.character_corpse)
          for i = 1, #inventory do
            if inventory[i].valid_for_read then
              local inserted = player.insert(inventory[i])
              if inserted >= inventory[i].count then inventory[i].clear() else inventory[i].count = inventory[i].count - inserted end
            end
          end
          if inventory.is_empty() then corpse.destroy() end
        end
      end
    end

    -- Respawn next to the partner.
    local partner = state.partner(player)
    if partner and partner.connected and partner.character then
      local surface = state.physical_surface(partner)
      local position = surface.find_non_colliding_position(player.character.name, state.physical_position(partner), 10, 0.5)
      if position then player.teleport(position, surface) end
    end
  end,
}

return extras
