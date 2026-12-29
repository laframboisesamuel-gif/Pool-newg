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
from datetime import date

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--upto", default="2026-12-28",
                    help="date de coupure incluse (dernière soirée complète)")
    ap.add_argument("--photo", default=None,
                    help="libellé affiché, défaut : date de coupure en français")
    ap.add_argument("--refresh", action="store_true",
                    help="vider le cache API (game logs, calendriers) avant calcul")
    args = ap.parse_args()

    if args.refresh:
        for pattern in ("gamelog_*.json", "schedule_*.json"):
            for path in glob.glob(os.path.join(pool_engine.CACHE, pattern)):
                os.remove(path)

    totals = pool_engine.compute(args.upto)
    assets = json.load(open(os.path.join(HERE, "data", "assets.json")))
    movements = json.load(open(os.path.join(HERE, "data", "movements.json")))

    data = {
        "saison": "2026-27",
        "photo": args.photo or fr_date(args.upto),
        "coupure": args.upto,
        "source": ("Classement officiel. Calcul maison depuis l'API de "
                   "la LNH, changements effectifs à la date inscrite "
                   "au journal."),
        "plafond": assets["cap_m"],
        "dgs": build_dgs(totals, assets),
        "historique": build_history(movements),
    }

    out = os.path.join(HERE, "..", "data.js")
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

    print(f"Coupure : {args.upto} (photo : {data['photo']})")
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
