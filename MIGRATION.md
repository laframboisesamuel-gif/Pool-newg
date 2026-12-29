# Bascule vers l'app autonome GitHub Actions

Préparé le 29 déc 2026, en local seulement. Rien n'est poussé tant que
Samuel n'a pas donné le go sur l'inventaire.

## Ce qui entre dans le dépôt

Les 7 fichiers publics actuels, plus :

- `.gitignore`, `README.md` (mis à jour)
- `engine/pool_engine.py`, `engine/generate_data.py`, `engine/guard.py`,
  `engine/README.md`
- `engine/data/statuses.json` (255 intervalles datés),
  `engine/data/players.json` (170 joueurs avec ID LNH),
  `engine/data/assets.json`, `engine/data/movements.json`,
  `engine/data/team_history.json`,
  `engine/data/adjustments.json` et `engine/data/status_overrides.json`
  (trace historique du 29 déc 2026)
- `.github/workflows/mise-a-jour.yml`, ajouté par Samuel (voir plus bas)

Total du dépôt : environ 228 Ko, 20 fichiers, ce document inclus.

## Ce qui reste local, et pourquoi

- Le cache API (4,5 Mo) : régénérable, inutile dans le dépôt.
- Les résultats de validation et snapshots Sheets : données de travail,
  certaines issues du document personnel de Samuel.
- `build_assets.py` et `validate.py` : outils locaux de Muse, liés aux
  snapshots; les actifs se mettent maintenant à jour par commit
  (voir `engine/README.md`).

## Simulation à froid (29 déc 2026)

Copie propre des seuls fichiers du dépôt, aucun cache, coupure au
28 déc 2026 : concordance exacte, 0 point et 0 PJ d'écart pour les
8 DG (Sam 677/558, Max 644/531, Gab 636/539, Alex 589/570,
Marco 511/528, Dan 504/523, Jé 487/543, Raf 470/506).
178 appels API LNH, 17 secondes avec préchargement parallèle.

## Geste demandé à Samuel : ajouter l'automatisation

GitHub refuse à Muse de pousser un fichier `.github/workflows`, donc
cette étape se fait sur le site web (pas l'app mobile), une seule fois,
après la poussée des fichiers du moteur :

1. Ouvrir le dépôt `Pool-newg` sur github.com, onglet **Actions**.
2. **New workflow**, puis **set up a workflow yourself**.
3. Nommer le fichier `mise-a-jour.yml`.
4. Coller le contenu de `.github/workflows/mise-a-jour.yml` préparé
   localement, puis **Commit changes**.
5. Onglet **Actions**, « Mise à jour Le Pool NewG », **Run workflow**
   pour un premier essai manuel, et vérifier que le site se met à jour.

## Plan de bascule

1. Pousser les fichiers du moteur et des données (Muse, avec le go de
   Samuel), Samuel ajoute le workflow, premier essai manuel.
2. Comparaison pendant environ une semaine : l'automatisation publie,
   les passes Muse (pool-newg-app-3h, pool-newg-app-soir) vérifient
   sans publier, ou publient seulement si l'automatisation a manqué.
   Tout écart est signalé avec les chiffres.
3. Quand l'automatisation est stable (nuits et soirées de match
   concordantes), éteindre les passes Muse de l'app. L'artefact
   Dashboard Pool et ses passes restent inchangés tant que Samuel
   compare.
