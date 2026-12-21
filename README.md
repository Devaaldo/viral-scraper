# viral-scraper

Scraper **berita viral sosmed Indonesia** — gratis, tanpa API key, tanpa login.
Satu file: `viral_scraper.py` (stdlib Python; Playwright cuma dipakai untuk Threads).

- Panduan tutor + naskah presentasi ke dosen: [TUTORIAL.md](TUTORIAL.md)
- Notebook TikTok (satu platform, topik viral): `notebooks/viral_tiktok.ipynb`
- Notebook topik MBG (≥2.000 baris berita): `notebooks/viral_mbg.ipynb`
- Contoh output run 21 Des 2026 (116 baris): `examples/`

## Jalankan

```bash
python viral_scraper.py --topic viral --days 3 --out out
python viral_scraper.py --topic "harga pangan" --days 7 --no-threads
```

| Argumen | Default | Keterangan |
|---|---|---|
| `--topic` | `viral` | kata kunci untuk Google News + portal |
| `--days` | `3` | jendela waktu berita |
| `--region` | `ID` | region Google Trends & TikTok |
| `--limit` | `30` | batas baris per sumber |
| `--out` | `./out` | folder output |
| `--threads-accounts` | `cnnindonesia,detikcom,kumparancom` | akun Threads di-scrape |
| `--only` | semua | pilih sumber, mis. `--only tiktok` atau `--only tiktok,google_news` |
| `--no-threads` | off | skip Playwright (lebih cepat) |

Output per run: `out/viral_<YYYYMMDD_HHMM>.csv` (utf-8-sig, siap Excel),
`.json`, dan `.md` (brief ringkas).

Kolom: `source, kind, title, url, author, metric, published, detail`.

## Sumber & trik (semua gratis)

| Sumber | Endpoint | Isi | Jenis |
|---|---|---|---|
| Google Trends ID | `https://trends.google.com/trending/rss?geo=ID` | topik trending + traffic + berita terkait | RSS publik |
| X Trends ID | `https://trends24.in/indonesia/` | 30 trend X teratas Indonesia | scrape HTML |
| TikTok | `https://www.tikwm.com/api/feed/list?region=ID&count=50` | video populer: views, likes, comments, shares, author, URL | API pihak ketiga gratis (tanpa key) |
| Google News | `https://news.google.com/rss/search?q=<topik> when:<N>d&hl=id&gl=ID&ceid=ID:id` | berita terbaru | RSS publik |
| Portal | detik, cnnindonesia, cnbcindonesia, tribunnews, okezone, tempo `/rss` | berita yang match kata kunci | RSS publik |
| Threads | `https://www.threads.com/@<akun>` via Playwright (Chromium Hermes) | post publik dari akun berita | browser headless |

Catatan teknis:
- `tikwm feed/list` **acak tiap call** → script union 4× call biar item region ID terkumpul, lalu filter `region == ID` dan dedupe `video_id`.
- Threads **search** butuh login (tanpa login: "Tidak ada hasil"), jadi yang di-scrape cuma **profil publik** (`threads.com/@akun`).
- TikTok search & Instagram (API tag/profil, search) balas 403/429 tanpa login → **tidak** dipakai.
- Google News link berbentuk redirect `news.google.com/rss/articles/...` (tetap bisa dibuka di browser).

## Batas & etika

Ini jalur abu-abu: endpoint publik/undocumented, tanpa kredensial, tanpa bypass login.
Bukan untuk data pribadi, bukan untuk bypass paywall/auth, dan jangan kenceng-kenceng
rate-nya (bisa kena blokir IP/Cloudflare). Untuk volume besar/komersial, pakai API resmi
(ScrapeCreators/Apify) — bukan script ini.
