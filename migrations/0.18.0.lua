-- The adjustable inserter panel left Duo Stars: remove one left open in the save.
for _, player in pairs(game.players) do
  local panel = player.gui.relative["duo_stars_inserter"]
  if panel then panel.destroy() end
end
storage.inserter_panel = nil
