#!/usr/bin/env python3
"""
Gabungkan klip animasi 3D (hasil /low-poly, /minecraft, /map-route, dst.) + footage asli jadi satu Reels 9:16,
lalu tambahkan voiceover, musik (otomatis turun saat VO bicara), kartu penutup, dan loudness -14 LUFS.

  python3 gabung3d.py --clips a.mp4 b.mp4 [c.mp4 ...] --out out/hasil.mp4
                      [--vo vo.mp3] [--music bgm.mp3] [--music-vol 0.35]
                      [--endcard kartu.png --endcard-dur 3] [--xfade 0.35] [--max-mb 45]

Semua klip diseragamkan ke 1080x1920, 30 fps. Audio asli klip dibuang (pakai VO/musik).
Kalau file > --max-mb, otomatis dikompres ulang (CRF naik bertahap).
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

W, H, FPS = 1080, 1920, 30


def sh(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"✗ ffmpeg gagal:\n{r.stderr[-1500:]}")
    return r


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def has_audio(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    return bool(r.stdout.strip())


def norm(src, dst, still_dur=None, keep_audio=False):
    vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},format=yuv420p,setsar=1"
    pre = ["-loop", "1", "-t", f"{still_dur}"] if still_dur else []
    venc = ["-c:v", "libx264", "-crf", "16", "-preset", "fast"]
    if not keep_audio:
        sh(["ffmpeg", "-y", "-v", "error", *pre, "-i", src, "-an", "-vf", vf, *venc, dst])
    elif not still_dur and has_audio(src):
        sh(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", vf, "-af", "aresample=48000,aformat=channel_layouts=stereo",
            *venc, "-c:a", "aac", "-b:a", "192k", "-shortest", dst])
    else:  # klip tanpa suara (animasi 3D / foto) → isi hening supaya bisa disambung
        sh(["ffmpeg", "-y", "-v", "error", *pre, "-i", src, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-vf", vf, *venc, "-c:a", "aac", "-shortest", dst])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--vo"); ap.add_argument("--music")
    ap.add_argument("--music-vol", type=float, default=0.35)
    ap.add_argument("--endcard"); ap.add_argument("--endcard-dur", type=float, default=3.0)
    ap.add_argument("--xfade", type=float, default=0.35)
    ap.add_argument("--max-mb", type=float, default=45)
    ap.add_argument("--clip-audio", action="store_true", help="pertahankan suara asli klip (mis. audio Veo); klip tanpa suara diisi hening")
    ap.add_argument("--clip-vol", type=float, default=0.8, help="volume suara klip saat dicampur VO/musik")
    a = ap.parse_args()

    out = Path(a.out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); parts = []
        for i, c in enumerate(a.clips):
            p = tmp / f"c{i}.mp4"; norm(c, p, keep_audio=a.clip_audio); parts.append(p)
        if a.endcard:
            p = tmp / "end.mp4"; norm(a.endcard, p, a.endcard_dur, keep_audio=a.clip_audio); parts.append(p)

        # rantai crossfade video
        durs = [dur(p) for p in parts]
        inputs, fc, last, t, alast = [], [], "0:v", durs[0], "0:a"
        for p in parts:
            inputs += ["-i", p]
        for i in range(1, len(parts)):
            x = min(a.xfade, durs[i] / 3, durs[i - 1] / 3)
            off = t - x
            fc.append(f"[{last}][{i}:v]xfade=transition=fade:duration={x:.3f}:offset={off:.3f}[v{i}]")
            if a.clip_audio:
                fc.append(f"[{alast}][{i}:a]acrossfade=d={x:.3f}[ca{i}]")
                alast = f"ca{i}"
            last, t = f"v{i}", off + durs[i]
        total = t
        vmap = f"[{last}]" if len(parts) > 1 else "0:v"

        # audio: suara klip (opsional) + VO + musik (turun otomatis saat VO bicara)
        n = len(parts); amap = []
        vo = mu = None
        if a.vo:
            inputs += ["-i", a.vo]; vo = n; n += 1
        if a.music:
            inputs += ["-stream_loop", "-1", "-i", a.music]; mu = n; n += 1
        fade_out = max(total - 1.5, 0)
        mix = []
        if a.clip_audio:
            fc.append(f"[{alast}]atrim=0:{total:.3f},volume={a.clip_vol if (a.vo or a.music) else 1.0}[cl]"); mix.append("[cl]")
        if vo is not None:
            fc.append(f"[{vo}:a]aresample=48000,apad,atrim=0:{total:.3f},asplit=2[vo][sc]"); mix.append("[vo]")
        if mu is not None:
            fc.append(f"[{mu}:a]aresample=48000,atrim=0:{total:.3f},volume={a.music_vol},afade=t=out:st={fade_out:.2f}:d=1.5[mu]")
            if vo is not None:
                fc.append("[mu][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[duck]"); mix.append("[duck]")
            else:
                mix.append("[mu]")
        elif vo is not None:
            fc.append("[sc]anullsink")
        if mix:
            pre = "".join(mix) + (f"amix=inputs={len(mix)}:normalize=0," if len(mix) > 1 else "anull,")
            fc.append(pre + "loudnorm=I=-14:TP=-1.5:LRA=11[a]")
            amap = ["-map", "[a]"]

        crf = 20
        while True:
            cmd = ["ffmpeg", "-y", "-v", "error", *inputs]
            if fc:
                cmd += ["-filter_complex", ";".join(fc)]
            cmd += ["-map", vmap, *amap, "-t", f"{total:.3f}", "-c:v", "libx264", "-crf", str(crf), "-preset", "slow",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
            cmd += ["-c:a", "aac", "-b:a", "160k"] if amap else ["-an"]
            sh(cmd + [out])
            mb = out.stat().st_size / 1e6
            if mb <= a.max_mb or crf >= 32:
                break
            crf += 3
        lufs = fix_loudness(out, tmp) if amap else None
    print(json.dumps({"out": str(out), "detik": round(total, 2), "mb": round(mb, 1), "crf": crf, "lufs": lufs}))


def measure(p):
    r = subprocess.run(["ffmpeg", "-i", str(p), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    vals = [float(l.split("I:")[1].split()[0]) for l in r.stderr.splitlines() if l.strip().startswith("I:")]
    return vals[-1] if vals else None


def fix_loudness(out, tmp, target=-14.0):
    """loudnorm satu-pass sering meleset; ukur lalu koreksi gain (video disalin, tidak di-encode ulang)."""
    i = measure(out)
    if i is None or abs(i - target) <= 0.7:
        return i
    fixed = Path(tmp) / "fix.mp4"
    sh(["ffmpeg", "-y", "-v", "error", "-i", out, "-c:v", "copy", "-af", f"volume={target - i:.2f}dB,alimiter=limit=0.89",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", fixed])
    fixed.replace(out)
    return measure(out)


if __name__ == "__main__":
    main()
