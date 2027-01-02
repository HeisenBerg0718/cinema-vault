#!/usr/bin/env python3
"""Daily Box Office auto-updater for Absolute Cinema (cinema-vault).
Uses only Python stdlib so GitHub Actions needs zero pip installs.
Reads & updates box_office.json from Wikipedia API + optional TMDB_API_KEY secret.
v438.3 fixes:
  - Unescapes HTML entities (&nbsp;, &#160;, {{nbsp}}) and strips <ref> tags before USD/INR parsing
  - Extracts Domestic / North America gross from Wikipedia Box office prose with sanity guard
  - Preserves non-null indiaNetCr / indiaGrossCr cleanly
  - Refreshes stale "Day N" / live summary banner when figures advance
  - Calls _append_daily_history() inside main() to record daily WW jumps
"""
import copy
import datetime
import html as html_lib
import json
import os
import re
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(ROOT, "box_office.json")
UA = "AbsoluteCinemaBoxOfficeBot/1.1 (https://github.com/HeisenBerg0718/cinema-vault)"
TMDB_KEY = os.environ.get("TMDB_API_KEY", "").strip()


def http_get_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def clean_wikitext(raw):
    if not raw:
        return ""
    s = html_lib.unescape(str(raw))
    # Strip <ref>...</ref> and self-closing <ref .../> so citation dates/numbers don't pollute parsing
    s = re.sub(r"<ref\b[^>]*>.*?</ref>", " ", s, flags=re.I | re.S)
    s = re.sub(r"<ref\b[^>]*/\s*>", " ", s, flags=re.I)
    # Normalize common Wikipedia spacing templates & non-breaking spaces
    s = re.sub(r"\{\{\s*(?:nbsp|spaces|snd|spnd)\s*(?:\|[^}]*)?\}\}", " ", s, flags=re.I)
    s = re.sub(r"\{\{\s*nowrap\s*\|([^}]*)\}\}", r"\1", s, flags=re.I)
    s = re.sub(r"[\u00a0\u2007\u202f\t]+", " ", s)
    return s


def parse_usd_millions(raw):
    if not raw:
        return None
    s = clean_wikitext(raw).replace(",", "").lower()
    m = re.search(r"\$\s*([\d]+(?:\.\d+)?)\s*(billion|million|b|m)?\b", s)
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
    s = clean_wikitext(raw).replace(",", "").lower()
    m = re.search(r"(?:₹|rs\.?|inr)\s*([\d]+(?:\.\d+)?)\s*(?:crore|cr)\b", s)
    return round(float(m.group(1)), 2) if m else None


def extract_domestic_usd_from_wikitext(wikitext):
    """Extract cumulative US & Canada / domestic gross (in USD millions) from Wikipedia Box office section."""
    if not wikitext:
        return None
    sec_m = re.search(r"==\s*Box office\s*==([\s\S]{0,6000})", wikitext, re.I)
    chunk = clean_wikitext(sec_m.group(1) if sec_m else wikitext[:8000])
    patterns = [
        r"grossed\s+(\$[\d.,]+\s*(?:billion|million))\s+in\s+the\s+United\s+States\s+and\s+Canada",
        r"(\$[\d.,]+\s*(?:billion|million))\s+in\s+the\s+United\s+States\s+and\s+Canada",
        r"(\$[\d.,]+\s*(?:billion|million))\s+in\s+North\s+America",
        r"domestic\s+(?:box\s+office\s+)?(?:gross|total)\s+of\s+(\$[\d.,]+\s*(?:billion|million))",
        r"earned\s+(\$[\d.,]+\s*(?:billion|million))\s+domestically",
    ]
    for pat in patterns:
        m = re.search(pat, chunk, re.I)
        if m:
            val = parse_usd_millions(m.group(1))
            if val and val >= 10.0:
                return val
    return None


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
                "domUsd": extract_domestic_usd_from_wikitext(wikitext),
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


