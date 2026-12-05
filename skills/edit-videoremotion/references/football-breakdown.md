# Konten sepak bola: klip berlisensi terbuka + "Bedah Taktik & Analisis Komedi"

Panduan untuk video breakdown sepak bola (tarkam, freestyle, street soccer) yang aman hak cipta:
klip berlisensi CC BY / milik sendiri → freeze-frame di momen lucu → lingkaran/panah penunjuk
pemain → narasi suara sendiri.

---

## 1. Alat

| Kebutuhan | Utama | Alternatif |
|---|---|---|
| Cari & unduh klip CC | `scripts/yt_cc.py` (yt-dlp terbaru via `uvx` + Node, **cek lisensi wajib**) | yt-dlp MCP `@kevinwatt/yt-dlp-mcp` |
| Info/berita olahraga | Tool bawaan WebFetch / skill `firecrawl:*` | Fetch MCP `mcp-server-fetch` |
| Lacak pemain/bola | `scripts/track_player.py` (OpenCV) | keyframe manual di Remotion |
| Freeze, anotasi, teks | Remotion (`<Freeze>`, SVG overlay) | ffmpeg `tpad` (freeze saja) |
| Narasi | Rekaman suara pengguna sendiri | ElevenLabs (berbayar, izin dulu) |

**Kalau memakai yt-dlp MCP**: MCP itu tidak mengecek lisensi. Sebelum klip dipakai, tetap jalankan
`python3 -I scripts/yt_cc.py check <url>` dan pastikan `reuse_allowed: true` serta `broadcast_risk: null`.

Setup MCP (opsional): lihat `setup-mcp.md` bagian "yt-dlp MCP & Fetch MCP".

---

## 2. Aturan sumber klip (wajib)

1. **Hanya** klip berlisensi **Creative Commons Attribution (CC BY)**, video milik pengguna sendiri,
   atau yang punya izin tertulis pemiliknya. Lisensi "Standard YouTube License" = **tidak boleh** dipakai ulang.
2. **Tolak rekaman siaran TV / kompetisi resmi** (Liga 1, EPL, UCL, timnas, Piala Dunia, highlight
   resmi klub/broadcaster) — walau diunggah ulang dengan label CC, pengunggah tidak punya hak atas
   siaran itu. `yt_cc.py` menolak otomatis judul/deskripsi yang mengandung kata kunci siaran;
   kalau ragu, tanyakan pengguna dan pilih klip lain.
3. Fokus: **tarkam/amatir, freestyle football, street soccer, futsal komunitas, latihan, kamera penonton
   di pertandingan akar rumput.** Kata kunci pencarian yang bagus: `tarkam`, `sepak bola kampung`,
   `street soccer`, `freestyle football`, `futsal funny`, `sunday league`, `amateur football fails`.
4. **Atribusi**: setiap unduhan menulis kredit ke `stock/stock-credits.md`. Salin ke deskripsi video:
   `Klip: "<judul>" oleh <channel> (<url>), CC BY.`
5. **Pemain amatir adalah orang biasa**: komedi menertawakan *kejadiannya*, bukan merendahkan
   orangnya (fisik, SARA, dll.). Hindari menampilkan nama/identitas pribadi pemain anak-anak.
6. Berita olahraga lewat Fetch/WebFetch: ambil **fakta** (skor, nama tim, waktu), tulis ulang dengan
   kata-kata sendiri. Jangan menyalin artikel atau memakai foto dari situs berita.

### Perintah
```bash
Y=~/.claude/skills/edit-videoremotion/scripts/yt_cc.py
python3 -I $Y search "tarkam lucu" -n 15                      # hasil sudah difilter Creative Commons
python3 -I $Y check "https://www.youtube.com/watch?v=<id>"    # lisensi, channel, broadcast_risk
python3 -I $Y download "<url>" source/tarkam-01.mp4 --section 01:12-01:24 --max-height 1080
python3 -I $Y download "<url>" source/latihan-saya.mp4 --own              # video milik sendiri
python3 -I $Y download "<url>" source/klip.mp4 --permission "izin DM IG @pemilik 15-11-2026"
```
- Skrip mengunduh video utuh lalu memotong `--section` dengan ffmpeg (re-encode, presisi frame).
- Selalu jalankan ffprobe pada hasil unduhan (SKILL.md Langkah 3). Klip YouTube sering 29.97 fps —
  normalisasi ke 30 fps sebelum masuk Remotion bila perlu.

---

## 3. Struktur video breakdown (contoh 45–60 detik, 9:16 atau 16:9)

