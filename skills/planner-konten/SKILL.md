---
name: planner-konten
description: Planner ide konten otomatis yang memilih "otak" sesuai permintaan — analisis mendalam/strategi pakai Neon (gemini-4-neon-high), ide/hook/naskah cepat pakai Hydrogen (gemini-4-hydrogen-medium) yang digabung dengan DeepSeek deepseek-v4.1-flash-1017 lewat router.ariaseta.com, dan ide gambar (cover, thumbnail, feed, poster) dibuat prompt-nya lalu digambar — semua model Gemini lewat Antigravity CLI (agy) dengan login akun Google, tanpa API key Gemini. Hasil disimpan ke plans/ dan diringkas untuk Telegram. Use when the user asks for content ideas, hooks, scripts, shot lists, content calendars, content strategy or analysis, or image/visual ideas — "ide konten", "buat hook", "naskah reels", "rencana konten", "analisis konten", "strategi konten", "kalender konten", "ide gambar", "buat gambar cover/thumbnail", "planner" — especially from the Telegram bot, before handing off to /produksi-video-remotion or /edit-videoremotion.
metadata:
  version: "1.0"
  bahasa: Indonesia
---

# /planner-konten — planner otomatis Neon · Hydrogen · DeepSeek · gambar (via Antigravity CLI)

## Aturan

- Balas dalam **Bahasa Indonesia**, singkat (dibaca di Telegram).
- **Jangan pernah** membaca, menampilkan, atau mengirim isi `~/.config/planner-konten/.env` atau API key apa pun. Kalau key belum ada, minta pengguna menjalankan sendiri:
  `zsh ~/.claude/skills/planner-konten/scripts/simpan-api-key.sh`
- Setelah rencana jadi: kirim ringkasan + path file, lalu **tunggu kata "lanjut"** sebelum mengedit video.
- Planner melayani **semua brand/klien/topik** pengguna. Konteks dasarnya umum; profil brand (CTA, kontak, gaya) diambil dari `brands.json` di folder skill **hanya kalau brief menyebut kata kuncinya**. Tambah brand baru dengan menyalin satu blok di file itu.

## Routing otomatis

| Permintaan | Mode | Mesin |
|---|---|---|
| Analisis, riset, strategi, kompetitor, kalender konten, persona, tren, "kenapa…", atau brief > 700 karakter | `deep` | **Neon** = `agy --model gemini-4-neon-high` (cadangan otomatis `gemini-4-hydrogen-high`) |
| Ide konten, hook, naskah, shot list cepat (default) | `fast` | **Hydrogen** = `agy --model gemini-4-hydrogen-medium` **+ DeepSeek** `deepseek-v4.1-flash-1017` paralel, lalu **digabung oleh DeepSeek** jadi 3 ide terbaik + naskah 30 detik |
| Gambar, visual, cover, thumbnail, poster, feed, carousel, moodboard | `image` | Hydrogen menulis konsep + `PROMPT_GAMBAR`, lalu `agy` membuat gambar (tersimpan di `~/.gemini/antigravity-cli/brain/…`) dan disalin otomatis ke `plans/images/<slug>/` |

Kalau pengguna menyebut mode secara eksplisit ("analisis mendalam", "cepat aja", "buat gambarnya"), pakai `--mode` yang sesuai.

## Riset pendukung ide (OpenAlex)

Kalau ide butuh dasar riset — konten edukasi, kesehatan, kedokteran gigi, gizi, parenting, teknologi/AI, mitos vs fakta,
"menurut penelitian…", atau tren topik akademik — **sebelum** menjalankan `planner.py`:

1. Cari 3–5 temuan kunci dengan tool `openalex_*` (resolve topik/judul → `openalex_search_entities` /
   `openalex_analyze_trends`), mengikuti panduan filter & ID di [references/openalex-riset.md](references/openalex-riset.md).
2. Tempelkan ke brief sebagai blok **"Fakta pendukung:"** (judul singkat, tahun, jurnal, angka/tren, DOI atau ID `W…`).
3. Jalankan planner seperti biasa; agy/DeepSeek akan memakai fakta itu untuk hook & naskah.
4. Di ringkasan Telegram, sebut sumbernya ("data OpenAlex") dan jangan klaim angka di luar yang ditemukan.

Brief promo biasa (penginapan, produk, CTA) tidak perlu langkah ini.

## Cara menjalankan

Dari folder kerja (mis. `~/Documents/EDITINGVIDEO`):

```bash
python3 ~/.claude/skills/planner-konten/scripts/planner.py "<brief pengguna apa adanya>"
python3 ~/.claude/skills/planner-konten/scripts/planner.py --mode deep "<pertanyaan>"
python3 ~/.claude/skills/planner-konten/scripts/planner.py --mode image --count 3 "<brief visual>"
python3 ~/.claude/skills/planner-konten/scripts/planner.py --dry-run "<brief>"   # cek routing & kesiapan tanpa memanggil model
```

