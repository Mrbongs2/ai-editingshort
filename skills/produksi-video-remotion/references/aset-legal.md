# Sumber aset & lisensi

| Sumber | Untuk | Cara | Catatan lisensi |
|---|---|---|---|
| Folder Google Drive pengguna (publik) | Footage asli properti/brand | `drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t` | Milik pengguna |
| Pixabay API | Video stok (pohon natal, kopi, tirai, kembang api) | `scripts/pixabay-search.mjs`, key di `.env` | Pixabay Content License, atribusi opsional |
| Pexels | Video stok vertikal (christmas dinner, teman backpacking, kamar mandi) | Cari ID via WebSearch → `pexels.com/download/video/<ID>/` dengan UA browser | Pexels License, atribusi opsional |
| Wikimedia Commons | Foto tokoh nyata, bendera SVG | `scripts/wikimedia-fetch.py` → `CREDITS.txt` | Pakai hanya Public domain / CC BY / CC BY-SA; tampilkan kreator + lisensi di layar |
| Natural Earth (paket `world-atlas`) | Peta dunia | `npm i d3-geo topojson-client world-atlas @types/d3-geo @types/topojson-client` | Public domain |
| ElevenLabs | Musik, SFX, VO | Lihat `elevenlabs-audio.md` | Sesuai paket langganan pengguna |

## Pilihan klip

- Utamakan footage asli pengguna untuk produk yang dijual (kamar, fasilitas, gedung). Stok hanya untuk suasana (natal, kembang api, kopi, teman).
- Jangan pakai stok yang menjanjikan hal yang tidak dimiliki (bathtub mewah, kolam renang, pemandangan laut). Kalau terpaksa, sebutkan di laporan dan sarankan ganti dengan footage asli lewat prop `shotX`.
- Klip AI-generated di Pixabay ditandai tag "ai generated" — boleh untuk suasana, hindari untuk produk.
- Pixabay jarang punya video portrait; klip landscape 4K tetap bagus setelah di-crop 9:16.

## Foto tokoh

- Cari di Commons: `generator=search&gsrsearch=filetype:bitmap <nama>&gsrnamespace=6&prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=900` — baca `LicenseShortName` dan `Artist`.
- Pilih potret close-up resmi bila ada (potret presiden AS = public domain).
- Potong jadi avatar persegi (PIL `crop` sekitar wajah → 600×600), tampilkan bulat dengan ring warna.
- Commons membatasi laju (HTTP 429): satu permintaan API untuk banyak judul (`titles=A|B|C`), jeda 1,5–5 detik antar unduhan, User-Agent deskriptif tanpa data pribadi.

## Keamanan

- Key API tidak pernah ditempel di chat atau terminal yang terekam; pakai `scripts/set-pixabay-key.mjs`.
- Jangan masukkan data pribadi pengguna ke URL / header permintaan eksternal.
