-- The moons changed: Lumen in 0.23.0 (light in colours, raw titanium refined on
-- Nauvis), Cendre, Ion and Muta in 0.24.0, Givre in 0.25.0 (a puzzle each, and
-- a raw metal refined on Nauvis with a product of their planet), then Cendre, Ion
-- and Muta again in 0.27.0 (harder puzzles, with a fluid each). Players who
-- already live on a moon keep the recipes their factories run on, next to the
-- new ones (scripts/moon-legacy.lua); for everyone else these recipes do not exist.
--
-- Old recipes keep their names, so that running machines keep their recipe:
-- the new ones have new names.
--
-- Per moon, and per moon and generation ("-2": what 0.24.0 to 0.26.0 made):
--   moon      the moon, when the key is not its name
--   replaced  recipes replaced on the moon -> the research that used to unlock them
--   moved     recipes of Nauvis that take its metal and moved to the research of
--             its refining -> the research that used to unlock them

local legacy = {}

legacy.moons = {
  ["duo-stars-lumen"] = {
    replaced = {
      ["duo-stars-titanium-plate"] = "duo-stars-lumen-discovery",
      ["duo-stars-regolith-refining"] = "duo-stars-lumen-refining",
      ["duo-stars-lumen-electronic-circuit"] = "duo-stars-lumen-power",
      ["duo-stars-photonic-processor"] = "duo-stars-lumen-processors",
      ["duo-stars-photonic-fuel"] = "duo-stars-lumen-processors",
      ["duo-stars-photonic-matrix"] = "duo-stars-lumen-rocket",
      ["duo-stars-lumen-silo"] = "duo-stars-lumen-rocket",
      ["duo-stars-lumen-silo-rocket-part"] = "duo-stars-lumen-rocket",
      ["duo-stars-lumen-data"] = "duo-stars-lumen-rocket",
    },
    moved = {
      ["duo-stars-titanium-gear-wheel"] = "duo-stars-lumen-discovery",
      ["duo-stars-titanium-pipe"] = "duo-stars-lumen-discovery",
      ["duo-stars-titanium-pipe-to-ground"] = "duo-stars-lumen-discovery",
      ["duo-stars-titacier"] = "duo-stars-lumen-discovery",
    },
  },
  ["duo-stars-cendre"] = {
    replaced = {
      ["duo-stars-gold-plate"] = "duo-stars-cendre-discovery",
      ["duo-stars-gold-circuit"] = "duo-stars-cendre-processors",
      ["duo-stars-ember-core"] = "duo-stars-cendre-rocket",
      ["duo-stars-cendre-silo"] = "duo-stars-cendre-rocket",
      ["duo-stars-cendre-silo-rocket-part"] = "duo-stars-cendre-rocket",
      ["duo-stars-cendre-data"] = "duo-stars-cendre-rocket",
    },
    moved = {
      ["duo-stars-gold-wire"] = "duo-stars-cendre-discovery",
    },
  },
  ["duo-stars-ion"] = {
    replaced = {
      ["duo-stars-silver-plate"] = "duo-stars-ion-discovery",
      ["duo-stars-ion-cell"] = "duo-stars-ion-processors",
      ["duo-stars-ion-capacitor"] = "duo-stars-ion-processors",
      ["duo-stars-silver-core"] = "duo-stars-ion-rocket",
      ["duo-stars-ion-silo"] = "duo-stars-ion-rocket",
      ["duo-stars-ion-silo-rocket-part"] = "duo-stars-ion-rocket",
      ["duo-stars-ion-data"] = "duo-stars-ion-rocket",
    },
    moved = {
      ["duo-stars-silver-paste"] = "duo-stars-ion-discovery",
      ["duo-stars-argenfer"] = "duo-stars-ion-discovery",
    },
  },
  ["duo-stars-muta"] = {
    replaced = {
      ["duo-stars-mutanium-bar"] = "duo-stars-muta-discovery",
      ["duo-stars-mutant-neuron"] = "duo-stars-muta-processors",
      ["duo-stars-mutant-cortex"] = "duo-stars-muta-rocket",
      ["duo-stars-muta-silo"] = "duo-stars-muta-rocket",
      ["duo-stars-muta-silo-rocket-part"] = "duo-stars-muta-rocket",
      ["duo-stars-muta-data"] = "duo-stars-muta-rocket",
    },
    moved = {
      ["duo-stars-mutanium-rod"] = "duo-stars-muta-discovery",
    },
  },
  ["duo-stars-givre"] = {
    replaced = {
      ["duo-stars-cryonite-crystal"] = "duo-stars-givre-discovery",
      ["duo-stars-cryo-chip"] = "duo-stars-givre-processors",
      ["duo-stars-frost-core"] = "duo-stars-givre-rocket",
      ["duo-stars-givre-silo"] = "duo-stars-givre-rocket",
      ["duo-stars-givre-silo-rocket-part"] = "duo-stars-givre-rocket",
      ["duo-stars-givre-data"] = "duo-stars-givre-rocket",
    },
    moved = {
      ["duo-stars-cryonite-lens"] = "duo-stars-givre-discovery",
      ["duo-stars-cryolithe"] = "duo-stars-givre-discovery",
    },
  },
  ["duo-stars-cendre-2"] = {
    moon = "duo-stars-cendre",
    replaced = {
      ["duo-stars-gold-casting"] = "duo-stars-cendre-processors",
      ["duo-stars-gold-reheating"] = "duo-stars-cendre-processors",
      ["duo-stars-hot-gold-circuit"] = "duo-stars-cendre-processors",
      ["duo-stars-hot-ember-core"] = "duo-stars-cendre-rocket",
    },
    moved = {},
  },
  ["duo-stars-ion-2"] = {
    moon = "duo-stars-ion",
    replaced = {
      ["duo-stars-ion-cell-recharge"] = "duo-stars-ion-processors",
      ["duo-stars-charged-ion-capacitor"] = "duo-stars-ion-processors",
      ["duo-stars-charged-silver-core"] = "duo-stars-ion-rocket",
    },
    moved = {},
  },
  ["duo-stars-muta-2"] = {
    moon = "duo-stars-muta",
    replaced = {
      ["duo-stars-mutanium-seeding"] = "duo-stars-muta-processors",
      ["duo-stars-mutanium-culture"] = "duo-stars-muta-processors",
      ["duo-stars-living-mutant-neuron"] = "duo-stars-muta-processors",
      ["duo-stars-living-mutant-cortex"] = "duo-stars-muta-rocket",
    },
    moved = {},
  },
}

--- True when `recipe` is a recipe of an old moon.
function legacy.is_replaced(recipe)
  for _, moon in pairs(legacy.moons) do
    if moon.replaced[recipe] then return true end
  end
  return false
end

return legacy
