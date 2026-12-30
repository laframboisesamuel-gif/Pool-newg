#!/usr/bin/env python3
"""Génère le data.js public de l'app Le Pool NewG depuis le moteur autonome.

Sources :
  - pool_engine.compute() : points et PJ recalculés depuis l'API de la LNH,
    changements effectifs à la date inscrite au journal. Décision de Samuel
    le 29 déc 2026 : l'app est le classement officiel, dates du journal
    ajustées pour reproduire l'historique PoolExpert au départ de 2027
    (engine/data/adjustments.json), ensuite l'app fait foi.
  - data/assets.json : alignements, masses, crédits, changements, choix
    (figée le 29 déc 2026, mise à jour par commit quand les actifs changent).
  - data/movements.json : historique des mouvements.
  - data/prospects.json : banques de prospects partagées entre DG,
    extraites de l'onglet Prospect Pools du Sheet officiel.

Usage :
  python3 generate_data.py [--upto 2026-12-28] [--photo "28 décembre 2026"]
                           [--refresh]

--refresh vide le cache des game logs et calendriers avant le calcul, pour
que les passes de rafraîchissement récupèrent les derniers matchs de l'API.
Sans --refresh, le cache local est réutilisé tel quel.

Le fichier produit est ../data.js. Aucune donnée personnelle : prénoms des
DG et chiffres du pool seulement.
"""
import argparse
import glob
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    TORONTO = ZoneInfo("America/Toronto")
except Exception:  # repli si les données de fuseaux sont absentes
    TORONTO = timezone(timedelta(hours=-5))

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pool_engine  # noqa: E402

DISPLAY = {"SAM": "Sam", "MAX": "Max", "MARCO": "Marco", "GAB": "Gab",
           "JÉ": "Jé", "DAN": "Dan", "ALEX": "Alex", "RAF": "Raf"}
MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
             "août", "septembre", "octobre", "novembre", "décembre"]
POS_ORDER = {"F": 0, "D": 1, "G": 2, "TEAM": 3}
POS_LABEL = {"F": "A", "D": "D", "G": "G", "TEAM": "Éq"}


def fr_date(iso):
    if not iso:
        return None
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS_FR[d.month - 1]} {d.year}"


def pick_label(p):
    return f"{DISPLAY.get(p['original_owner'], p['original_owner'].title())} r{p['round']}"


def roster_section(players, lines_by_id):
    rows = []
    for p in players:
        line = lines_by_id.get(p.get("nhl_id"))
        rows.append({
            "nom": p["player"],
            "pos": POS_LABEL.get(p.get("pos") or "F", p.get("pos") or "A"),
            "salaire": p.get("salary_m"),
            "pj": line["pj"] if line else 0,
            "points": line["points"] if line else 0,
        })
    rows.sort(key=lambda r: (POS_ORDER.get(
        {"A": "F", "D": "D", "G": "G", "Éq": "TEAM"}[r["pos"]], 9),
        -r["points"], r["nom"]))
    return rows


def build_dgs(totals, assets):
    dgs = []
    for gm, info in assets["gms"].items():
        key = gm.upper()
        total = totals[key]
        lines_by_id = {l["nhl_id"]: l for l in total["lines"]
                       if l["nhl_id"] is not None}
        jeu = roster_section(info["roster"]["on_ice"], lines_by_id)
        # Ligne(s) d'équipe : une par segment daté, points du segment
        # seulement.
        for line in total["lines"]:
            if line["pos"] == "TEAM":
                jeu.append({"nom": line["player"], "pos": "Éq",
                            "salaire": None, "pj": line["pj"],
                            "points": line["points"]})
        dgs.append({
            "nom": DISPLAY[key],
            "equipe": info["team"],
            "points": total["points"],
            "pj": total["pj"],
            "masse": info["masse_m"],
            "changements": info["change_ups_used"],
            "credits2027": info["credits_2027"],
            "alignement": {
                "jeu": jeu,
                "banc": roster_section(info["roster"]["bench"], lines_by_id),
                "ltir": roster_section(info["roster"]["ltir"], lines_by_id),
            },
            "choix2027": [pick_label(p) for p in sorted(
                (p for p in info["picks"] if p["year"] == 2027),
                key=lambda p: (p["round"], p["original_owner"]))],
            "choix2028": [pick_label(p) for p in sorted(
                (p for p in info["picks"] if p["year"] == 2028),
                key=lambda p: (p["round"], p["original_owner"]))],
        })
    dgs.sort(key=lambda d: -d["points"])
    return dgs


