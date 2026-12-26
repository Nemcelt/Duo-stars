-- Runs in data-final-fixes: copies placement rules that Space Age adds to
-- vanilla buildings during its data-updates (after our tiers were generated),
-- such as "needs gravity" or heating on Aquilo, onto every generated tier.

local config = require("prototypes.tiers.config")
local lines = require("prototypes.tiers.lines")

local copied_fields = {"surface_conditions", "heating_energy"}

local all = {}
for _, list in pairs({lines, DuoStars.added_lines}) do
  for _, line in pairs(list) do table.insert(all, line) end
end

for _, line in pairs(all) do
  local entities = data.raw[line.type]
  local source = entities and entities[line.source or line.chain[#line.chain]]
  if source then
    for tier = 1, 6 do
      local generated = not line.chain[tier] and entities["duo-stars-" .. line.id .. "-" .. tier]
      if generated then
        for _, field in pairs(copied_fields) do
          if source[field] ~= nil then generated[field] = table.deepcopy(source[field]) end
        end
      end
    end
  end
end

return config
