# TUTORIAL — viral-scraper (buat presentasi ke dosen)

## 0. Satu paragraf: ini apa

`viral-scraper` = satu script Python yang mengumpulkan sinyal **berita/topik viral Indonesia**
dari 6 sumber publik sekaligus — Google Trends, X trends, TikTok, Google News, portal berita,
dan Threads — **tanpa API key dan tanpa login**. Output: CSV + JSON + ringkasan Markdown,
siap dibuka di Excel.

## 1. Alur data

```
[Google Trends RSS]  ─┐
[trends24.in]        ─┤
[tikwm TikTok feed]  ─┼─▶ normalisasi ke 1 skema (8 kolom) ─▶ dedupe ─▶ CSV + JSON + MD brief
[Google News RSS]    ─┤
[6 portal RSS]       ─┤
[Threads profiles]   ─┘   (Playwright, opsional)
```

Inti desainnya: **semua sumber beda bentuk (RSS/XML, HTML, JSON), tapi ujungnya satu tabel.**
Tiap baris = satu sinyal (trend / video / berita / post), dengan URL sumber supaya bisa dicek manual.

## 2. Peta kode (`viral_scraper.py`, 352 baris, stdlib + Playwright opsional)

| Fungsi | Tugas |
|---|---|
| `fetch(url)` | HTTP GET dengan UA Chrome + Accept-Language ID |
| `rss_items(data)` | parser RSS generik (title, link, pubDate, source, description) |
| `recent(pub, days)` | filter tanggal berita |
| `google_trends(geo)` | parse RSS Google Trends (namespace `ht:`), ambil traffic + berita terkait |
| `x_trends(limit)` | regex `class=trend-link` di `trends24.in/indonesia` |
| `tiktok(region, count)` | `tikwm.com/api/feed/list` — union 4× call, filter `region == ID`, dedupe `video_id` |
| `google_news(query, days)` | RSS Google News dengan operator `when:Nd` |
| `portals(keyword, days)` | RSS detik / cnnindonesia / cnbcindonesia / tribunnews / okezone / tempo, filter kata kunci |
| `find_chromium()` | cari `chrome.exe` di `~/AppData/Local/hermes/tools/chromium-*` |
| `threads_posts(accounts)` | Playwright: buka `threads.com/@akun`, ambil `a[href*="/post/"]` + teks ancestor |
| `write_outputs(rows, outdir, topic)` | tulis CSV (utf-8-sig), JSON, dan `.md` brief |
| `main()` | argparse → jalanin semua sumber → dedupe `(source,url,title)` → lapor jumlah per sumber |

Titik yang paling sering ditanya: **kenapa TikTok ada loop 4×?** Karena feed `tikwm` acak tiap
request (2–18 item, region campur), jadi di-union beberapa call lalu disaring `region == ID`.

## 3. Sumber & alasannya (semua gratis, tanpa key)

| Sumber | Endpoint | Isi | Jenis |
|---|---|---|---|
| Google Trends ID | `trends.google.com/trending/rss?geo=ID` | topik trending + `approx_traffic` + berita terkait | RSS publik |
| X Trends ID | `trends24.in/indonesia/` | 30 trend X teratas | scrape HTML |
| TikTok | `tikwm.com/api/feed/list?region=ID&count=50` | video populer: views, likes, comments, shares, author, URL | API pihak ketiga gratis |
| Google News | `news.google.com/rss/search?q=<topik> when:<N>d` | berita terbaru | RSS publik |
| Portal | detik, cnnindonesia, cnbcindonesia, tribunnews, okezone, tempo `/rss` | berita yang match kata kunci | RSS publik |
| Threads | `threads.com/@akun` via Playwright | post publik akun berita (cnnindonesia, detikcom, kumparancom) | browser headless |

Yang **tidak** dipakai (dicoba, gagal tanpa login): Threads search ("Tidak ada hasil"),
TikTok search (server error), Instagram API/search (429/404). Instagram di-skip.

## 4. Cara jalanin

```bash
git clone <url-repo> && cd viral-scraper
python viral_scraper.py --topic viral --days 3 --out out          # default, ~40-60 dtk
python viral_scraper.py --topic "harga pangan" --days 7 --no-threads   # tanpa browser, ~15 dtk
```

Prasyarat: Python 3.10+ (cukup stdlib). Untuk Threads: `pip install playwright` +
`playwright install chromium`; kalau tidak ada, pakai `--no-threads`.

Versi notebook (TikTok doang, topik viral): buka `notebooks/viral_tiktok.ipynb` → Run All.
Isinya sama dengan `--only tiktok`: ambil feed, tabel 15 teratas, ringkasan, simpan CSV/JSON/MD.

Versi notebook satu topik (MBG, ≥2.000 baris): buka `notebooks/viral_mbg.ipynb` → Run All (~8 menit).
Sumber: Google News RSS per bulan (Agu 2024–Des 2026) + tag page detik/kompas/tribun/okezone. Output: `out/mbg_<stamp>.csv`.

