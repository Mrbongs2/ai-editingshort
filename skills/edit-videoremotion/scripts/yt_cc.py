#!/usr/bin/env python3
"""YouTube Creative-Commons helper for /edit-videoremotion (wraps the local yt-dlp CLI).

Purpose: find and download ONLY clips that are licensed for reuse (YouTube
"Creative Commons Attribution" = CC BY), or clips the user owns / has written
permission for. TV-broadcast footage (Liga 1, EPL, Champions League, timnas
broadcasts, etc.) is NOT allowed even if someone re-uploaded it under CC —
that uploader cannot grant rights they don't hold. Prefer amateur/tarkam,
freestyle, street soccer, training, fan-filmed grassroots matches.

Every download appends a CC BY credit line to <output-dir>/stock-credits.md.
CC BY requires attribution: put those credits in the video description.

Usage (run with python3 -I):
  yt_cc.py search "<query>" [-n 15]          # YouTube search filtered to Creative Commons
  yt_cc.py check <youtube-url>                # show license / channel / duration
  yt_cc.py download <youtube-url> <output.mp4> [--section 01:10-01:40] [--max-height 1080]
                    [--own | --permission "<who/when>"]
"""
import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.parse

CC_FILTER = "EgIwAQ%3D%3D"  # YouTube search param: Creative Commons only
BROADCAST_HINTS = re.compile(
    r"\b(highlights?|full match|liga ?1|bri liga|premier league|epl|champions league|ucl|laliga|"
    r"serie a|bundesliga|world cup|piala dunia|aff|afc|timnas|bein|vidio|rcti|indosiar|sctv|"
    r"mola|espn|sky sports|fifa)\b",
    re.I,
)


def ytdlp():
    """Prefer the latest yt-dlp via uvx (isolated, always current — YouTube blocks
    old versions with HTTP 403) and Node as the JS runtime YouTube now requires.
    Fall back to a system yt-dlp."""
    uvx, node = shutil.which("uvx"), shutil.which("node")
    if uvx:
        cmd = [uvx, "--from", "yt-dlp[default]", "yt-dlp"]
        return cmd + (["--js-runtimes", f"node:{node}"] if node else [])
    exe = shutil.which("yt-dlp")
    if not exe:
        sys.exit("yt-dlp/uvx tidak ditemukan. Pasang uv (https://docs.astral.sh/uv/) atau: brew install yt-dlp deno "
                 "(minta izin pengguna dulu).")
    return [exe]


def run(args):
    r = subprocess.run([*ytdlp(), *args], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"yt-dlp gagal: {r.stderr.strip()[-400:]}")
    return r.stdout


def info(url):
    return json.loads(run(["-J", "--no-playlist", "--skip-download", url]))


def is_cc(meta):
    return "creative commons" in (meta.get("license") or "").lower()


def broadcast_warning(meta):
    text = " ".join(str(meta.get(k) or "") for k in ("title", "description", "channel"))
    m = BROADCAST_HINTS.search(text[:3000])
    return m.group(0) if m else None


def search(a):
    q = urllib.parse.quote_plus(a.query)
    url = f"https://www.youtube.com/results?search_query={q}&sp={CC_FILTER}"
    data = json.loads(run(["-J", "--flat-playlist", "--playlist-end", str(a.n), url]))
    out = []
    for e in data.get("entries") or []:
        if not e or e.get("_type") not in (None, "url"):
            continue
        out.append({
            "id": e.get("id"),
            "title": e.get("title"),
            "channel": e.get("channel") or e.get("uploader"),
            "duration_s": e.get("duration"),
            "url": e.get("url") or f"https://www.youtube.com/watch?v={e.get('id')}",
            "broadcast_risk": bool(BROADCAST_HINTS.search(e.get("title") or "")),
        })
    print(json.dumps({"shown": len(out), "hits": out,
                      "note": "Hasil difilter Creative Commons oleh YouTube; lisensi tetap dicek ulang saat download."},
                     indent=2, ensure_ascii=False))


def check(a):
    m = info(a.url)
    print(json.dumps({
        "title": m.get("title"),
        "channel": m.get("channel"),
        "channel_url": m.get("channel_url"),
        "license": m.get("license") or "Standard YouTube License (TIDAK boleh dipakai ulang)",
        "reuse_allowed": is_cc(m),
        "broadcast_risk": broadcast_warning(m),
        "duration_s": m.get("duration"),
        "url": m.get("webpage_url"),
    }, indent=2, ensure_ascii=False))


def download(a):
    m = info(a.url)
    cc = is_cc(m)
    if not cc and not (a.own or a.permission):
        sys.exit(
            f"DITOLAK: lisensi video ini '{m.get('license') or 'Standard YouTube License'}' — bukan Creative Commons.\n"
            "Pakai klip CC BY, video milik sendiri (--own), atau yang sudah ada izin tertulis (--permission \"...\")."
        )
    hint = broadcast_warning(m)
    if hint and not (a.own or a.permission):
        sys.exit(
            f"DITOLAK: judul/deskripsi menyebut '{hint}' — kemungkinan rekaman siaran TV/kompetisi berlisensi "
            "yang di-upload ulang. Lisensi CC dari pengunggah tidak sah untuk materi siaran. Pilih klip amatir/tarkam/freestyle."
        )
    dest = pathlib.Path(a.output)
    if dest.exists():
        sys.exit(f"Sudah ada, tidak ditimpa: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Download the whole video first, then cut locally with ffmpeg: yt-dlp's
    # --download-sections streams through ffmpeg and YouTube often answers 403.
    full = dest.with_name(dest.stem + ".full.mp4") if a.section else dest
    run([
        "--no-playlist", "--no-overwrites", "--no-update",
        "-f", f"bv*[height<={a.max_height}][ext=mp4]+ba[ext=m4a]/b[height<={a.max_height}][ext=mp4]/b[height<={a.max_height}]",
        "--merge-output-format", "mp4",
        "-o", str(full),
        m["webpage_url"],
    ])
    if a.section:
        start, _, end = a.section.partition("-")
        if not end:
            sys.exit("--section harus berformat MULAI-SELESAI, mis. 01:10-01:40")
        r = subprocess.run([
            "ffmpeg", "-v", "error", "-n", "-ss", start, "-to", end, "-i", str(full),
            "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dest),
        ], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"ffmpeg gagal memotong: {r.stderr.strip()[-300:]} (file utuh tetap ada: {full})")
        full.unlink(missing_ok=True)
    basis = "CC BY (YouTube Creative Commons)" if cc else ("milik sendiri" if a.own else f"izin: {a.permission}")
    with open(dest.parent / "stock-credits.md", "a") as f:
        f.write(f"- `{dest.name}` — \"{m.get('title')}\" oleh {m.get('channel')} ({m.get('channel_url')}) — "
                f"{basis} — {m.get('webpage_url')}" + (f" — potongan {a.section}" if a.section else "") + "\n")
    print(f"OK {dest} — {basis}. Kredit dicatat di {dest.parent / 'stock-credits.md'}")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("-n", type=int, default=15)
    s.set_defaults(fn=search)
    c = sub.add_parser("check")
    c.add_argument("url")
    c.set_defaults(fn=check)
    d = sub.add_parser("download")
    d.add_argument("url")
    d.add_argument("output")
    d.add_argument("--section", help="mis. 01:10-01:40")
    d.add_argument("--max-height", type=int, default=1080)
    g = d.add_mutually_exclusive_group()
    g.add_argument("--own", action="store_true", help="video milik pengguna sendiri")
    g.add_argument("--permission", help="catatan izin tertulis dari pemilik video")
    d.set_defaults(fn=download)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
