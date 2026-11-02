# Duo Stars

Overhaul for Factorio 2.1 + Space Age, designed for two players: 6-tier buildings, new ores, a satellite near each planet and configurable difficulty.

Refonte de Factorio 2.1 + Space Age pensée pour deux joueurs : bâtiments à 6 niveaux, nouveaux minerais, un satellite près de chaque planète et difficulté configurable.

## État / Status

Phase 1 (fondations) :

- Préréglages de difficulté : Normal, Difficile, Extrême, Personnalisé (réglages de démarrage).
- Taille maximale des piles configurable, 2000 par défaut.
- Kit de départ pour chaque joueur, selon la difficulté.

Les multiplicateurs de coût et l'agressivité des ennemis sont déjà dans les réglages, mais ne sont appliqués qu'à partir de la phase 3.

## Structure

| Fichier | Rôle |
| --- | --- |
| `settings.lua` | Réglages du mod (étape « réglages ») |
| `data-final-fixes.lua`, `prototypes/` | Prototypes : objets, recettes, bâtiments (étape « données ») |
| `control.lua`, `scripts/` | Scripts pendant la partie |
| `lib/difficulty.lua` | Traduit les réglages de difficulté en paramètres, utilisable partout |
| `locale/en`, `locale/fr` | Tous les textes affichés, en anglais et en français |
| `tools/test-load.ps1` | Test de chargement dans un Factorio isolé |

## Tester / Testing

Fermer Factorio, puis :

```powershell
powershell -ExecutionPolicy Bypass -File tools\test-load.ps1
```

Le script utilise sa propre configuration sous `%LOCALAPPDATA%\duo-stars-test` et ne touche ni à vos réglages, ni à votre liste de mods, ni à vos parties.

## Jouer avec la version en développement

Créer un lien du dossier du dépôt vers le dossier des mods de Factorio (sans droits administrateur) :

```powershell
New-Item -ItemType Junction -Path "$env:APPDATA\Factorio\mods\duo-stars" -Target "$env:USERPROFILE\Documents\Projets\duo-stars"
```

Puis activer « Duo Stars » dans le menu Mods du jeu.

## Licence

MIT, voir [LICENSE](LICENSE).
