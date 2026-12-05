---
name: edit-videoremotion
description: Edit video end-to-end — mode FFmpeg (ffprobe/ffmpeg lewat Bash atau Bash MCP untuk cut, reformat 9:16, gabung klip, audio), mode Remotion (React — teks animasi, caption TikTok, transisi), atau hybrid. Termasuk footage stok dari Pixabay MCP, voiceover ElevenLabs (konektor / MCP / API), opsional VoiceStudio lokal atau OpenWhispr, transkripsi & subtitle Whisper, B-roll AI (Open-Higgsfield / konektor video), musik & SFX, akses file lewat Filesystem MCP, lalu preview & render MP4. Use when the user says "/edit-videoremotion", "edit video", "potong video", "gabung klip", "ubah ke 9:16", "cari footage pixabay", "cari foto unsplash", "cari gambar/SFX openverse", "aset gratis", "konten sepak bola", "bedah taktik", "breakdown lucu", "tarkam", "freeze frame", "lingkaran/panah pemain", "download klip youtube creative commons", "tambah voiceover", "kasih subtitle/caption", "edit teks di video", "bikin reels/shorts/TikTok", or wants to combine footage + voiceover + captions + text overlays.
---

# /edit-videoremotion — Edit video: FFmpeg + Remotion + Pixabay + ElevenLabs

Skill ini adalah **orkestrator**. Komponennya:

| Bagian | Alat | Status |
|---|---|---|
| Akses file | Tool bawaan Claude Code (Read/Write/Bash) — atau **Filesystem MCP** di Claude Desktop | wajib |
| Eksekusi FFmpeg | **Bash** bawaan — atau **Bash / Command Execution MCP** (Desktop Commander) | wajib |
| Footage stok | **Pixabay MCP** (`@hanoak/pixabay-mcp-server`), cadangan `scripts/pixabay.py` | opsional |
| Foto stok | **Unsplash** (konektor resmi `mcp.unsplash.com`, cadangan `scripts/unsplash.py`) | opsional |
| Foto & SFX Creative Commons | **Openverse** `scripts/openverse.py` (tanpa API key) | opsional |
| Klip YouTube CC BY (sepak bola amatir, dll.) | `scripts/yt_cc.py` (yt-dlp via uvx, cek lisensi wajib) / **yt-dlp MCP** | opsional |
| Berita / info olahraga | WebFetch bawaan / `firecrawl:*` / **Fetch MCP** | opsional |
| Lacak pemain/bola untuk anotasi | `scripts/track_player.py` (OpenCV) | mode breakdown |
| Voiceover | **ElevenLabs** (konektor `creative_generate_speech` / ElevenLabs MCP / API) | default |
| Voiceover lokal | **VoiceStudio** | opsional, hanya bila diminta |
| Dikte naskah | **OpenWhispr** | opsional, hanya bila diminta |
| Transkripsi/caption | Whisper (`@remotion/install-whisper-cpp`) atau `creative_transcribe_audio` | sesuai kebutuhan |
| Teks animasi & render React | plugin **Remotion** (`remotion:*`) | mode Remotion/hybrid |
| B-roll AI | konektor `creative_generate_video` / Open-Higgsfield (MuAPI) | opsional, berbayar |

Setup MCP & kunci API: lihat **[references/setup-mcp.md](references/setup-mcp.md)**.
Resep FFmpeg lengkap: lihat **[references/ffmpeg-recipes.md](references/ffmpeg-recipes.md)**.

Bahasa ke pengguna: **Bahasa Indonesia** (ikuti bahasa pengguna).

---

## 0. Aturan wajib

