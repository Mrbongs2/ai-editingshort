# Motion berita: wajah tokoh, bendera, wilayah

## 1. Verifikasi dulu

- Ringkasan berita dari pengguna (RSS, catatan sesi lain) adalah bahan, bukan fakta. Jalankan 1–3 WebSearch (`mode: "extended"` untuk peristiwa terbaru) pada klaim inti: siapa, apa, kapan, angka.
- Masukkan ke video hanya yang terkonfirmasi. Contoh yang dulu dihapus: order pesawat yang tidak ditemukan beritanya, jumlah hari yang berbeda antar-sumber, nama komite yang tidak cocok.
- Tuduhan terhadap orang/perusahaan: "dalam penyelidikan", "diduga", plus sumber. Kutipan langsung ≤ 15 kata dengan atribusi ("— Donald Trump kepada ABC News").
- Data: hanya angka yang ada di sumber (World Bank, ECB, dll.). Jangan membuat garis grafik dari dua titik data — tampilkan sebagai "A → B" dengan counter.
- Penutup selalu: "Bukan saran investasi" (untuk topik pasar), daftar sumber, kredit foto.

## 2. Struktur 60–75 detik (VO per adegan)

| Adegan | Isi | Visual |
|---|---|---|
| Hook | Peristiwa utama | Avatar tokoh besar + bendera, judul Bebas, sub, chip sumber |
| Aktor kedua | Siapa yang berperan | Dua avatar dihubungkan garis, kartu kutipan |
| Wilayah | Lokasi kejadian | Peta zoom ke negara/kota, pin berdenyut, bendera, kartu fakta |
| Hubungan dua negara | Arus barang/kebijakan | Peta Pasifik (`rotate -160`), negara disorot, busur beranimasi + label |
| Data | Angka pembanding | Bar chart dengan bendera + counter |
| Pasar | Reaksi | Kartu ▲▼, counter kurs, avatar analis |
| Penutup | Inti + disclaimer | Dua baris kontras, sumber, kredit foto |

Durasi dihitung dari VO: `starts[i] = intro + Σ(ceil(dur×30) + gap)`, total = akhir VO terakhir + outro; pasang lewat `calculateMetadata`.

## 3. Peta (assets/WorldMap.tsx)

- Butuh `npm i d3-geo topojson-client world-atlas @types/d3-geo @types/topojson-client` dan `"resolveJsonModule": true` di `tsconfig.json`.
- `WorldMap` menerima `rotate` (bujur), `center` [lon,lat], `zoom`, `highlight` (id ISO numerik → warna: AS `840`, China `156`, Jepang `392`, Prancis `250`, Jerman `276`), `arcs` (from/to/progress/color/lift), `pins` (at/color/pulse).
- `projectPoint(...)` memberi posisi layar sebuah koordinat dengan kamera yang sama — untuk menaruh bendera/avatar di atas negara.
- Negara kecil (Singapura) tidak ada di data 110m → pakai pin di koordinatnya.
- Zoom animasi: interpolasi `zoom` 1,6 → 5,2 dan `center` dalam 60 frame; bungkus peta dengan `overflow: hidden` supaya tidak meluber ke ticker.

## 4. Avatar & bendera

- Foto dari Wikimedia Commons (`scripts/wikimedia-fetch.py`), crop wajah 600×600, tampil bulat dengan ring warna (hijau Nvidia `#76B900`, biru AS `#3C78F0`, merah China `#DE2910`), bendera kecil di pojok, nama Bebas + jabatan + kredit 18 px di bawahnya.
- Bendera: SVG Commons (public domain), `Img` dengan border putih 2 px dan sudut 8 px.

## 5. Musik & suara

Musik berita: "modern serious financial news background, 110 BPM, pulsing synth bass, ticking hi-hats, light tension, unobtrusive under anchor voice, no vocals". VO pembaca berita dengan tag `[news anchor, authoritative, clear]`, atempo 1,05.
