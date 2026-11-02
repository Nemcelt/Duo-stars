local difficulty = require("lib.difficulty")
local starter_kit = require("scripts.starter-kit")

script.on_init(function()
  starter_kit.on_init()
end)

script.on_event(defines.events.on_player_created, function(event)
  local player = game.get_player(event.player_index)
  if not player then return end
  player.print({"duo-stars.welcome", {"string-mod-setting.duo-stars-difficulty-" .. difficulty.get().name}})
end)
