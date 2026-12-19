# Serveur dédié Duo Stars

Un serveur Factorio en Docker sur un VPS (dossier `/opt/docker/factorio`), allumé en permanence, avec Space Age, Duo Stars et Waxo & Magneta. La liste des mods est fixée ici, côté serveur.

- Port : `34197/udp`. Partie cachée (ni publique ni LAN), protégée par un mot de passe.
- La partie se met en pause quand personne n'est connecté.
- Sauvegarde automatique toutes les 10 minutes (6 emplacements), sur le VPS dans `/opt/docker/factorio/data/saves`.

## Déployer ou mettre à jour

```powershell
powershell -ExecutionPolicy Bypass -File server\deploy.ps1
```

Le script fabrique les zips des mods (les mêmes que sur le portail), envoie tout sur le VPS et redémarre le serveur (les joueurs connectés sont déconnectés, la partie est sauvegardée avant).

Au premier lancement, il crée `server\.env` (ignoré par git) avec :

- `FACTORIO_VERSION` : la version du serveur, **identique à celle des joueurs** (Steam met le jeu à jour : changer cette ligne et redéployer) ;
- `GAME_PASSWORD` : le mot de passe de la partie, tiré au hasard ;
- `ADMINS` : les pseudos Factorio des admins, séparés par des virgules ;
- `VPS_HOST` : la cible SSH du VPS (`utilisateur@hôte`), à remplir.

Réglages de démarrage des mods (difficulté…) : copier son `mod-settings.dat` dans `server\config\` puis redéployer. Les joueurs reçoivent ces réglages du serveur en se connectant.

## Rejoindre

1. Factorio doit être en même version que le serveur, avec Space Age.
2. Jouer → Multijoueur → Connexion à une adresse : l'adresse du VPS, puis le mot de passe.
3. Factorio propose de télécharger les mods manquants depuis le portail : accepter, puis redémarrer quand il le demande.

Les versions envoyées au serveur doivent être publiées sur le portail avant de jouer, sinon le téléchargement échoue.

## Suivre le serveur

```powershell
ssh <utilisateur@hôte> "sudo docker logs -f --tail 100 factorio"
```

Repartir d'une carte neuve : arrêter le conteneur, déplacer `data/saves/duo.zip`, relancer (une nouvelle carte est générée).
