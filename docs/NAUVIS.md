# Nauvis, planète centrale

Décidé le 4 novembre 2026. Ce document fixe la refonte de Nauvis dans Duo Stars : ce qu'on y fait, à quel acte, et ce qu'on y voit. Rien n'est encore codé ; chaque partie dit ce qui change dans les prototypes.

## Pourquoi

- **Nauvis est trop proche du jeu de base.** Trois minerais (plomb, étain, quartz) et deux fluides (gaz naturel, saumure), et le gaz naturel donne directement du gaz de pétrole : c'est un raccourci, pas une difficulté. Le pétrole est celui du jeu de base.
- **Le passage au niveau supérieur se répète.** Niveau N+1 = niveau N + châssis + carte de commande, pour toutes les familles.
- **Des familles n'ont pas de niveaux** : pompe à pétrole, raffinerie, usine chimique, réservoir, pompe côtière, centrifugeuse, balise, trains, artillerie, recycleur.
- **Le joueur resté sur Nauvis attend.** Pendant Lumen, le niveau 4 demande les données de Lumen ; aux actes IV et V, Nauvis ne fait que les sciences du jeu de base et les alliages.
- **Le visuel est pauvre** par rapport à Waxo & Magneta (environ 70 entités dessinées) : la tourelle plasma et la tourelle jumelée sont des recolorations, les niveaux 2 à 6 ne changent que la teinte de leur peinture.

## Le but

Nauvis est la **base centrale** de la partie : une base immense, des trains partout, une défense entièrement automatisée, des milliers de robots. Il y a **presque toujours un joueur sur Nauvis**, et il a toujours quelque chose d'utile à faire, qui aide aussi celui qui voyage.

Les règles :

1. **Pas de matière en double.** Un nouveau nom ne reprend jamais une matière déjà présente dans Duo Stars, dans Space Age ou dans une planète connue (voir « Noms réservés »).
2. **Pas de Bob.** Une dizaine de fluides, quelques bâtiments, chaque produit sert à quelque chose de visible. Mieux vaut cinq chaînes qui se croisent que cinquante recettes.
3. **L'équilibrage reste dans les tables** (`prototypes/tiers/config.lua` et ses nouvelles tables), pas dans les générateurs.
4. **Sans extension, Duo Stars joue pareil** : tout ce document vaut pour Duo Stars seul. Les retouches de Waxo & Magneta sont à part (dernière partie).
5. **Chaque nouveau bâtiment a son modèle 3D** (`tools/models/render.py`), comme le four à alliage.

## Noms réservés

