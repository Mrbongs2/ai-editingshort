# Gaya tipografi siap pakai

Semua lewat `@remotion/google-fonts`. Ukuran untuk kanvas 1080×1920.

## A. Minimalis "aesthetic" (Marcellus + Fredoka) — POV vlog, promo lifestyle

Meniru Reels hotel estetik: judul tipis elegan + aksen bulat kuning, label kecil huruf kecil di kiri atas, **tanpa kotak, tanpa progress bar**.

```tsx
import { loadFont as loadMarcellus } from "@remotion/google-fonts/Marcellus";
import { loadFont as loadFredoka } from "@remotion/google-fonts/Fredoka";
const { fontFamily: serif } = loadMarcellus("normal", { weights: ["400"], subsets: ["latin"] });
const { fontFamily: rounded } = loadFredoka("normal", { weights: ["500", "600"], subsets: ["latin"] });
const SHADOW = "0 2px 14px rgba(0,0,0,0.45), 0 1px 3px rgba(0,0,0,0.35)";
```

- Judul baris 1: `serif`, 60–70 px, putih, `whiteSpace: "nowrap"` bila harus satu baris.
- Judul baris 2: `rounded` 600, 84–92 px, kuning `#F9C86A` / emas `#FFD166` (atau teal `#9ED9D4`, hijau daun `#BEE3BB`).
- Label kiri atas: `serif` 48–56 px, `left: 92, top: 300`, `whiteSpace: "pre-line"`, teks huruf kecil ditumpuk ("kamar luas\n& bersih").
- Label kamar: nama kamar `rounded` 76 px berwarna + keterangan `serif` 48 px.
- Animasi masuk: opacity + `translateY((1-t)*18)` + `blur((1-t)*6px)` selama 16 frame, `Easing.out(Easing.cubic)`.
- Gradasi tipis pengganti kotak: `linear-gradient(180deg, rgba(0,0,0,0.22) 0%, transparent 30%, transparent 62%, rgba(0,0,0,0.35) 100%)`.
- CTA: tombol pill gradasi teal→hijau dengan ikon Instagram, denyut `scale(1 + 0.035*sin(frame/6))`.

## B. Promo tebal (Poppins 700–900)

Badge pill berwarna + headline tebal dengan `*kata*` di-highlight, shadow tebal `0 6px 20px rgba(0,0,0,0.85)`, progress bar atas (hanya bila pengguna mau — beberapa pengguna minta dihapus).

## C. Berita (Bebas Neue + Inter)

```tsx
import { loadFont as loadBebas } from "@remotion/google-fonts/BebasNeue";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
```

- Headline Bebas 84–130 px, `lineHeight: 0.98`, highlight kata dengan `*...*`.
- Isi Inter 600, 34–40 px, `rgba(255,255,255,0.72)`.
- Latar navy gradasi radial + grid 60 px yang bergerak pelan, header merah "BERITA", ticker merah di `top: 1560`, chip sumber di `top: 1488`.

## Aturan teks

- Satu ide per layar, ≤ 2 baris judul. Kata yatim di baris kedua → perpendek kalimat atau pindahkan sebagian ke label kecil.
- Hindari zona UI Instagram: ±250 px bawah dan ±120 px kanan (ikon like/share).
- Emoji Apple tampil normal di render Mac; emoji 🎆 terlihat seperti kotak ungu kecil di ukuran kecil — wajar.
- Teks putih di atas latar terang (gedung siang, langit) butuh shade lebih gelap atau shadow lebih tebal.