def _append_daily_history(entry, prev_entry, today_str):
    hist = list((prev_entry or {}).get("daily_history") or [])
    if any(str(h.get("date")) == today_str for h in hist):
        entry["daily_history"] = hist[-30:]
        return
    prev_ww = (prev_entry or {}).get("wwUsd")
    cur_ww = entry.get("wwUsd")
    if prev_ww is not None and cur_ww is not None and cur_ww > prev_ww:
        delta = round(cur_ww - prev_ww, 2)
        if delta > 0:
            day_num = len(hist) + 1
            hist.append({
                "day": day_num,
                "label": today_str[5:],
                "date": today_str,
                "daily_usd_m": delta,
                "note": "Auto-synced WW jump"
            })
    entry["daily_history"] = hist[-30:]


def _refresh_day_banner(mv, today_date):
    """Keep the live banner fresh when WW/Dom updates and avoid stale 'Day 6' labels."""
    rel = mv.get("release_date")
    day_suffix = ""
    if rel:
        try:
            d0 = datetime.date.fromisoformat(str(rel)[:10])
            days = (today_date - d0).days + 1
            if 1 <= days <= 120:
                day_suffix = f"Day {days}"
        except Exception:
            pass
    parts = []
    if mv.get("indiaNetCr"):
        ig = f" (₹{mv['indiaGrossCr']} Cr Gross)" if mv.get("indiaGrossCr") else ""
        parts.append(f"India Net: ₹{mv['indiaNetCr']} Cr{ig}")
    if mv.get("domUsd"):
        parts.append(f"Dom: ${mv['domUsd']}M")
    if mv.get("wwUsd"):
        ww_txt = f"${mv['wwUsd']/1000.0:.2f}B" if mv["wwUsd"] >= 1000 else f"${mv['wwUsd']}M"
        parts.append(f"WW: {ww_txt}")
    if day_suffix:
        parts.append(day_suffix)
    if parts:
        mv["day1"] = " • ".join(parts)


def main():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        payload = json.load(f)

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    today_str = now_utc.strftime("%Y-%m-%d")
    today_date = now_utc.date()

    updated = 0
    for mv in payload.get("movies", []):
        prev_mv = copy.deepcopy(mv)
        title = mv.get("title", "")
        wiki_title = mv.get("wiki_title") or title
        print(f"Checking: {title}")

        mv_changed = False
        wiki = fetch_wikipedia_gross(wiki_title, mv.get("year"))
        if wiki:
            if wiki.get("wwUsd") and wiki["wwUsd"] > (mv.get("wwUsd") or 0):
                mv["wwUsd"] = wiki["wwUsd"]
                mv["source"] = "Wikipedia Auto-Sync"
                updated += 1
                mv_changed = True
            if wiki.get("domUsd"):
                cur_ww = mv.get("wwUsd") or wiki.get("wwUsd") or 0
                if wiki["domUsd"] > (mv.get("domUsd") or 0) and (not cur_ww or wiki["domUsd"] <= cur_ww):
                    mv["domUsd"] = wiki["domUsd"]
                    updated += 1
                    mv_changed = True
            if wiki.get("wwInrCr") and wiki["wwInrCr"] > (mv.get("wwInrCr") or 0):
                mv["wwInrCr"] = wiki["wwInrCr"]
                updated += 1
                mv_changed = True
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
                mv_changed = True
            if tmdb.get("budgetUsd") and not mv.get("budgetUsd"):
                mv["budgetUsd"] = tmdb["budgetUsd"]

        # Preserve non-null India totals if present
        for k in ("indiaNetCr", "indiaGrossCr"):
            if prev_mv.get(k) is not None and mv.get(k) is None:
                mv[k] = prev_mv[k]

        if mv_changed:
            _refresh_day_banner(mv, today_date)
        _append_daily_history(mv, prev_mv, today_str)

    payload["updated_at"] = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"Done. Updated fields: {updated}. Timestamp: {payload['updated_at']}")


if __name__ == "__main__":
    main()
