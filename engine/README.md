# Moteur Le Pool NewG

Calcul des points depuis l'API de la LNH seulement (Python standard,
aucune dépendance). Tourne en automatisation GitHub Actions et en local :

```
python3 engine/generate_data.py --refresh --upto 2026-12-28
```

## Données d'entrée

| Fichier | Rôle |
|---|---|
| `data/statuses.json` | Intervalles datés par joueur : `player`, `gm`, `inn` (sur le jeu), `pos` (`F`/`D`/`G`), `from`, `to` (`null` = statut courant) |
| `data/players.json` | `player`, `nhl_id`, `pos` pour chaque joueur du pool |
| `data/assets.json` | Alignements affichés, masses, crédits, compteurs, choix 2027/2028 |
| `data/movements.json` | Historique affiché : échanges, changements, ballotages |
| `data/team_history.json` | Équipe LNH de chaque DG par période |
| `data/adjustments.json`, `data/status_overrides.json` | Trace des ajustements historiques du 29 déc 2026, déjà intégrés à `statuses.json`, ne pas réappliquer |

## Enregistrer un nouveau mouvement

Un simple commit suffit; l'automatisation recalcule ensuite toute seule.
Exemple, changement effectif le 2027-01-05 chez Sam, A entre, B sort :

1. `data/statuses.json` : fermer l'intervalle courant de A et de B
   (`"to": "2027-01-04"`), ajouter pour chacun un nouvel intervalle
   `{"player": "A", "gm": "SAM", "inn": true, "pos": "F",
   "from": "2027-01-05", "to": null}` et l'équivalent `inn: false`
   pour B. Pour un échange, le nouvel intervalle porte le nouveau `gm`.
   Pour un joueur libéré, fermer son intervalle sans en ouvrir.
   Pour un nouveau joueur, l'ajouter aussi à `data/players.json` avec
   son ID LNH.
2. `data/movements.json` : ajouter l'entrée au journal avec sa date
   (changement, échange ou ballotage), pour l'onglet Historique.
3. `data/assets.json` : alignement affiché, masse, crédits, compteurs
   de changements et choix touchés.
4. Commit et push. Au besoin, lancer l'automatisation à la main
   (onglet Actions, « Mise à jour Le Pool NewG », Run workflow) pour
   publier tout de suite plutôt qu'à la prochaine passe.

Règle : l'effet commence à la date inscrite (`from`), jamais avant.
