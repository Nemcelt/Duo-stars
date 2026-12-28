# Duo Stars et ses planètes : architecture des extensions

Décidé le 4 novembre 2026. Ce document fait référence pour tout mod de planète qui s'ajoute à Duo Stars (Waxo & Magneta est le premier : deux planètes jumelles dans un seul mod).

## Le principe

**Duo Stars est le cœur. Chaque planète est une extension qui s'y déclare.**

1. **Une extension dépend de Duo Stars, jamais l'inverse.** Son `info.json` déclare `"duo-stars >= x.y.z"` (dépendance obligatoire). Duo Stars fonctionne seul, et son code **ne nomme aucune extension** : pas de `mods["wax-o"]` dans Duo Stars.
2. **Sans extension, Duo Stars est identique.** Chaque extension ajoute des choses, elle n'en retire pas (sauf ce qu'elle réserve à sa propre planète, voir « Réservé »).
3. **Une planète installée est obligatoire.** On ne peut pas finir la partie sans y passer. Chaque extension déclare au moins un **verrou** ou une **clé** (voir plus bas). C'est le contraire de Cerys ou Corrundum, qui sont facultatives.
4. **Une planète a son identité.** Ce qui se fabrique sur elle reste sur elle, sauf ce qu'elle exporte volontairement (sa clé), comme les satellites, dont seuls le métal et les données repartent.
5. **On déclare, Duo applique.** L'extension remplit une fiche. Duo Stars applique toutes les fiches au même endroit, avec les mêmes règles.

## Ce que font les autres mods (novembre 2026)

| Mod | Obligatoire ? | Comment |
| --- | --- | --- |
| Cerys, Corrundum | Non | Ne touchent ni aux recettes ni aux recherches du jeu de base |
| Maraxsis | En partie | Son pack est ajouté aux recherches de fin de partie (bord du système solaire) ; un réglage l'enlève |
| Muluna | Oui (par défaut) | Première étape après Nauvis ; son pack entre dans des recherches du jeu de base ; un réglage l'enlève |
| Lignumis | Oui | Planète de départ ; ses packs entrent dans les recherches et les labos |

