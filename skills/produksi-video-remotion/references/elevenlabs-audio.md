# ElevenLabs MCP — musik, SFX, voiceover

Konektor ElevenLabs (tool `creative_*`). Muat schema dulu dengan ToolSearch `select:` bila tool masih deferred.

## Urutan kerja

1. `account_get_usage` → cek sisa kuota (character_limit − character_count).
2. `creative_create_flow` dengan nama video → simpan `flow_id`, pakai di semua panggilan.
3. Musik:
   ```json
   creative_add_flow_node {
     "flow_id": "...", "node_type": "music", "model_id": "eleven_music_v2_5",
     "label": "Chill travel indie 46s",
     "model_parameters": {"duration_seconds": 46, "lyrics_type": "instrumental", "instrumental": true},
     "prompt": "Upbeat yet chill indie-pop travel instrumental: 104 BPM, bright clean guitar, warm bass, light drums with claps, subtle sleigh bells, lift at 15 s, festive build at 36 s, clean ending, no vocals."
   }
   ```
   lalu `creative_run_flow_nodes` dengan `generations_count: 1`. Biaya ≈ 15 kredit/detik (36 dtk ≈ 540, 46 dtk ≈ 690, 64 dtk ≈ 960).
4. SFX: `node_type: "sfx"`, `model_id: "eleven_text_to_sound_v2"`, `model_parameters: {"duration_seconds": 2.5, "prompt_influence": 0.6}`. Prompt diakhiri "no music". Murah (8–20 kredit).
5. VO: `creative_generate_speech` dengan `model_id: "eleven_v4"`, `voice_id` dari `creative_list_voices` (atau voice brand yang sudah dipakai), `generations_count: 1`, tag nada di depan kalimat:
   - Promo: `[upbeat, excited, youthful]`, `[warm, chill, convincing]`, `[energetic, urgent]`
   - Vlog: `[soft, intimate]`, `[calm, dreamy, relaxed]`
   - Berita: `[news anchor, authoritative, clear]`, `[news anchor, measured]`
   Tulis angka sebagai kata bila perlu dibaca jelas ("dua puluh tujuh Januari", "delapan ratus lima puluh tujuh miliar dolar"); handle IG dibaca "fajaresidence titik id".
6. Hasil tidak perlu di-poll: panggil `creative_get_generations` (≤4 id per panggilan) untuk `full_res_url`, unduh dengan `curl` sebelum URL kedaluwarsa (±2 jam).

## Pemrosesan audio (ffmpeg)

VO — buang hening, opsional percepat, normalisasi:
```bash
ffmpeg -y -i raw/vo_1.mp3 -af "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12,areverse,atempo=1.05,loudnorm=I=-16:TP=-1.5:LRA=11" -ar 44100 -c:a libmp3lame -b:a 192k vo_1.mp3
```
Ukur durasi → frame: `ceil(durasi × 30)`. Masukkan ke prop `voDurationsSec`.

SFX terlalu pelan (mean < -28 dB): `loudnorm=I=-17:TP=-1.5:LRA=11`.

Musik kurang panjang — sambung bagian tengah dengan crossfade:
```bash
ffmpeg -y -i bed.mp3 -i bed.mp3 -filter_complex "[0:a]atrim=0:56,asetpts=PTS-STARTPTS[a];[1:a]atrim=20:64,asetpts=PTS-STARTPTS[b];[a][b]acrossfade=d=3:c1=tri:c2=tri" bed_ext.mp3
```

## Mixing di Remotion

- Musik 0,16–0,20 saat VO, 0,32–0,38 di jeda (hitung jarak frame ke rentang VO terdekat, interpolasi 10 frame), fade-in 8–15 frame, fade-out 25–60 frame terakhir.
- Tanpa VO (silent vlog): musik 0,36, SFX 0,45–0,7 di Sequence masing-masing dengan fade.
- Setelah render: `loudnorm=I=-14` ke file final (target Instagram/TikTok). Video tanpa VO biasanya hanya -23 LUFS sebelum dinormalisasi.

## Jebakan

- Jangan memanggil generate dua kali untuk "retry" — setiap panggilan ditagih.
- VO 7,7 dtk untuk adegan 5 dtk: lebih baik generate ulang kalimat pendek (±100 kredit) daripada mempercepat > 1,12×.
- Cek stereo/mono hanya kalau level aneh: `pan=mono|c0=c0` vs `c0=c1` dengan `volumedetect`.
