#!/usr/bin/env python3
"""Daily Box Office auto-updater for Absolute Cinema (cinema-vault).
Uses only Python stdlib so GitHub Actions needs zero pip installs.
Reads & updates box_office.json from Wikipedia API + optional TMDB_API_KEY secret.
"""
import datetime
import json
import os
import re
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(ROOT, "box_office.json")
UA = "AbsoluteCinemaBoxOfficeBot/1.0 (https://github.com/HeisenBerg0718/cinema-vault)"
TMDB_KEY = os.environ.get("TMDB_API_KEY", "").strip()


def http_get_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_usd_millions(raw):
    if not raw:
        return None
    s = raw.replace(",", "").lower()
    m = re.search(r"\$\s*([\d.]+)\s*(billion|million|b|m)?", s)
    if not m:
        return None
    val = float(m.group(1))
    unit = (m.group(2) or "").strip()
    if unit in ("billion", "b"):
        return round(val * 1000.0, 2)
    if unit in ("million", "m"):
        return round(val, 2)
    return round(val / 1e6, 2) if val > 1e5 else round(val, 2)


def parse_inr_crore(raw):
    if not raw:
        return None
    s = raw.replace(",", "").lower()
    m = re.search(r"(?:₹|rs\.?|inr)\s*([\d.]+)\s*(?:crore|cr)", s)
    return round(float(m.group(1)), 2) if m else None


def fetch_wikipedia_gross(title, year=None):
    params = urllib.parse.urlencode({
        "action": "query",
        "prop": "revisions",
        "rvprop": "content",
        "rvslots": "main",
        "titles": title,
        "redirects": "1",
        "format": "json",
    })
    url = f"https://en.wikipedia.org/w/api.php?{params}"
    try:
        data = http_get_json(url)
        pages = data.get("query", {}).get("pages", {})
        for _, pg in pages.items():
            revs = pg.get("revisions") or []
            if not revs:
                continue
            wikitext = revs[0].get("slots", {}).get("main", {}).get("*", "")
            gross_m = re.search(r"\|\s*gross\s*=\s*([^\n]+)", wikitext, re.I)
            budget_m = re.search(r"\|\s*budget\s*=\s*([^\n]+)", wikitext, re.I)
            gross_raw = gross_m.group(1) if gross_m else ""
            budget_raw = budget_m.group(1) if budget_m else ""
            return {
                "wwUsd": parse_usd_millions(gross_raw),
                "wwInrCr": parse_inr_crore(gross_raw),
                "budgetUsd": parse_usd_millions(budget_raw),
                "budgetInrCr": parse_inr_crore(budget_raw),
            }
    except Exception as exc:
        print(f"  [wiki] {title}: {exc}")
    return None


def fetch_tmdb(tmdb_id, title):
    if not TMDB_KEY:
        return None
    try:
        if not tmdb_id:
            q = urllib.parse.urlencode({"api_key": TMDB_KEY, "query": title})
            d = http_get_json(f"https://api.themoviedb.org/3/search/movie?{q}")
            hits = d.get("results") or []
            if not hits:
                return None
            tmdb_id = hits[0].get("id")
        det = http_get_json(f"https://api.themoviedb.org/3/movie/{tmdb_id}?api_key={TMDB_KEY}")
        rev = det.get("revenue") or 0
        bud = det.get("budget") or 0
        return {
            "tmdb_id": tmdb_id,
            "wwUsd": round(rev / 1e6, 2) if rev > 0 else None,
            "budgetUsd": round(bud / 1e6, 2) if bud > 0 else None,
        }
    except Exception as exc:
        print(f"  [tmdb] {title}: {exc}")
    return None


def main():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        payload = json.load(f)

    updated = 0
    for mv in payload.get("movies", []):
        title = mv.get("title", "")
        wiki_title = mv.get("wiki_title") or title
        print(f"Checking: {title}")

        wiki = fetch_wikipedia_gross(wiki_title, mv.get("year"))
        if wiki:
            if wiki.get("wwUsd") and wiki["wwUsd"] >= (mv.get("wwUsd") or 0):
                mv["wwUsd"] = wiki["wwUsd"]
                mv["source"] = "Wikipedia Auto-Sync"
                updated += 1
            if wiki.get("wwInrCr") and wiki["wwInrCr"] >= (mv.get("wwInrCr") or 0):
                mv["wwInrCr"] = wiki["wwInrCr"]
                updated += 1
            if wiki.get("budgetUsd") and not mv.get("budgetUsd"):
                mv["budgetUsd"] = wiki["budgetUsd"]
            if wiki.get("budgetInrCr") and not mv.get("budgetInrCr"):
                mv["budgetInrCr"] = wiki["budgetInrCr"]

        tmdb = fetch_tmdb(mv.get("tmdb_id"), title)
        if tmdb:
            mv["tmdb_id"] = tmdb["tmdb_id"]
            if tmdb.get("wwUsd") and tmdb["wwUsd"] > (mv.get("wwUsd") or 0):
                mv["wwUsd"] = tmdb["wwUsd"]
                mv["source"] = "TMDB + Wikipedia Auto-Sync"
                updated += 1
            if tmdb.get("budgetUsd") and not mv.get("budgetUsd"):
                mv["budgetUsd"] = tmdb["budgetUsd"]

    payload["updated_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"Done. Updated fields: {updated}. Timestamp: {payload['updated_at']}")


if __name__ == "__main__":
    main()