| Argumen | Default | Keterangan |
|---|---|---|
| `--topic` | `viral` | kata kunci Google News + portal |
| `--days` | `3` | jendela waktu berita |
| `--region` | `ID` | region Google Trends & TikTok |
| `--limit` | `30` | batas baris per sumber |
| `--out` | `./out` | folder output |
| `--threads-accounts` | `cnnindonesia,detikcom,kumparancom` | akun Threads |
| `--only` | semua | mode satu platform, mis. `--only tiktok` |
| `--no-threads` | off | skip Playwright |

## 5. Cara baca output

File: `out/viral_<YYYYMMDD_HHMM>.csv` (utf-8-sig, langsung rapi di Excel), `.json`, `.md`.

| Kolom | Isi |
|---|---|
| `source` | `google_trends`, `x_trends`, `tiktok`, `google_news`, `detik`, `okezone`, `threads`, … |
| `kind` | `trend` / `video` / `news` / `post` |
| `title` | judul/topik/caption |
| `url` | link sumber (bisa diklik) |
| `author` | akun / media |
| `metric` | traffic Google Trends atau views TikTok |
| `published` | tanggal (RFC822 / ISO) |
| `detail` | metrik tambahan (likes/comments/shares) atau ringkasan |

Contoh baris: `tiktok | video | "Gue lagi ngantre gorengan…" | https://tiktok.com/@kacaurus/video/… | @kacaurus | 23544228 | 2026-12-11T… | likes=… comments=… shares=… region=ID`

## 6. Naskah presentasi (±7 menit)

1. **Menit 0–1 — masalah.** "Saya diminta scraping berita viral di sosmed. API resmi
   (ScrapeCreators/Apify) berbayar; situs sosmed butuh login. Pertanyaannya: bisa nggak
   dapat sinyal viral lintas platform secara gratis?"
2. **Menit 1–2 — solusi.** 6 sumber publik, satu skema 8 kolom, satu script 352 baris.
   Tunjukkan diagram alur (bagian 1) dan tabel sumber (bagian 3).
3. **Menit 2–4 — demo live.** Jalankan:
   ```bash
   python viral_scraper.py --topic viral --days 3 --out out
   ```
   Lalu buka `out/viral_*.md` (ringkasan) dan `.csv` di Excel. Tunjukkan 1 baris TikTok
   dan 1 baris Google News beserta URL sumbernya.
4. **Menit 4–5 — hasil nyata (run 21 Des 2026).** 116 baris: 10 Google Trends, 30 X trends,
   19 TikTok, 30 Google News, 6 portal, 21 Threads. Contoh: `bucks vs warriors (500+)`,
   TikTok 23,5 jt views `@kacaurus`, berita "Viral Pesawat Berputar-putar di Langit Bogor".
5. **Menit 5–6 — batasan & etika.** Hanya data publik, tanpa login/kredensial, tanpa bypass
   auth; endpoint publik/undocumented = area abu-abu ToS; rate dijaga; untuk volume besar
   pakai API resmi. Instagram & search Threads/TikTok tidak bisa tanpa login → di-skip.
6. **Menit 6–7 — pengembangan.** Output `.xlsx`, jadwal harian (cron/Task Scheduler),
   filter topik, sentimen, dashboard.

## 7. Antisipasi pertanyaan dosen

| Pertanyaan | Jawaban singkat |
|---|---|
| "Ini legal?" | Ambil data publik tanpa login dan tanpa kredensial; tidak bypass auth/paywall. ToS-nya area abu-abu — itu sebabnya ada batas rate dan tidak untuk data pribadi. |
| "Kenapa nggak pakai API resmi?" | Berbayar + butuh key. Ini prototipe gratis; kalau produksi, pindah ke ScrapeCreators/Apify. |
| "Kenapa Instagram nggak ada?" | Tanpa login, API IG balas 429/404 dan search butuh login. Jujur masuk batasan, bukan diklaim ada. |
| "Kok TikTok cuma 19?" | Feed pihak ketiga acak per call (2–18 item) → di-union 4×, filter `region == ID`, dedupe `video_id`. |
| "Datanya valid?" | Tiap baris ada URL + timestamp; metrik diambil dari respons platform; dedupe `(source,url,title)`; bisa dicek manual. |
| "Bisa otomatis harian?" | Bisa: tinggal jadwalkan script (cron / Task Scheduler). Belum dibuat di repo ini. |
| "Skalabilitas?" | 1 run ~40–60 detik, ~100–200 baris. Volume besar → API resmi. |
| "Link Google News kok aneh?" | Itu redirect resmi `news.google.com/rss/articles/...`, tetap bisa dibuka di browser. |
| "Privasi?" | Cuma konten publik dari akun/media publik; tidak menyimpan data pribadi. |
| "Bedanya dengan social listening tool?" | Ini gratis, multi-sumber, tanpa key — cocok untuk prototipe/riset cepat, bukan monitoring penuh. |

## 8. Batasan (jujur)

- Endpoint bisa berubah/block kapan saja (Cloudflare, rate limit, API pihak ketiga tutup).
- Tidak ada sentimen/klasifikasi topik — masih data mentah + ringkasan.
- Threads cuma profil publik (search butuh login); IG tidak ada.
- Feed TikTok acak, bukan "top 100" resmi.

## 9. Ide lanjutan

`--xlsx` (openpyxl), cron harian, filter topik, scoring viral (views/jam), sentimen,
dashboard HTML, atau pindah ke API resmi untuk skala besar.