La plupart utilisent PlanetsLib (lunes, pièces de fusée, outils pour l'arbre de recherche). Duo Stars n'en a pas besoin pour l'instant ; à reconsidérer si on fait des lunes autour des planètes ajoutées.

## La fiche d'une planète

Une extension s'inscrit dans son `data.lua` (ou `data-updates.lua`) :

```lua
DuoStars.register_world{
  name = "wax-o",                 -- la planète (data.raw.planet)
  start = true,                   -- la partie commence ici (voir « Plusieurs planètes de départ »)

  -- Verrou : une recherche de la planète devient prérequise d'une étape du voyage.
  visits = {
    {after = "lumen", discovery = "planet-discovery-wax-o",
     gate = "wax-o-lost-wax-casting", opens = "inner-planets"},
  },

  -- Clé : un objet de la planète entre dans une recette de Duo Stars.
  keys = {
    {item = "wax-o-titanium-casting", into = "duo-stars-frame-5", amount = 2},
  },

  -- Réservé : recettes et bâtiments qui n'existent que sur cette planète.
  local_only = {
    recipes  = {"wax-o-logicire-belt", "wax-o-logicire-underground", "wax-o-logicire-splitter"},
    entities = {"wax-o-logicire-belt", "wax-o-logicire-underground", "wax-o-logicire-splitter"},
  },

  -- Interdit : recettes qu'on ne peut pas fabriquer sur cette planète, par nom
  -- ou par type de bâtiment posé (ici : tous les convoyeurs sauf ceux de « local_only »).
  forbidden = {recipes = {}, entity_types = {"transport-belt", "underground-belt", "splitter",
                                             "loader", "loader-1x1", "lane-splitter", "linked-belt"}},

  -- Variantes : la version locale d'une recette commune, réservée à la planète
  -- et débloquée par les mêmes recherches que l'originale.
  variants = {
    {of = "rocket-part", recipe = "exemple-rocket-part-local"},
  },

  -- Niveaux : Duo Stars fabrique les niveaux 2 à 6 des bâtiments de la planète
  -- (voir « Les niveaux des bâtiments de la planète »).
  tiers = {
    {chain = {"wax-o-melter", "wax-o-induction-melter"}, group = "wax-o-candle-making"},
    {chain = {"wax-o-lost-wax-foundry"}, group = "wax-o-lost-wax", science = {1, 4, 4, 5, 5, 6}},
  },
}
```

Une seconde recette pour un objet courant, si elle n'est pas réservée à sa planète, doit porter `allow_as_intermediate = false` : sinon, en fabrication à la main, le jeu peut la choisir pour l'étape intermédiaire et réclamer les pièces de la planète partout (c'est arrivé à la Pump 2, wax-o 0.6.10).

Tous les champs sont facultatifs, mais un verrou (`visits` avec `gate`) ou une clé (`keys`) est obligatoire (règle 3) : sans, Duo Stars refuse de charger. Un champ inconnu, une recherche, une recette ou un objet qui n'existe pas arrêtent aussi le chargement, avec un message qui nomme la planète.

## Plusieurs planètes de départ

Plusieurs planètes peuvent déclarer `start = true`, par exemple deux planètes jumelles où chaque joueur commence sur la sienne. Duo Stars l'accepte et ne fait rien de plus : `start` sert à documenter la fiche et à vérifier qu'elle est cohérente (vrai ou faux, rien d'autre).

- **Qui atterrit où** est l'affaire de l'extension, dans son `control.lua` : choix du joueur, répartition des suivants, réapparition sur sa planète jusqu'au départ, kits de départ par planète.
- Duo Stars ne déplace jamais un joueur au début de la partie, et son kit de départ (selon la difficulté) reste commun à tous les joueurs.
- Deux extensions qui ne se connaissent pas et déclarent chacune un départ se gênent : chacune voudra placer les joueurs. Une extension qui déclare plusieurs départs les gère ensemble.
- `require("lib.worlds").starts()` (dans `data-final-fixes`) donne la liste des planètes de départ déclarées.

## Les étapes du voyage

Les verrous se posent sur des étapes nommées, que Duo Stars traduit en recherches. Une extension ne cite jamais directement une recherche de Duo Stars : si Duo Stars change, seule la table des étapes change.

| Étape (`after` / `opens`) | Recherche(s) dans Duo Stars | Moment |
| --- | --- | --- |
| `start` | (début de partie) | Avant Nauvis |
| `nauvis` | `space-platform-thruster` | On quitte Nauvis |
| `lumen` | `duo-stars-lumen-survey` | Lumen relevé |
| `inner-planets` | `planet-discovery-vulcanus`, `-fulgora`, `-gleba` | Découverte des planètes intérieures |
| `inner-satellites` | relevés de Cendre, Ion, Muta | Les trois satellites relevés |
| `aquilo` | `planet-discovery-aquilo` (et Givre) | Vers Aquilo |
| `edge` | `promethium-science-pack`, bord du système | Fin de partie |

`visits = {{after = A, discovery = D, gate = G, opens = B}}` veut dire : la recherche D, qui ouvre le voyage vers la planète (par défaut `planet-discovery-<nom>`), demande l'étape A, et la recherche G est prérequise de toutes les recherches de l'étape B. La planète crée elle-même D et G.

## Les clés

Une clé est un objet fabriqué sur la planète et exporté, qui entre dans une recette de Duo Stars. Elle crée une demande durable : il faut garder la planète en activité, comme les satellites.

- Cibles conseillées : les **châssis** et **cartes de commande** de niveau N (`duo-stars-frame-N`, `duo-stars-board-N`), ce qui touche une bonne partie du niveau N sans modifier chaque bâtiment (châssis : machines, fluides, chaleur ; carte : électricité, défense ; et chacun entre dans celui du niveau d'après), ou un pack scientifique.
- Une clé ne vise jamais un niveau débloqué avant que la planète soit accessible.

## Les niveaux des bâtiments de la planète

Chaque famille de bâtiments de Duo Stars a 6 niveaux : le niveau N+1 se fabrique avec le niveau N, les pièces métier de sa famille (`trade`) et un châssis ou une carte de commande de son niveau, et le remplace avec le planificateur d'amélioration. Les bâtiments d'une planète ont les mêmes niveaux avec le champ `tiers` : Duo Stars les fabrique dans son `data-final-fixes`, avec le même générateur, les mêmes tables (`prototypes/tiers/config.lua` : matériaux, tailles, sciences, prérequis, multiplicateurs) et les mêmes noms que ses propres familles.

Chaque entrée de `tiers` est une famille :

| Champ | Obligatoire | Sens |
| --- | --- | --- |
| `chain` | oui | Les bâtiments que l'extension fabrique elle-même, du plus bas au plus haut (au moins un, au plus cinq). Duo Stars fait les niveaux suivants en copiant le dernier. |
| `type` | non | Type du prototype (`assembling-machine`, `furnace`…). Trouvé tout seul ; à donner seulement si deux prototypes portent le même nom. |
| `size` | non | `small`, `medium` ou `large` (quantité de châssis et de cartes, temps de fabrication). Par défaut d'après la taille : 2 cases ou moins, 3, 4 et plus. |
| `stats` | non | Ce qui monte avec le niveau : `crafting` (vitesse de fabrication, par défaut pour les machines et les fours), `mining` (foreuses), `research` (labos), `health` (la vie seulement), ou une fonction `function(proto, base, tier, source)` comme dans `lines.lua`. |
| `group` | non | Les familles d'un même groupe partagent une recherche par niveau ; par défaut, chaque famille a la sienne. Le nom d'un groupe partagé se traduit dans la section `[duo-stars-group]` de l'extension. |
| `id` | non | Nom de la famille (par défaut le premier bâtiment) : les niveaux s'appellent `duo-stars-<id>-<N>`. |
| `label` | non | Nom affiché (par défaut celui du premier bâtiment) : « Fondoir 3 ». |
| `min_science` | non | Niveau de science minimal des packs des recherches (comme `min_science` dans `lines.lua`). |
| `science` | non | Niveau de science de chaque niveau de bâtiment, par exemple `{1, 4, 4, 5, 5, 6}` pour un bâtiment qui n'existe qu'après Lumen (comme les familles de Space Age). |
| `trade` | non | Métier de la famille : chaque niveau demande la pièce métier de son niveau (`config.trade_parts`, faite sur Nauvis) et un seul composant commun, châssis ou carte (`config.trade_generic`) ; un bâtiment `small` ne prend que la pièce métier. `"mechanics"` (roulement : machines, foreuses, bras, trains), `"fluids"` (bloc de vannes : pompes, réservoirs, chimie), `"electric"` (stator : poteaux, production d'électricité), `"heat"` (réfractaire : fours, chaudières, réacteurs) ou `"defense"` (viseur : tourelles, radars). Sans `trade`, châssis et carte (comme les labos et les roboports de Duo Stars). Une autre valeur arrête le chargement. |

Les règles :

- **Les statistiques suivent le dernier bâtiment de la chaîne** : avec `crafting`, la vitesse, la consommation et la vie sont celles du dernier bâtiment multipliées par le rapport des multiplicateurs de Duo Stars entre le niveau et ce bâtiment (`config.multiplier`). Le reste est copié : un bâtiment à combustible reste à combustible, ses catégories, ses fluides et ses modules ne changent pas.
- **Les sciences sont celles de Duo Stars** (`config.science`) : le niveau 2 demande le pack vert, le niveau 4 les données de Lumen, et ainsi de suite. Une planète de départ n'a donc aucun niveau 2 avant Nauvis. Chaque recherche demande aussi celle qui débloque le bâtiment de la planète et celles des châssis et cartes, comme pour les familles de Duo Stars.
- **Réservé** : un niveau copie son bâtiment, conditions de surface comprises. Un bâtiment de `local_only.entities` (ou qui a ses propres conditions) ne se pose donc, à tous ses niveaux, que là où il se pose. Si la recette du même nom qu'un bâtiment de la chaîne est dans `local_only.recipes`, les recettes de ses niveaux ne se fabriquent aussi que sur la planète.
- **Graphismes** : Duo Stars ne fabrique pas de fichiers de peinture pour les graphismes d'une extension ; ses niveaux prennent une **teinte douce** de la couleur du niveau (sprites et icônes, ombres et lueurs à part), avec le numéro du niveau sur l'icône.
- **Amélioration** : si les bâtiments de la chaîne ont la même taille, Duo Stars leur donne un groupe de remplacement rapide (le nom du premier) quand ils n'en ont pas, pour que le planificateur d'amélioration passe d'un niveau à l'autre.
- Les recettes de recyclage des niveaux sont faites comme celles du jeu.
- Les recherches s'appellent `duo-stars-tier-<niveau>-<groupe>` : une par niveau de bâtiment, jamais deux niveaux à la fois ; le niveau de science ne change que ses packs. Un nom de famille ou de groupe déjà pris (par Duo Stars ou une autre planète), un bâtiment inconnu ou un champ inconnu arrêtent le chargement avec un message qui nomme la planète. Une extension ne déclare donc que les bâtiments qui existent (un module absent : on retire la famille).
- Un bâtiment piloté par un script qui le reconnaît par son nom ne doit pas avoir de niveaux : le script ne verrait pas les copies.

## Réserver à une planète (propriété de surface)

Pour chaque planète déclarée, Duo Stars crée une propriété de surface cachée `duo-stars-world-<nom>`, qui vaut 1 sur la planète et 0 ailleurs.

- `local_only` ajoute la condition « au moins 1 » aux recettes et aux bâtiments : ils ne se fabriquent et ne se posent que là.
- Les missions de Nauvis ne demandent jamais un bâtiment du mod qui a créé une planète déclarée, ses niveaux 2 à 6 compris (`scripts/world-buildings.lua`) : rien à déclarer.
- `forbidden` ajoute la condition « au plus 0 » : la recette ne se fabrique pas là.

Les satellites de Duo Stars gardent leur propre propriété (`duo-stars-satellite`, numérotée de 1 à 5).

## Images de Duo Stars

Une extension trouve une image de Duo Stars avec `DuoStars.graphics.path("entity/...")` : le chemin mène au bon pack d'images, ou au dépôt en développement (depuis la 0.18.0).

## Lignes de paliers d'une extension

Une extension qui n'est pas une planète crée une ligne de bâtiments à 6 paliers comme celles de Duo Stars : dans son `data.lua`, `DuoStars.generate_tiers({ligne, ...})` avec les champs de `prototypes/tiers/lines.lua` (depuis la 0.18.1). `DuoStars.tier_stats` donne les calculs communs (vie, consommation). Exemple : la tourelle réparatrice de `duo-stars-qol`.

## Ordre de chargement

1. `data.lua` de Duo Stars : crée la table globale `DuoStars` et `register_world`.
2. `data.lua` / `data-updates.lua` des extensions : créent leurs prototypes et s'inscrivent.
3. `data-final-fixes.lua` de Duo Stars : `lib/worlds.lua` applique toutes les fiches (verrous, clés, réservé, variantes, niveaux des bâtiments, interdit) et vérifie la règle 3, avant la mise à l'échelle des coûts par la difficulté.
4. `data-final-fixes.lua` des extensions : seulement pour des retouches qui ne concernent qu'elles.

## Tests

- `tools\test-load.ps1` de Duo Stars doit passer **sans aucune extension** (Duo Stars identique).
- Chaque extension a son test de chargement avec Duo Stars, qui vérifie : la fiche est appliquée, les verrous sont dans l'arbre, la clé est dans la recette visée, les recettes réservées ne se fabriquent pas ailleurs.

## Planètes déclarées

| Planète | Mod | Place | Verrou | Clé |
| --- | --- | --- | --- | --- |
| Waxo | `wax-o` (mod « Waxo & Magneta ») | Départ ; retour après Lumen | Fonte à cire perdue → planètes intérieures et leurs satellites | Pièce coulée en titane (`wax-o-titanium-casting`) ×2 → châssis de niveau 5 (`duo-stars-frame-5`) |
| Magneta | `wax-o` (jumelle de Waxo) | Départ (l'autre joueur) ; retour après Lumen | Maîtrise du champ → planètes intérieures et leurs satellites | Inductance de précision (`magneta-precision-inductor`) ×2 → carte de commande de niveau 5 (`duo-stars-board-5`) |
