#!/usr/bin/env python3
"""Track one player (or the ball) through a clip with OpenCV and write the
positions as JSON for a Remotion overlay (circle / arrow / spotlight that follows
the player). Optional --preview renders a quick MP4 with the circle drawn so the
track can be checked before using it.

Usage (run with python3 -I):
  track_player.py <clip.mp4> --start 3.2 --box 812,430,60,140 [--duration 4] \
                  [--out work/track-bek4.json] [--preview work/track-bek4-preview.mp4]

  --start     time (s) of the frame where you mark the player
  --box       x,y,w,h of the player in that frame, in VIDEO pixels
              (tip: grab the frame with  ffmpeg -ss 3.2 -i clip.mp4 -frames:v 1 work/mark.png
               and read the coordinates, or let Claude estimate them from that image)
  --duration  how many seconds to follow (default: until tracking is lost)

Output JSON:
  {"fps":30,"width":1920,"height":1080,"startFrame":96,
   "points":[{"frame":96,"t":3.2,"cx":842,"cy":500,"w":60,"h":140,"ok":true}, ...]}
Frames where the tracker loses the player keep the last good position (ok=false);
positions are smoothed (moving average) to avoid jitter.

Tracker: MIL (bundled with opencv-python). For fast/occluded action, track in
shorter segments and re-mark the box, or fall back to hand keyframes in Remotion.
"""
import argparse
import json
import pathlib
import sys

import cv2


def make_tracker():
    for name in ("TrackerCSRT_create", "TrackerKCF_create", "TrackerMIL_create"):
        fn = getattr(cv2, name, None) or getattr(getattr(cv2, "legacy", None), name, None)
        if fn:
            return fn(), name.replace("_create", "")
    sys.exit("OpenCV tidak punya tracker yang bisa dipakai (butuh opencv-python >= 4.5).")


def smooth(points, k=5):
    out = []
    for i, p in enumerate(points):
        win = points[max(0, i - k // 2): i + k // 2 + 1]
        q = dict(p)
        for key in ("cx", "cy", "w", "h"):
            q[key] = round(sum(w[key] for w in win) / len(win), 1)
        out.append(q)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("--start", type=float, required=True)
    ap.add_argument("--box", required=True, help="x,y,w,h")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--out")
    ap.add_argument("--preview")
    a = ap.parse_args()

    cap = cv2.VideoCapture(a.clip)
    if not cap.isOpened():
        sys.exit(f"Tidak bisa membuka {a.clip}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    start_f = int(round(a.start * fps))
    end_f = start_f + int(round(a.duration * fps)) if a.duration else None
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_f)
    ok, frame = cap.read()
    if not ok:
        sys.exit("Tidak bisa membaca frame awal (cek --start).")

    x, y, w, h = [int(float(v)) for v in a.box.split(",")]
    if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > W or y + h > H:
        sys.exit(f"--box di luar frame {W}x{H}")
    tracker, tname = make_tracker()
    tracker.init(frame, (x, y, w, h))

    writer = None
    if a.preview:
        pathlib.Path(a.preview).parent.mkdir(parents=True, exist_ok=True)
        writer = cv2.VideoWriter(a.preview, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))

    points = []
    last = (x, y, w, h)
    lost_run = 0
    f = start_f
    while True:
        if f > start_f:
            ok, frame = cap.read()
            if not ok:
                break
            found, box = tracker.update(frame)
        else:
            found, box = True, last
        if found:
            last = tuple(int(v) for v in box)
            lost_run = 0
        else:
            lost_run += 1
        bx, by, bw, bh = last
        points.append({"frame": f, "t": round(f / fps, 3), "cx": bx + bw / 2, "cy": by + bh / 2,
                       "w": bw, "h": bh, "ok": bool(found)})
        if writer is not None:
            color = (60, 220, 255) if found else (80, 80, 255)
            cv2.ellipse(frame, (int(bx + bw / 2), int(by + bh)), (int(bw * 0.9), int(bw * 0.35)),
                        0, 0, 360, color, 3)
            writer.write(frame)
        f += 1
        if end_f is not None and f >= end_f:
            break
        if end_f is None and lost_run > fps:  # lost for > 1 s → stop
            break
    cap.release()
    if writer is not None:
        writer.release()

    result = {"clip": a.clip, "tracker": tname, "fps": fps, "width": W, "height": H,
              "startFrame": start_f, "points": smooth(points)}
    lost = sum(not p["ok"] for p in points)
    out = a.out or str(pathlib.Path(a.clip).with_suffix(".track.json"))
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(out).write_text(json.dumps(result, indent=1))
    print(f"OK {out}: {len(points)} frame ({len(points) / fps:.1f} s), hilang {lost} frame, tracker {tname}"
          + (f"\nPreview: {a.preview}" if a.preview else ""))


if __name__ == "__main__":
    main()