def build_history(movements):
    items = []
    for t in movements["trades"]:
        a, b = DISPLAY.get(t["gm_a"], t["gm_a"]), DISPLAY.get(t["gm_b"], t["gm_b"])
        items.append({
            "date": t["date"], "type": "Échange",
            "titre": f"{a} et {b}",
            "detail": (f"{a} donne {', '.join(t['gm_a_gives'])} · "
                       f"{b} donne {', '.join(t['gm_b_gives'])}"),
        })
    for c in movements["change_ups"]:
        gm = DISPLAY.get(c["gm"], c["gm"])
        items.append({
            "date": c["date"], "type": "Changement",
            "titre": gm,
            "detail": f"{c['in']} sur le jeu, {c['out']} au banc",
        })
    for w in movements["waivers"]:
        items.append({
            "date": w["date"], "type": "Ballotage",
            "titre": w["player"],
            "detail": "Libéré au ballotage, non réclamé",
        })
    dated = sorted((i for i in items if i["date"]),
                   key=lambda i: i["date"], reverse=True)
    undated = [i for i in items if not i["date"]]
    for i in dated:
        i["dateLabel"] = fr_date(i["date"])
    for i in undated:
        i["dateLabel"] = "Sans date au journal"
    return dated + undated


def _heure_toronto(start_utc):
    try:
        dt = datetime.fromisoformat((start_utc or "").replace("Z", "+00:00"))
        local = dt.astimezone(TORONTO)
        return f"{local.hour} h {local.minute:02d}"
    except Exception:
        return ""


def _statut_match(game):
    state = game.get("gameState")
    if state in ("OFF", "FINAL"):
        outcome = (game.get("gameOutcome") or {}).get("lastPeriodType")
        return "Final (prolongation)" if outcome in ("OT", "SO") else "Final"
    if state in ("PRE", "FUT"):
        return _heure_toronto(game.get("startTimeUTC"))
    period = (game.get("periodDescriptor") or {}).get("number")
    clock = (game.get("clock") or {}).get("timeRemaining")
    if period and clock:
        return f"P{period} · {clock}"
    if period:
        return f"P{period}"
    return "En cours"


def _current_club(player):
    """Club actuel d'un joueur, pour repérer les matchs à venir."""
    try:
        data = pool_engine.get_json(
            f"https://api-web.nhle.com/v1/player/{player['nhl_id']}/landing",
            f"landing_{player['nhl_id']}.json")
        return player["nhl_id"], data.get("currentTeamAbbrev")
    except Exception:
        return player["nhl_id"], None


