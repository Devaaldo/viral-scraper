#!/usr/bin/env python3
"""viral_scraper.py — scraper berita viral sosmed Indonesia, gratis, tanpa API key.

Sumber (endpoint publik / undocumented, tanpa login):
  google_trends : trends.google.com/trending/rss?geo=ID
  x_trends      : trends24.in/indonesia (scrape HTML)
  tiktok        : tikwm.com/api/feed/list (API pihak ketiga gratis)
  google_news   : news.google.com/rss/search?q=...&when:Nd
  portal        : news.detik.com/rss, cnnindonesia.com/rss, cnbcindonesia.com/rss
  threads       : threads.com/@akun (Playwright, opsional — pakai --no-threads untuk skip)

Pemakaian:
  python viral_scraper.py --topic viral --days 3 --out out
  python viral_scraper.py --topic "harga pangan" --no-threads
"""
import argparse
import csv
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
HT = "{https://trends.google.com/trending/rss}"
PORTALS = {
    "detik": "https://news.detik.com/rss",
    "cnnindonesia": "https://www.cnnindonesia.com/rss",
    "cnbcindonesia": "https://www.cnbcindonesia.com/rss",
    "tribunnews": "https://www.tribunnews.com/rss",
    "okezone": "https://www.okezone.com/rss",
    "tempo": "https://rss.tempo.co/",
}
FIELDS = ["source", "kind", "title", "url", "author", "metric", "published", "detail"]


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def strip_tags(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def rss_items(data):
    root = ET.fromstring(data.lstrip())
    out = []
    for it in root.iter("item"):
        src = it.find("source")
        out.append({
            "title": (it.findtext("title") or "").strip(),
            "url": (it.findtext("link") or "").strip(),
            "published": (it.findtext("pubDate") or "").strip(),
            "author": (src.text or "").strip() if src is not None and src.text else "",
            "detail": strip_tags(it.findtext("description"))[:300],
        })
    return out


def recent(pub, days):
    try:
        dt = parsedate_to_datetime(pub)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt >= datetime.now(timezone.utc) - timedelta(days=days)
    except Exception:
        return True


def google_trends(geo="ID", limit=20):
    root = ET.fromstring(fetch(f"https://trends.google.com/trending/rss?geo={geo}"))
    rows = []
    for it in root.iter("item"):
        news = []
        first_url = ""
        for ni in it.findall(HT + "news_item"):
            t = (ni.findtext(HT + "news_item_title") or "").strip()
            u = (ni.findtext(HT + "news_item_url") or "").strip()
            if not first_url:
                first_url = u
            news.append(f"{t} — {u}")
        rows.append({
            "source": "google_trends", "kind": "trend",
            "title": (it.findtext("title") or "").strip(),
            "url": first_url, "author": "Google Trends ID",
            "metric": (it.findtext(HT + "approx_traffic") or "").strip(),
            "published": (it.findtext("pubDate") or "").strip(),
            "detail": " | ".join(news)[:600],
        })
    return rows[:limit]


def x_trends(limit=30):
    h = fetch("https://trends24.in/indonesia/").decode("utf-8", "ignore")
    seen, rows = set(), []
    for m in re.finditer(r'<a href="https://twitter\.com/search\?q=([^"]+)" class=trend-link>([^<]+)</a>', h):
        name = m.group(2).strip()
        if not name or name in seen:
            continue
        seen.add(name)
        rows.append({
            "source": "x_trends", "kind": "trend", "title": name,
            "url": f"https://x.com/search?q={m.group(1)}",
            "author": "X Trends ID", "metric": "", "published": "", "detail": "",
        })
        if len(rows) >= limit:
            break
    return rows


def tiktok(region="ID", count=30, attempts=4):
    # feed tikwm acak tiap call -> union beberapa call biar item region ID terkumpul
    rows, seen = [], set()
    for _ in range(attempts):
        if len(rows) >= count:
            break
        try:
            data = json.loads(fetch(f"https://www.tikwm.com/api/feed/list?region={region}&count=50"))
        except Exception as e:
            print(f"  [tiktok] attempt gagal: {e}")
            continue
        for it in data.get("data", []):
            if region and it.get("region") != region:
                continue
            vid = it.get("video_id")
            if vid in seen:
                continue
            seen.add(vid)
            au = it.get("author") or {}
            uid = au.get("unique_id", "")
            ts = it.get("create_time")
            pub = datetime.fromtimestamp(ts, tz=timezone.utc).isoformat() if ts else ""
            rows.append({
                "source": "tiktok", "kind": "video",
                "title": (it.get("title") or "").strip(),
                "url": f"https://www.tiktok.com/@{uid}/video/{vid}",
                "author": f"@{uid}", "metric": str(it.get("play_count") or ""),
                "published": pub,
                "detail": (f"likes={it.get('digg_count')} comments={it.get('comment_count')} "
                           f"shares={it.get('share_count')} region={it.get('region')}"),
            })
            if len(rows) >= count:
                break
    return rows


def google_news(query, days=3, limit=40):
    q = f"{query} when:{days}d"
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q, "hl": "id", "gl": "ID", "ceid": "ID:id"})
    rows = []
    for r in rss_items(fetch(url)):
        if not recent(r["published"], days):
            continue
        r.update(source="google_news", kind="news", metric="")
        rows.append(r)
    return rows[:limit]


