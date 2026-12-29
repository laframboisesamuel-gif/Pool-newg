# Le Pool NewG

Application web publique du pool de hockey Le Pool NewG (saison 2026-27) :
classement des 8 DG, fiches par DG avec alignements, actifs (masse,
changements, crédits, choix de repêchage) et historique des mouvements.

## Données et automatisation

Cette app est le classement officiel du pool. Les points sont recalculés
depuis l'API de la LNH par le moteur dans `engine/`, jamais depuis
PoolExpert. Un changement prend effet à la date inscrite au journal. Les
dates historiques du journal ont été ajustées le 29 décembre 2026 pour
reproduire l'ancien historique PoolExpert, de sorte que les totaux
concordent exactement au départ de 2027; à partir de là, l'app fait foi.

L'automatisation `.github/workflows/mise-a-jour.yml` régénère `data.js`
chaque nuit vers 3 h 20 et les soirs de match toutes les 30 minutes
(heure de Toronto), puis publie le fichier seulement si les chiffres ont
changé. `data.js` est généré, jamais édité à la main.

Prénoms des DG et chiffres du pool seulement. Aucune donnée personnelle,
aucun courriel, aucun identifiant de compte dans ce dépôt.

## Structure

- `index.html`, `styles.css`, `app.js` : l'application, sans dépendance
  ni étape de build.
- `data.js` : données générées par le moteur.
- `manifest.webmanifest`, `icon.svg` : installation sur l'écran
  d'accueil (PWA).
- `engine/` : moteur de calcul et données du pool (voir
  `engine/README.md` pour enregistrer un mouvement).