| Nom pris | Par | Conséquence |
| --- | --- | --- |
| Méthane (gelé) | Givre (satellite d'Aquilo), moteur à méthane | Le gaz naturel ne donne pas de « méthane » : on parle de **gaz sec** |
| Ammoniac | Aquilo (Space Age) | Pas d'ammoniac sur Nauvis : l'acide nitrique se fait à l'arc électrique, avec l'air |
| Hydrogène | Waxo (`wax-o-hydrogen`) | L'électrolyse de la saumure ne garde pas l'hydrogène (il est brûlé dans la cellule) |
| Éthanol | Waxo | Pas d'« éthane » à côté : le gaz naturel donne des **LGN** (liquides de gaz naturel) |
| Bobine | Ion (bobine ionique), Magneta (bobineuse, bobines de champ) | La pièce électrique s'appelle **stator** |
| Relais | Waxo & Magneta (le Relais) | La fusée d'un relevé porte une **sonde de relevé** |
| Bouclier | Bouclier Duo (aura Duo) | Le grand chantier de défense s'appelle **Rempart planétaire** |
| Balise | Balise du jeu (beacon, en français) | Pas de « balise » pour autre chose |
| Maglev | Train Maglev (Réseau ferroviaire) | Pas d'autre « Maglev » ; la lévitation reste à Magneta |
| Cryogénique, fluorocétone | Aquilo (Space Age) | Le refroidissement de Nauvis passe par le **glycol** et une tour à eau |
| Saumure | Duo Stars (Nauvis) ; saumure de lithium (Aquilo) | Déjà le cas ; on garde « saumure » seul pour celle de Nauvis |

Avant d'ajouter un nom, chercher dans `locale/fr` de Duo Stars et des extensions connues.

## Les actes

Estimations pour un duo qui connaît le jeu de base (à mesurer avec l'outil de la partie E). « Avec extension » : Waxo & Magneta installé.

| Acte | Contenu | Aujourd'hui | Cible | Sur Nauvis |
| --- | --- | --- | --- | --- |
| I (avec extension) | Waxo et Magneta séparés, reliés par le Relais | 6 à 10 h | inchangé | personne |
| II | Nauvis jusqu'au départ : pétrochimie, niveaux 2 et 3, premiers chantiers | 12 à 18 h | 18 à 25 h | les deux |
| II bis | Lumen (un joueur) | 3 à 5 h | inchangé | l'autre : Tremplin orbital, sonde de relevé de Lumen, gisements profonds, niveau 3 partout |
| III (avec extension) | Retour sur Waxo et Magneta : verrous, clés du niveau 5 | 8 à 12 h | inchangé | personne : les défenses de Nauvis doivent tenir seules |
| IV | Vulcanus, Fulgora, Gleba et leurs satellites | 15 à 25 h | inchangé | un joueur : alliages refroidis au glycol, sondes de relevé, Centre de calcul, Rempart planétaire |
| V | Aquilo et Givre | 6 à 10 h | inchangé | un joueur : niveau 6 puis Phare du duo, après le pack cryogénique (0.25.0) |
| VI | Bord du système, recherches infinies | 5 à 10 h et plus | inchangé | les deux |

Sans extension, l'acte I n'existe pas et l'acte III se fait sur Nauvis.

## A. Visuel

1. **Tourelle plasma** : un vrai modèle 3D (socle blindé, tête tournante, canon court entouré d'anneaux de confinement, cœur de plasma violet en lueur). Puis la **tourelle jumelée**. *En cours.*
2. **La matière des niveaux.** Aujourd'hui, un niveau ne change que la teinte de sa peinture. On ajoute, par-dessus le sprite, un jeu d'éléments par taille de bâtiment (petit, moyen, grand), le même pour toutes les familles :

   | Niveau | Matière | Ce qu'on voit |
   | --- | --- | --- |
   | 2 | Bronze | Rivets et cerclages bronze |
   | 3 | Verre et silicium | Hublots, voyants bleus |
   | 4 | Titane | Plaques de titane brossé sur les angles |
   | 5 | Or et argent | Liserés dorés, lueur chaude |
   | 6 | Cryonite | Peinture obsidienne, liserés argent, cristaux bleus lumineux (calque de lueur) |

   Les fichiers se font avec `tools/make-graphics.py --only tiers`, comme la peinture. Les familles des extensions les reçoivent aussi (en plus de leur teinte douce).

   *Fait : trois jeux partagés (petit 2×2, moyen 3×3, grand 4×4 et plus, d'après le plus petit côté de la boîte de sélection), dessinés en relief éclairé en haut à gauche par `make-graphics.py`, avec un calque de lueur pour l'or et la cryonite. La place des pièces (deux coins avant symétriques et le sommet) est mesurée sur chaque sprite et écrite dans `prototypes/tiers/material-anchors.lua`. Sans pièces : bâtiments de moins de 2 cases (convoyeurs, bras, poteaux, tuyaux, murs, pompes), équipement, et par choix (`material = false` dans `lines.lua`) le grand poteau, la sous-station, le radar et le paratonnerre. Toutes les icônes de niveau ont une marque de la matière en haut à gauche. Seuls les niveaux générés ont les pièces, comme la peinture : les machines d'assemblage 2 et 3 du jeu gardent leur aspect.*

   *Retiré (5 novembre 2026) : en jeu, les pièces collées sur les bâtiments du jeu de base faisaient rapiécé, et une pastille de niveau en mode Alt ne plaisait pas non plus. Remplacé par un modèle 3D propre à chaque famille du jeu de base, qui évolue avec le niveau (`tools/models/families`, `prototypes/looks`).*
3. **Silos des satellites** : chacun le sien (Lumen a déjà son faisceau, à faire pour Cendre, Ion, Muta et Givre).
4. **Chaque nouveau bâtiment de la partie B** a son modèle 3D, avec lueur au travail.

## B. Pétrochimie de Nauvis

Trois sources (gaz naturel, saumure, air), qui se croisent. Les bâtiments du jeu (usine chimique, raffinerie) font une partie des recettes, pour limiter les nouveaux bâtiments.

### Fluides

| Fluide | Fait avec | Sert à |
| --- | --- | --- |
| Gaz sec | Gaz naturel (usine de traitement du gaz) | Gaz de pétrole (moins qu'aujourd'hui), combustible |
| LGN | Gaz naturel (usine de traitement du gaz) | Éthylène |
| Éthylène | LGN (vapocraqueur) | PVC, glycol, plastique (recette plus rentable que celle du jeu) |
| Chlore | Saumure (cellule chlore-soude) | PVC, silane |
| Soude | Saumure (cellule chlore-soude) ; saumure + pierre, sans chlore (usine chimique) | Lavage des minerais, verre à la soude. D'autres recettes sont prévues plus tard, quand le mod sera enrichi (propriétaire, 2026-12-30) |
| Oxygène | Air (séparateur d'air) | Acier à l'oxygène, glycol, acide nitrique, acide sulfurique |
| Azote | Air (séparateur d'air) | Acide nitrique, soudure sous azote (carte 3), câble recuit |
| Acide nitrique | Oxygène + azote (four à arc) | Explosifs, munitions perforantes, carburant de fusée, circuits gravés |
| Silane | Silicium + chlore (usine chimique) | Silicium pur, donc les plaquettes de silicium |
| Glycol / glycol chaud | Éthylène + oxygène + eau (usine chimique) ; refroidi dans la tour de refroidissement | Refroidissement des recettes de niveau 4 et plus (boucle fermée) |

Le soufre vient du gaz acide du traitement du gaz : c'est le soufre du jeu, pas une nouvelle matière.

### Bâtiments

| Bâtiment | Taille | Rôle |
| --- | --- | --- |
| Usine de traitement du gaz | 5×5 | Gaz naturel → gaz sec, LGN, soufre |
| Vapocraqueur | 3×5 (colonne) | LGN → éthylène |
| Cellule chlore-soude | 3×3 | Saumure → chlore, soude |
| Séparateur d'air | 3×5 (colonne) | Électricité seule → oxygène, azote |
| Four à arc | 3×3 | Oxygène + azote → acide nitrique |
| Convertisseur à oxygène | 3×3 | Fonte + oxygène → acier, plus vite qu'au four |
| Tour de refroidissement | 3×3 | Glycol chaud + eau → glycol |

Tous ont leurs niveaux 2 à 6 (famille « pétrochimie », pièce métier « fluides »).

### Chaînes

- **Lavage des minerais** (usine chimique) : minerai de fer, cuivre, plomb ou étain + soude + eau → minerai concentré, qui donne 50 % de plaques en plus. Facultatif au début, indispensable pour une très grande base. *Depuis 0.20.7 : cinq recherches « Rendement du lavage » à +10 % (`config.ore_washing_yield`), 2,25 plaques par minerai au bout, autant que la fonderie sans modules (choix du propriétaire ; doubler le gain de base a été refusé).*
- **Autres façons de faire** (0.22.0, choix du propriétaire après le retour d'un joueur) : câble recuit à l'azote (2 cuivre + 10 azote → 6), circuits gravés (4 fer, 4 cuivre, 4 fils d'étain, 10 acide nitrique → 4, sans câble), verre à la soude (2 quartz + 10 soude → 3, four à alliage), acide sulfurique à l'oxygène (5 soufre, 20 oxygène, 100 eau → 75, sans fer). Chacune s'ajoute à la recette habituelle, économise une matière et a un défaut (un fluide à amener, souvent bien plus de courant) ; elle vient avec la recherche de son fluide.
- **Silicium pur** : la plaquette de silicium passe par le silane. La carte de niveau 3 demande donc chlore et quartz.
- **PVC** : éthylène + chlore. Il entre dans les joints des blocs de vannes et les gaines des stators (partie C).
- **Glycol** : les recettes de niveau 4 et plus qui chauffent (alliages des satellites, Alliage Duo, cartes 4 à 6) prennent du glycol et rendent du glycol chaud, à ramener à une tour de refroidissement. Le four à alliage reçoit des entrées de fluide. *Contrainte technique : Factorio ne sait pas faire consommer un fluide à un bâtiment quelle que soit sa recette ; le refroidissement passe donc par les recettes, pas par les bâtiments.*

### Recherches

| Science | Recherches |
| --- | --- |
| Verte | Traitement du gaz (remplace « Gaz naturel »), Électrolyse de la saumure, Lavage des minerais |
| Bleue | Vapocraqueur et PVC, Silane, Séparateur d'air, Acide nitrique, Convertisseur à oxygène |
| Violette et jaune | Glycol et tour de refroidissement (avant le niveau 4) |

### Niveaux des bâtiments à fluides et des trains

Nouvelles familles dans `lines.lua` : pompe à pétrole, raffinerie, usine chimique, réservoir, pompe côtière, centrifugeuse, balise, artillerie, recycleur, et les bâtiments ci-dessus. Les trains n'ont qu'un niveau (voir « Trains : un seul niveau » plus bas).

### Fait (5 novembre 2026)

*Fait : la pétrochimie côté jeu (`prototypes/petrochemistry/`), les niveaux des bâtiments à fluides et des trains (`prototypes/tiers/lines.lua`). Les sept nouveaux bâtiments ont leur modèle 3D (`tools/models/petrochemistry.py`, planches par `tools/models/petrochemistry_art.py`) ; tout leur aspect est dans `prototypes/petrochemistry/looks.lua`, une entrée par bâtiment. Les icônes des fluides et du PVC sont faites par `tools/make-graphics.py` (`--only icons`).*

**Recettes** (temps à vitesse 1) :

| Bâtiment | Recette |
| --- | --- |
| Usine de traitement du gaz (5×5, 500 kW) | 100 gaz naturel → 60 gaz sec + 30 LGN + 1 soufre (5 s) ; un gisement de gaz donne 30 par cycle, trois fois le pétrole (0.20.5) |
| Usine de produits chimiques | 40 gaz sec → 30 gaz de pétrole (2 s) : 100 gaz naturel donnent 45 gaz de pétrole au lieu de 75 |
| Vapocraqueur (3×5, 750 kW brûlés en gaz sec, 250 kJ par unité) | 30 LGN + 20 vapeur → 20 éthylène (2 s) |
| Cellule chlore-soude (3×3, 1 MW) | 100 saumure → 100 chlore + 40 soude (2 s) ; un gisement de saumure donne 100 par cycle, dix fois le pétrole (0.20.2) |
| Usine de produits chimiques | 100 saumure + 2 pierres → 40 soude (2 s), sans chlore (0.20.7) |
| Séparateur d'air (3×5, 1,5 MW) | rien → 40 oxygène + 60 azote (2 s), pression d'au moins 800 |
| Four à arc (3×3, 2 MW) | 20 oxygène + 20 azote → 20 acide nitrique (2 s) |
| Convertisseur à oxygène (3×3, 600 kW) | 4 plaques de fer + 1 charbon + 20 oxygène → 2 aciers (4 s ; au four : 5 plaques → 2 aciers, 16 s) |
| Tour de refroidissement (3×3, 100 kW) | 100 glycol chaud + 20 eau → 95 glycol (1 s) |
| Usine de produits chimiques | 1 silicium + 20 chlore → 20 silane ; 10 silane → 1 plaquette de silicium (3 s) |
| Usine de produits chimiques | 20 éthylène + 10 chlore → 2 PVC ; 20 éthylène → 3 plastiques (le jeu : 20 gaz de pétrole + 1 charbon → 2) |
| Usine de produits chimiques | 10 éthylène + 10 oxygène → 20 glycol |
| Usine de produits chimiques | 5 minerai (fer, cuivre, plomb, étain) + 10 soude + 20 eau → 5 concentré ; au four, 2 concentrés → 3 plaques (6,4 s) |
| Usine de produits chimiques | 1 soufre + 1 charbon + 10 acide nitrique → 4 explosifs (la recette du jeu, à l'eau, en donne 2) |
| Machine d'assemblage | 2 chargeurs + 1 acier + 1 cuivre + 10 acide nitrique → 3 munitions perforantes (le jeu : 2 chargeurs, 1 acier, 2 cuivre → 2) |

**Recettes existantes changées** : acier : 5 fer → 2 aciers au four et 30 fer fondu → 2 aciers à la fonderie (le jeu : 1), pour toutes les planètes ; plaquette de silicium par le silane (le sel disparaît) ; châssis de niveau 3 : 2 PVC au lieu de 2 plastiques ; carte de niveau 3 : +20 azote (soudure sous azote) ; carburant pour fusée : 10 acide nitrique au lieu de 10 huile légère ; recettes chaudes : Titacier et Argenfer 10 glycol, Goldanium et Cryolithe 15, Alliage Duo 25, cartes 4, 5 et 6 : 10, 15 et 20 glycol, rendus en glycol chaud (le glycol chaud n'est pas multiplié par la productivité). Le four à alliage a une entrée et une sortie de fluide, visibles seulement pour ces recettes ; les cartes 3 à 6 se font en machine d'assemblage 2 et plus (plus à la main). La recette directe gaz naturel → gaz de pétrole est retirée (question ouverte tranchée : l'usine de traitement arrive avec la même recherche verte).

**Recherches** :

| Science | Recherche (nom interne) | Débloque |
| --- | --- | --- |
| Verte | Traitement du gaz (`duo-stars-natural-gas`, nom gardé) | usine de traitement du gaz, traitement, gaz sec → gaz de pétrole |
| Verte | Électrolyse de la saumure (`duo-stars-brine-electrolysis`) | cellule chlore-soude |
| Verte | Lavage des minerais (`duo-stars-ore-washing`) | lavage et fonte des quatre concentrés, soude seule |
| Bleue, spatiale, violette | Rendement du lavage 1 à 5 (`duo-stars-ore-washing-yield-N`) | +10 % de concentré par niveau |
| Verte | Plaquettes de silicium (existante) | silane, plaquette ; demande l'électrolyse |
| Bleue | Vapocraqueur et PVC (`duo-stars-steam-cracking`) | vapocraqueur, éthylène, PVC, plastique à l'éthylène |
| Bleue | Séparation de l'air (`duo-stars-air-separation`) | séparateur d'air |
| Bleue | Acide nitrique (`duo-stars-nitric-acid`) | four à arc, explosifs et munitions à l'acide ; prérequis du carburant pour fusée |
| Bleue | Convertisseur à oxygène (`duo-stars-oxygen-steelmaking`) | convertisseur, acier à l'oxygène |
| Rouge, verte, bleue et espace | Glycol et tour de refroidissement (`duo-stars-glycol`) | glycol, tour, refroidissement ; prérequis de la découverte de Lumen |
| Rouge, verte, bleue et espace | Affinage du titane (`duo-stars-titanium-refining`) | chlorure, éponge et refonte du titane brut de Lumen, pièces en titane, Titacier ; prérequis de Cendre, Ion et Muta (leurs sondes prennent du titane) |

Écarts au plan, décidés en route :

- **Le silane est vert, pas bleu** : les circuits avancés (donc le pack bleu) demandent des plaquettes. Le silane arrive avec la recherche des plaquettes, qui demande maintenant l'électrolyse.
- **Le glycol se recherche au pack d'espace, pas aux packs violet et jaune** : le Titacier (débloqué par l'affinage du titane, juste après Lumen) est refroidi au glycol, et les packs de production et d'utilité n'arrivent qu'avec Aquilo. La découverte de Lumen demande donc la recherche du glycol ; les étapes du voyage gardent leurs noms, la table de `docs/ADDONS.md` reste juste (test de Waxo & Magneta passé).
- **Le four à arc ne prend pas d'eau, ni le glycol** : l'usine de produits chimiques n'a que deux entrées de fluide.
- **Les explosifs et les munitions perforantes gardent leur recette du jeu** (vertes) ; l'acide nitrique donne des recettes de remplacement plus rentables. Le carburant pour fusée, bleu, prend vraiment l'acide nitrique : le départ de Nauvis passe par le four à arc.
- **Pas de fonte ni de minerai de silicium pur** : le silane donne directement la plaquette. Le seul nouvel objet utile partout est le PVC (plus les quatre concentrés).
- **Le séparateur d'air** demande une pression d'au moins 800 (bâtiment et recette) : il marche sur Nauvis, Vulcanus, Fulgora, Gleba, Waxo, Magneta et Muta ; pas sur Aquilo, Lumen, Cendre, Ion, Givre ni les plateformes.
- **Rien de tout cela sur les satellites** : leurs recettes locales ne prennent ni glycol ni fluide nouveau (test d'autonomie passé).

**Niveaux** (groupes de recherche) : Pétrole (pompe à pétrole, raffinerie, usine de produits chimiques), Réservoirs et pompes côtières, Gaz et saumure (usine de traitement du gaz, cellule chlore-soude), Pétrochimie (vapocraqueur, séparateur d'air, four à arc, convertisseur ; niveaux 2 et 3 à la science bleue), tour de refroidissement (à partir de la science 4), Artillerie (tourelle), centrifugeuse (science bleue d'abord), diffuseur de modules (science 4), recycleur. L'artillerie et le recycleur n'existent qu'à l'acte IV : leurs niveaux 2 à 5 demandent la science 5, le 6 la science 6.

| Famille | Ce qui monte par niveau |
| --- | --- |
| Machines (raffinerie, usine chimique, centrifugeuse, les sept nouveaux ; recycleur : `config.fast_lines`) | vitesse ×1,5 à ×3,75 (`config.multiplier`), puissance, vie |
| Pompe à pétrole, pompe côtière | vitesse d'extraction ou de pompage ×1,5 à ×3,75 |
| Réservoir | +25 000 par niveau : 25 000 à 150 000 (`config.storage_tank`) |
| Baril | 500 de chaque fluide, au lieu de 50 dans le jeu de base (`config.barrel_fluid`) |
| Diffuseur de modules | +5 % d'efficacité de diffusion par niveau seulement (×1,25 au niveau 6), même zone et mêmes emplacements |
| Tourelle d'artillerie | un canon par niveau : +6 % de portée (291 cases au niveau 6), +10 % de cadence, +15 % de dégâts |

### Trains : un seul niveau (novembre 2026)

Les niveaux 2 à 6 des locomotives, wagons, wagons-citernes et wagons d'artillerie sont retirés : trop de variantes à gérer pour un gain faible, et un réseau qui mélange les niveaux se lit mal. Les lignes restent dans `lines.lua` avec `tiers = 1`, pour que les trains du jeu gardent leur modèle 3D. Les parties existantes passent sur les trains du jeu (`migrations/0.11.0.json` : entités et objets renommés, les trains restent en place avec leur chargement ; l'excédent d'un wagon plus grand que 40 cases est perdu par le jeu).

- **Vitesse des locomotives** : une recherche à 5 niveaux (`config.locomotive_speed`), +10 % de vitesse maximale chacun (+50 % au niveau 5), de la science verte à la science 6. Le jeu ne sait pas changer la vitesse d'une locomotive en cours de partie : chaque locomotive a dans son prototype la vitesse du niveau 5, et `scripts/train-speed.lua` retient les trains en marche à la vitesse que l'équipe a recherchée (vérifié toutes les 10 ticks, seulement les trains qui roulent, rien du tout quand les 5 niveaux sont faits). Choisi plutôt que des locomotives cachées par niveau échangées sur place : un échange détruit et recrée les locomotives (horaire, interruptions, groupe, attelage, carburant, nom, couleur à recopier, trajet interrompu), alors que ralentir un train ne gêne ni ses freinages ni ses réservations de cantons. Les carburants rapides gardent leur bonus. L'infobulle de la locomotive affiche la vitesse du niveau 5. Les wagons sont rendus au moins aussi rapides pour ne pas retenir un train.
- **Ce que porte un wagon** (`scripts/train-cargo.lua`) : chaque wagon de marchandises et wagon-citerne prend la couleur de son chargement principal (l'objet qui occupe le plus d'emplacements, ou le fluide ; table `lib/cargo-colors.lua`, sinon la couleur sur la carte du minerai d'origine ou la couleur du fluide, sinon gris) et son icône est dessinée sur le toit, dans le monde et sur la carte. Mise à jour au départ d'une gare, à la fermeture de la fenêtre du wagon, et par un tour lent (20 wagons toutes les 6 ticks) : jamais tous les wagons à chaque tick. Un wagon repeint à la main ou qui copie la couleur des gares garde son choix ; deux réglages de carte coupent la couleur et l'icône.

**Coût des packs** (`python tools\cost-report.py`, objets bruts par pack, Normal) : bleu 149,3 → 171,8 (+15 %), violet 335,6 → 385,6 (+15 %), jaune 379,2 → 419,2 (+11 %). Difficile et Extrême restent à ×1,50 et ×3,00. La hausse vient du chlore des plaquettes (la saumure compte par unité). Décembre 2026 : la cellule donne 100 chlore au lieu de 50 (choix du propriétaire, la saumure s'épuisait trop vite en Extrême), et le silane 20 par cycle au lieu de 10 (son choix aussi) : un circuit avancé demande 10 saumure au lieu de 40 et moitié moins de silicium ; bleu 122,1, violet 259,8, jaune 328,5 (calculés).

**Actes** (`python tools\nauvis-report.py`, Normal, Duo Stars seul, après la pétrochimie) :

| Acte | Recherches (Nauvis / mixte / ailleurs) | Labo Nauvis | Labo mixte | Labo ailleurs | Artisanat Nauvis | Artisanat ailleurs | Part de Nauvis (artisanat) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| II chemin | 42 / 0 / 0 | 206,9 k s | 0 s | 0 s | 984,2 k s | 0 s | 100 % |
| II facultatif | 66 / 0 / 0 | 398,8 k s | 0 s | 0 s | 2,01 M s | 0 s | 100 % |
| II **total** | 108 / 0 / 0 | 605,7 k s | 0 s | 0 s | 3,00 M s | 0 s | 100 % |
| II bis chemin | 4 / 0 / 5 | 48,0 k s | 0 s | 6 000 s | 212,4 k s | 15,5 k s | 93 % |
| II bis facultatif | 20 / 2 / 0 | 141,0 k s | 27,0 k s | 0 s | 1,17 M s | 24,9 k s | 98 % |
| II bis **total** | 24 / 2 / 5 | 189,0 k s | 27,0 k s | 6 000 s | 1,38 M s | 40,4 k s | 97 % |
| IV chemin | 13 / 0 / 31 | 279,9 k s | 0 s | 18,0 k s | 948,0 k s | 52,6 k s | 95 % |
| IV facultatif | 10 / 10 / 0 | 48,0 k s | 343,5 k s | 0 s | 2,19 M s | 564,0 k s | 80 % |
| IV **total** | 23 / 10 / 31 | 327,9 k s | 343,5 k s | 18,0 k s | 3,14 M s | 616,7 k s | 84 % |
| V chemin | 12 / 6 / 9 | 30,4 k s | 420,0 k s | 6 000 s | 7,02 M s | 565,9 k s | 93 % |
| V facultatif | 95 / 95 / 0 | 1,24 M s | 3,54 M s | 0 s | 102,17 M s | 11,28 M s | 90 % |
| V **total** | 107 / 101 / 9 | 1,27 M s | 3,96 M s | 6 000 s | 109,19 M s | 11,84 M s | 90 % |
| VI chemin | 2 / 6 / 0 | 3 000 s | 450,0 k s | 0 s | 7,93 M s | 1,21 M s | 87 % |
| VI facultatif | 15 / 59 / 0 | 378,8 k s | 3,73 M s | 0 s | 87,87 M s | 11,69 M s | 88 % |
| VI **total** | 17 / 65 / 0 | 381,8 k s | 4,18 M s | 0 s | 95,80 M s | 12,89 M s | 88 % |

Le rapport a changé de forme depuis la mesure d'avant (chemin et facultatif séparés) : comparer acte par acte avec prudence. Reste pour les modèles 3D : les sept bâtiments, avec lueur au travail (partie A, point 4).

## C. Pièces métier

*Revu en 0.17.1 (choix du propriétaire) : 262 recettes de niveau sur 264 demandaient châssis et carte, la carte faisait 60 à 80 % du coût et la pièce de métier 3 à 7 % à partir du niveau 4. Désormais chaque famille prend sa pièce de métier en double et un seul composant commun : le châssis (mécanique, fluides, chaleur) ou la carte (électricité, défense). Les petits bâtiments (bras, poteaux, pompes, caloducs) ne prennent que leur pièce, la sous-station une seule carte, les robots un châssis seul, et les convoyeurs 5 et 6 comme tous les chargeurs que les métaux de leur niveau. Labos, roboports et équipement gardent les deux. Si c'est trop facile, monter les pièces de métier plutôt que remettre des cartes. La suite décrit la première version.*

Le châssis et la carte de commande restent la base de chaque niveau, en plus petite quantité. Chaque famille ajoute **une pièce de son métier**, faite des matériaux de son niveau. Une table dans `config.lua` donne les pièces par métier et par niveau ; chaque ligne de `lines.lua` dit son métier (`trade = "mechanics"`).

| Métier | Familles | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| Mécanique : **roulement** | Machines d'assemblage, foreuses, bras, centrifugeuses, recycleurs | Bronze | Bronze et lubrifiant | Titane | Argenfer | Cryolithe |
| Fluides : **bloc de vannes** | Pompes, raffinerie, usine chimique, pompe à pétrole, réservoir, pétrochimie | Tuyaux en bronze | Joints en PVC | Tuyaux en titane | Goldanium | Cryolithe |
| Électricité : **stator** | Poteaux, sous-station, solaire, accumulateurs, machines à vapeur, turbines | Fil d'étain | Gaine en PVC | Titane | Fil d'or | Lentille de cryonite |
| Chaleur : **réfractaire** | Fours, four à alliage, chaudières, réacteur, échangeur | Brique et quartz | Silicium | Titacier | Goldanium | Cryolithe |
| Défense : **viseur** | Tourelles, artillerie, radar | Lentille | Lentille et circuit avancé | Titane | Pâte d'argent | Lentille de cryonite |

Restent sans pièce métier (châssis et carte seuls) : convoyeurs, labos, robots et roboports, équipement. Les murs ne prennent ni châssis, ni carte, ni pièce depuis la 0.17.1 : du béton, puis du béton armé et l'alliage du niveau (`config.wall`, choix du propriétaire). Les convoyeurs suivent déjà les matériaux des astres.

Pour les extensions : le champ `tiers` reçoit un champ facultatif `trade` (sans lui, châssis et carte seuls). *Fait : documenté dans `docs/ADDONS.md`, une valeur inconnue arrête le chargement.*

*Fait (5 novembre 2026) : 25 pièces (`prototypes/trade-parts.lua`), débloquées avec les composants de leur niveau (`duo-stars-tier-N-components`), qui demandent donc aussi la recherche de chaque ingrédient (le niveau 3 demande maintenant « Lubrifiant »). Chaque ligne de `lines.lua` dit son métier (`trade`), `config.trade_parts` donne la pièce et sa quantité (1 par petit bâtiment, ×4 moyen, ×10 grand, comme les matériaux), le générateur l'ajoute. Icônes rendues en 3D (`tools/models/trade_parts.py`), avec un anneau ou un socle de la couleur du niveau.*

| Pièce | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- |
| Roulement | 2 bronze, 1 acier (2 s) | 3 bronze, 1 acier, 20 lubrifiant (3 s, machine à fluide) | 2 engrenages en titane, 2 plaques de titane (3 s) | 3 Argenfer, 1 engrenage en titane (4 s) | 2 Cryolithe, 1 Argenfer (5 s) |
| Bloc de vannes | 4 tuyaux en bronze, 1 engrenage en fer (2 s) | 4 tuyaux en bronze, 1 PVC (3 s) | 4 tuyaux en titane, 1 PVC (3 s) | 1 Goldanium, 2 tuyaux en titane (4 s) | 2 Cryolithe, 2 tuyaux en titane (5 s) |
| Stator | 8 fils d'étain, 2 plaques de fer (2 s) | 8 fils d'étain, 1 PVC, 1 acier (3 s) | 2 plaques de titane, 8 fils d'étain, 1 PVC (3 s) | 8 fils d'or, 2 plaques de titane (4 s) | 1 lentille de cryonite, 6 fils d'or (5 s) |
| Réfractaire | 4 briques, 2 quartz (2 s) | 2 silicium, 4 briques (3 s) | 2 Titacier, 4 briques (3 s) | 1 Goldanium, 4 briques (4 s) | 2 Cryolithe, 4 briques (5 s) |
| Viseur | 1 lentille, 2 circuits électroniques (2 s) | 2 lentilles, 1 circuit avancé (3 s) | 2 plaques de titane, 2 lentilles, 1 circuit avancé (3 s) | 2 pâtes d'argent, 2 lentilles (4 s) | 2 lentilles de cryonite, 1 pâte d'argent (5 s) |

Écarts et choix faits en route :

- **Châssis réduit, carte entière** : un niveau prend 0,75 châssis par petit bâtiment (arrondi au-dessus : 1 petit, 3 moyens, 8 grands) au lieu de 1, et toujours 1 carte. La carte fait l'essentiel du coût (carte 4 : 696 bruts, châssis 4 : 172) ; réduire aussi les cartes faisait baisser la mise en place de 10 % aux actes V et VI. Les familles sans métier profitent aussi du châssis réduit.
- **Métiers** : pompe à pétrole en fluides (pas en mécanique) ; centrifugeuse et recycleur en mécanique ; diffuseur, paratonnerre et usine électromagnétique en électricité ; caloduc, fonderie, four à arc et convertisseur à oxygène en chaleur ; tour de refroidissement, usine cryogénique et biochambre en fluides ; tourelle réparatrice, tourelle d'artillerie en défense.
- **PVC dès le niveau 3 et encore au niveau 4** (joints des vannes, gaine du stator), pour garder la pétrochimie utile après Lumen. Lubrifiant au niveau 3 seulement, comme prévu.
- Les pièces ne contiennent pas celle du niveau d'avant (pas d'empilement comme les châssis) : leur coût reste petit, ce sont surtout des métaux des satellites à faire venir.

**Mesures** (Normal, Duo Stars seul). `cost-report.py` : packs inchangés (aucune science ne demande de bâtiment à niveaux). `nauvis-report.py` : labo et chemin inchangés ; mise en place facultative, brut Nauvis : II 24,8 k → 25,0 k (+1 %), II bis 22,7 k → 23,8 k (+5 %), IV 3 010 → 3 297 (+10 %), V 318,8 k → 325,5 k (+2 %), VI 359,7 k → 363,3 k (+1 %) ; brut ailleurs : V 40,7 k → 42,5 k (+4 %), VI 50,1 k → 51,0 k (+2 %). Artisanat total : V 109,19 → 109,20 M s, VI 95,80 → 95,80 M s. Exemples : machine d'assemblage 4 : 5 594 → 5 470 bruts ; tourelle 3 : 1 915 bruts.

## D. Nauvis, base centrale

### Les chantiers de Nauvis

De grandes constructions posées sur Nauvis, qu'on alimente par étapes comme un silo. Chaque étape demande une grosse commande permanente (pas de minuteur, contrairement aux missions). Une fois fini, le chantier donne un bonus **aux deux joueurs, sur toutes les planètes**. Chacun a son modèle 3D, qui se construit à vue d'étape en étape.

| Chantier | Acte | Bonus |
| --- | --- | --- |
| Réseau ferroviaire | II | Train Maglev sur batterie, deux fois et demie plus rapide |
| Rempart planétaire | IV (après l'artillerie) | Portée de l'artillerie |
| Tremplin orbital | II bis (pendant Lumen) | Fusées moins chères, une 2ᵉ aire de réception par planète |
| Centre de calcul | IV | Productivité de la recherche, diffuseurs de modules |
| Phare du duo | V | Capacités rechargées deux fois plus vite, aura Duo entre deux planètes |

*Fait (5 novembre 2026) : `prototypes/projects.lua` (prototypes), `lib/projects.lua` (table d'équilibrage, lue aussi par les scripts), `scripts/projects.lua` (en jeu), modèles 3D dans `tools/models/projects.py`.*

- *Mécanisme : chaque chantier est une machine d'assemblage 7×7, sans modules ni balises, avec sa propre catégorie de recettes, posable seulement sur Nauvis (pression 1000 et aucun satellite, comme la sonde de relevé). Une recette par étape ; chaque fabrication donne un objet caché « commande » que le script retire de la sortie chaque seconde et compte. Le script pose la recette de l'étape en cours et la verrouille ; quand l'étape a ses commandes, il passe à la suivante. Choisi parce que tout passe par le jeu (bras, convoyeurs, trains, pas de fenêtre à part), que les ingrédients d'une commande restent petits, et que la progression se lit dans la fenêtre de la machine. Le silo (pièces de fusée) ne permettait pas plusieurs étapes de recettes différentes.*
- *Bonus : une recherche « scriptée » par chantier (`duo-stars-<chantier>-bonus`), visible dans l'arbre, que le script termine à la dernière étape : ses effets valent pour toute l'équipe, sur toutes les planètes, et ne dépendent plus du bâtiment. Les bonus que le jeu ne sait pas faire sont des lignes « rien » décrites, appliquées par script (recharges et aura du Phare).*
- *La progression appartient à l'équipe, pas au bâtiment : un chantier détruit ou démonté garde ses étapes ; un seul bâtiment par chantier à la fois (le second est rendu à qui le pose), et refusé hors de Nauvis même posé par script.*
- *Visuel : une image par étape (0 à 4). L'étape 0, le chantier vide (dalle de béton, coins à rayures, piquets, grue jaune), est l'image du bâtiment lui-même (fantômes et plans compris) ; le script dessine par-dessus l'image de la dernière étape finie (`rendering.draw_sprite` attaché au bâtiment, détruit avec lui). La grue reste jusqu'à la fin. Icônes des étapes (recettes, fenêtre) et images des recherches rendues avec les mêmes modèles. 25 images, 4 Mo. Limite connue : l'image dessinée par le script passe au-dessus de ce qui se tient juste devant le bâtiment (pas de tri en profondeur des dessins de script).*
- *Fenêtre : un panneau à gauche de la fenêtre de la machine (étapes en icônes, l'étape en cours, barre des commandes, bonus), dans le style des missions. Les actions combinées ne s'y proposent pas (pas de modules ni de balises).*
- *Les chantiers s'ajoutent aux missions (question ouverte tranchée) ; les missions ne demandent jamais un chantier.*

| Chantier | Débloqué par (recherche `duo-stars-<chantier>`) | Étapes (commandes × recette ; 30 s par commande, 60 s à la dernière étape) | Bonus |
| --- | --- | --- | --- |
| Réseau ferroviaire | Signalisation ferroviaire automatisée, béton, composants 3 ; 300 × rouge, vert, bleu | 20 × (50 béton, 10 acier) ; 20 × (25 rails, 5 acier) ; 20 × (10 signaux, 5 signaux de chaîne, 5 circuits avancés) ; 10 × (1 locomotive, 2 wagons, 4 roulements 3) | Débloque le train Maglev (motrice, wagon, citerne, batterie, borne de charge) |
| Rempart planétaire | Artillerie, porte, tourelle laser, composants 3 ; 400 × rouge, vert, militaire, bleu | 20 × (40 murs, 20 béton) ; 20 × (5 portes, 4 tourelles, 1 viseur 3) ; 20 × (3 tourelles laser, 2 viseurs 3) ; 10 × (4 radars, 50 kits de réparation, 10 processeurs) | Portée de l'artillerie +30 % |
| Tremplin orbital | Découverte de Lumen, silo ; 500 × rouge, vert, bleu, espace | 20 × (50 béton armé, 20 acier) ; 20 × (10 structures légères, 2 blocs de vannes 3) ; 20 × (20 carburants pour fusée, 10 PVC) ; 10 × (20 processeurs, 4 stators 3, 2 radars) | Pièces de fusée +50 % de productivité, une 2ᵉ aire de réception par planète |
| Centre de calcul | Relevés de Cendre, Ion et Muta, composants 4 ; 1000 × rouge, vert, bleu, espace | 20 × (40 béton armé, 10 titane) ; 20 × (10 processeurs, 20 fils d'or, 4 pâtes d'argent) ; 20 × (2 blocs de vannes 4, 10 tuyaux en titane) ; 10 × (2 labos, 2 cartes 4, 20 processeurs) | Productivité de la recherche +20 %, diffuseurs de modules +25 % (les zones de rôle et la Forge aussi : elles passent par des diffuseurs cachés) |
| Phare du duo | Relevé de Givre, Goldanium, Alliage Duo (donc l'affinage de la cryonite, après Aquilo), Lien 3 ; 1500 × rouge, vert, bleu, espace | 20 × (50 béton armé, 10 Titacier) ; 20 × (10 Argenfer, 20 acier) ; 20 × (5 Goldanium, 5 Cryolithe) ; 10 × (10 lentilles de cryonite, 5 Alliage Duo, 20 processeurs) | Capacités rechargées deux fois plus vite, aura Duo active même sur deux planètes différentes |

*Le bâtiment vide coûte en plus quelques centaines d'objets (champ `building` de la table). Tous les ingrédients sont des produits finis : la difficulté les renchérit par leur minerai, sans changer le nombre de commandes. Les recherches de déblocage ne demandent que des packs de Nauvis : le joueur resté sur place les fait seul.*

*Écarts au plan :*

- *Vitesse des trains et capacité des wagons : aucun effet de recherche du jeu ne les change. Remplacées par le freinage (+50 %, effet du jeu), des bras de masse plus gros (chargement et déchargement plus rapides en gare) et des rails moins chers. La vitesse vient de la recherche Vitesse des locomotives (partie B, « Trains : un seul niveau ») ; la capacité des wagons ne change pas. Depuis la 0.17.0, tout cela est remplacé par le train Maglev.*
- *Train Maglev (0.17.0 ; table `lib/maglev.lua`, prototypes `prototypes/maglev.lua`, scripts `scripts/maglev.lua`) : 972 km/h (1 166 avant la 0.20.8), deux fois et demie le plafond d'un train standard avec toutes les recherches, 12 MW, sur les rails, gares et signaux du jeu. Il ne brûle pas de carburant : une batterie de 100 MJ, qui revient vide et se recharge à l'infini. La borne de charge (3×3, 10 MW) recharge les batteries vides qu'un bras y met, et tout Maglev arrêté à côté d'elle (un tampon électrique caché dans la borne). Un wagon standard dans la rame la ralentit ; un wagon Maglev n'accélère pas un train standard. Une personne percutée est projetée sur le côté au lieu de mourir. Les recherches de vitesse et la qualité ne changent pas sa vitesse.*
- *Plateformes plus rapides : la poussée est dans les prototypes. Remplacée d'abord par la productivité du carburant de propulseur, puis (0.16.8) par une 2ᵉ aire de réception par planète.*
- *Bonus revus en 0.16.8, trop faibles pour des chantiers facultatifs : Tremplin, Centre de calcul et Phare. Puis, en 0.17.0, le Réseau ferroviaire (train Maglev) et le Rempart, qui ne garde que la portée de l'artillerie et se débloque après elle (choix du propriétaire). Refusés par le propriétaire : bloquer les nouveaux nids près de la base, freinage, bras de masse, rails moins chers, murs qui se réparent seuls, alerte d'attaque, dégâts gagnés en détruisant des nids, tourelle géante unique, dôme qui absorbe les coups.*
- *`tools/nauvis-report.py` compte le Réseau ferroviaire et le Rempart à l'acte V : leurs prérequis du jeu (signalisation automatisée, artillerie) n'y sont exigés par aucun jalon plus tôt (le pack de production demande les rails), même si le Réseau se fait dès l'acte II et le Rempart dès l'acte IV. Le Tremplin tombe bien à l'acte II bis et le Centre de calcul à l'acte IV. Le travail des étapes n'est pas compté par le rapport (seul le bâtiment vide l'est, en mise en place).*

*Mesuré après les chantiers (`python tools\nauvis-report.py`, Normal, Duo Stars seul) :*

| Acte | Recherches (Nauvis / mixte / ailleurs) | Labo Nauvis | Labo mixte | Labo ailleurs | Artisanat Nauvis | Artisanat ailleurs | Part de Nauvis (artisanat) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| II chemin | 42 / 0 / 0 | 206,9 k s | 0 s | 0 s | 984,2 k s | 0 s | 100 % |
| II facultatif | 57 / 0 / 0 | 382,9 k s | 0 s | 0 s | 1,96 M s | 0 s | 100 % |
| II **total** | 99 / 0 / 0 | 589,8 k s | 0 s | 0 s | 2,95 M s | 0 s | 100 % |
| II bis chemin | 7 / 0 / 5 | 55,7 k s | 0 s | 6 000 s | 260,4 k s | 15,5 k s | 94 % |
| II bis facultatif | 29 / 2 / 0 | 179,2 k s | 27,0 k s | 0 s | 1,33 M s | 24,9 k s | 98 % |
| II bis **total** | 36 / 2 / 5 | 234,9 k s | 27,0 k s | 6 000 s | 1,59 M s | 40,4 k s | 98 % |
| IV chemin | 16 / 0 / 31 | 279,9 k s | 0 s | 18,0 k s | 1,07 M s | 53,0 k s | 95 % |
| IV facultatif | 12 / 10 / 0 | 108,0 k s | 343,5 k s | 0 s | 2,42 M s | 564,3 k s | 81 % |
| IV **total** | 28 / 10 / 31 | 387,9 k s | 343,5 k s | 18,0 k s | 3,49 M s | 617,4 k s | 85 % |

### La sonde de relevé

Chaque relevé de satellite (Lumen, Cendre, Ion, Muta, Givre) demande aussi une **sonde de relevé** lancée par une fusée de Nauvis (recherche à déclencheur « envoyer en orbite »). Le satellite reste autonome : rien n'y arrive. Mais pendant que l'un relève le satellite, l'autre fabrique et lance la sonde. Les noms des recherches de relevé ne changent pas : la table des étapes de `docs/ADDONS.md` reste valable.

*Fait (5 novembre 2026) : `prototypes/survey-probes.lua`. Une recherche à déclencheur « envoyer en orbite » ne distingue pas les satellites : chaque satellite a donc sa sonde (objet, recette et recherche `duo-stars-<satellite>-probe`, avec `lumen`, `cendre`, `ion`, `muta`, `givre`). La recette est débloquée par la découverte du satellite et ne se fait que sur Nauvis (pression 1000 et aucun satellite : ni Vulcanus, Fulgora, Gleba, Aquilo, ni les plateformes, ni Waxo à 1100 ni Magneta à 900). La sonde pèse une tonne (une par fusée) et part toute seule dès qu'elle est dans la fusée (`send_to_orbit_mode = "automated"`) ; sa recherche n'a que la découverte comme prérequis et devient un prérequis du relevé. L'ordre marche donc à deux : découverte avant de partir, puis l'un relève le satellite pendant que l'autre fabrique et lance la sonde ; le relevé se termine quand les deux sont faits. Coût (table `PROBES` du fichier, plus les 50 pièces de la fusée) : Lumen 10 structures légères, 10 processeurs, 4 panneaux solaires, 2 radars, 20 PVC, 10 carburants pour fusée ; Cendre, Ion et Muta 20 structures, 20 processeurs, 4 panneaux, 2 radars, 20 plaques de titane (le métal de Lumen), 10 carburants ; Givre 40 structures, 40 processeurs, 4 panneaux, 2 radars, 10 plaques d'or, 10 d'argent, 10 barres de mutanium, 20 carburants. Icônes et images de recherche : modèle 3D (`tools/models/probe.py`), une sonde dorée à deux ailes solaires, avec des feux de la couleur du satellite. Choix : on n'empêche pas par script de lancer une sonde depuis un satellite (il faudrait l'y apporter dans son inventaire ; elle a de toute façon été faite sur Nauvis). `tools/nauvis-report.py` compte maintenant les déclencheurs « envoyer en orbite » comme du travail fait là où l'objet se fabrique, fusée comprise.*

### Gisements profonds

- Les gisements de départ de plomb, d'étain et de quartz restent petits. Les gisements riches sont loin, comme sur les satellites : il faut des trains.
- Une nouvelle catégorie de ressource, les **gisements profonds** (fer, cuivre, plomb, étain, pétrole), très riches et loin du départ, qui ne s'exploitent qu'avec les foreuses et les pompes à pétrole de niveau 3 et plus, après la recherche « Forage profond » (sciences jaune et spatiale).

*Fait (5 novembre 2026) :*

- *Plomb, étain, quartz : gisement de départ plus petit (rayon ×0,8) et richesse qui grandit avec la distance, en plus de celle du jeu (`duo_stars_nauvis_richness` dans `lib/resources.lua` : ×0,6 au départ, ×1 vers 160 cases, ×2 à 560, ×4 à partir de 1 360). Carte de test : plomb près du départ 1 273 par case, contre 5 407 pour le fer.*
- *Gisements profonds (`prototypes/nauvis-resources.lua`) : `duo-stars-deep-iron-ore`, `-copper-ore`, `-lead-ore`, `-tin-ore`, qui donnent le minerai ordinaire, et `duo-stars-deep-crude-oil` (pétrole brut). Catégories `duo-stars-deep` (solide) et `duo-stars-deep-fluid` (pétrole), un seul réglage de carte « Gisements profonds ». Aucun à moins de 450 cases du départ (apparition sur 50 cases), puis richesse ×1 à 450 cases jusqu'à ×4 à 1 950 (`duo_stars_deep_richness`). Densité 30 (fer du jeu : 10), 0,5 gisement par km² (fer : 2,5). Puits profonds : au moins 1 M (333 %). Carte de test (±768 cases) : environ 50 k par case de minerai profond (9 fois le fer), puits profonds de 2,9 M en moyenne (950 %).*
- *Seuls les niveaux 3 à 6 de la foreuse électrique et de la pompe à pétrole les exploitent : `config.deep_mining` (`prototypes/tiers/config.lua`) donne le niveau minimal et la catégorie par famille, le générateur l'ajoute. La grande foreuse de Space Age n'en a pas (elle n'a pas de niveaux).*
- *Recherche « Forage profond » (26 décembre 2026, 0.18.4, choix du propriétaire : le niveau 3 seul arrivait trop tôt) : `duo-stars-deep-mining`, 500 fois les sciences rouge, verte, bleue, jaune et, depuis la 0.20.10 (choix du propriétaire), spatiale (`config.deep_mining.research`), après la foreuse électrique de niveau 3. Elle n'est pas obligatoire pour quitter Nauvis. Aucun effet de recherche du jeu n'ouvre une catégorie de ressource : `scripts/deep-mining.lua` arrête les foreuses et pompes posées sur un gisement profond, avec un état qui dit pourquoi, et les remet en marche à la fin de la recherche. Une sauvegarde qui exploite déjà un gisement profond reçoit la recherche (`migrations/0.18.4.lua`).*
- *Graphismes : minerais du jeu plus sombres avec un reflet violet (sarcelle pour le plomb), `python tools\make-graphics.py --only ores` ; pétrole profond teinté violet. Le test de chargement vérifie : aucun gisement profond à moins de 450 cases, des minerais profonds plus loin, et seuls les niveaux 3 et plus les exploitent.*

### Défense automatisée

- Les attaques grandissent avec la taille de la base et sa pollution, y compris quand personne n'est sur Nauvis.
- Les Titans visent les avant-postes isolés (gisements profonds, gares) : il faut défendre le réseau ferroviaire, pas seulement la base.
- Outils : niveaux de l'artillerie, murs et portes à niveaux, tourelle réparatrice, et le Rempart planétaire.

*Fait (5 novembre 2026) : `scripts/defense.lua`, cinq réglages de carte (modifiables en cours de partie).*

- *Vagues (« Défense : attaques qui grandissent avec la base », oui par défaut) : toutes les 30 minutes environ (réglage de 5 à 240, divisé par la racine du facteur d'expansion de la difficulté, ±25 % au hasard, aucune avant 30 minutes), le nid le plus proche de la base (à moins de 900 cases du point d'apparition) envoie une vague sur la cible militaire la plus proche, sinon sur le centre de la base. Taille : force × facteur de groupe de la difficulté × (bâtiments sur Nauvis / 400 + racine de la pollution totale / 30), au plus 100 et la taille de groupe de la carte ; sous 5, rien. Les unités sont tirées dans la table du nid à l'évolution du moment, comme le jeu. Les Titans s'y joignent tard, selon la difficulté, et seulement s'il y a un nid de Titans à moins de 900 cases. Ça tourne même quand personne n'est sur Nauvis ; rien en mode paisible, sans ennemis, sans nid proche, ni tant que Nauvis n'a pas de base (avec une planète de départ).*
- *Raids de Titans (« Défense : raids de Titans sur les avant-postes », oui par défaut, toutes les 60 minutes environ, aucun avant 60 minutes) : seulement quand l'évolution de Nauvis atteint celle où les Titans apparaissent (`lib/aggression.lua`). Cibles : gares, foreuses et pompes sur gisement profond, à au moins 250 cases de la base et avec un nid de Titans à moins de 600 cases ; 2 Titans (jusqu'à 5 avec l'évolution et la force) et 6 unités d'escorte.*
- *« Défense : force des attaques » (×0,1 à ×5) multiplie les deux. Les vagues des missions de défense restent à part.*

### Trains et robots

- Vitesse des locomotives et wagons qui montrent leur chargement (partie B), gisements profonds loin : le train devient le transport principal.
- Des milliers de robots : les roboports à niveaux existent ; les chantiers et les gisements profonds donnent la surface à couvrir.

## E. Mesurer les actes

Un outil `tools/nauvis-report.py`, sur le modèle de `twin-report.py` de Waxo & Magneta : il lit le dump du test de chargement et donne, pour chaque acte de Duo Stars, les secondes de labo, le coût brut des packs et la mise en place (un exemplaire de chaque bâtiment débloqué). Il sert à vérifier deux cibles :

- l'acte II passe de 12 à 18 h à 18 à 25 h ;
- pendant Lumen, le joueur de Nauvis a au moins autant de travail que celui de Lumen.

Mesuré le 4 novembre 2026, avant la refonte (`python tools\nauvis-report.py`, dump Normal du jour, Duo Stars seul ; écrit `tools/build/nauvis-report.md`). Chaque recherche va au premier acte dont un jalon l'exige (II : `space-platform-thruster` ; II bis : `duo-stars-lumen-survey` ; IV : les relevés de Cendre, Ion et Muta et les packs métallurgique, électromagnétique et agricole ; V : relevé de Givre, Aquilo, pack cryogénique ; VI : pack prométhium), sinon, si aucun jalon ne l'exige, au premier acte où elle devient faisable. « Nauvis » : tous ses packs se font sur Nauvis ou en orbite ; « ailleurs » : aucun ; « mixte » : labos de Nauvis nourris de packs venus d'ailleurs. Artisanat : secondes de recette à vitesse 1 des packs, des déclencheurs et d'un exemplaire de chaque bâtiment débloqué, comptées sur l'astre qui fabrique.

| Acte | Recherches Nauvis / mixtes / ailleurs | Labo Nauvis | Labo mixte | Labo ailleurs | Artisanat Nauvis | Artisanat ailleurs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| II | 99 / 0 / 0 | 635 k s | — | — | 3,37 M s | — |
| II bis | 2 / 2 / 5 | 39 k s | 27 k s | 6 k s | 284 k s | 40 k s |
| IV | 23 / 10 / 31 | 328 k s | 344 k s | 18 k s | 3,09 M s | 617 k s |
| V | 121 / 84 / 9 | 1,30 M s | 3,54 M s | 6 k s | 94 M s | 9,8 M s |
| VI | 17 / 54 / 0 | 382 k s | 3,54 M s | — | 80 M s | 10,5 M s |

- **Pendant Lumen, Nauvis n'a presque rien de neuf.** Sur les 39 k s de labo « Nauvis » de l'acte II bis, 30 k s sont `duo-stars-lumen-discovery`, faite avant de partir ; il reste `duo-stars-shared-satchel` (9 k s) et deux recherches qui attendent les données de Lumen (`duo-stars-rocket-cost-1`, `duo-stars-tier-4-components`, 27 k s). Le joueur resté ne peut qu'avancer des recherches d'actes suivants déjà faisables (20, 124 k s, dont 90 k s pour les découvertes des trois satellites, qui attendent la fin du relevé de Lumen ; le reste, ce sont des recherches rouges et vertes bon marché comme `logistics`, `railway` ou `electric-mining-drill`, qu'aucun jalon n'exige avant l'acte IV et qu'on fait en vrai dès l'acte II) ou rattraper le facultatif de l'acte II (445 k s, niveaux 2 et 3). Lumen, lui, demande 6 k s de labo et environ 40 k s d'artisanat.
- **À l'acte IV, Nauvis fabrique 83 % de l'artisanat, mais ce sont les packs du jeu de base** (rouge, vert, bleu, espace) des recherches de découverte et des recherches mixtes ; le chemin propre à Nauvis se réduit aux découvertes (180 k s pour les trois planètes, 90 k s pour les trois satellites). Les 31 recherches « ailleurs » sont presque toutes à déclencheur.
- Les packs de production et d'utilité n'entrent qu'à l'acte V (découverte d'Aquilo) : c'est là que tombe tout le facultatif des niveaux 4 à 6, d'où les chiffres de V et VI.
- Le modèle fait l'objet là où il peut se faire avec les ressources locales, sinon il l'importe (les satellites n'importent rien). Une recherche exigée par un acte suivant reste comptée dans cet acte, même si elle est faisable plus tôt (ligne « Déjà faisables » du rapport).

*Mesuré le 5 novembre 2026, après la pétrochimie, les pièces métier et la sonde de relevé (même outil, Normal, Duo Stars seul), acte II bis :*

| Acte | Recherches (Nauvis / mixte / ailleurs) | Labo Nauvis | Labo mixte | Labo ailleurs | Artisanat Nauvis | Artisanat ailleurs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| II bis chemin | 7 / 0 / 5 | 55,7 k s | 0 s | 6 000 s | 260,4 k s | 15,5 k s |
| II bis total | 34 / 2 / 5 | 204,9 k s | 27,0 k s | 6 000 s | 1,47 M s | 40,4 k s |

*Le chemin de Lumen demande maintenant sur Nauvis la sonde et sa fusée (déclencheurs : 11,3 k bruts, 35,2 k s d'artisanat) et ce qu'il faut pour la faire (PVC donc vapocraquage et gaz naturel, glycol, radar, énergie solaire). Le joueur de Nauvis a plus d'artisanat sur le chemin (260 k s) que celui de Lumen (15,5 k s), en plus des gisements profonds à ouvrir avec le niveau 3.*

## Waxo & Magneta

- **L'acte I ne change pas** : aucune science verte avant Nauvis, donc rien de la pétrochimie.
- **Les étapes du voyage ne changent pas** (les recherches de relevé gardent leur nom) : la table de `docs/ADDONS.md` reste juste. À vérifier avec le test de chargement de Waxo & Magneta.
- **Variantes possibles**, déclarées par l'extension (champ `variants`) : un roulement graissé à la graisse de cire, réservé à Waxo, moins cher ; un stator à moteur électrique, réservé à Magneta.
- Les familles de Waxo et Magneta peuvent dire leur métier (`trade`) dans leur fiche.
- L'hydrogène reste propre à Waxo : Nauvis n'en produit pas.

## Ordre de réalisation

1. Tourelle plasma (en cours), puis tourelle jumelée.
2. Matière des niveaux.
3. `tools/nauvis-report.py`, pour mesurer avant de changer.
4. Pétrochimie, niveaux des bâtiments à fluides et des trains.
5. Pièces métier.
6. Gisements profonds et sonde de relevé. *Fait, sauf la défense automatisée.*
7. Chantiers de Nauvis. *Fait, avec la défense automatisée.*
8. Retouches de Waxo & Magneta.

## Questions ouvertes

- La boucle de glycol ressemble à celle de la fluorocétone d'Aquilo. Différence voulue : elle vient plus tôt, se refroidit à l'eau, et ne sert qu'aux recettes chaudes. À revoir si c'est trop proche.
- Faut-il garder la recette directe gaz naturel → gaz de pétrole pour les toutes premières heures, ou passer tout de suite par l'usine de traitement ? *Tranché : retirée, l'usine arrive avec la même recherche verte.*
- Les chantiers remplacent-ils une partie des missions de production, ou s'ajoutent-ils ? *Tranché : ils s'ajoutent.*
