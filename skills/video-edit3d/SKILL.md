---
name: video-edit3d
description: Edit video dengan animasi 3D & motion grafis plus klip realistis Google Veo (prompt ditulis agy-Gemini, dibuat lewat Google Flow) — memilih gaya yang cocok dari brief (low-poly PS1, Minecraft/voxel, peta rute 3D, exploded view produk, kartun 3D "what if", stick-figure, flat-vector ala Kurzgesagt, line-art minimalis, grafik angka naik), membuat klipnya dengan skill animasi yang terpasang, lalu menggabungkannya dengan footage asli, voiceover ElevenLabs, musik, teks Indonesia, dan kartu CTA jadi Reels 9:16 siap upload. Use when the user says "/video-edit3d", "/edit3d", "video 3D", "animasi 3D", "edit video 3d", "low poly", "minecraft", "voxel", "peta rute", "animasi rute ke lokasi", "exploded view", "grafik naik", "angka naik", "stick figure", "kartun what if", "motion graphic minimalis", "veo", "video AI realistis", "gabung veo dan 3d", or wants a 3D/animated scene mixed into a promo or content video.
---

# /video-edit3d — animasi 3D + edit jadi Reels

Skill ini **mengarahkan** ke 11 skill animasi (repo `~/.claude/skill-repos/claude-animation-skills`, ditautkan ke
`~/.claude/skills/`) lalu **menyelesaikan** videonya: gabung klip, VO, musik, CTA, loudness, ukuran file.
Semua skill animasi menghasilkan MP4 **1080×1920, 30 fps** — langsung cocok dengan Remotion dan footage 9:16.

Balas dalam Bahasa Indonesia. Kalau dipanggil dari Telegram, kirim progres singkat dan MP4 akhir lewat `reply`.

## 1. Pilih gaya dari brief

| Brief menyebut / butuh | Skill | Waktu render | Catatan |
|---|---|---|---|
| Rute/arah ke lokasi, "dari A ke B", "dekat bandara/mall" | `/map-route` | ±1,5 mnt | nama tujuan ≤ 26 karakter, menit + km nyata |
| Angka tumbuh, statistik, "0 → 10K", okupansi, rating | `/graph` | ±10 dtk | **pakai angka asli**, jangan mengarang |
| Bangun sesuatu blok demi blok, "membangun", voxel | `/minecraft` | ±1,5 mnt | 1 kata besar pixel di akhir |
| Suasana nostalgia/cerita pendek retro, PS1 | `/low-poly` | ±1,5 mnt | caption kuning kecil |
| Isi/bagian produk, "apa saja di dalamnya", teardown | `/breakdown` | ±1,5 mnt | tepat 6 label |
| Sains/skala/luar angkasa, penjelasan datar berwarna | `/kurzgesagt` | ±10 dtk | gaya flat vector |
| Kebiasaan, pilihan, compounding — hitam-putih tenang | `/dan-koe` atau `/minimalistic-graphics` | ±10 dtk | 1–2 baris huruf kecil |
| Explainer kartun "bagaimana kalau…" 30–45 dtk dengan VO | `/stick-figure` | beberapa mnt | perlu `setup.sh --voice` (±1 GB) sekali |
| Explainer kartun 3D "what if" dengan tokoh & properti | `/zach-d-films` (`/zach-3d-films`) | beberapa mnt | perlu `--voice`; GPU Mac |
| **Adegan realistis/sinematik**: orang, kamar asli bergerak, suasana kota, makanan, cuaca | **`/video-veo3d`** (agy-Gemini → Google Veo di Flow) | ±1–3 mnt/klip | **pakai kredit Flow → wajib persetujuan**; bisa dari foto asli |

Kalau brief cocok ke lebih dari satu gaya, pilih satu dan sebutkan alasannya dalam satu kalimat. Kalau sama sekali
tidak jelas, tawarkan 2 pilihan teratas. Jangan memakai nama/merek/tokoh pihak lain di teks video.

### Kombinasi Veo + 3D (pola yang disarankan)

