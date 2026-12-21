-- Crafting-menu rows for vanilla items with no tier line: the twelve modules
-- (three levels each) would run over the 10-column grid, so two kinds share a
-- row of six, level 1 always in the same column. Tier lines get their rows in
-- prototypes/tiers/generator.lua.

local ROWS = {
  {"speed", "efficiency"},
  {"productivity", "quality"},
}

local vanilla = data.raw["item-subgroup"]["module"]
if vanilla then
  for index, kinds in ipairs(ROWS) do
    local row = "duo-stars-row-modules-" .. index
    data:extend({{type = "item-subgroup", name = row, group = vanilla.group, order = vanilla.order .. "-" .. index}})
    for _, kind in ipairs(kinds) do
      for level = 1, 3 do
        local module = data.raw.module[level == 1 and kind .. "-module" or kind .. "-module-" .. level]
        if module and not module.hidden then module.subgroup = row end
      end
    end
  end
end
