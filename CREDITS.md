# Credits

The code of Duo Stars and its original graphics are under the MIT licence
(see [LICENSE](LICENSE)), with two exceptions:

- Graphics derived from Factorio and Space Age sprites by Wube Software (all
  of `graphics/paint/`, and the recoloured ores, turrets and icons) stay
  Wube's and may only be used in Factorio mods, under Wube's terms.
- The creature sprites below are rendered from third-party 3D models with
  `tools/creatures` and keep the licence of their model.

| Creature | Model | Author | Licence | Changes |
| --- | --- | --- | --- | --- |
| Titan biter | [A Rhino beetle](https://sketchfab.com/3d-models/a-rhino-beetle-83b3e7f2c3d84678a06d68d360efac50) | aaadragon | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Recoloured, rendered to sprites |
| Titan spitter | [Worm Monster](https://sketchfab.com/3d-models/worm-monster-5563066315694125b741901681d387c5) | CR!STALLL | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Recoloured, rendered to sprites |
| Boss (Colossus) | [Beetle Golem](https://opengameart.org/content/beetle-golem) | killyoverdrive (model), Dm3d (animations) | [CC-BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | New lava-crack material, rendered to sprites; the derived sprites in `graphics/entity/beetle-golem` are under CC-BY-SA 3.0 too |

## Code and ideas

- **Merged chests** (`scripts/merge-chests.lua`, `prototypes/merge-chests.lua`):
  the merge tool and its mechanics follow the
  [Merging Chests](https://github.com/Atria1234/WideChests) mod by Atria (MIT).
  It covers merging the largest rectangles first, splitting with shift,
  moving items, the red bar and circuit wires. The code was written for
  Duo Stars, and the graphics are Duo Stars' own.