def build_evening(upto, totals, assets):
    """Soirée du jour de coupure : matchs, points par DG, joueurs en action.

    Le matin, la coupure est la veille : la section montre la soirée
    terminée. Le soir, la coupure est le jour même : matchs à venir, en
    cours et terminés. Patineurs en direct depuis les boxscores; gardien
    et équipe seulement à la décision finale, comme le moteur.
    """
    score = pool_engine.get_json(
        f"https://api-web.nhle.com/v1/score/{upto}", f"score_{upto}.json")
    games = [g for g in score.get("games", []) if g.get("gameType") == 2]
    if not games:
        return None

    game_by_club = {}
    matchs = []
    for g in games:
        away, home = g["awayTeam"]["abbrev"], g["homeTeam"]["abbrev"]
        game_by_club[away] = g
        game_by_club[home] = g
        matchs.append({
            "visiteur": away, "local": home,
            "scoreVisiteur": g["awayTeam"].get("score"),
            "scoreLocal": g["homeTeam"].get("score"),
            "statut": _statut_match(g),
            "heure": _heure_toronto(g.get("startTimeUTC")),
        })

    # Joueurs habillés et statistiques du soir, par ID LNH, pour les
    # matchs commencés ou terminés.
    dressed = {}
    for g in games:
        if g.get("gameState") in ("PRE", "FUT"):
            continue
        try:
            box = pool_engine.get_json(
                f"https://api-web.nhle.com/v1/gamecenter/{g['id']}/boxscore",
                f"boxscore_{g['id']}.json")
        except Exception:
            continue
        for side, club in (("awayTeam", g["awayTeam"]["abbrev"]),
                           ("homeTeam", g["homeTeam"]["abbrev"])):
            stats = (box.get("playerByGameStats") or {}).get(side) or {}
            for group in ("forwards", "defense", "goalies"):
                for p in stats.get(group, []):
                    if group == "goalies" and not (
                            p.get("starter") or p.get("toi") not in (None, "00:00")):
                        continue
                    dressed[p["playerId"]] = (club, p)

    # Points exacts du jour depuis le moteur pour les matchs terminés
    # (inclut gardien et équipe à la décision finale).
    final_points = {}
    for gm, total in totals.items():
        for line in total["lines"]:
            for game in line.get("games", []):
                if game["date"] == upto:
                    final_points[(gm, line["nhl_id"], line["player"])] = game["points"]

    statuses = pool_engine.Statuses()
    players = pool_engine.load("players.json")["players"]
    bench_ids = {}
    for gm, info in assets["gms"].items():
        for p in info["roster"].get("bench", []):
            bench_ids[p.get("nhl_id")] = gm.upper()
    on_ice = []
    for player in players:
        s = statuses.on(upto, player["player"])
        if s and (s["inn"] or bench_ids.get(player["nhl_id"]) == s["gm"]):
            on_ice.append((player, s))

    # Club actuel seulement pour les joueurs dont le match n'a pas
    # commencé, donc absents des boxscores.
    unknown = [p for p, _ in on_ice if p["nhl_id"] not in dressed]
    clubs = {}
    if unknown:
        with ThreadPoolExecutor(max_workers=10) as ex:
            clubs = dict(ex.map(_current_club, unknown))

    joueurs = []
    points_dg = {gm: 0 for gm in DISPLAY}
    count_dg = {gm: 0 for gm in DISPLAY}
    for player, s in on_ice:
        pid = player["nhl_id"]
        if pid in dressed:
            club, box_stats = dressed[pid]
        else:
            club, box_stats = clubs.get(pid), None
            if club not in game_by_club:
                continue
            if game_by_club[club].get("gameState") not in ("PRE", "FUT"):
                continue  # match commencé et joueur non habillé
        game = game_by_club.get(club)
        if not game:
            continue
        opponent = (game["homeTeam"]["abbrev"]
                    if game["awayTeam"]["abbrev"] == club
                    else game["awayTeam"]["abbrev"])
        pos = player.get("pos") or s.get("pos") or "F"
        final = game.get("gameState") in ("OFF", "FINAL")
        if final:
            points = final_points.get((s["gm"], pid, player["player"]), 0)
        elif box_stats and pos != "G":
            points = pool_engine.pool_points(box_stats, pos)
        else:
            points = 0
        groupe = "jeu" if s["inn"] else "banc"
        detail = ""
        resultat = (box_stats or {}).get("toi") or ""
        if pos == "G" and box_stats:
            detail = (f"{box_stats.get('goalsAgainst', 0)} BA, "
                      f"{box_stats.get('saves', 0)}/{box_stats.get('shotsAgainst', 0)} arrêts")
            decision = box_stats.get("decision")
            resultat = (f"{box_stats.get('toi', '')} · " +
                        {"W": "Victoire", "L": "Défaite", "O": "Défaite en prolongation"}.get(
                            decision, "En cours" if not final else "")).strip(" ·")
        joueurs.append({
            "nom": player["player"], "dg": DISPLAY[s["gm"]], "groupe": groupe,
            "pos": POS_LABEL.get(pos, pos), "club": club,
            "adversaire": opponent,
            "heure": _heure_toronto(game.get("startTimeUTC")),
            "statut": _statut_match(game),
            "points": points,
            "buts": (box_stats or {}).get("goals"),
            "passes": (box_stats or {}).get("assists"),
            "victoires": 1 if pos == "G" and (box_stats or {}).get("decision") == "W" else None,
            "defaitesProlongation": 1 if pos == "G" and (box_stats or {}).get("decision") == "O" else None,
            "tourDuChapeau": 1 if (box_stats or {}).get("goals", 0) >= 3 else 0,
            "blanchissage": 1 if pos == "G" and final and (box_stats or {}).get("goalsAgainst") == 0 else 0,
            "tirs": (box_stats or {}).get("sog"),
            "tg": resultat,
            "detail": detail,
            "joue": game.get("gameState") not in ("PRE", "FUT"),
        })
        if groupe == "jeu":
            points_dg[s["gm"]] += points
            if game.get("gameState") not in ("PRE", "FUT"):
                count_dg[s["gm"]] += 1

    # Équipes des DG en action ce soir-là.
    for gm, segments in pool_engine.load("team_history.json")["segments"].items():
        for seg in segments:
            if not (seg["from"] <= upto and (not seg["to"] or upto <= seg["to"])):
                continue
            game = game_by_club.get(seg["abbr"])
            if not game:
                continue
            opponent = (game["homeTeam"]["abbrev"]
                        if game["awayTeam"]["abbrev"] == seg["abbr"]
                        else game["awayTeam"]["abbrev"])
            points = final_points.get((gm, None, f"Équipe {seg['team']}"), 0)
            score_me = (game["awayTeam"].get("score")
                        if game["awayTeam"]["abbrev"] == seg["abbr"]
                        else game["homeTeam"].get("score"))
            score_opp = (game["homeTeam"].get("score")
                         if game["awayTeam"]["abbrev"] == seg["abbr"]
                         else game["awayTeam"].get("score"))
            if game.get("gameState") in ("OFF", "FINAL"):
                if score_me > score_opp:
                    resultat = f"Victoire {score_me}-{score_opp}"
                elif points == 1:
                    resultat = f"Défaite en prolongation {score_me}-{score_opp}"
                else:
                    resultat = f"Défaite {score_me}-{score_opp}"
            elif game.get("gameState") in ("PRE", "FUT"):
                resultat = _heure_toronto(game.get("startTimeUTC"))
            else:
                resultat = f"{score_me}-{score_opp} · {_statut_match(game)}"
            joueurs.append({
                "nom": f"Équipe {seg['team']}", "dg": DISPLAY[gm], "groupe": "jeu",
                "pos": "Éq", "club": seg["abbr"], "adversaire": opponent,
                "heure": _heure_toronto(game.get("startTimeUTC")),
                "statut": _statut_match(game), "points": points,
                "buts": None, "passes": None, "victoires": None,
                "defaitesProlongation": None, "tourDuChapeau": 0,
                "blanchissage": 0, "tirs": None, "tg": resultat,
                "detail": "", "joue": game.get("gameState") not in ("PRE", "FUT"),
            })
            points_dg[gm] += points
            if game.get("gameState") not in ("PRE", "FUT"):
                count_dg[gm] += 1

    # Prospects des DG en action ce soir-là. Fichier optionnel :
    # sans prospects.json, la section reste simplement absente.
    prospects_path = os.path.join(HERE, "data", "prospects.json")
    if os.path.exists(prospects_path):
        with open(prospects_path) as f:
            prospects = json.load(f).get("prospects", [])
        prospects = [p for p in prospects if p.get("nhl_id")]
        unknown_prospects = [p for p in prospects
                             if p["nhl_id"] not in dressed]
        prospect_clubs = {}
        if unknown_prospects:
            with ThreadPoolExecutor(max_workers=10) as ex:
                prospect_clubs = dict(ex.map(_current_club,
                                             unknown_prospects))
        for prospect in prospects:
            pid = prospect["nhl_id"]
            if pid in dressed:
                club, box_stats = dressed[pid]
            else:
                club = prospect_clubs.get(pid) or prospect.get("club")
                box_stats = None
                if club not in game_by_club:
                    continue
                if game_by_club[club].get("gameState") not in ("PRE", "FUT"):
                    continue
            game = game_by_club.get(club)
            if not game:
                continue
            opponent = (game["homeTeam"]["abbrev"]
                        if game["awayTeam"]["abbrev"] == club
                        else game["awayTeam"]["abbrev"])
            pos = prospect.get("pos") or "F"
            final = game.get("gameState") in ("OFF", "FINAL")
            if box_stats and pos != "G":
                points = pool_engine.pool_points(box_stats, pos)
            elif box_stats and final:
                points = ((2 if box_stats.get("decision") == "W" else
                           1 if box_stats.get("decision") == "O" else 0) +
                          3 * (box_stats.get("assists") or 0) +
                          5 * (box_stats.get("goals") or 0) +
                          (3 if box_stats.get("goalsAgainst") == 0 else 0))
            else:
                points = 0
            detail = ""
            resultat = (box_stats or {}).get("toi") or ""
            if pos == "G" and box_stats:
                detail = (f"{box_stats.get('goalsAgainst', 0)} BA, "
                          f"{box_stats.get('saves', 0)}/{box_stats.get('shotsAgainst', 0)} arrêts")
                decision = box_stats.get("decision")
                resultat = (f"{box_stats.get('toi', '')} · " +
                            {"W": "Victoire", "L": "Défaite",
                             "O": "Défaite en prolongation"}.get(
                                decision,
                                "En cours" if not final else "")).strip(" ·")
            joueurs.append({
                "nom": prospect["player"], "dg": DISPLAY[prospect["gm"]],
                "groupe": "prospects",
                "pos": POS_LABEL.get(pos, pos), "club": club,
                "adversaire": opponent,
                "heure": _heure_toronto(game.get("startTimeUTC")),
                "statut": _statut_match(game), "points": points,
                "buts": (box_stats or {}).get("goals"),
                "passes": (box_stats or {}).get("assists"),
                "victoires": 1 if pos == "G" and (box_stats or {}).get("decision") == "W" else None,
                "defaitesProlongation": 1 if pos == "G" and (box_stats or {}).get("decision") == "O" else None,
                "tourDuChapeau": 1 if (box_stats or {}).get("goals", 0) >= 3 else 0,
                "blanchissage": 1 if pos == "G" and final and (box_stats or {}).get("goalsAgainst") == 0 else 0,
                "tirs": (box_stats or {}).get("sog"),
                "tg": resultat, "detail": detail,
                "joue": game.get("gameState") not in ("PRE", "FUT"),
            })

    pos_rank = {"A": 0, "D": 1, "G": 2, "Éq": 3}
    groupe_rank = {"jeu": 0, "banc": 1, "prospects": 2}
    joueurs.sort(key=lambda j: (groupe_rank.get(j["groupe"], 9),
                                pos_rank.get(j["pos"], 9), j["nom"]))
    classement = sorted(
        ({"nom": DISPLAY[gm], "points": points_dg[gm],
          "mj": count_dg[gm]} for gm in DISPLAY),
        key=lambda d: (-d["points"], d["nom"]))
    return {
        "date": upto,
        "dateLabel": fr_date(upto),
        "matchs": matchs,
        "classement": classement,
        "joueurs": joueurs,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--upto", default="2026-12-28",
                    help="date de coupure incluse (dernière soirée complète)")
    ap.add_argument("--photo", default=None,
                    help="libellé affiché, défaut : date de coupure en français")
    ap.add_argument("--refresh", action="store_true",
                    help="vider le cache API (game logs, calendriers) avant calcul")
    ap.add_argument("--out", default=None,
                    help="fichier de sortie, défaut : ../data.js")
    args = ap.parse_args()

    if args.refresh:
        for pattern in ("gamelog_*.json", "schedule_*.json", "score_*.json",
                        "boxscore_*.json", "landing_*.json"):
            for path in glob.glob(os.path.join(pool_engine.CACHE, pattern)):
                os.remove(path)

    totals = pool_engine.compute(args.upto)
    assets = json.load(open(os.path.join(HERE, "data", "assets.json")))
    movements = json.load(open(os.path.join(HERE, "data", "movements.json")))

    data = {
        "saison": "2026-27",
        "photo": args.photo or fr_date(args.upto),
        "coupure": args.upto,
        # Horodatage du dernier import, heure de Toronto, affiché par
        # l'app en ligne subtile « Stats mises à jour à ... ».
        "genereLe": datetime.now(TORONTO).isoformat(timespec="seconds"),
        "source": ("Classement officiel. Calcul maison depuis l'API de "
                   "la LNH, changements effectifs à la date inscrite "
                   "au journal."),
        "plafond": assets["cap_m"],
        "soiree": build_evening(args.upto, totals, assets),
        "dgs": build_dgs(totals, assets),
        "historique": build_history(movements),
    }

    out = args.out or os.path.join(HERE, "..", "data.js")
    header = (
        "// Généré par engine/generate_data.py depuis le moteur autonome.\n"
        "// Points recalculés depuis l'API de la LNH, changements effectifs\n"
        "// à la date inscrite au journal. Ne pas éditer à la main.\n"
        "// Aucune donnée personnelle : prénoms des DG et chiffres du pool seulement.\n"
    )
    with open(out, "w") as f:
        f.write(header)
        f.write("window.POOL_DATA = ")
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write(";\n")

    print(f"Coupure : {args.upto} (photo : {data['photo']}, "
          f"généré le {data['genereLe']})")
    for d in data["dgs"]:
        jeu = [r for r in d["alignement"]["jeu"] if r["pos"] != "Éq"]
        print(f"{d['nom']:6} {d['points']:4} pts  {d['pj']:4} PJ  "
              f"jeu={len(jeu)} banc={len(d['alignement']['banc'])} "
              f"ltir={len(d['alignement']['ltir'])} "
              f"choix27={len(d['choix2027'])} choix28={len(d['choix2028'])}")
    print(f"Historique : {len(data['historique'])} mouvements "
          f"({sum(1 for i in data['historique'] if i['date'])} datés, "
          f"{sum(1 for i in data['historique'] if not i['date'])} sans date)")
    print("->", os.path.normpath(out))


if __name__ == "__main__":
    main()