1. **Kunci API tidak pernah ditulis di kode, di skill ini, atau di chat.** Kunci hanya hidup di konfigurasi MCP (`env`), di `~/Documents/apikey/*.env` (pixabay.env, pexels.env, unsplash.env — chmod 600), atau di `~/.config/edit-videoremotion/.env` (symlink ke `~/Documents/apikey/pixabay.env`). Kalau pengguna menempelkan kunci di chat, jangan diulang; sarankan mereka menjalankan perintah setup sendiri di terminal.
2. **Generasi berbayar butuh izin eksplisit** (ElevenLabs, MuAPI/Open-Higgsfield, konektor `creative_*`): sebutkan berapa adegan/detik/klip yang dibuat, tunggu "ya".
3. **Jangan menimpa file sumber.** Semua output ke `work/` atau `out/`; ffmpeg selalu menulis ke nama file baru. Pakai `-n` (jangan overwrite) kecuali file itu buatan skill ini.
4. **Cek dulu, baru potong**: selalu jalankan `ffprobe` pada setiap footage sebelum perintah ffmpeg pertama.
5. **Render final hanya kalau diminta.** Default-nya berhenti di preview (file `work/preview.mp4` resolusi rendah atau Remotion Studio).
6. Mode Remotion: animasi **wajib** lewat `useCurrentFrame()` + `interpolate()`; muat Skill `remotion:remotion-best-practices` dulu, jangan menebak API Remotion.
7. Jangan timpa editan pengguna (kode yang berubah di luar percakapan dianggap disengaja).

---

## 1. Cek alat (sekali per sesi)

```bash
command -v ffmpeg ffprobe node npx uvx; ffmpeg -hide_banner -version | head -1
```
- Di **Claude Code**: Bash & file tools sudah bawaan, tidak perlu Filesystem/Bash MCP.
- Di **Claude Desktop (chat)**: perlu Filesystem MCP + Desktop Commander MCP (lihat setup-mcp.md).
- Cek MCP yang tersedia: cari tool bernama `mcp__pixabay__*`, `mcp__yt-dlp__*`, `mcp__fetch__*`, `mcp__elevenlabs__*`, `creative_generate_speech` (muat lewat ToolSearch bila deferred). Yang tidak ada → pakai cadangan atau beri tahu pengguna cara setup-nya.
- ffmpeg tidak ada → `brew install ffmpeg` (minta izin pengguna dulu).

---

## 2. Intake (tanyakan sekali, ringkas, pakai default)

- **Footage**: path file/folder. Atau "cari di Pixabay" + kata kunci.
- **Format**: 9:16 1080×1920 (default Reels/TikTok/Shorts), 16:9 1920×1080, 1:1 1080×1080. FPS 30.
- **Durasi target** & **tujuan** video.
- **Voiceover**: naskah ada / perlu ditulis / tidak. Provider default **ElevenLabs**; VoiceStudio hanya bila pengguna minta gratis/lokal.
- **Caption**: TikTok kata-per-kata (default), subtitle bawah, atau tidak.
- **Teks overlay**: judul, lower third, poin kunci, CTA; warna & font brand.
- **Musik/SFX**.

### Pilih mode
| Mode | Kapan | Alat |
|---|---|---|
| **FFmpeg-only** | potong, gabung, reformat, kompres, ganti audio, subtitle sederhana; cepat, tanpa React | Bash/MCP + ffmpeg |
| **Remotion** | teks animasi, caption gaya TikTok, transisi, lower third, edit interaktif di Studio | plugin Remotion |
| **Hybrid** (default bila ada teks animasi) | ffmpeg untuk pra-proses (cut, normalisasi fps/resolusi, audio), Remotion untuk lapisan teks & render akhir | keduanya |

Tulis rencana ke `edit-plan.md` (adegan, sumber, in/out, teks, VO per adegan).

Struktur folder kerja:
```
<proyek>/
  source/      # footage asli (read-only)
  stock/       # unduhan Pixabay + stock-credits.md
  work/        # hasil antara ffmpeg
  voiceover/   # scene-01.mp3 …
  captions/    # *.json / *.srt
  out/         # hasil akhir
```
(Mode Remotion: aset yang dipakai komposisi disalin/symlink ke `public/`.)

---

## 3. Analisis footage — ffprobe

Untuk setiap file:
```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=codec_name,width,height,r_frame_rate,pix_fmt,bit_rate:format=duration,size \
  -of json "source/clip1.mp4"
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels -of json "source/clip1.mp4"
```
Rangkum ke tabel (file, resolusi, fps, codec, durasi, ada audio?). Tandai klip yang beda fps/resolusi/codec → wajib dinormalisasi sebelum digabung.

Talking head: deteksi jeda diam
```bash
ffmpeg -hide_banner -i source/clip1.mp4 -af silencedetect=noise=-35dB:d=0.6 -f null - 2>&1 | grep silence_
```