| Bagian | Durasi | Isi |
|---|---|---|
| Hook | 0–3 s | Potongan momen paling lucu (1–2 detik) + teks besar "Perhatikan bek nomor 4…" |
| Setup | 3–15 s | Putar klip normal dari ±3–5 detik sebelum kejadian, narasi memperkenalkan situasi |
| **Freeze 1** | 1.5–3 s | Frame berhenti, zoom pelan 1.0→1.15 ke area pemain, lingkaran + panah muncul, narasi menjelaskan |
| Lanjut / slow-mo | 2–5 s | Putar lagi (opsional 0.5× di momen puncak) dengan lingkaran mengikuti pemain (data tracking) |
| **Freeze 2** (punchline) | 1.5–3 s | Freeze di momen lucu + teks/emoji, jeda narasi untuk efek komedi |
| Replay | 3–5 s | Ulang dari sudut/zoom berbeda |
| Penutup | 2–4 s | Kesimpulan lucu + CTA; kredit klip di deskripsi (boleh juga teks kecil di layar) |

Narasi gaya: santai, menunjuk detail, timing komedi. Contoh baris:
"Perhatikan posisi bek nomor 4 ini, tiga detik sebelum kejadian…", "Secara taktik ini disebut… nggak, ini nggak ada namanya."

---

## 4. Lacak pemain → JSON (OpenCV)

1. Ambil frame penanda: `ffmpeg -ss 3.0 -i source/tarkam-01.mp4 -frames:v 1 work/mark.png`
2. Tentukan kotak pemain/bola `x,y,w,h` (piksel video) — Claude bisa membaca `work/mark.png` dan memperkirakan.
3. Lacak + preview:
```bash
T=~/.claude/skills/edit-videoremotion/scripts/track_player.py
python3 -I $T source/tarkam-01.mp4 --start 3.0 --box 812,430,60,140 --duration 4 \
  --out public/tracks/bek4.json --preview work/bek4-preview.mp4
```
4. Cek preview (ambil 4 still atau tonton). Kalau lingkaran lepas (pemain tertutup/gerak cepat):
   lacak per segmen pendek dengan kotak baru, atau pakai keyframe manual.

Output: `{fps, width, height, startFrame, points:[{frame, t, cx, cy, w, h, ok}]}` — `cx,cy` = pusat
kotak dalam piksel video. Lingkaran "di kaki" digambar di `cy + h/2`.

---

## 5. Remotion: freeze-frame + anotasi

Muat `remotion:remotion-best-practices` dulu. Pola timeline (klip asli tetap satu file, tanpa render ulang):

```tsx
import {AbsoluteFill, Freeze, Sequence, interpolate, Easing, useCurrentFrame, useVideoConfig, staticFile} from "remotion";
import {Video} from "@remotion/media";
import track from "../public/tracks/bek4.json";

const CLIP = staticFile("source/tarkam-01.mp4"); // klip sudah di public/
const FREEZE_AT = 96;   // frame klip saat freeze (3.2 s × 30)
const HOLD = 75;        // lama freeze (2.5 s)

export const Breakdown: React.FC = () => (
  <AbsoluteFill style={{backgroundColor: "black"}}>
    {/* 1. putar sampai momen freeze */}
    <Sequence name="Play to freeze" durationInFrames={FREEZE_AT}>
      <Video src={CLIP} />
      <TrackedRing />
    </Sequence>

    {/* 2. freeze-frame + zoom + anotasi (audio klip dimatikan saat freeze) */}
    <Sequence name="Freeze 1" from={FREEZE_AT} durationInFrames={HOLD}>
      <FreezeZoom>
        <Freeze frame={FREEZE_AT}>
          <Video src={CLIP} muted />
          <TrackedRing />
        </Freeze>
      </FreezeZoom>
      <Arrow fromX={1300} fromY={250} toX={860} toY={520} />
      <Callout text="Bek no. 4 masih sibuk benerin kaos kaki" />
    </Sequence>

    {/* 3. lanjut dari frame yang sama */}
    <Sequence name="Continue" from={FREEZE_AT + HOLD} durationInFrames={120}>
      <Video src={CLIP} trimBefore={FREEZE_AT} />
      <TrackedRing offset={FREEZE_AT} />
    </Sequence>
  </AbsoluteFill>
);
```

Komponen pendukung (semua animasi lewat `useCurrentFrame()` + `interpolate()`):

