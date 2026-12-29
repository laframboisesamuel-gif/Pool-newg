#!/usr/bin/env python3
"""Moteur autonome de calcul des points du Pool NewG.

Conçu pour tourner dans un environnement vierge (GitHub Actions) :
Python standard seulement, aucun chemin absolu, aucune dépendance locale.
Entrées, toutes dans ce dépôt :
  - data/statuses.json : intervalles datés (dg, sur le jeu ou banc, position)
  - data/players.json : IDs LNH et positions
  - data/team_history.json : équipe LNH de chaque DG par période
Stats : API LNH api-web.nhle.com (game logs, calendriers des clubs).
Jamais PoolExpert. Un changement prend effet à la date inscrite au journal.
Cache optionnel dans engine/cache/ (ignoré par git, absent en CI).
"""
import json, os, sys, threading, time, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("POOL_CACHE_DIR", os.path.join(HERE, "cache"))
SEASON = "20262027"
SEASON_START = "2026-09-29"
API_CALLS = 0
_LOCK = threading.Lock()

GM_TEAM = {"SAM": ("Dallas", "DAL"), "MAX": ("Minnesota", "MIN"),
           "MARCO": ("San Jose", "SJS"), "GAB": ("Montréal", "MTL"),
           "JÉ": ("Vegas", "VGK"), "DAN": ("Colorado", "COL"),
           "ALEX": ("Edmonton", "EDM"), "RAF": ("Carolina", "CAR")}
NAME_ALIASES = {"otto stenberg": "ivar stenberg",
                "matthew shaeffer": "matthew schaefer"}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    k = s.lower().replace("-", " ").replace(".", "").strip()
    return NAME_ALIASES.get(k, k)


def get_json(url, cache_name):
    global API_CALLS
    path = os.path.join(CACHE, cache_name)
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    last = None
    for attempt in range(3):
        try:
            with _LOCK:
                API_CALLS += 1
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)
            break
        except Exception as e:  # réseau ou API temporairement indisponible
            last = e
            time.sleep(2 * (attempt + 1))
    else:
        raise last
    os.makedirs(CACHE, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f)
    return data


def load(name):
    with open(os.path.join(HERE, "data", name)) as f:
        return json.load(f)


class Statuses:
    """Statut d'un joueur pour une date, depuis les intervalles datés."""

    def __init__(self):
        self.by_player = {}
        for iv in load("statuses.json")["intervals"]:
            self.by_player.setdefault(norm(iv["player"]), []).append(iv)

    def on(self, game_date, name):
        for iv in self.by_player.get(norm(name), []):
            if iv["from"] <= game_date and (not iv["to"] or game_date <= iv["to"]):
                return {"gm": iv["gm"], "inn": iv["inn"], "pos": iv.get("pos"),
                        "source": f"intervalle {iv['from']}..{iv['to'] or '...'}"}
        return None


def game_log(pid):
    d = get_json(f"https://api-web.nhle.com/v1/player/{pid}/game-log/{SEASON}/2",
                 f"gamelog_{pid}.json")
    return sorted(d.get("gameLog", []), key=lambda x: x["gameDate"])


def pool_points(game, pos):
    if pos == "G":
        pts = {"W": 2, "O": 1}.get(game.get("decision"), 0)
        if (game.get("shutouts") or 0) > 0:
            pts += 3
        return pts + 3 * (game.get("assists") or 0) + 5 * (game.get("goals") or 0)
    g, a = game.get("goals") or 0, game.get("assists") or 0
    if pos == "D":
        return 2 * g + a + (5 if g >= 3 else 0)
    return g + a + (3 if g >= 3 else 0)


def team_games(abbr, upto):
    d = get_json(f"https://api-web.nhle.com/v1/club-schedule-season/{abbr}/{SEASON}",
                 f"schedule_{abbr}.json")
    out = []
    for g in d.get("games", []):
        if g.get("gameType") != 2 or g["gameDate"] > upto:
            continue
        if g.get("gameState") not in ("OFF", "FINAL"):
            continue
        home = g["homeTeam"]["abbrev"] == abbr
        me = g["homeTeam"] if home else g["awayTeam"]
        opp = g["awayTeam"] if home else g["homeTeam"]
        if me.get("score", 0) > opp.get("score", 0):
            pts = 2
        elif g.get("gameOutcome", {}).get("lastPeriodType") in ("OT", "SO"):
            pts = 1
        else:
            pts = 0
        out.append((g["gameDate"], pts))
    return sorted(out)


def compute(upto, verbose=True):
    st = Statuses()
    players = load("players.json")["players"]
    # Préchargement parallèle des game logs (178 appels séquentiels
    # prenaient plus de 2 minutes en simulation à froid).
    with ThreadPoolExecutor(max_workers=10) as ex:
        logs = dict(zip((p["nhl_id"] for p in players),
                        ex.map(game_log, (p["nhl_id"] for p in players))))
    totals = {gm: {"points": 0, "pj": 0, "lines": []} for gm in GM_TEAM}
    for player in players:
        name, pid, pos = player["player"], player["nhl_id"], player.get("pos")
        per_gm = {}
        for game in logs[pid]:
            gd = game["gameDate"]
            if gd < SEASON_START or gd > upto:
                continue
            s = st.on(gd, name)
            if not s or not s["inn"]:
                continue
            p = pos or s.get("pos") or "F"
            pts = pool_points(game, p)
            line = per_gm.setdefault(s["gm"], {"player": name, "nhl_id": pid,
                                               "pos": p, "pj": 0, "points": 0,
                                               "games": []})
            line["pj"] += 1
            line["points"] += pts
            line["games"].append({"date": gd, "points": pts,
                                  "goals": game.get("goals"),
                                  "assists": game.get("assists"),
                                  "decision": game.get("decision"),
                                  "shutouts": game.get("shutouts"),
                                  "status_source": s["source"]})
        for gm, line in per_gm.items():
            totals[gm]["points"] += line["points"]
            totals[gm]["pj"] += line["pj"]
            totals[gm]["lines"].append(line)
    for gm, segments in load("team_history.json")["segments"].items():
        for seg in segments:
            games = [(d, p) for d, p in team_games(seg["abbr"], upto)
                     if d >= seg["from"] and (not seg["to"] or d <= seg["to"])]
            pts = sum(p for _, p in games)
            totals[gm]["points"] += pts
            totals[gm]["pj"] += len(games)
            totals[gm]["lines"].append({"player": f"Équipe {seg['team']}",
                                        "nhl_id": None, "pos": "TEAM",
                                        "pj": len(games), "points": pts,
                                        "games": [{"date": d, "points": p}
                                                  for d, p in games]})
    for gm in totals:
        totals[gm]["lines"].sort(key=lambda l: -l["points"])
    if verbose:
        print(f"Appels API LNH : {API_CALLS}", file=sys.stderr)
    return totals


if __name__ == "__main__":
    upto = sys.argv[1] if len(sys.argv) > 1 else date.today().isoformat()
    totals = compute(upto)
    for gm in sorted(totals, key=lambda g: -totals[g]["points"]):
        print(f"{gm:6} {totals[gm]['points']:4} pts  {totals[gm]['pj']:4} PJ")
