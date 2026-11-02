local events = require("lib.events")
local difficulty = require("lib.difficulty")

local welcome = {
  events = {
    [defines.events.on_player_created] = function(event)
      local player = game.get_player(event.player_index)
      player.print({"duo-stars.welcome", {"string-mod-setting.duo-stars-difficulty-" .. difficulty.get().name}})
    end,
  },
}

events.register({
  welcome,
  require("scripts.starter-kit"),
  require("scripts.enemies"),
  require("scripts.satellites"),
  require("scripts.repair-turret"),
  require("scripts.adjustable-inserter"),
  require("scripts.duo.bonuses"),
  require("scripts.duo.roles-gui"),
  require("scripts.duo.powers"),
})
