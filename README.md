# Le Pool NewG

Application web publique du pool de hockey Le Pool NewG (saison 2026-27) :
classement des 8 DG, fiches par DG et actifs (masse, changements, crédits).

## Structure

- `index.html`, `styles.css`, `app.js` : l'application, sans dépendance ni étape de build.
- `data.js` : la seule source de données. Les passes de rafraîchissement du pool
  réécrivent ce fichier avec la photo du moment, puis le site se redéploie.
- `manifest.webmanifest`, `icon.svg` : installation sur l'écran d'accueil (PWA).

## Données

Prénoms des DG et chiffres du pool seulement. Aucune donnée personnelle,
aucun courriel, aucun identifiant de compte dans ce dépôt.

## Hébergement

GitHub Pages, déploiement automatique à chaque poussée sur la branche principale.

## Itérations prévues

- Alignements par DG (sur le jeu, banc, LTIR, prospects) depuis le Sheet officiel.
- Section soirée en cours les soirs de match.
- Historique hebdomadaire et graphique de progression.