---

## 4. Footage stok — Pixabay

**Utama: Pixabay MCP** (tool `mcp__pixabay__*`; cek nama tool yang sebenarnya setelah dimuat).
- Cari video: kata kunci bahasa Inggris memberi hasil terbaik; filter orientasi `vertical` untuk 9:16, `min_width`/`min_height` ≥ 1080, `safesearch=true`.
- Tampilkan 5–8 kandidat (id, durasi, resolusi, tag, link preview halaman Pixabay), biarkan pengguna memilih.
- Unduh file yang dipilih ke `stock/` dengan nama `pixabay-<id>-<slug>.mp4`. **Jangan hotlink** URL Pixabay di komposisi; selalu file lokal.
- Catat sumber di `stock/stock-credits.md` (id, URL halaman, kontributor). Lisensi Pixabay tidak mewajibkan atribusi, tapi catatan ini berguna.

**Cadangan bila MCP belum terpasang**: skrip bawaan skill ini membaca kunci dari environment / file `.env` pribadi (bukan dari chat):
```bash
P=~/.claude/skills/edit-videoremotion/scripts/pixabay.py
python3 -I $P check                                              # tes kunci
python3 -I $P videos "ocean sunset" --orientation vertical -n 8 --min-height 1080
python3 -I $P images "dentist smile" --orientation vertical -n 8
python3 -I $P download "<download-url dari hasil>" stock/pixabay-<id>-<slug>.mp4
```
Hasil berupa JSON (id, durasi, resolusi, tag, kontributor, halaman, URL unduh). Skrip tidak pernah mencetak kunci dan hanya mau mengunduh dari domain pixabay.com.
Kalau skrip melapor kunci tidak ditemukan → arahkan pengguna ke references/setup-mcp.md bagian Pixabay.

Setelah unduh, jalankan ffprobe (Langkah 3) pada file stok juga.

### 4b. Foto — Unsplash

**Utama: konektor resmi Unsplash** (`https://mcp.unsplash.com/mcp`, disambungkan pengguna lewat kartu konektor / Settings → Connectors; muat tool-nya lewat ToolSearch "unsplash"). Kalau belum tersambung, tawarkan kartunya (`search_mcp_registry` → `suggest_connectors`).

**Cadangan / bisa di-script: `scripts/unsplash.py`** — Access Key dibaca dari env `UNSPLASH_ACCESS_KEY` atau `~/Documents/apikey/unsplash.env` (disimpan pengguna lewat `zsh ~/Documents/apikey/simpan-unsplash-key.sh`).
```bash
U=~/.claude/skills/edit-videoremotion/scripts/unsplash.py
python3 -I $U check
python3 -I $U search "wedding bouquet" --orientation landscape -n 8
python3 -I $U download <photo-id> stock/unsplash-<id>-<slug>.jpg --width 2400
```
- `download` memanggil endpoint `download_location` (wajib menurut aturan API Unsplash), hanya mengunduh dari `images.unsplash.com`, dan menambahkan baris "Photo by … on Unsplash" ke `stock-credits.md` di folder tujuan.
- Lisensi Unsplash: gratis termasuk komersial, kredit dianjurkan (bukan wajib); tidak boleh menjual ulang foto mentah. Mode demo: 50 request/jam — jangan spam pencarian.
- Unsplash hanya foto (tidak ada video).

### 4c. Foto & audio Creative Commons — Openverse (tanpa API key)

`scripts/openverse.py` — mencari di api.openverse.org (Flickr, Wikimedia Commons, Freesound, museum, dll.). Tidak perlu kunci; batas anonim ±20 hasil per halaman dan rate limit per menit.
```bash
O=~/.claude/skills/edit-videoremotion/scripts/openverse.py
python3 -I $O check
python3 -I $O images "wedding rings" -n 10 --aspect wide --size large          # default: boleh komersial + boleh diedit
python3 -I $O images "church interior" --license pd                              # hanya public domain (tanpa atribusi)
python3 -I $O audio  "church bells" -n 8                                          # SFX / ambience
python3 -I $O download image <openverse-id> stock/openverse-<slug>.jpg
python3 -I $O download audio <openverse-id> stock/sfx-<slug>.mp3
```
- **Lisensi berbeda per file.** Tampilkan kolom `license` + `attribution_required` ke pengguna saat memberi kandidat. Default filter `commercial` = CC0, PDM, CC BY, CC BY-SA (boleh komersial & dimodifikasi). CC BY / BY-SA **wajib atribusi** → `download` otomatis menulis kredit lengkap ke `stock-credits.md`; ingatkan pengguna mencantumkannya di deskripsi/end card. CC BY-SA: hasil turunan harus berlisensi sama — sebutkan bila relevan.
- URL file diambil dari API Openverse (bukan dari input pengguna), dicek tipe konten (image/audio) dan dibatasi 300 MB.
- Openverse tidak punya video; untuk video pakai Pixabay/Pexels.

