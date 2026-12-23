# Le Duo

Référence du système Duo, décidée avec les joueurs le 2026-11-06 après une partie test où « on n'a rien compris ».
Il remplace tout l'ancien système (rôle d'appoint, double compétence, reconversion, maîtrise, actions combinées,
charges, énergie de duo, relève, sacoche, veille, œil, colis, synergies par paire, relais d'absence). Pas de
migration : on recommence une partie à chaque test.

**En une phrase : un rôle pour toute la partie, qui grandit avec son armure ; ensemble, l'aura Duo vous renforce.**

## 1. Les deux rôles

Deux rôles complémentaires, choisis une fois, définitifs. Chacun tient une moitié du jeu : la Valkyrie fait
tourner la base, le Pilote ouvre et tient le terrain. Aucun n'est « le meilleur » : chacun a besoin de l'autre.

Identifiants dans le code : `valkyrie` et `pilot`. Apparences : la valkyrie jade et or (look `armor-logistician`,
effets `ability-logistician`) et le pilote bleu nuit (`armor-pilot`, `ability-pilot`). Le paladin blanc
(`armor-engineer`, `ability-engineer`) est retiré.

Chaque rôle débloque un bonus par **palier d'armure** : palier 1 = armure de rôle 1-2 (dès le départ),
palier 2 = armure 3-4, palier 3 = armure 5-6 (recherches « Armure de rôle 2..6 », inchangées).

| | Valkyrie — la base | Pilote — le terrain |
|---|---|---|
| Palier 1 | **Mains habiles** : fabrication à la main +30 %. **Bûcheron** : arbres et rochers abattus d'un coup, +50 % de bois et de pierre | **Chef de chantier** : foreuses dans sa zone +25 % de vitesse. **Bélier** : immunité aux chocs (le personnage) et le véhicule conduit ne prend aucun dégât d'impact |
| Palier 2 | **Contremaître** : machines (assembleurs, fours, usines chimiques...) dans sa zone +25 % de vitesse | **Pied au plancher** : voiture ou tank conduit +30 % de puissance (Factorio ne permet pas d'accélérer l'araignée ni la locomotive). **Robots vifs** : roboports perso zone ×1,5, recharge ×2, +50 % de robots |
| Palier 3 | **Chercheur** : labos dans sa zone +25 % de vitesse. **Économie** : 20 % de chance de récupérer les ingrédients d'une fabrication à la main | **Blindage** : le véhicule conduit (voiture, tank, araignée, locomotive) subit −40 % de dégâts. **Mécano** : il se répare de 1 % par seconde. **Boucliers chargés** : boucliers d'armure +50 % |
| Capacité | **Forge** : machines à 8 cases +100 % de vitesse pendant 30 s (recharge 90 s) | **Atelier express** : fabrication à la main ×10 pendant 30 s (recharge 180 s) |

Les armures de rôle gardent leur saveur : Valkyrie +10 emplacements, Pilote +10 % de résistances.

### Zone de rôle

Les bonus « dans sa zone » s'appliquent à **toutes** les machines, foreuses ou labos à portée du joueur, peu importe
qui les a posés. Un bâtiment ne reçoit le bonus qu'une fois. La portée grandit avec le Lien (section 3) jusqu'à
toute la planète. Quand l'aura est active, la zone de chacun s'applique aussi autour de l'autre.

## 2. Pour vous deux

- **Repère de retour** : poser un repère (n'importe où), puis y revenir (même planète ; recharge 120 s).
- **Sprint** : course ×3 pendant 10 s, à pied, avec une traînée de lumière (recharge 60 s). Il remplace le ping,
  jamais utilisé (0.16.3).
- **L'aura Duo** (section 3).
- **Recherche à distance** : +20 % de vitesse de recherche quand vous êtes sur deux planètes différentes (gardé
  pour les départs séparés, comme Waxo & Magneta).
- **La tourelle jumelée** (2,5× dégâts quand vous êtes deux à côté) et le **Phare du duo** (projet de Nauvis :
  recharges des capacités ÷2, et l'aura reste active même entre deux planètes, depuis 0.16.8).

## 3. L'aura Duo et le Lien

Quand les deux joueurs sont proches (même planète, à portée), l'aura s'allume chez les deux (l'anneau discret
`duo-aura` sous les pieds) et tous ces bonus s'activent ensemble :

| Lien | Portée de l'aura | Zone de rôle | Fabrication et course | Régénération | Bouclier Duo |
|---|---|---|---|---|---|
| Base | 20 cases | 24 cases | +15 % | +1 PV/s | 50 points |
| Lien 1 | 40 cases | 36 cases | +25 % | +2 PV/s | 100 points |
| Lien 2 | 80 cases | 50 cases | +35 % | +3 PV/s | 200 points |
| Lien 3 | toute la planète | toute la planète | +50 % | +5 PV/s | 400 points |

Le **bouclier Duo** : des points qui absorbent les dégâts subis par le personnage avant ses PV ; ils se rechargent
(10 % par seconde) tant que l'aura est active.

Le Lien est **la** recherche Duo : 3 niveaux, avec une icône propre et un texte qui dit exactement ce qu'il change
(jamais l'icône « + » par défaut). Coûts : Lien 1 = 100 × rouge ; Lien 2 = 300 × rouge, vert, bleu ;
Lien 3 = 1000 × rouge, vert, bleu, espace.

## 4. Seul

Seul (pas de binôme dans la force) : le rôle, ses bonus et sa capacité, le repère, le sprint. Pas d'aura.

## 5. L'interface

- **Pas de fenêtre à ouvrir.** Un petit bandeau toujours visible (en bas, juste au-dessus de la barre de raccourcis ; on peut le déplacer) : le badge du rôle et son palier,
  les capacités (bouton, touche, recharge), l'état de l'aura (« Duo actif : +25 % » ou « Binôme à 63 cases »
  avec une flèche vers lui, ou « Binôme sur Vulcanus »).
- **Choix du rôle** : un écran à deux grandes cartes, qui dit que le choix est définitif et demande de confirmer.
  Il s'ouvre dès que le joueur a un personnage au sol et aucun autre écran devant (le choix de planète d'un add-on
  passe donc toujours avant ; Duo Stars ne connaît pas l'add-on).
- **Touches** : capacité de rôle F1, repère F2 (poser : Maj+F2), sprint F3.
- **Explications** : 3 entrées dans les Astuces du jeu (Le Duo, Les rôles, L'aura et le Lien), et des infobulles
  avec les chiffres partout.
