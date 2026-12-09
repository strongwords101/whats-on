"""Fetch UK and Irish TV listings, keep only programmes featuring the people in
config.json, and write site/data.json for the phone page.

    python build.py                 # download feeds and build
    python build.py --cache DIR     # reuse feeds already downloaded to DIR (ie.xml, uk.xml)

Standard library only, so it runs anywhere (including a scheduled GitHub Action).
"""
import argparse
import gzip
import json
import re
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent
CONFIG = HERE / "config.json"
OUT = HERE / "site" / "data.json"


def norm(s):
    """Lower-case, strip accents and punctuation, '&' -> 'and', drop a leading 'the'."""
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    s = s.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return re.sub(r"^the ", "", s)


def parse_time(s):
    # XMLTV: "20261208210000 +0000"
    return datetime.strptime(s.strip(), "%Y%m%d%H%M%S %z").astimezone(timezone.utc)


def load_feed(key, url, cache):
    if cache:
        return ET.parse(Path(cache) / f"{key}.xml").getroot()
    req = urllib.request.Request(url, headers={"User-Agent": "tv-picks/0.1"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return ET.fromstring(gzip.decompress(r.read()))


def year_of(p):
    m = re.match(r"\d{4}", p.findtext("date") or "")
    return int(m.group()) if m else None


def match_person(person, title, text, year):
    """Return a reason string if this programme features the person, else None."""
    ntitle = norm(title)
    name_hit = any(norm(a) in text for a in person["aliases"])
    for t in person["titles"]:
        nt = norm(t["t"])
        exact = ntitle == nt
        prefix = not t.get("strict") and ntitle.startswith(nt + " ")
        if not (exact or prefix):
            continue
        if year and t.get("y") and abs(year - t["y"]) > 1:
            continue  # same title, different film (e.g. the 1974 Orient Express)
        if t.get("strict") and not name_hit and not (year and t.get("y")):
            continue  # generic title, nothing to confirm it
        return "title"
    if name_hit:
        return "name"
    return None


def build(cache=None):
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    chans = {(c["feed"], c["id"]): c for c in cfg["channels"]}
    wanted = {k: c["name"] for k, c in chans.items()}
    picks, seen = [], set()

    for key, url in cfg["feeds"].items():
        root = load_feed(key, url, cache)
        for p in root.iter("programme"):
            ch = wanted.get((key, p.get("channel")))
            if not ch:
                continue
            stop = parse_time(p.get("stop"))
            if stop < now:
                continue
            title = p.findtext("title") or ""
            sub = p.findtext("sub-title") or ""
            desc = p.findtext("desc") or ""
            credits = " ".join(e.text or "" for e in p.iter() if e is not p and e.tag in
                               ("actor", "presenter", "director", "writer", "guest", "commentator"))
            text = norm(" ".join([title, sub, desc, credits]))
            year = year_of(p)
            people = []
            for person in cfg["people"]:
                why = match_person(person, title, text, year)
                if why:
                    people.append({"name": person["name"], "why": why})
            if not people:
                continue
            start = parse_time(p.get("start"))
            dedupe = (ch, start, norm(title))
            if dedupe in seen:
                continue
            seen.add(dedupe)
            cats = [c.text for c in p.findall("category") if c.text]
            cinfo = chans[(key, p.get("channel"))]
            extra = {"radio": True, "listen": cinfo.get("listen"), "player": cinfo.get("player")} if cinfo.get("radio") else {}
            picks.append({
                **extra,
                "title": title,
                "subtitle": sub,
                "desc": desc,
                "channel": ch,
                "start": start.isoformat().replace("+00:00", "Z"),
                "stop": stop.isoformat().replace("+00:00", "Z"),
                "year": year,
                "film": any(c.lower() in ("film", "films", "movie", "movies") for c in cats),
                "people": people,
            })

    picks.sort(key=lambda x: (x["start"], x["channel"]))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({
        "built": now.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "people": [p["name"] for p in cfg["people"]],
        "channels": [c["name"] for c in cfg["channels"] if not c.get("radio")],
        "stations": [c["name"] for c in cfg["channels"] if c.get("radio")],
        "picks": picks,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    return picks


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", help="folder holding ie.xml and uk.xml already downloaded")
    args = ap.parse_args()
    for x in build(args.cache):
        who = ", ".join(f"{p['name']} ({p['why']})" for p in x["people"])
        print(f"{x['start'][:16]}  {x['channel']:<20} {x['title']}  <- {who}")
