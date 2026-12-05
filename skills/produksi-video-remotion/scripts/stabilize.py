"""
Stabilisasi video handheld (mis. room tour dari HP) lalu ubah ke 1080x1920 / 30fps.

    python3 scripts/stabilize.py input.mp4 output.mp4 [--smooth 25] [--zoom 1.10]

Cara kerja: lacak titik fitur antar frame (optical flow), hitung gerak kamera
(geser + rotasi), haluskan jalurnya dengan Gaussian, lalu koreksi tiap frame.
Tepi hitam akibat koreksi ditutup dengan sedikit zoom. Encode akhir lewat ffmpeg.
Butuh: opencv-python, numpy, ffmpeg di PATH.
"""

import argparse
import subprocess

import cv2
import numpy as np


def estimate_motion(frames):
    transforms = []
    prev_gray = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
    for f in frames[1:]:
        gray = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        pts = cv2.goodFeaturesToTrack(prev_gray, maxCorners=300, qualityLevel=0.01, minDistance=20, blockSize=3)
        dx = dy = da = 0.0
        if pts is not None and len(pts) >= 10:
            nxt, status, _ = cv2.calcOpticalFlowPyrLK(prev_gray, gray, pts, None)
            good = status.reshape(-1) == 1
            if good.sum() >= 10:
                m, _ = cv2.estimateAffinePartial2D(pts[good], nxt[good], method=cv2.RANSAC)
                if m is not None:
                    dx, dy = m[0, 2], m[1, 2]
                    da = np.arctan2(m[1, 0], m[0, 0])
        transforms.append((dx, dy, da))
        prev_gray = gray
    return np.array(transforms)


def gaussian_smooth(traj, sigma):
    radius = int(sigma * 3)
    k = np.exp(-0.5 * (np.arange(-radius, radius + 1) / sigma) ** 2)
    k /= k.sum()
    out = np.zeros_like(traj)
    for i in range(traj.shape[1]):
        padded = np.pad(traj[:, i], (radius, radius), mode="edge")
        out[:, i] = np.convolve(padded, k, mode="valid")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--smooth", type=float, default=25, help="sigma (frame) penghalusan jalur kamera")
    ap.add_argument("--zoom", type=float, default=1.10, help="zoom untuk menutup tepi")
    args = ap.parse_args()

    cap = cv2.VideoCapture(args.input)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    h, w = frames[0].shape[:2]

    motion = estimate_motion(frames)
    # Jalur kamera kumulatif (frame 0 = titik nol), lalu dihaluskan
    traj = np.vstack([[0.0, 0.0, 0.0], np.cumsum(motion, axis=0)])
    smooth = gaussian_smooth(traj, args.smooth)
    diff = smooth - traj  # koreksi per frame (bukan kumulatif)

    # Batasi koreksi agar tertutup zoom (tanpa tepi kosong / pantulan)
    margin_x = (args.zoom - 1) * w / 2 * 0.9
    margin_y = (args.zoom - 1) * h / 2 * 0.9
    diff[:, 0] = np.clip(diff[:, 0], -margin_x, margin_x)
    diff[:, 1] = np.clip(diff[:, 1], -margin_y, margin_y)
    diff[:, 2] = np.clip(diff[:, 2], -np.radians(1.5), np.radians(1.5))

    ff = subprocess.Popen(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
            "-vf", "scale=w=1080:h=1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,unsharp=5:5:0.6",
            "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-an",
            args.output,
        ],
        stdin=subprocess.PIPE,
    )
    cx, cy = w / 2, h / 2
    for i, f in enumerate(frames):
        dx, dy, da = diff[i]
        # rotasi + zoom di sekitar pusat, lalu geser
        m = cv2.getRotationMatrix2D((cx, cy), -np.degrees(da), args.zoom)  # tanda dibalik: konvensi OpenCV
        m[0, 2] += dx
        m[1, 2] += dy
        stab = cv2.warpAffine(f, m, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
        ff.stdin.write(stab.tobytes())
    ff.stdin.close()
    ff.wait()

    def jitter(path):
        return float(np.mean(np.abs(np.diff(path[:, :2], axis=0, n=2))))

    print(
        f"{args.input}: {len(frames)} frame | guncangan (percepatan) sebelum {jitter(traj):.3f} → sesudah {jitter(traj + diff):.3f} px/frame² "
        f"| koreksi maks {np.abs(diff[:, 0]).max():.1f}/{np.abs(diff[:, 1]).max():.1f}px"
    )


if __name__ == "__main__":
    main()