```tsx
// Lingkaran yang mengikuti data tracking. `offset` = frame klip saat Sequence ini mulai.
const TrackedRing: React.FC<{offset?: number}> = ({offset = 0}) => {
  const frame = useCurrentFrame();
  const {width} = useVideoConfig();
  const s = width / track.width;                         // skala piksel video → komposisi
  const clipFrame = frame + offset;
  const p = track.points.find((q) => q.frame === clipFrame)
        ?? (clipFrame < track.startFrame ? null : track.points[track.points.length - 1]);
  if (!p) return null;
  return (
    <svg style={{position: "absolute", inset: 0}} width="100%" height="100%">
      <ellipse cx={p.cx * s} cy={(p.cy + p.h / 2) * s} rx={p.w * 0.9 * s} ry={p.w * 0.35 * s}
               fill="none" stroke="#FFD400" strokeWidth={6}
               style={{opacity: interpolate(frame, [0, 8], [0, 1], {extrapolateRight: "clamp"})}} />
    </svg>
  );
};

// Zoom pelan saat freeze, ke arah pemain.
const FreezeZoom: React.FC<{children: React.ReactNode}> = ({children}) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{
      transformOrigin: "45% 50%",
      scale: interpolate(frame, [0, 40], [1, 1.15], {extrapolateRight: "clamp", easing: Easing.bezier(0.16, 1, 0.3, 1)}),
    }}>{children}</AbsoluteFill>
  );
};

// Panah yang "tergambar" (stroke-dashoffset).
const Arrow: React.FC<{fromX: number; fromY: number; toX: number; toY: number}> = ({fromX, fromY, toX, toY}) => {
  const frame = useCurrentFrame();
  const len = Math.hypot(toX - fromX, toY - fromY);
  const draw = interpolate(frame, [6, 24], [len, 0], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  return (
    <svg style={{position: "absolute", inset: 0}} width="100%" height="100%">
      <defs><marker id="head" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto">
        <path d="M0,0 L8,4 L0,8 z" fill="#FFD400" /></marker></defs>
      <line x1={fromX} y1={fromY} x2={toX} y2={toY} stroke="#FFD400" strokeWidth={8}
            strokeDasharray={len} strokeDashoffset={draw} markerEnd={draw < 1 ? "url(#head)" : undefined} />
    </svg>
  );
};
```

Variasi efek yang cocok:
- **Spotlight**: layer hitam 55% dengan lubang radial-gradient di posisi pemain (pakai data tracking).
- **Desaturate sekeliling**: `filter: grayscale(1)` pada salinan klip + mask di area pemain.
- **Slow-mo** momen puncak: `<Video playbackRate={0.5} />` di Sequence tersendiri.
- **SFX komedi** di freeze (record scratch, "dun dun"): cari lewat `openverse.py audio` — cek lisensi.
- Teks callout gaya komik: font tebal, outline, muncul dengan `spring`/`Easing.spring`.

### Alternatif FFmpeg-only (freeze saja, tanpa anotasi animasi)
Freeze 2.5 detik di detik 3.2:
```bash
ffmpeg -i source/tarkam-01.mp4 -filter_complex \
 "[0:v]trim=0:3.2,setpts=PTS-STARTPTS[a];[0:v]trim=3.2,setpts=PTS-STARTPTS[b];\
  [b]tpad=start_mode=clone:start_duration=2.5[b2];[a][b2]concat=n=2:v=1:a=0[v]" \
 -map "[v]" -an work/freeze.mp4
```
(Audio perlu disisipi hening 2.5 s dengan `adelay`/`apad` bila klip berbunyi.)

---

## 6. Narasi suara sendiri

- Rekam per adegan (HP / mic laptop) → `voiceover/scene-01.m4a`, dst. Atau satu file utuh lalu potong per jeda (`silencedetect`).
- Bersihkan: `ffmpeg -i in.m4a -af "highpass=f=80,afftdn=nf=-25,loudnorm=I=-16:TP=-1.5" voiceover/scene-01.wav`
- Transkripsi untuk caption kata-per-kata: SKILL.md Langkah 7 (Whisper, bahasa Indonesia = model multibahasa).
- Turunkan volume audio klip saat narasi (ducking `volume` callback di `<Video>`), naikkan lagi saat jeda komedi.
- TTS ElevenLabs hanya bila pengguna minta (berbayar, izin dulu).

---

## 7. Checklist sebelum render

- [ ] Semua klip: `reuse_allowed: true` / `--own` / izin tertulis, dan bukan siaran TV.
- [ ] `stock/stock-credits.md` lengkap → disalin ke deskripsi video.
- [ ] Lingkaran/panah tidak lepas dari pemain (cek preview tracking & still di setiap freeze).
- [ ] Narasi tidak merendahkan orang; tidak ada data pribadi pemain.
- [ ] Loudness akhir −14 LUFS (sosial media), teks di zona aman 9:16.
