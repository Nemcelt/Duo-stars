-- Lumen changed in 0.23.0: light in colours instead of flux, raw titanium
-- refined on Nauvis instead of plates made on the spot. Players who already
-- live on Lumen keep the recipes their factories run on, next to the new ones
-- (scripts/lumen-legacy.lua); for everyone else these recipes do not exist.
--
-- Old recipes keep their names, so that running machines keep their recipe:
-- the new ones have new names.

local legacy = {}

--- Recipes replaced on Lumen -> the research that used to unlock them.
legacy.replaced = {
  ["duo-stars-titanium-plate"] = "duo-stars-lumen-discovery",
  ["duo-stars-regolith-refining"] = "duo-stars-lumen-refining",
  ["duo-stars-lumen-electronic-circuit"] = "duo-stars-lumen-power",
  ["duo-stars-photonic-processor"] = "duo-stars-lumen-processors",
  ["duo-stars-photonic-fuel"] = "duo-stars-lumen-processors",
  ["duo-stars-photonic-matrix"] = "duo-stars-lumen-rocket",
  ["duo-stars-lumen-silo"] = "duo-stars-lumen-rocket",
  ["duo-stars-lumen-silo-rocket-part"] = "duo-stars-lumen-rocket",
  ["duo-stars-lumen-data"] = "duo-stars-lumen-rocket",
}

--- Recipes of Nauvis that take titanium plates and moved to the research of
--- titanium refining -> the research that used to unlock them.
legacy.moved = {
  ["duo-stars-titanium-gear-wheel"] = "duo-stars-lumen-discovery",
  ["duo-stars-titanium-pipe"] = "duo-stars-lumen-discovery",
  ["duo-stars-titanium-pipe-to-ground"] = "duo-stars-lumen-discovery",
  ["duo-stars-titacier"] = "duo-stars-lumen-discovery",
}

return legacy
