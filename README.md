# Le Pool NewG

Application web publique du pool de hockey Le Pool NewG (saison 2026-27) :
classement des 8 DG, fiches par DG avec alignements, actifs (masse,
changements, crédits, choix de repêchage) et historique des mouvements.

## Données

Cette app est le classement officiel du pool. Les points sont recalculés à
la maison depuis l'API de la LNH par le moteur local (`engine/`, non
publié). Un changement prend effet à la date inscrite au journal. Les dates
historiques du journal ont été ajustées le 29 décembre 2026 pour reproduire
l'ancien historique PoolExpert, de sorte que les totaux concordent
exactement au départ de 2027; à partir de là, l'app fait foi. `data.js` est
généré par `engine/generate_data.py`, jamais édité à la main.

Prénoms des DG et chiffres du pool seulement. Aucune donnée personnelle,
aucun courriel, aucun identifiant de compte dans ce dépôt.

## Structure

Fichiers publics, les seuls à pousser :

- `index.html`, `styles.css`, `app.js` : l'application, sans dépendance ni
  étape de build.
- `data.js` : données générées par le moteur local.
- `manifest.webmanifest`, `icon.svg` : installation sur l'écran d'accueil (PWA).
- `README.md` : ce fichier.

Le dossier `engine/` (moteur, cache API, données de travail) reste local et
ne doit jamais être poussé.

## Hébergement

GitHub Pages, déploiement automatique à chaque poussée sur la branche principale.

## Itérations prévues

- Section soirée en cours les soirs de match.
- Historique hebdomadaire et graphique de progression.
