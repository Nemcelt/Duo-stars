-- Where the released graphics live. The mod portal caps the size of a zip, so
-- the big sprites ship in graphics mods that duo-stars requires; everything
-- not listed here ships in duo-stars itself. A development checkout has all
-- the files in graphics/ and loads them from there (lib/graphics.lua).
--
-- Folder of graphics/ -> mod; the longest matching folder wins. Read by
-- tools/package.ps1 too: keep one ["folder"] = "mod" entry per line.
-- When a pack nears the size limit, split it (duo-stars-buildings-2...).
return {
  -- Buildings: every building family not listed below.
  ["entity/families"] = "duo-stars-buildings",

  -- Vehicles: trains, rails and road vehicles.
  ["entity/families/locomotive"] = "duo-stars-vehicles",
  ["entity/families/cargo-wagon"] = "duo-stars-vehicles",
  ["entity/families/fluid-wagon"] = "duo-stars-vehicles",
  ["entity/families/artillery-wagon"] = "duo-stars-vehicles",
  ["entity/families/maglev-locomotive"] = "duo-stars-vehicles",
  ["entity/families/maglev-cargo-wagon"] = "duo-stars-vehicles",
  ["entity/families/maglev-fluid-wagon"] = "duo-stars-vehicles",
  ["entity/families/maglev-charger"] = "duo-stars-vehicles",
  ["entity/families/rail"] = "duo-stars-vehicles",
  ["entity/families/rail-signal"] = "duo-stars-vehicles",
  ["entity/families/rail-chain-signal"] = "duo-stars-vehicles",
  ["entity/families/train-stop"] = "duo-stars-vehicles",
  ["entity/families/car"] = "duo-stars-vehicles",
  ["entity/families/tank"] = "duo-stars-vehicles",

  -- Characters: role armors, role abilities and creatures.
  ["entity/families/armor-pilot"] = "duo-stars-characters",
  ["entity/families/armor-logistician"] = "duo-stars-characters",
  ["entity/families/ability-pilot"] = "duo-stars-characters",
  ["entity/families/ability-logistician"] = "duo-stars-characters",
  ["entity/families/duo-aura"] = "duo-stars-characters",
  ["entity/beetle-golem"] = "duo-stars-characters",
  ["entity/rhino-beetle"] = "duo-stars-characters",
  ["entity/worm-monster"] = "duo-stars-characters",
  ["entity/titan-biter-nest"] = "duo-stars-characters",
  ["entity/titan-spitter-nest"] = "duo-stars-characters",
}