### 4d. Klip YouTube Creative Commons & konten "Bedah Taktik & Analisis Komedi" (sepak bola)

Panduan lengkap: **[references/football-breakdown.md](references/football-breakdown.md)** — baca sebelum mengerjakan konten olahraga/breakdown.

Ringkas:
- **Sumber**: hanya klip **CC BY**, milik pengguna (`--own`), atau ada izin tertulis (`--permission`). **Tolak rekaman siaran TV / kompetisi resmi** walau berlabel CC. Fokus tarkam/amatir, freestyle, street soccer.
- **Unduh** lewat `scripts/yt_cc.py` (memakai yt-dlp terbaru via `uvx` + Node; yt-dlp lama diblokir YouTube 403). Skrip mengecek lisensi & kata kunci siaran, memotong `--section` dengan ffmpeg, dan menulis kredit ke `stock-credits.md`. Kalau pakai yt-dlp MCP, tetap jalankan `yt_cc.py check <url>` dulu.
```bash
Y=~/.claude/skills/edit-videoremotion/scripts/yt_cc.py
python3 -I $Y search "tarkam lucu" -n 15
python3 -I $Y check "<url>"
python3 -I $Y download "<url>" source/tarkam-01.mp4 --section 01:12-01:24
```
- **Breakdown**: putar → **freeze-frame** di momen lucu (Remotion `<Freeze frame={n}>` + zoom pelan) → **lingkaran/panah** penunjuk pemain (data dari `scripts/track_player.py` atau keyframe manual) → **narasi suara pengguna sendiri** ("Perhatikan posisi bek nomor 4 ini tiga detik sebelum kejadian…") → punchline freeze kedua → replay.
```bash
python3 -I ~/.claude/skills/edit-videoremotion/scripts/track_player.py source/tarkam-01.mp4 \
  --start 3.0 --box 812,430,60,140 --duration 4 --out public/tracks/bek4.json --preview work/bek4-preview.mp4
```
- Komedi menertawakan kejadian, bukan merendahkan orangnya. Berita olahraga (Fetch/WebFetch): ambil fakta, tulis ulang sendiri.

### Urutan sumber yang disarankan
Video → Pixabay (lalu Pexels bila pengguna punya key). Foto → Unsplash, Pixabay, lalu Openverse. SFX/ambience → Openverse audio. Musik latar → file milik pengguna. **Jangan pernah memakai API key milik orang lain** atau key yang "ditemukan" di internet; minta pengguna mendaftar key sendiri.

---

## 5. Pra-proses & editing dengan FFmpeg

Pakai resep di [references/ffmpeg-recipes.md](references/ffmpeg-recipes.md). Ringkasan:

- **Cut cepat** (tanpa re-encode, bisa meleset ke keyframe): `ffmpeg -ss 00:00:05 -to 00:00:12 -i in.mp4 -c copy work/cut.mp4`
- **Cut presisi frame** (re-encode): `ffmpeg -i in.mp4 -ss 5 -to 12 -c:v libx264 -crf 18 -preset medium -c:a aac -b:a 192k work/cut.mp4`
- **Reformat ke 9:16** (crop tengah) atau **pad blur** (16:9 di atas latar blur) — lihat resep.
- **Normalisasi** semua klip ke 1080×1920, 30 fps, yuv420p, AAC 48 kHz **sebelum** digabung.
- **Gabung**: concat demuxer (`-f concat -safe 0 -i list.txt -c copy`) bila semua klip sudah seragam; selain itu filter `concat` atau `xfade` untuk transisi.
- **Audio**: `loudnorm` ke −14 LUFS (sosial media), ekstrak WAV 16 kHz untuk Whisper, mix VO + musik dengan ducking (`sidechaincompress`).
- **Subtitle sederhana** (mode FFmpeg-only): bakar `.srt`/`.ass` dengan filter `subtitles=` — **hanya bila build ffmpeg punya libass** (`ffmpeg -filters | grep subtitles`). ffmpeg Homebrew standar di Mac pengguna ini TIDAK punya `subtitles`/`drawtext` → teks & caption dikerjakan di Remotion (mode hybrid), atau lapisan teks transparan dari Remotion di-`overlay` dengan ffmpeg.
- **Preview cepat**: `-vf scale=-2:640 -crf 28 -preset veryfast` ke `work/preview.mp4`.