Contoh Reels 25–30 dtk: **Veo hook** (kamar asli bergerak, 6–8 dtk) → **3D** (`/map-route` "15 menit ke pusat kota" atau
`/graph` angka tamu) → **Veo isi** (tamu bersantai) → **kartu CTA**. Urutannya:
1. agy menulis prompt Veo (`veo_prompt.py`) **dan** spec 3D → kirim rencana gabungan ke pengguna, tunggu persetujuan.
2. Render 3D (gratis) dan, setelah pengguna setuju kredit, generate Veo di Flow — boleh paralel.
3. Gabung dengan `gabung3d.py --clip-audio` (suara Veo dipertahankan, klip 3D diisi hening).

## 2. Buat klip animasinya

1. Panggil skill terpilih (Skill tool) — ikuti langkah **First use**, **Spec**, **Build** di SKILL.md-nya.
   Tulis spec & hasil di folder kerja proyek, mis. `EDITINGVIDEO/anim/<nama>/`.
2. Teks di spec **dalam Bahasa Indonesia** dan sependek batas karakter skill itu.
3. Cek cepat dulu dengan `--snap <detik>` (PNG) sebelum render penuh; lihat gambarnya.
4. Render penuh berjalan lama (WebGL) → jalankan di background, jangan polling.

## 3. Selesaikan jadi Reels

Pilih salah satu (untuk klip Veo yang bersuara tambahkan `--clip-audio`):

**A. Cepat (ffmpeg)** — klip 3D + footage + VO + musik + kartu penutup:
```bash
python3 ~/.claude/skills/video-edit3d/scripts/gabung3d.py \
  --clips anim/rute/rute.mp4 footage/kamar-01.mp4 anim/grafik/grafik.mp4 \
  --vo assets/vo.mp3 --music assets/bgm.mp3 --endcard assets/kartu-cta.png --endcard-dur 3 \
  --out out/<nama>.mp4
```
Menyeragamkan semua klip ke 1080×1920/30 fps, crossfade 0,35 dtk, musik otomatis turun saat VO bicara,
loudness −14 LUFS, kompres otomatis sampai ≤ 45 MB. Foto (`.jpg/.png`) di `--endcard` jadi still N detik.

**B. Lengkap (Remotion)** — kalau perlu teks animasi, judul, caption, logo: pakai skill `/produksi-video-remotion`
dan masukkan klip 3D sebagai `<OffthreadVideo muted>` (letakkan di `public/assets/video/3d/`).

**Audio:** VO, musik, SFX dari ElevenLabs (lihat `produksi-video-remotion/references/elevenlabs-audio.md`)
atau suara bawaan skill (Kokoro, gratis, lokal). Jangan memakai musik berhak cipta.

## 4. Cek & kirim

- Ambil 3–4 frame (`ffmpeg -ss <t> -i out.mp4 -frames:v 1 cek_<t>.jpg`) dan lihat: teks terbaca, tidak tertutup
  safe zone (bawah 240 px, kanan 130 px), animasi tidak hitam/kosong.
- Laporkan: path MP4, durasi, ukuran, gaya yang dipakai, dan setiap penyimpangan dari brief.
- Hasil akhir di `./out` (dari folder EDITINGVIDEO), ≤ 45 MB.

## Brand

Profil brand hanya dipakai bila brief menyebutnya (lihat `~/.claude/skills/planner-konten/brands.json`).
Contoh Fajar Residence: CTA **Instagram @fajaresidence.id** (bukan website), logo asli di kartu putih,
footage kamar asli yang distabilkan, font Marcellus + Fredoka. Untuk `/map-route`, tujuan = "Fajar Residence"
dan menit/km harus dari pengguna.

## Prasyarat & pembaruan

- Sudah terpasang: three.js, Playwright Chromium, GSAP, HyperFrames (lewat `kit/setup.sh`).
- Suara gratis + timing kata (untuk `/stick-figure`, `/zach-d-films`): sekali saja
  `bash ~/.claude/skill-repos/claude-animation-skills/kit/setup.sh --voice` (±1 GB).
- Perbarui skill animasi: `cd ~/.claude/skill-repos/claude-animation-skills && git pull && bash install.sh`.
