# Duo Stars

Refonte de Factorio 2.1 + Space Age pensée pour deux joueurs : bâtiments à 6 niveaux, nouveaux minerais, un satellite près de chaque planète, rôles et actions combinées, difficulté configurable.

*Overhaul for Factorio 2.1 + Space Age, designed for two players: 6-tier buildings, new ores, a satellite near each planet, roles and combined actions, configurable difficulty.*

Cahier des charges : Duo Stars – Cahier des charges.

## Contenu

| Domaine | Ce que fait le mod |
| --- | --- |
| Difficulté | Normal, Difficile (coûts ×1,5), Extrême (coûts ×3), Personnalisé. Le multiplicateur porte sur la facture totale de minerai et de recherche. Les ennemis attaquent plus souvent et plus fort ; les tempêtes de Fulgora s'intensifient. Vers à portée réduite en Normal (×0,8) et Difficile (×0,9). Titans (mordeur, cracheur, ver) au-dessus des behemoths, plus tôt et plus nombreux selon la difficulté ; ennemis de qualité, de plus en plus fréquents. |
| Bâtiments | 6 niveaux par famille. Les bâtiments du jeu deviennent les premiers niveaux, y compris pompe à pétrole, raffinerie, usine chimique, réservoir, pompe côtière, centrifugeuse, diffuseur de modules (+5 % d'efficacité par niveau seulement), recycleur, tourelle d'artillerie (portée, cadence et dégâts), et les sept bâtiments de la pétrochimie ; le niveau N+1 se fabrique avec le niveau N, des châssis et des cartes de commande de son niveau, et une pièce de son métier : roulement (machines, foreuses, bras), bloc de vannes (pompes, réservoirs, pétrole, gaz, pétrochimie), stator (poteaux, électricité), réfractaire (fours, chaudières, réacteurs) ou viseur (tourelles, artillerie, radars, murs), faite des matériaux du niveau (bronze, PVC, titane, métaux des satellites, Cryolithe) ; convoyeurs, labos, robots et équipement n'en ont pas. Il remplace le niveau N avec le planificateur d'amélioration. Chaque famille du jeu de base a son propre modèle 3D (`tools/models/families`), qui évolue avec le niveau : même silhouette, couleur du niveau, puis équipement en bronze (2), hublots et voyants (3), blindage de titane (4), liserés d'or et conduits lumineux (5), cristaux de cryonite et cœur d'énergie (6) ; icônes et images de recherche viennent des mêmes rendus. Les planètes ajoutées par une extension déclarent leurs propres familles (`tiers`, voir docs/ADDONS.md) : mêmes niveaux, mêmes châssis, cartes et sciences, avec une teinte douce du niveau. |
| Logistique | Convoyeurs de 15 à 150 objets par seconde, souterrains de 50 à 75 cases, chargeurs 1×1 par niveau de convoyeur (modèle 3D), chaque niveau fait des matériaux du dernier astre visité (T1-T3 Nauvis, lubrifiant au T3 seulement, T4 Lumen, T5 Cendre/Ion/Muta, T6 Givre/Aquilo). Tuyaux en fer, bronze et titane, souterrains de 50, 75 et 100 cases, bras réglables (prise et dépôt à 1, 2 ou 3 cases), piles de 2000 (réglable). Trains à un seul niveau : la recherche Vitesse des locomotives (5 niveaux, +10 % de vitesse maximale chacun) accélère tous les trains ; chaque wagon de marchandises et wagon-citerne montre l'icône de son chargement sur le toit (et sur la carte), sans qu'on ait à l'ouvrir, et prend la couleur du minerai ou du fluide qu'il transporte (réglages de carte pour couper la couleur ou l'icône ; un wagon repeint à la main garde sa couleur). Réservoirs +25 % par niveau. |
| Alliages et pièces | Four à alliage : bronze (cuivre + étain), silicium (quartz + charbon), Titacier (acier + titane), Argenfer (fer + argent), Goldanium (or + mutanium), Cryolithe (cryonite + silicium), Alliage Duo (les quatre). Pièces par métal : fil d'étain, engrenages et tuyaux en bronze et en titane, verre, lentilles, blindage en plomb, fil d'or, pâte d'argent, tiges de mutanium, lentilles de cryonite. Les bâtiments de niveau 2 à 6 se font avec un châssis, une carte de commande et une pièce métier de leur niveau. Beaucoup de recettes du jeu de base, dont les sciences des planètes, demandent ces matériaux. |
| Ressources | Nauvis : plomb, étain, quartz, gaz naturel, saumure, et l'air ; petits gisements de plomb, d'étain et de quartz au départ, plus riches en s'éloignant. Gisements profonds sur Nauvis (fer, cuivre, plomb, étain, pétrole) : environ 9 fois plus riches, aucun à moins de 450 cases du départ, exploités seulement par les foreuses électriques et les pompes à pétrole de niveau 3 et plus ; un réglage de carte « Gisements profonds ». Satellites : titane (Lumen), or (Cendre), argent (Ion), mutanium (Muta), cryonite (Givre). |
| Pétrochimie | Sur Nauvis, trois sources qui se croisent. Le gaz naturel passe par l'usine de traitement du gaz (gaz sec, LGN, soufre) : le gaz sec donne le gaz de pétrole et chauffe le vapocraqueur, qui fait de l'éthylène avec les LGN. La cellule chlore-soude sépare la saumure en chlore et soude ; le séparateur d'air fait oxygène et azote avec de l'électricité seule (pas sans atmosphère) ; le four à arc en tire l'acide nitrique. Produits : PVC (châssis de niveau 3), plastique à l'éthylène, silane (toutes les plaquettes de silicium), minerai concentré (lavé à la soude, +50 % de plaques), acier au convertisseur à oxygène, explosifs et munitions perforantes à l'acide nitrique, carburant pour fusée (acide nitrique au lieu d'huile légère), cartes de niveau 3 soudées sous azote. À partir du niveau 4, les recettes chaudes (alliages des satellites, cartes 4 à 6) prennent du glycol et le rendent chaud : il se refroidit à l'eau dans la tour de refroidissement. Les sept nouveaux bâtiments ont leur modèle 3D, avec lueur, lumière et animations au travail (flamme de torchère, arc, étincelles, ventilateur, vapeur). |
| Satellites | Lumen ouvre le premier voyage ; chaque autre satellite doit être relevé avant d'atterrir sur sa planète. Chaque relevé demande aussi une sonde de relevé, fabriquée sur Nauvis et lancée par une fusée de Nauvis : pendant que l'un relève le satellite, l'autre construit et lance la sonde. Chaque satellite est autonome : on y arrive les mains vides et on en repart avec une fusée de 10 pièces bâtie sur place (ressources, bâtiments, recettes et silo propres au satellite). Ce qui y est fabriqué y reste, sauf son métal et ses données. Relever un satellite donne un bonus durable (vitesse de fabrication, inventaire, productivité minière, vitesse des labos et robots, santé, bras). Lumen, lune de lumière : régolithe, cristaux lumineux, titane, charbon, Prisme et lanterne à flux. Cendre : scories, cendre ardente, or, creuset. Ion : débris ionisés, cristaux ioniques, argent, bobine, paratonnerres. Muta : limon, biomasse, mutanium, cuve de mutation. Givre, gelé comme Aquilo : moraine, méthane gelé, cryonite, cryo-forge et braseros pour chauffer. Carte de 2048 cases : gisements d'environ 400k autour de l'atterrissage, de plus en plus riches en s'éloignant (jusqu'à 50M), à aller chercher en train avec le carburant du satellite. |
| Défense | Tourelle plasma, tourelle réparatrice, tourelle jumelée, 6 niveaux de tourelles à balles, laser, Tesla, plasma et lance-roquettes (cadence ou dégâts et +2 de portée par niveau, +3 pour le lance-roquettes, tourelle de siège ; recherches du jeu valables pour tous les niveaux), niveaux de paratonnerres. Défense automatisée de Nauvis : des vagues qui grandissent avec la base et sa pollution, même quand personne n'y est, et des raids de Titans sur les avant-postes isolés (gares, gisements profonds) ; réglages de carte « Défense ». |
| Chantiers | Sur Nauvis, cinq grands bâtiments 7×7 posés une seule fois et alimentés par étapes comme un silo, sans minuteur (en plus des missions) ; chacun se construit à vue (modèle 3D, une image par étape). Fini, il donne un bonus aux deux joueurs sur toutes les planètes : Réseau ferroviaire (acte II : freinage, bras de masse, rails moins chers), Rempart planétaire (acte II : murs et tourelles qui se réparent seuls, portée de l'artillerie, alerte quand Nauvis est attaquée en votre absence), Tremplin orbital (pendant Lumen : fusées de Nauvis moins chères, carburant de propulseur), Centre de calcul (acte IV : vitesse et productivité des labos), Phare du duo (acte V : +2 charges, Œil et Colis rechargés plus vite). |
| Équipement | 6 niveaux pour batteries, boucliers, exosquelettes, lasers, roboports, panneaux et réacteurs portatifs ; deux armures supplémentaires. |
| Duo | Rôles (Ingénieur, Logisticien, Pilote), synergie, relais d'absence, Reconversion, Lien, Maîtrise, Relève, Sacoche commune, Double compétence. Duo à distance, pour s'aider d'une planète à l'autre : dès Lien 1, les actions sur les machines se lancent sur la planète du partenaire en vue à distance (un cadeau, sans qu'il ait à appuyer), Œil du duo (vue à distance sur lui, gratuit) et Colis d'urgence (la pile en main part dans son inventaire, 1 ⚡) ; Lien 2, Veille (un Bouclier jumelé d'un clic quand sa base est attaquée) ; Lien 3, Synchro (chacun appuie de son côté : foreuses et laboratoires plus rapides sur les deux bases). |
| Actions combinées | Surcharge, Forage tandem, Eurêka, Bouclier jumelé, Cri de ralliement, Frappe combinée, Réacteur synchronisé : déclenchées à deux, avec une réserve de charges. |
| Recherches infinies | Productivité par recette, dégâts plasma, cadence de tir, labos, robots, bras, personnage. Pièces de fusée jusqu'à 50 % moins chères, 10 % par satellite relevé. |
| Missions | De temps en temps, une mission de production sur Nauvis (seulement quand un joueur s'y trouve : avec une planète de départ, à partir de l'acte II), calibrée sur le rythme de la base. Le minuteur part quand tous les joueurs sont prêts ; aucune pénalité en cas d'échec. Missions de boss : le Colosse marche sur la base avec une escorte. Réglages de carte « Missions » ; conception : Duo Stars – Missions. |

## Structure

| Dossier | Rôle |
| --- | --- |
| `settings.lua` | Réglages de démarrage |
| `data.lua`, `data-final-fixes.lua`, `prototypes/` | Prototypes ; `prototypes/tiers/config.lua` est la table d'équilibrage des niveaux |
| `control.lua`, `scripts/` | Scripts en jeu (rôles, actions, tourelles, satellites, missions, chantiers, défense, trains) |
| `lib/` | Fonctions partagées (difficulté, graphismes, satellites, énergie) |
| `graphics/` | Graphismes du mod, générés par `tools/make-graphics.py` |
| `locale/en`, `locale/fr` | Tous les textes |
| `tools/` | Tests et outils, non publiés |

## Outils

Fermer Factorio avant de lancer les tests.

| Commande | Rôle |
| --- | --- |
| `powershell -ExecutionPolicy Bypass -File tools\test-load.ps1 [-Difficulty hard] [-FromZip]` | Charge le mod dans un Factorio isolé, vérifie que chaque image du mod existe, génère une carte, vérifie ressources, satellites et actions, puis simule 600 ticks |
| `python tools\cost-report.py` | Coût en matières premières de chaque science, par difficulté |
| `python tools\nauvis-report.py [--difficulty hard]` | Rythme des actes de Duo Stars seul, d'après le dump du test de chargement : secondes de labo, coût brut et secondes d'artisanat des packs, mise en place, et ce qui se fait sur Nauvis ou ailleurs ; écrit `tools/build/nauvis-report.md` (voir docs/NAUVIS.md, partie E) |
| `python tools\check-locale.py` | Traductions manquantes en anglais ou en français |
| `python tools\merge-locale.py` | Fusionne les sections en double des fichiers de traduction |
| `powershell -ExecutionPolicy Bypass -File tools\package.ps1` | Construit `dist\duo-stars_<version>.zip` pour le portail |
| `powershell -ExecutionPolicy Bypass -File tools\make-thumbnail.ps1` | Redessine `thumbnail.png` |
| `python tools\make-graphics.py [--preview apercu.png] [--only missions\|tiers\|satellites\|icons\|ores]` | Régénère `graphics/` (minerais, matériaux, satellites, tourelles, Titans, interface des missions, peinture des niveaux) à partir des sprites de Factorio ; `--only missions` ne refait que l'interface des missions, sans Factorio ; `--only ores` ne refait que les minerais ; `--only tiers` ne refait que la peinture des niveaux, d'après le dump du test de chargement (à relancer quand une famille de bâtiments change) ; `--tier-preview apercu.png` (avec `--only tiers`) dessine quelques familles du niveau 1 au niveau 6 comme le jeu ; demande `pip install pillow numpy imagequant` |
| `python tools\models\make.py [modèle ...] [--preview apercu.png]` | Rend avec Blender 5.2 les modèles 3D procéduraux de `tools/models/render.py` (alliages, pièces, four à alliage ; pièces métier dans `tools/models/trade_parts.py`, sondes de relevé dans `tools/models/probe.py`, chantiers étape par étape dans `tools/models/projects.py`) en icônes, images de recherche et sprites ; relancer ensuite `make-graphics.py --only tiers` |
| `python tools\creatures\make.py <créature> [--quick] [--only <anim>] [--resume]` | Rend une créature 3D (`art-sources/`, non versionné) en planches de sprites avec Blender 5.2 ; réglages dans `tools/creatures/creatures.json`, licences des modèles dans `CREDITS.md` ; `pip install imagequant` pour des planches 3 fois plus légères (256 couleurs) |

Les tests automatiques ne remplacent pas une vraie partie : les fenêtres, les rôles et le déclenchement à deux des actions demandent des joueurs.

## Jouer avec la version en développement

```powershell
New-Item -ItemType Junction -Path "$env:APPDATA\Factorio\mods\duo-stars" -Target "$env:USERPROFILE\Documents\Projets\duo-stars"
```

Puis activer « Duo Stars » dans le menu Mods du jeu.

## Licence

MIT, voir [LICENSE](LICENSE).