Setiap perintah: tampilkan apa yang dilakukan dalam satu kalimat, jalankan, lalu verifikasi output dengan ffprobe (durasi & resolusi sesuai rencana).

---

## 6. Voiceover

Naskah dipecah **per adegan**; output `voiceover/scene-XX.mp3` (mode Remotion: `public/voiceover/<compId>/scene-XX.mp3`).

**Default — ElevenLabs** (pilih yang tersedia, urut prioritas):
1. **Konektor ElevenLabs** yang tersambung di akun (`creative_generate_speech`, `creative_list_voices`, `creative_design_voice`) — pilih `voice_id` lewat `creative_list_voices`, jangan dari ingatan. Unduh hasilnya ke folder voiceover.
2. **ElevenLabs MCP resmi** (`elevenlabs-mcp` via `uvx`, tool `mcp__elevenlabs__*`) — file langsung tersimpan ke disk.
3. **API langsung** lewat skrip Node (`remotion-markup/voiceover.md`), kunci dari `process.env.ELEVENLABS_API_KEY`. Model `eleven_multilingual_v2` (mendukung Bahasa Indonesia).

**Opsional — VoiceStudio** (lokal, gratis, AGPL-3.0; hanya bila pengguna memintanya):
- Pengguna menjalankan VoiceStudio sendiri. Port tergantung cara install (Docker umumnya `3900`, backend langsung umumnya `8000`).
- **Buka `http://localhost:<port>/docs` dulu** untuk memastikan route & auth (biasanya ada `POST /v1/audio/speech` gaya OpenAI). Kunci (bila ada) di `VOICESTUDIO_API_KEY`.

**Opsional — OpenWhispr** (app dikte desktop; hanya bila diminta): untuk pengguna yang ingin **mendiktekan naskah VO atau revisi** dengan suara. Hasil dikte ditempel ke `edit-plan.md`. Tidak dipakai untuk transkripsi file video.

Setelah VO jadi:
- Ukur durasi tiap file: `ffprobe -v error -show_entries format=duration -of csv=p=0 voiceover/scene-01.mp3`.
- Mode FFmpeg: sesuaikan panjang klip per adegan dengan durasi VO, lalu mix (resep "VO + musik ducking").
- Mode Remotion: `calculateMetadata` menyetel durasi komposisi dari durasi VO.

---

## 7. Transkripsi & caption

Format caption kanonis: JSON tipe `Caption` (`@remotion/captions`): `text`, `startMs`, `endMs`, `timestampMs`, `confidence`. Untuk mode FFmpeg-only, ekspor juga ke `.srt`.

Sumber:
- **Whisper lokal** (`remotion-captions/transcribe-captions.md`): audio → WAV 16 kHz (`ffmpeg -i in.mp4 -vn -ac 1 -ar 16000 work/audio.wav`), `transcribe({ tokenLevelTimestamps: true })`, `toCaptions()`. Bahasa Indonesia: model multibahasa (`medium` / `large-v3`), **bukan** `*.en`.
- **Konektor `creative_transcribe_audio`** (ElevenLabs) → ubah ke format `Caption`.
- **.srt yang sudah ada** → `import-srt-captions.md`.
- VO dari TTS: transkripsi MP3 VO itu sendiri agar timestamp pasti cocok.

