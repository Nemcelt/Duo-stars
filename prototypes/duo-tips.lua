-- Tips & Tricks: the Duo explained in three entries (Le Duo, Les rôles,
-- L'aura et le Lien), unlocked from the start. Also loads the HUD sprites
-- and styles.

require("prototypes.duo-hud")

data:extend({
  -- Sorted just before the satellites category ("l-[duo-stars]").
  {type = "tips-and-tricks-item-category", name = "duo-stars-duo", order = "l-[duo-stars-a]"},
  {
    type = "tips-and-tricks-item",
    name = "duo-stars-duo",
    category = "duo-stars-duo",
    order = "a",
    is_title = true,
    starting_status = "suggested",
    tag = "[img=duo-stars-hud-aura]",
  },
  {
    type = "tips-and-tricks-item",
    name = "duo-stars-duo-roles",
    category = "duo-stars-duo",
    order = "b",
    indent = 1,
    starting_status = "unlocked",
    tag = "[img=duo-stars-hud-role-valkyrie][img=duo-stars-hud-role-pilot]",
  },
  {
    type = "tips-and-tricks-item",
    name = "duo-stars-duo-aura",
    category = "duo-stars-duo",
    order = "c",
    indent = 1,
    starting_status = "unlocked",
    tag = "[img=duo-stars-hud-shield]",
  },
})
