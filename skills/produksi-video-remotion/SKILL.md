---
name: produksi-video-remotion
description: Produksi video vertikal 9:16 dari brief sampai MP4 siap upload dengan Remotion — Reels/TikTok promo penginapan atau bisnis (hook, room tour, fasilitas, CTA), POV / silent vlog minimalis, kampanye musiman (libur sekolah, Nataru, tahun baru), dan motion berita (wajah tokoh, bendera, peta wilayah, kartu data). Termasuk aset dari folder Google Drive publik, Pixabay API, Pexels, foto berlisensi Wikimedia Commons, stabilisasi footage HP, voiceover + musik + SFX lewat ElevenLabs MCP, mixing & loudness, cek frame, dan render. Use when the user pastes a video brief or script ("buatkan video promo", "Reels 30 detik", "TikTok 45 detik", "video Nataru/tahun baru/libur sekolah", "POV silent vlog", "video motion berita", "muka tokoh, bendera dan wilayah", "pakai ElevenLabs", "video dari Drive saya + Pexels/Pixabay"), or asks to change fonts, text, VO, or CTA of such a video and re-render.
metadata:
  version: "1.0"
  bahasa: Indonesia
---

# /produksi-video-remotion — dari brief ke MP4 9:16

Skill ini merangkum alur yang sudah terbukti jalan untuk membuat video promo dan motion berita 1080×1920 @30fps dengan Remotion + ElevenLabs. Untuk sekadar memotong/menggabung video yang sudah ada, pakai `/edit-videoremotion`.

## 0. Aturan wajib

- **Balas dalam Bahasa Indonesia**, singkat, sebut apa yang berubah dari brief dan kenapa.
- **Cek preferensi brand di memori dulu** (mis. CTA Instagram bukan website, logo asli di kartu putih, footage kamar yang distabilkan). Kalau brief bertentangan dengan preferensi tersimpan, ikuti preferensi dan sebutkan penyimpangannya di laporan.
- **Jangan pernah meminta, menampilkan, atau mengetik API key.** Pengguna memasukkan key sendiri lewat `scripts/set-pixabay-key.mjs` (input tersembunyi / clipboard → `.env`, chmod 600). Jangan cetak isi `.env`.
- **Tokoh nyata:** pakai foto berlisensi (public domain / CC BY) dari Wikimedia Commons, tampilkan kredit di layar. Jangan membuat wajah tokoh nyata dengan AI.
- **Berita:** cek ulang klaim utama dengan WebSearch sebelum produksi. Klaim yang tidak ditemukan atau bertentangan antar-sumber **tidak dimasukkan**; tuduhan ditulis sebagai "diduga / dalam penyelidikan", selalu dengan sumber. Lihat `references/berita-motion.md`.
- **Jangan unduh musik berhak cipta** (YouTube, dsb.). Musik & SFX dibuat di ElevenLabs atau dari sumber bebas royalti.
- Kredit ElevenLabs dipakai tanpa bertanya hanya kalau pengguna sudah meminta ElevenLabs; cek sisa kuota dengan `account_get_usage` sebelum generate besar (musik 45–64 dtk ≈ 690–960 kredit, satu baris VO ≈ 80–225).

## 1. Intake (dari brief, tanpa banyak tanya)

Ambil dari brief: ID komposisi, durasi & timeline per adegan (frame), teks layar, naskah VO, palet warna, font, aset (Drive / stok), CTA, nama file output. Default kalau tidak disebut: 1080×1920, 30 fps, `--concurrency=2`, render ke `out/<nama>.mp4`, caption IG ke `out/caption_*.txt` bila diminta.

## 2. Aset video

1. **Folder Drive publik** → unduh per file:
   `curl -sL -A "Mozilla/5.0" "https://drive.usercontent.google.com/download?id=<FILE_ID>&export=download&confirm=t" -o file.mp4`
   (ID file bisa didapat dari konektor Drive bila tersedia, atau dari pengguna.)
2. **Footage HP goyang** → `python3 scripts/stabilize.py in.mp4 out.mp4 --smooth 10 --zoom 1.08` (OpenCV). Bandingkan frame sebelum/sesudah.
3. **Pixabay** → key di `.env` (`PIXABAY_API_KEY`). Cari dengan `node scripts/pixabay-search.mjs '{"hook":["curtain opening"],"kopi":["pouring coffee"]}'` — hasil diurutkan portrait dulu. Pixabay tidak punya API musik/SFX, dan konten lokal Indonesia sangat sedikit.
4. **Pexels** → halaman pencarian 403 untuk skrip; cari ID lewat WebSearch (`allowed_domains: ["pexels.com"]`), lalu unduh langsung:
   `curl -sL -A "<UA browser>" "https://www.pexels.com/download/video/<ID>/" -o pexels_<ID>.mp4`
5. **Pilih klip dengan contact sheet**: ambil 3–5 frame per kandidat (`ffmpeg -ss ... -frames:v 1 -vf scale=180:320`), gabungkan dengan PIL, lalu lihat. Hindari stok yang menyesatkan (mis. laut/kolam untuk kota yang tidak punya).
6. **Transcode ke 9:16** (pakai ffmpeg sistem `/opt/homebrew/bin/ffmpeg`, bukan bawaan Remotion):
   `-vf "fps=30,scale=w=1080:h=1920:force_original_aspect_ratio=increase,crop=1080:1920" -an -c:v libx264 -crf 19 -pix_fmt yuv420p -movflags +faststart`
   Crop offset untuk sumber landscape: `crop=ih*9/16:ih:iw*X-ih*9/32:0`. Simpan per proyek di subfolder (`public/assets/video/<kampanye>/`) supaya nama tidak bentrok; footage asli di `public/assets/real/` agar mudah menggantikan stok.