Tampilan:
- Remotion: `createTikTokStyleCaptions({ captions, combineTokensWithinMilliseconds: 1200 })`, highlight kata aktif (`display-captions.md`).
- FFmpeg-only: bakar `.ass` dengan style (font besar, outline hitam, posisi tengah-bawah di zona aman) — hanya bila ffmpeg punya filter `subtitles` (lihat ffmpeg-recipes.md bagian 0); kalau tidak, pakai Remotion.

---

## 8. Komposisi Remotion (mode Remotion / hybrid)

Muat Skill `remotion:remotion-best-practices`, lalu:
- **Setup**: `remotion:remotion-create` (`npx create-video@latest --yes --blank --no-tailwind <nama>`), tambah paket dengan `npx remotion add @remotion/media @remotion/transitions @remotion/captions @remotion/rough-notation @remotion/google-fonts`.
- **Timeline** (`remotion-markup/video-editing.md`): tiap `<Video>` dari `@remotion/media` node JSX sendiri dengan `from` / `durationInFrames` / `trimBefore` di-hardcode, `name` deskriptif; ripple edit pakai `<TransitionSeries>`. Pakai klip **hasil normalisasi ffmpeg** dari `work/`.
- **Teks** (bungkus `Interactive.Div` + `name`, `interpolate()` inline, properti `scale`/`translate`/`rotate`):
  - `TitleCard`, `LowerThird`, `KeyPoint` (`@remotion/rough-notation` `<Highlight>`/`<Underline>`/`<Circle>`), `Captions`, `CTA`.
  - 9:16: teks utama ≥ 64 px, caption 56–80 px, hindari ±250 px atas & ±350 px bawah (UI TikTok/Reels). `fitText()`/`measureText()` dari `@remotion/layout-utils`.
- **Audio**: `<Audio>` VO per `<Sequence>`, musik `loop` dengan `volume` fungsi untuk ducking, SFX di titik transisi.
- **Preview**: `npx remotion studio --no-open`, buka URL di browser bawaan.
- **Render** (hanya bila diminta): `npx remotion render <CompId> out/<nama>.mp4 --codec=h264 --crf=18`.

---

## 9. B-roll AI (opsional, berbayar — minta izin)

- Konektor `creative_generate_video` / `creative_generate_image` → unduh ke `stock/ai/`.
- Open-Higgsfield AI (self-hosted, gateway MuAPI, kunci di app pengguna atau `MUAPI_API_KEY`) → simpan hasil ke `stock/ai/`.
- Selalu normalisasi hasilnya dengan ffmpeg (Langkah 5) sebelum dipakai. Utamakan Pixabay (gratis) sebelum generatif.

---

## 10. Finishing & QA

1. Loudness akhir −14 LUFS, true peak −1 dB (resep `loudnorm`).
2. ffprobe output akhir: resolusi, fps, durasi, ada audio, ukuran file.
3. Ambil 3 still untuk dicek (awal, tengah, akhir): `ffmpeg -ss 3 -i out/final.mp4 -frames:v 1 work/check-1.png`.
4. Ekspor: H.264 + AAC, `-movflags +faststart`, `yuv420p` (kompatibel IG/TikTok/WhatsApp).

## 11. Laporan ke pengguna
- Yang sudah jadi + path (`out/…`, `edit-plan.md`, `stock/stock-credits.md`).
- Yang belum diverifikasi / menunggu (kunci API belum diset, VO belum digenerate, render belum dijalankan).
- Cara revisi: ubah `edit-plan.md` atau edit langsung di Remotion Studio, lalu jalankan `/edit-videoremotion` lagi.

## Referensi
- Remotion: https://www.remotion.dev/docs
- FFmpeg: https://ffmpeg.org/ffmpeg-filters.html
- Pixabay API: https://pixabay.com/api/docs/ · MCP: https://www.npmjs.com/package/@hanoak/pixabay-mcp-server
- ElevenLabs MCP: https://github.com/elevenlabs/elevenlabs-mcp
- Filesystem MCP: https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem
- Desktop Commander MCP: https://github.com/wonderwhy-er/DesktopCommanderMCP
- VoiceStudio (opsional): https://github.com/debpalash/VoiceStudio
- OpenWhispr (opsional): https://github.com/OpenWhispr
- Open-Higgsfield AI (opsional): https://github.com/Anil-matcha/Open-Higgsfield-AI
