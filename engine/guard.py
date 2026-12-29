#!/usr/bin/env python3
"""Garde horaire de l'automatisation, heure de Toronto.

GitHub Actions planifie en UTC; ce script décide, à l'heure de Toronto,
si la passe doit tourner et avec quelle coupure. Écrit dans GITHUB_OUTPUT :
run=true/false, mode=night/evening/manual, upto=AAAA-MM-JJ, photo=AAAA-MM-JJ.

- night : entre 3 h et 4 h 59 à Toronto, coupure à la veille.
- evening : entre 19 h et 23 h 30 à Toronto et matchs LNH le soir même,
  coupure au jour même.
- manual : toujours, coupure à la veille avant 19 h, au jour même ensuite.
"""
import json, os, sys, urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

now = datetime.now(ZoneInfo("America/Toronto"))
mode = os.environ.get("POOL_MODE", "auto")
today = now.date()
run, upto = False, today

if mode == "manual":
    run = True
    upto = today if now.hour >= 19 else today - timedelta(days=1)
elif 3 <= now.hour < 5:
    mode, run, upto = "night", True, today - timedelta(days=1)
elif (now.hour, now.minute) >= (19, 0) and (now.hour, now.minute) <= (23, 30):
    mode = "evening"
    try:
        req = urllib.request.Request(
            f"https://api-web.nhle.com/v1/score/{today.isoformat()}",
            headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            run = bool(json.load(r).get("games"))
    except Exception as e:
        print(f"Vérification des matchs impossible : {e}", file=sys.stderr)
        run = False
    upto = today

out = os.environ.get("GITHUB_OUTPUT")
MONTHS = ["janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre"]
photo_label = f"{today.day} {MONTHS[today.month-1]} {today.year}"
lines = [f"run={'true' if run else 'false'}", f"mode={mode}",
         f"upto={upto.isoformat()}", f"photo={today.isoformat()}", f"photo_label={photo_label}"]
print(f"Toronto {now:%Y-%m-%d %H:%M} : " + ", ".join(lines))
if out:
    with open(out, "a") as f:
        f.write("\n".join(lines) + "\n")
