-- Recipes the base game draws with one picture of its own (uranium...): they are
-- drawn again from the icons the items show now. Each layer is {item, scale,
-- shift}: a scale of 0.5 fills the icon, 32 wide. Read by looks.apply_technologies.
return {
  ["uranium-processing"] = {
    {"uranium-ore", 0.3, {0, -7}}, {"uranium-238", 0.28, {-7, 7}}, {"uranium-235", 0.28, {7, 7}},
  },
  ["kovarex-enrichment-process"] = {
    {"uranium-238", 0.42, {-3, -3}}, {"uranium-235", 0.3, {6, 6}},
  },
  ["nuclear-fuel-reprocessing"] = {
    {"depleted-uranium-fuel-cell", 0.36, {-5, -5}}, {"uranium-238", 0.3, {6, 6}},
  },
}