def portals(keyword, days=3, limit=40):
    rows = []
    for name, url in PORTALS.items():
        try:
            items = rss_items(fetch(url))
        except Exception as e:
            print(f"  [portal:{name}] gagal: {e}")
            continue
        for it in items:
            if keyword.lower() in (it["title"] + " " + it["detail"]).lower() and recent(it["published"], days):
                it.update(source=name, kind="news", metric="")
                rows.append(it)
    return rows[:limit]


def find_chromium():
    base = Path.home() / "AppData/Local/hermes/tools"
    cands = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"))
    if not cands:
        cands = sorted(base.glob("chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe"))
    return str(cands[-1]) if cands else None


def threads_posts(accounts, per_account=8):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("  [threads] playwright tidak terpasang, skip")
        return []
    rows = []
    exe = find_chromium()
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, executable_path=exe,
                              args=["--no-sandbox", "--disable-blink-features=AutomationControlled"])
        ctx = b.new_context(user_agent=UA, locale="id-ID", viewport={"width": 1366, "height": 900})
        pg = ctx.new_page()
        for acc in accounts:
            try:
                pg.goto(f"https://www.threads.com/@{acc}", wait_until="domcontentloaded", timeout=45000)
                pg.wait_for_timeout(5000)
                items = pg.evaluate("""() => {
                  const els=[...document.querySelectorAll('a[href*="/post/"]')];
                  return els.map(a=>{
                    let n=a;
                    for(let i=0;i<7 && n.parentElement;i++){ n=n.parentElement; if((n.innerText||'').length>120) break; }
                    return {href:a.getAttribute('href'), text:(n.innerText||'').trim().slice(0,400)};
                  });
                }""")
            except Exception as e:
                print(f"  [threads:@{acc}] gagal: {e}")
                continue
            seen = set()
            for it in items:
                href = it.get("href") or ""
                if not href or href in seen:
                    continue
                seen.add(href)
                text = " | ".join(x.strip() for x in it["text"].splitlines() if x.strip())
                parts = [p for p in text.split(" | ")
                         if p.lower() != acc.lower() and not re.fullmatch(r"\d+ (jam|hari|menit|mnt|h|d)", p)]
                rows.append({
                    "source": "threads", "kind": "post",
                    "title": (max(parts, key=len) if parts else text)[:120], "url": "https://www.threads.com" + href,
                    "author": f"@{acc}", "metric": "", "published": "", "detail": text,
                })
                if len(seen) >= per_account:
                    break
        b.close()
    return rows


