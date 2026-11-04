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
| Bouclier | Action Bouclier jumelé | Le grand chantier de défense s'appelle **Rempart planétaire** |
| Balise | Balise du jeu (beacon, en français) | Pas de « balise » pour autre chose |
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
| III (avec extension) | Retour sur Waxo et Magneta : verrous, clés du niveau 5 | 8 à 12 h | inchangé | personne : le Rempart planétaire doit tenir seul |
| IV | Vulcanus, Fulgora, Gleba et leurs satellites | 15 à 25 h | inchangé | un joueur : alliages refroidis au glycol, sondes de relevé, Centre de calcul |
| V | Aquilo et Givre | 6 à 10 h | inchangé | un joueur : niveau 6, Phare du duo |
| VI | Bord du système, recherches infinies | 5 à 10 h et plus | inchangé | les deux |

Sans extension, l'acte I n'existe pas et l'acte III se fait sur Nauvis : le Rempart planétaire reste utile pendant les voyages.

## A. Visuel

1. **Tourelle plasma** : un vrai modèle 3D (socle blindé, tête tournante, canon court entouré d'anneaux de confinement, cœur de plasma violet en lueur). Puis la **tourelle jumelée**. *En cours.*
2. **La matière des niveaux.** Aujourd'hui, un niveau ne change que la teinte de sa peinture. On ajoute, par-dessus le sprite, un jeu d'éléments par taille de bâtiment (petit, moyen, grand), le même pour toutes les familles :

   | Niveau | Matière | Ce qu'on voit |
   | --- | --- | --- |
   | 2 | Bronze | Rivets et cerclages bronze |
   | 3 | Verre et silicium | Hublots, voyants bleus |
   | 4 | Titane | Plaques de titane brossé sur les angles |
   | 5 | Or et argent | Liserés dorés, lueur chaude |
   | 6 | Cryonite | Cristaux bleus lumineux (calque de lueur) |

   Les fichiers se font avec `tools/make-graphics.py --only tiers`, comme la peinture. Les familles des extensions les reçoivent aussi (en plus de leur teinte douce).

   *Fait : trois jeux partagés (petit 2×2, moyen 3×3, grand 4×4 et plus, d'après le plus petit côté de la boîte de sélection), dessinés en relief éclairé en haut à gauche par `make-graphics.py`, avec un calque de lueur pour l'or et la cryonite. La place des pièces (deux coins avant symétriques et le sommet) est mesurée sur chaque sprite et écrite dans `prototypes/tiers/material-anchors.lua`. Sans pièces : bâtiments de moins de 2 cases (convoyeurs, bras, poteaux, tuyaux, murs, pompes), équipement, et par choix (`material = false` dans `lines.lua`) le grand poteau, la sous-station, le radar et le paratonnerre. Toutes les icônes de niveau ont une marque de la matière en haut à gauche. Seuls les niveaux générés ont les pièces, comme la peinture : les machines d'assemblage 2 et 3 du jeu gardent leur aspect.*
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
| Soude | Saumure (cellule chlore-soude) | Lavage des minerais |
| Oxygène | Air (séparateur d'air) | Acier à l'oxygène, glycol, acide nitrique |
| Azote | Air (séparateur d'air) | Acide nitrique, soudure sous azote (cartes 3 et 4) |
| Acide nitrique | Oxygène + azote (four à arc) | Explosifs, munitions perforantes, carburant de fusée |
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

- **Lavage des minerais** (usine chimique) : minerai de fer, cuivre, plomb ou étain + soude + eau → minerai concentré, qui donne 50 % de plaques en plus. Facultatif au début, indispensable pour une très grande base.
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

Nouvelles familles dans `lines.lua` : pompe à pétrole, raffinerie, usine chimique, réservoir, pompe côtière, centrifugeuse, balise, locomotive, wagon, wagon-citerne, wagon d'artillerie, artillerie, recycleur, et les bâtiments ci-dessus. Locomotives : vitesse, puissance, freinage. Wagons : capacité.

## C. Pièces métier

Le châssis et la carte de commande restent la base de chaque niveau, en plus petite quantité. Chaque famille ajoute **une pièce de son métier**, faite des matériaux de son niveau. Une table dans `config.lua` donne les pièces par métier et par niveau ; chaque ligne de `lines.lua` dit son métier (`trade = "mechanics"`).

| Métier | Familles | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| Mécanique : **roulement** | Machines d'assemblage, foreuses, bras, locomotives, wagons | Bronze | Bronze et lubrifiant | Titane | Argenfer | Cryolithe |
| Fluides : **bloc de vannes** | Pompes, raffinerie, usine chimique, pompe à pétrole, réservoir, pétrochimie | Tuyaux en bronze | Joints en PVC | Tuyaux en titane | Goldanium | Cryolithe |
| Électricité : **stator** | Poteaux, sous-station, solaire, accumulateurs, machines à vapeur, turbines | Fil d'étain | Gaine en PVC | Titane | Fil d'or | Lentille de cryonite |
| Chaleur : **réfractaire** | Fours, four à alliage, chaudières, réacteur, échangeur | Brique et quartz | Silicium | Titacier | Goldanium | Cryolithe |
| Défense : **viseur** | Tourelles, artillerie, radar, murs | Lentille | Lentille et circuit avancé | Titane | Pâte d'argent | Lentille de cryonite |

Restent sans pièce métier (châssis et carte seuls) : convoyeurs, labos, robots et roboports, équipement. Les convoyeurs suivent déjà les matériaux des astres.

Pour les extensions : le champ `tiers` reçoit un champ facultatif `trade` (sans lui, châssis et carte seuls). À ajouter à `docs/ADDONS.md` quand ce sera codé.

## D. Nauvis, base centrale

### Les chantiers de Nauvis

De grandes constructions posées sur Nauvis, qu'on alimente par étapes comme un silo. Chaque étape demande une grosse commande permanente (pas de minuteur, contrairement aux missions). Une fois fini, le chantier donne un bonus **aux deux joueurs, sur toutes les planètes**. Chacun a son modèle 3D, qui se construit à vue d'étape en étape.

| Chantier | Acte | Bonus |
| --- | --- | --- |
| Réseau ferroviaire | II | Vitesse et freinage des trains, capacité des wagons |
| Rempart planétaire | II (avant le départ) | Murs et tourelles se réparent seuls, portée de l'artillerie, alerte quand Nauvis est attaquée en l'absence de tous |
| Tremplin orbital | II bis (pendant Lumen) | Fusées de Nauvis moins chères, plateformes plus rapides |
| Centre de calcul | IV | Vitesse et productivité des labos |
| Phare du duo | V | Duo à distance renforcé : plus de charges pour le Colis d'urgence et la Veille |

### La sonde de relevé

Chaque relevé de satellite (Lumen, Cendre, Ion, Muta, Givre) demande aussi une **sonde de relevé** lancée par une fusée de Nauvis (recherche à déclencheur « envoyer en orbite »). Le satellite reste autonome : rien n'y arrive. Mais pendant que l'un relève le satellite, l'autre fabrique et lance la sonde. Les noms des recherches de relevé ne changent pas : la table des étapes de `docs/ADDONS.md` reste valable.

### Gisements profonds

- Les gisements de départ de plomb, d'étain et de quartz restent petits. Les gisements riches sont loin, comme sur les satellites : il faut des trains.
- Une nouvelle catégorie de ressource, les **gisements profonds** (fer, cuivre, plomb, étain, pétrole), très riches et loin du départ, qui ne s'exploitent qu'avec les foreuses et les pompes à pétrole de niveau 3 et plus.

### Défense automatisée

- Les attaques grandissent avec la taille de la base et sa pollution, y compris quand personne n'est sur Nauvis.
- Les Titans visent les avant-postes isolés (gisements profonds, gares) : il faut défendre le réseau ferroviaire, pas seulement la base.
- Outils : niveaux de l'artillerie et des wagons d'artillerie, murs et portes à niveaux, tourelle réparatrice, et le Rempart planétaire.

### Trains et robots

- Niveaux des locomotives et des wagons (partie B), gisements profonds loin : le train devient le transport principal.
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
6. Gisements profonds et sonde de relevé.
7. Chantiers de Nauvis.
8. Retouches de Waxo & Magneta.

## Questions ouvertes

- La boucle de glycol ressemble à celle de la fluorocétone d'Aquilo. Différence voulue : elle vient plus tôt, se refroidit à l'eau, et ne sert qu'aux recettes chaudes. À revoir si c'est trop proche.
- Faut-il garder la recette directe gaz naturel → gaz de pétrole pour les toutes premières heures, ou passer tout de suite par l'usine de traitement ?
- Les chantiers remplacent-ils une partie des missions de production, ou s'ajoutent-ils ?