Detail lisensi & sumber: `references/aset-legal.md`.

## 3. Audio (ElevenLabs MCP)

Ringkas — detail di `references/elevenlabs-audio.md`:
- Satu flow per video (`creative_create_flow`) → musik (`node_type: music`, `eleven_music_v2_5`, `instrumental: true`, durasi ≥ video + 1 dtk), SFX (`eleven_text_to_sound_v2`), VO per adegan (`creative_generate_speech`, `eleven_v4`, tag nada seperti `[warm, inviting]`, `generations_count: 1`). Pakai voice yang sama antar video brand.
- Unduh via `creative_get_generations` (URL bertanda tangan, kedaluwarsa ±2 jam).
- Proses VO: buang hening awal/akhir → `atempo` 1.05–1.12 bila kepanjangan → `loudnorm=I=-16`. SFX lemah → `loudnorm=I=-17`. Simpan versi mentah di `raw/`.
- VO lebih panjang dari jendela adegan: percepat ≤1,12×, J-cut beberapa frame, atau **generate ulang kalimat yang lebih pendek** (jangan geser batas adegan dari brief).
- Musik kurang panjang: sambung dengan `acrossfade` (lihat referensi).

## 4. Komposisi Remotion

- Satu file per video (`src/<kampanye>/<Nama>.tsx`), daftarkan di `src/Root.tsx` dengan **skema Zod** (`zColor` untuk warna) dan **defaultProps inline** supaya semua teks/klip/volume bisa diedit di panel Props Studio.
- `<OffthreadVideo muted />` untuk semua klip, `premountFor={30}`, zoom pelan lewat `transform: scale()`, crossfade lewat opacity di Sequence yang mulai `fade` frame lebih awal.
- Audio: `Audio` dari `@remotion/media`; musik dengan fungsi volume yang **turun saat VO bicara** (jarak ke rentang VO → 0,16–0,2, naik ke 0,32–0,38 di jeda) + fade-in/out; VO di `Sequence` per adegan.
- Durasi bisa dihitung dari VO dengan `calculateMetadata`.
- Gaya teks siap pakai (minimalis Marcellus+Fredoka, promo Poppins, berita Bebas Neue+Inter): `references/gaya-tipografi.md`.
- Motion berita (peta d3-geo + world-atlas, avatar wajah, bendera, kartu data, ticker): `references/berita-motion.md`, komponen peta di `assets/WorldMap.tsx`.

## 5. QA sebelum render penuh

1. `npx tsc --noEmit` dan `npx eslint <file>` (aturan Remotion: jangan tulis `from={0}`).
2. Render still di frame kunci tiap adegan, gabungkan jadi satu contact sheet, lalu periksa:
   `npx remotion still <ID> out.png --frame=<f> --scale=0.35 --timeout=120000`
   Cari teks yang menabrak, kata yatim di baris kedua (perpendek teks atau `whiteSpace: "nowrap"`), teks putih di atas latar terang, elemen meluber ke area ticker/UI Instagram (±250 px bawah).
3. Kalau still gagal karena font timeout / `ERR_NETWORK_CHANGED`, ulangi dengan `--timeout=120000`.

## 6. Render & verifikasi

- Render di latar belakang (`run_in_background`), lalu normalisasi akhir:
  `ffmpeg -i raw.mp4 -c:v copy -af "loudnorm=I=-14:TP=-1.5:LRA=11" -ar 48000 -c:a aac -b:a 256k -movflags +faststart final.mp4`
- Verifikasi: jumlah frame (`ffprobe -count_frames -show_entries stream=nb_read_frames`), loudness (`ebur128` ≈ -14 LUFS), dan 6–10 frame sampel.
- Kirim file ke pengguna (SendUserFile), tambahkan bagian README untuk komposisi baru.

## 7. Laporan ke pengguna

Dalam Bahasa Indonesia: link file, hasil cek (frame, LUFS), tabel adegan → klip & sumber, biaya kredit ElevenLabs + sisa, semua penyimpangan dari brief beserta alasannya, klaim berita yang dihapus, dan hal yang masih perlu diganti (mis. stok yang sebaiknya diganti footage asli). Cantumkan link sumber stok/berita yang dipakai.

## Skrip & referensi

- `scripts/stabilize.py` — stabilisasi footage handheld (OpenCV + ffmpeg).
- `scripts/set-pixabay-key.mjs` — simpan key Pixabay ke `.env` proyek tanpa ditampilkan (jalankan dari root proyek).
- `scripts/pixabay-search.mjs` — cari video Pixabay per adegan, urut portrait dulu.
- `scripts/wikimedia-fetch.py` — unduh foto/bendera Wikimedia Commons + tulis `CREDITS.txt` (lisensi & kreator), dengan jeda anti-429.
- `references/elevenlabs-audio.md`, `references/aset-legal.md`, `references/gaya-tipografi.md`, `references/berita-motion.md`.
- `assets/WorldMap.tsx` — peta dunia SVG dengan kamera, sorotan negara, pin & busur.