def write_outputs(rows, outdir, topic):
    outdir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    csv_path = outdir / f"viral_{stamp}.csv"
    json_path = outdir / f"viral_{stamp}.json"
    md_path = outdir / f"viral_{stamp}.md"
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    json_path.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

    by = {}
    for r in rows:
        by.setdefault(r["source"], []).append(r)

    def top(src, n=10, key=None):
        items = by.get(src, [])
        if key:
            items = sorted(items, key=key, reverse=True)
        return items[:n]

    def num(r):
        try:
            return int(r["metric"] or 0)
        except ValueError:
            return 0

    lines = [f"# Viral brief — topik: {topic} — {stamp}", ""]
    lines.append("| sumber | jumlah |")
    lines.append("|---|---|")
    for s, items in by.items():
        lines.append(f"| {s} | {len(items)} |")
    lines.append("")
    lines.append("## Google Trends ID")
    for r in top("google_trends"):
        lines.append(f"- {r['title']} ({r['metric']}) — {r['url']}")
    lines.append("")
    lines.append("## X Trends ID")
    lines.append("- " + " · ".join(r["title"] for r in top("x_trends", 20)))
    lines.append("")
    lines.append("## TikTok populer (views)")
    for r in top("tiktok", 10, key=num):
        lines.append(f"- {r['metric']} views — {r['title'][:90]} — {r['author']} — {r['url']}")
    lines.append("")
    lines.append("## Berita (Google News + portal)")
    for r in top("google_news", 15):
        lines.append(f"- [{r['source']}] {r['title']} — {r['published']} — {r['url']}")
    lines.append("")
    lines.append("## Threads")
    for r in top("threads", 15):
        lines.append(f"- {r['author']}: {r['title']} — {r['url']}")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return csv_path, json_path, md_path


def main():
    ap = argparse.ArgumentParser(description="Scraper berita viral sosmed ID (gratis, tanpa API key)")
    ap.add_argument("--topic", default="viral", help="kata kunci berita (default: viral)")
    ap.add_argument("--days", type=int, default=3, help="jendela waktu berita (hari)")
    ap.add_argument("--region", default="ID", help="region TikTok / Google Trends (default: ID)")
    ap.add_argument("--limit", type=int, default=30, help="limit per sumber")
    ap.add_argument("--out", default=str(Path(__file__).parent / "out"), help="folder output")
    ap.add_argument("--threads-accounts", default="cnnindonesia,detikcom,kumparancom",
                    help="akun Threads dipisah koma")
    ap.add_argument("--only", default="",
                    help="satu/lebih sumber: google_trends,x_trends,tiktok,google_news,portals,threads (default: semua)")
    ap.add_argument("--no-threads", action="store_true", help="lewati Threads (tanpa browser)")
    args = ap.parse_args()

    only = {s.strip() for s in args.only.split(",") if s.strip()}
    want = lambda name: not only or name in only
    rows = []
    jobs = []
    if want("google_trends"):
        jobs.append(("google_trends", lambda: google_trends(args.region, args.limit)))
    if want("x_trends"):
        jobs.append(("x_trends", lambda: x_trends(args.limit)))
    if want("tiktok"):
        jobs.append(("tiktok", lambda: tiktok(args.region, args.limit)))
    if want("google_news"):
        jobs.append(("google_news", lambda: google_news(args.topic, args.days, args.limit)))
    if want("portals"):
        jobs.append(("portals", lambda: portals(args.topic, args.days, args.limit)))
    for name, fn in jobs:
        try:
            got = fn()
            rows.extend(got)
            print(f"[{name}] {len(got)} baris")
        except Exception as e:
            print(f"[{name}] GAGAL: {type(e).__name__}: {e}")
    if want("threads") and not args.no_threads:
        accs = [a.strip() for a in args.threads_accounts.split(",") if a.strip()]
        try:
            got = threads_posts(accs)
            rows.extend(got)
            print(f"[threads] {len(got)} baris")
        except Exception as e:
            print(f"[threads] GAGAL: {type(e).__name__}: {e}")

    seen, uniq = set(), []
    for r in rows:
        key = (r["source"], r["url"], r["title"])
        if key not in seen:
            seen.add(key)
            uniq.append(r)
    rows = uniq
    csv_path, json_path, md_path = write_outputs(rows, Path(args.out), args.topic)
    print(f"\nTOTAL {len(rows)} baris")
    print(f"CSV  : {csv_path}")
    print(f"JSON : {json_path}")
    print(f"MD   : {md_path}")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