Opsi: `--name <slug>` (nama file), `--out-dir plans` (default). Output: `plans/<tanggal>-<slug>-<mode>.md`; stdout berisi mode, mesin, path file, catatan, dan ringkasan ≤ 1.800 karakter untuk dikirim ke Telegram. Gambar (mode image) dikirim sebagai file ke chat.

### Gambar dari foto asli (`--ref`)

`--mode image --ref footage/kamar-fajar` (folder atau beberapa file foto): foto disalin ke folder kerja agy, Hydrogen menulis
prompt "Edit reference photo <file>: …", lalu agy **mengedit foto asli** (tata ruang, perabot, kasur, warna tetap; ditambah
dekorasi/cahaya/suasana). ±1–2 menit per gambar. Hasil disalin ke `plans/images/<slug>/`. Tanpa `--ref`, agy membuat gambar baru.

### Hasil panjang → Telegraph + PDF (otomatis)

Kalau file hasil ≥ 3.500 karakter, planner menjalankan `scripts/md_share.py` dan menambah bagian `--- BAGIKAN ---`:
`TELEGRAPH: <url>` (Instant View di Telegram; dipecah jadi beberapa halaman kalau > ±55 KB) dan `PDF: <path>` (di sebelah file .md).
Kirim ke Telegram: ringkasan + link Telegraph + PDF sebagai lampiran.

- `--share both|pdf|none|auto` (default `auto`), `--private` = PDF saja (isi sensitif; halaman Telegraph publik bagi pemegang link).
- Manual untuk file apa pun: `python3 scripts/md_share.py plans/file.md [--title "Judul"] [--pdf-only]`.
- Token akun Telegraph dibuat otomatis sekali di `~/.config/planner-konten/telegraph.json` (izin 600). PDF butuh Google Chrome.

Mode fast memakan kuota DeepSeek; biaya tercatat di baris "Catatan" (dari `usage.cost`).

## Konfigurasi (env var atau `~/.config/planner-konten/.env`)

| Variabel | Default | Keterangan |
|---|---|---|
| `ARIA_ROUTER_API_KEY` | — | Wajib untuk mode fast (diisi lewat `simpan-api-key.sh`) |
| `ARIA_ROUTER_BASE_URL` | `https://router.ariaseta.com/v1` | Endpoint OpenAI-compatible |
| `DEEPSEEK_MODEL` | `deepseek-v4.1-flash-1017` | |
| `PLANNER_CLI` | `agy` | `agy` (login Google, tanpa API key) atau `gemini` (butuh API key) |
| `AGY_BIN` | PATH / `~/.gemini/bin/agy` | Lokasi Antigravity CLI |
| `NEON_MODEL` | `gemini-4-neon-high` | Model analisis mendalam (`agy models` untuk daftar lengkap) |
| `HYDROGEN_MODEL` | `gemini-4-hydrogen-medium` | Model ide cepat & gambar |
| `NEON_FALLBACK` | `gemini-4-hydrogen-high` | Dipakai otomatis bila Neon gagal |
| `GEMINI_IMAGE_EXTENSION` / `GEMINI_API_KEY` | — | Hanya bila `PLANNER_CLI=gemini` |

Cek model yang tersedia: `~/.gemini/bin/agy models`.

## Biaya

- Model Gemini (Neon, Hydrogen, gambar) dipanggil lewat **Antigravity CLI dengan login akun Google** — memakai kuota paket akun Google-mu, tanpa API key dan tanpa billing API terpisah.
- Gemini CLI lama tidak lagi menerima login akun Google pribadi (sejak 18 Juni 2026), karena itu planner memakai `agy`.
- DeepSeek lewat router ARIA memakai saldo/kuota akun ARIA (biaya tercatat di `usage.cost`).

## Prasyarat

- Antigravity CLI `agy` terpasang dan sudah login sekali dengan akun Google (`agy`, ikuti login di browser).
- Python 3 dengan paket `openai` (`pip install openai`; tanpa paket ini skrip memakai HTTP biasa).
- `ARIA_ROUTER_API_KEY` diisi lewat `zsh ~/.claude/skills/planner-konten/scripts/simpan-api-key.sh`.
- Catatan teknis: `agy` dijalankan di folder sementara yang kosong dengan instruksi "tanpa tool" supaya agen langsung menjawab; jawabannya dibaca dari `--output-format json`.

## Kalau gagal

- "ARIA_ROUTER_API_KEY belum diisi" → minta pengguna menjalankan `simpan-api-key.sh`.
- "agy gagal / tidak mengembalikan jawaban" → jalankan `~/.gemini/bin/agy` sekali untuk cek login; cek nama model dengan `agy models`.
- Kalau salah satu mesin di mode fast gagal, skrip tetap menyimpan hasil dari mesin yang berhasil dan menulis catatannya.
- Mode image tanpa file gambar → prompt gambar tetap tersimpan dan bisa dipakai manual.
