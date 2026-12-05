#!/usr/bin/env python3
"""
Planner ide konten otomatis (Fajar Residence & konten lain) — memilih "otak" sesuai jenis permintaan.

  python3 planner.py "<brief>"                 # mode auto (dipilih otomatis)
  python3 planner.py --mode deep  "<brief>"    # analisis mendalam  → Neon (Antigravity CLI `agy`, login Google)
  python3 planner.py --mode fast  "<brief>"    # ide cepat          → Hydrogen (`agy`) + DeepSeek, digabung DeepSeek
  python3 planner.py --mode image "<brief>"    # ide gambar         → prompt gambar (Hydrogen) + gambar dibuat `agy`
  python3 planner.py --dry-run "<brief>"       # hanya tampilkan routing & perintah, tanpa memanggil model

Opsi: --name <slug>  --out-dir <folder> (default ./plans)  --count <jumlah gambar, default 2>

Konfigurasi (env var atau ~/.config/planner-konten/.env):
  ARIA_ROUTER_API_KEY   key router DeepSeek (wajib untuk mode fast) — isi dengan scripts/simpan-api-key.sh
  ARIA_ROUTER_BASE_URL  default https://router.ariaseta.com/v1
  DEEPSEEK_MODEL        default deepseek-v4.1-flash-1017
  PLANNER_CLI           agy (default, Antigravity CLI — login akun Google, tanpa API key) atau gemini
  AGY_BIN               lokasi agy (default: PATH atau ~/.gemini/bin/agy)
  NEON_MODEL            model analisis mendalam (default gemini-4-neon-high)
  HYDROGEN_MODEL        model ide cepat & gambar (default gemini-4-hydrogen-medium)
  NEON_FALLBACK         cadangan bila Neon ditolak (default gemini-4-hydrogen-high)
  GEMINI_IMAGE_EXTENSION hanya untuk PLANNER_CLI=gemini (default nanobanana)
Key tidak pernah dicetak ke layar.
"""

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

CONFIG_ENV = Path.home() / ".config" / "planner-konten" / ".env"


def load_env():
    if CONFIG_ENV.exists():
        for line in CONFIG_ENV.read_text().splitlines():
            m = re.match(r"^\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.*)\s*$", line)
            if m and not os.environ.get(m.group(1)):
                os.environ[m.group(1)] = m.group(2).strip().strip("'\"")


load_env()
BASE_URL = os.environ.get("ARIA_ROUTER_BASE_URL", "https://router.ariaseta.com/v1")
DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-v4.1-flash-1017")
AGY_BIN = os.environ.get("AGY_BIN") or shutil.which("agy") or str(Path.home() / ".gemini" / "bin" / "agy")
PLANNER_CLI = os.environ.get("PLANNER_CLI") or ("agy" if Path(AGY_BIN).exists() else "gemini")
_default = ("gemini-4-neon-high", "gemini-4-hydrogen-medium", "gemini-4-hydrogen-high") if PLANNER_CLI == "agy" else ("gemini-4-neon", "gemini-4-hydrogen", "gemini-4-hydrogen")
NEON_MODEL = os.environ.get("NEON_MODEL", _default[0])
HYDROGEN_MODEL = os.environ.get("HYDROGEN_MODEL", _default[1])
NEON_FALLBACK = os.environ.get("NEON_FALLBACK", _default[2])
AGY_BRAIN = Path.home() / ".gemini" / "antigravity-cli" / "brain"
IMAGE_EXT = os.environ.get("GEMINI_IMAGE_EXTENSION", "nanobanana")

KONTEKS = (
    "Kamu adalah planner konten media sosial berbahasa Indonesia untuk berbagai brand, klien, dan topik milik pengguna "
    "(video vertikal 9:16 untuk Instagram Reels, TikTok, YouTube Shorts, serta feed dan gambar). "
    "Jawab dalam Bahasa Indonesia yang natural, ringkas, dan siap dieksekusi editor video. "
    "Jangan menganggap brief tentang brand tertentu kecuali brief menyebutnya. "
    "Jangan mengarang harga, promo, kontak, atau fakta yang tidak disebut di brief atau profil brand."
)

BRANDS_FILE = Path(__file__).resolve().parent.parent / "brands.json"


def brand_context(brief: str) -> tuple[str, list[str]]:
    """Kembalikan teks profil brand yang disebut di brief (dari brands.json) + daftar namanya."""
    try:
        brands = json.loads(BRANDS_FILE.read_text()).get("brands", [])
    except Exception:  # noqa: BLE001
        return "", []
    b = brief.lower()
    hits = [x for x in brands if any(k.lower() in b for k in x.get("keywords", []))]
    if not hits:
        return "", []
    txt = "\n".join(f"PROFIL BRAND — {x['name']}: {x['profile']}" for x in hits)
    return "\n\n" + txt, [x["name"] for x in hits]


# ---------- Routing ----------

IMAGE_WORDS = r"\b(gambar|image|foto|visual|poster|thumbnail|cover|ilustrasi|mockup|desain feed|carousel|banner|key ?visual|moodboard)\b"
DEEP_WORDS = (
    r"\b(analisis|analisa|analisi[s]?|riset|research|strategi|strategy|mendalam|deep|kompetitor|competitor|evaluasi|"
    r"audit|insight|data|laporan|report|kalender konten|content calendar|funnel|positioning|target audiens|persona|"
    r"kenapa|mengapa|bandingkan|perbandingan|tren|trend)\b"
)


def route(brief: str) -> tuple[str, str]:
    b = brief.lower()
    if re.search(IMAGE_WORDS, b):
        return "image", "ada kata kunci visual/gambar"
    if re.search(DEEP_WORDS, b) or len(brief) > 700:
        return "deep", "butuh analisis/strategi atau brief panjang"
    return "fast", "permintaan ide/hook/naskah cepat"


# ---------- Pemanggil model ----------


def run_gemini(model: str, prompt: str, approval: str = "plan", extra: list[str] | None = None, timeout: int = 900,
               files: list[Path] | None = None, raw_out: dict | None = None) -> str:
    """Panggil 'otak' Gemini lewat Antigravity CLI (agy, login Google) atau Gemini CLI (API key)."""
    if PLANNER_CLI == "agy":
        if not Path(AGY_BIN).exists():
            raise RuntimeError("Antigravity CLI (agy) tidak ditemukan. Pasang: curl -fsSL https://antigravity.google/cli/install.sh | bash, lalu login dengan `agy`.")
        mode = {"plan": "plan", "yolo": "accept-edits", "auto_edit": "accept-edits"}.get(approval, approval)
        if mode == "plan":
            prompt = (
                "PENTING: jangan memakai tool atau menjalankan perintah apa pun, jangan memeriksa file. "
                "Langsung tulis jawaban akhir lengkap di respons ini.\n\n" + prompt
            )
        cmd = [AGY_BIN, "-p", prompt, "--model", model, "--mode", mode, "--print-timeout", f"{timeout}s",
               "--output-format", "json", "--disable-slash-commands", *(extra or [])]
        # jalankan di folder kosong supaya agen tidak sibuk menjelajah workspace
        with tempfile.TemporaryDirectory(prefix="planner-") as tmp:
            for f in files or []:
                shutil.copy2(f, Path(tmp) / f.name)
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 60, cwd=tmp)
        raw = (r.stdout or "").strip()
        try:
            data = json.loads(raw.splitlines()[-1]) if raw else {}
        except json.JSONDecodeError:
            data = {"response": raw}
        out = (data.get("response") or "").strip()
        if raw_out is not None:
            raw_out.update(data)
        if data.get("status") not in (None, "SUCCESS") and not out:
            raise RuntimeError(f"agy status {data.get('status')}: {(r.stderr or raw)[-300:]}")
        if not out:
            raise RuntimeError(f"agy tidak mengembalikan jawaban (kode {r.returncode}). {(r.stderr or '')[-300:]}")
        return out
    else:
        if not shutil.which("gemini"):
            raise RuntimeError("Gemini CLI belum terpasang (npm install -g @google/gemini-cli).")
        cmd = ["gemini", "-m", model, "--skip-trust", "--approval-mode", approval, *(extra or []), "-p", prompt]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 60)
    out = (r.stdout or "").strip()
    if r.returncode != 0 and not out:
        raise RuntimeError(f"{PLANNER_CLI} gagal (kode {r.returncode}): {(r.stderr or '').strip()[-400:]}")
    if out.startswith("jetski:") or "auto-denied" in out[:300]:
        raise RuntimeError(out[:300])
    return out


def run_deepseek(prompt: str, system: str | None = None, timeout: int = 300) -> tuple[str, dict]:
    key = os.environ.get("ARIA_ROUTER_API_KEY")
    if not key:
        raise RuntimeError("ARIA_ROUTER_API_KEY belum diisi. Jalankan: zsh <folder-skill>/scripts/simpan-api-key.sh")
    msgs = [{"role": "system", "content": system if system is not None else KONTEKS}, {"role": "user", "content": prompt}]
    try:
        from openai import OpenAI

        client = OpenAI(base_url=BASE_URL, api_key=key, timeout=timeout)
        resp = client.chat.completions.create(model=DEEPSEEK_MODEL, messages=msgs)
        usage = resp.usage.model_dump() if resp.usage else {}
        return resp.choices[0].message.content or "", usage
    except ImportError:
        req = urllib.request.Request(
            f"{BASE_URL}/chat/completions",
            data=json.dumps({"model": DEEPSEEK_MODEL, "messages": msgs}).encode(),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        data = json.load(urllib.request.urlopen(req, timeout=timeout))
        return data["choices"][0]["message"]["content"], data.get("usage", {})


# ---------- Mode ----------

PROMPT_FAST = """{konteks}

BRIEF:
{brief}

Buat 5 ide konten video 9:16 yang berbeda. Untuk tiap ide tulis:
- Judul ide
- Hook 3 detik pertama (teks layar + kalimat VO)
- Alur singkat per adegan (maks 4 adegan, durasi total 30 detik)
- Teks CTA
Format Markdown, ringkas."""

PROMPT_MERGE = """BRIEF ASLI:
{brief}

Berikut dua set ide dari dua planner berbeda.

=== IDE A (Gemini Hydrogen) ===
{a}

=== IDE B (DeepSeek) ===
{b}

Gabungkan jadi SATU rencana final terbaik:
1. Pilih 3 ide terkuat (boleh menggabungkan unsur A dan B), urutkan dari yang paling berpotensi viral.
2. Untuk ide nomor 1, tulis naskah lengkap 30 detik: tabel adegan (frame 0–900 @30fps), teks layar, VO, visual/footage, dan musik/SFX.
3. Satu kalimat alasan kenapa ide nomor 1 dipilih.
Format Markdown, ringkas, siap dieksekusi editor Remotion."""

PROMPT_DEEP = """{konteks}

BRIEF / PERTANYAAN:
{brief}

Lakukan analisis mendalam dan terstruktur:
1. Ringkasan masalah & tujuan
2. Target audiens dan insight perilaku mereka (lokal Pekanbaru bila relevan)
3. Analisis kompetitor/tren konten sejenis (sebut asumsi bila tidak ada data pasti)
4. Strategi konten: pilar, format, frekuensi, jam unggah
5. 5 ide konten prioritas lengkap dengan hook, alur, CTA
6. Metrik keberhasilan & rencana uji (A/B)
7. Risiko dan hal yang perlu dicek
Jangan mengarang angka; tandai jelas mana yang asumsi. Format Markdown."""

PROMPT_IMAGE_IDEAS = """{konteks}

BRIEF VISUAL:
{brief}

Buat {count} konsep gambar untuk konten ini. Untuk tiap konsep tulis:
- Nama konsep
- Kegunaan (cover Reels/thumbnail/feed/story)
- PROMPT_GAMBAR: satu paragraf prompt dalam Bahasa Inggris untuk image generator (rasio 9:16 atau 4:5, gaya, pencahayaan, komposisi, teks yang harus tampil)
Format Markdown. Tulis baris prompt diawali tepat dengan "PROMPT_GAMBAR:".{ref_note}"""

REF_NOTE = """

FOTO ASLI TERSEDIA (wajib dipakai sebagai dasar, jangan membuat ruangan baru): {names}.
Untuk tiap konsep, PROMPT_GAMBAR harus diawali "Edit reference photo <nama file>:" lalu jelaskan apa yang
DITAMBAHKAN/DIUBAH (dekorasi, cahaya, suasana, teks overlay), dengan tegas mempertahankan tata ruang, perabot,
kasur, dan warna asli kamar. Pilih foto yang paling cocok untuk tiap konsep (boleh berbeda-beda)."""


def slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return (s[:40] or "rencana").strip("-")


def mode_fast(brief: str, notes: list[str]) -> str:
    prompt = PROMPT_FAST.format(konteks=KONTEKS, brief=brief)
    with cf.ThreadPoolExecutor(max_workers=2) as ex:
        fa = ex.submit(run_gemini, HYDROGEN_MODEL, prompt)
        fb = ex.submit(run_deepseek, PROMPT_FAST.format(konteks="", brief=brief))
        a = b = ""
        usage_b: dict = {}
        try:
            a = fa.result()
        except Exception as e:  # noqa: BLE001
            notes.append(f"Hydrogen gagal: {e}")
        try:
            b, usage_b = fb.result()
        except Exception as e:  # noqa: BLE001
            notes.append(f"DeepSeek gagal: {e}")
    if not b and not any(n.startswith("DeepSeek gagal") for n in notes):
        notes.append("DeepSeek gagal: jawaban kosong dari router")
    if not a and not any(n.startswith("Hydrogen gagal") for n in notes):
        notes.append("Hydrogen gagal: jawaban kosong dari agy")
    if a and b:
        final, usage_m = run_deepseek(PROMPT_MERGE.format(brief=brief, a=a, b=b))
        notes.append(f"Biaya DeepSeek ≈ {fmt_cost(usage_b, usage_m)}")
    else:
        final = a or b
        if not final:
            raise RuntimeError("Kedua planner gagal. " + " | ".join(notes))
        notes.append("Hanya satu planner yang berhasil, jadi tidak digabung.")
    label = "gabungan, oleh DeepSeek" if (a and b) else (f"hanya Hydrogen · agy {HYDROGEN_MODEL}" if a else f"hanya DeepSeek {DEEPSEEK_MODEL}")
    return f"## Rencana final ({label})\n\n{final}\n\n---\n\n<details><summary>Ide mentah Hydrogen ({HYDROGEN_MODEL})</summary>\n\n{a or '(gagal)'}\n\n</details>\n\n<details><summary>Ide mentah DeepSeek ({DEEPSEEK_MODEL})</summary>\n\n{b or '(gagal)'}\n\n</details>\n"


def mode_deep(brief: str, notes: list[str]) -> str:
    prompt = PROMPT_DEEP.format(konteks=KONTEKS, brief=brief)
    try:
        return f"## Analisis mendalam (Neon · {NEON_MODEL})\n\n" + run_gemini(NEON_MODEL, prompt)
    except Exception as e:  # noqa: BLE001  — mis. Neon hanya untuk paket berbayar
        if NEON_FALLBACK == NEON_MODEL:
            raise
        notes.append(f"Neon ({NEON_MODEL}) tidak bisa dipakai ({str(e)[:160]}), jadi dialihkan ke {NEON_FALLBACK}.")
        return f"## Analisis mendalam (cadangan · {NEON_FALLBACK})\n\n" + run_gemini(NEON_FALLBACK, prompt)


def _agy_images_since(t0: float) -> list[Path]:
    if not AGY_BRAIN.exists():
        return []
    return sorted(
        (f for f in AGY_BRAIN.rglob("*") if f.is_file() and f.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"} and f.stat().st_mtime >= t0 - 1),
        key=lambda f: f.stat().st_mtime,
    )


IMG_RE = re.compile(r"file://(/[^)\s]+?\.(?:png|jpe?g|webp))", re.I)
REF_EXT = {".png", ".jpg", ".jpeg", ".webp"}


def collect_refs(items: list[str]) -> list[Path]:
    refs: list[Path] = []
    for it in items:
        p = Path(it).expanduser()
        refs += sorted(f for f in p.iterdir() if f.suffix.lower() in REF_EXT) if p.is_dir() else ([p] if p.suffix.lower() in REF_EXT and p.exists() else [])
    return refs[:12]


def mode_image(brief: str, notes: list[str], out_dir: Path, slug: str, count: int, refs: list[Path] | None = None) -> str:
    refs = refs or []
    ref_note = REF_NOTE.format(names=", ".join(r.name for r in refs)) if refs else ""
    if refs:
        notes.append(f"Foto referensi asli: {len(refs)} file ({refs[0].parent})")
    ideas = run_gemini(HYDROGEN_MODEL, PROMPT_IMAGE_IDEAS.format(konteks=KONTEKS, brief=brief, count=count, ref_note=ref_note))
    prompts = [m.group(1).strip() for m in re.finditer(r"PROMPT_GAMBAR:\s*(.+)", ideas)][:count]
    img_dir = out_dir / "images" / slug
    made: list[str] = []
    if not prompts:
        notes.append("Tidak menemukan baris PROMPT_GAMBAR di jawaban, jadi gambar tidak dibuat.")
    elif PLANNER_CLI == "agy":
        img_dir.mkdir(parents=True, exist_ok=True)
        for i, pr in enumerate(prompts, 1):
            t0 = time.time()
            used = [r for r in refs if r.name in pr] or refs[:1]
            if used:
                instr = (f"Use your image generation tool once and do nothing else. Use the reference photo {used[0].name} in this folder "
                         f"as the base image: keep the real room layout, furniture, bed and colours exactly the same. Edit: {pr}")
            else:
                instr = f"Generate exactly ONE image with your image generation tool and do nothing else. Image prompt: {pr}"
            meta: dict = {}
            try:
                resp = run_gemini(HYDROGEN_MODEL, instr, approval="accept-edits", timeout=420, files=used, raw_out=meta)
            except Exception as e:  # noqa: BLE001
                notes.append(f"Gambar {i} gagal: {str(e)[:160]}")
                continue
            # path gambar disebut di jawaban agy (file://...); kalau tidak, cari file baru di folder brain
            cited = [Path(m) for m in IMG_RE.findall(resp) if Path(m).exists()]
            found: list[Path] = cited
            for _ in range(0 if cited else 60):
                found = _agy_images_since(t0)
                if found:
                    break
                time.sleep(3)
            if not found:
                notes.append(f"Gambar {i}: agy tidak menyimpan file dalam 3 menit.")
                continue
            src = found[-1]
            dest = img_dir / f"{i:02d}-{src.stem[:40]}{src.suffix}"
            shutil.copy2(src, dest)
            made.append(str(dest))
    else:
        ext_ok = False
        try:
            ext_ok = IMAGE_EXT.lower() in subprocess.run(["gemini", "extensions", "list"], capture_output=True, text=True, timeout=60).stdout.lower()
        except Exception:  # noqa: BLE001
            pass
        if not ext_ok:
            notes.append(f"Ekstensi gambar '{IMAGE_EXT}' belum terpasang di Gemini CLI, jadi baru prompt gambarnya yang dibuat.")
        else:
            img_dir.mkdir(parents=True, exist_ok=True)
            gen_dir = Path.cwd() / "nanobanana-output"
            before = set(gen_dir.glob("*")) if gen_dir.exists() else set()
            for i, pr in enumerate(prompts, 1):
                try:
                    run_gemini(HYDROGEN_MODEL, f'/generate "{pr.replace(chr(34), chr(39))}"', approval="yolo", extra=["-e", IMAGE_EXT], timeout=600)
                except Exception as e:  # noqa: BLE001
                    notes.append(f"Gambar {i} gagal: {e}")
            after = set(gen_dir.glob("*")) if gen_dir.exists() else set()
            for f in sorted(after - before):
                dest = img_dir / f.name
                shutil.move(str(f), dest)
                made.append(str(dest))
    body = f"## Ide gambar (Hydrogen · {HYDROGEN_MODEL})\n\n{ideas}\n"
    if made:
        body += "\n## Gambar yang dibuat\n\n" + "\n".join(f"- {m}" for m in made) + "\n"
    elif prompts:
        notes.append("Belum ada file gambar; prompt di atas bisa dipakai manual.")
    return body


def fmt_cost(*usages: dict) -> str:
    total = sum(float(u.get("cost") or 0) for u in usages if u)
    toks = sum(int(u.get("total_tokens") or 0) for u in usages if u)
    return f"US${total:.4f} ({toks} token)" if total else f"{toks} token"


# ---------- Main ----------


def main():
    ap = argparse.ArgumentParser(description="Planner ide konten otomatis")
    ap.add_argument("brief", nargs="*", help="brief / pertanyaan (atau lewat stdin)")
    ap.add_argument("--mode", choices=["auto", "deep", "fast", "image"], default="auto")
    ap.add_argument("--name", default="")
    ap.add_argument("--out-dir", default="plans")
    ap.add_argument("--count", type=int, default=2)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--ref", nargs="*", default=[], help="foto asli (file atau folder) sebagai dasar gambar, mis. footage/kamar-fajar")
    ap.add_argument("--share", choices=["auto", "both", "pdf", "none"], default="auto",
                    help="auto: hasil panjang → Telegraph + PDF · both · pdf (privat, tanpa Telegraph) · none")
    ap.add_argument("--private", action="store_true", help="sama dengan --share pdf (isi sensitif)")
    a = ap.parse_args()

    brief = " ".join(a.brief).strip() or (sys.stdin.read().strip() if not sys.stdin.isatty() else "")
    if not brief:
        ap.error("brief kosong")

    mode, why = (a.mode, "dipilih manual") if a.mode != "auto" else route(brief)
    slug = slugify(a.name or brief)
    out_dir = Path(a.out_dir)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M")
    out_file = out_dir / f"{stamp}-{slug}-{mode}.md"

    engines = {
        "deep": f"Neon → {PLANNER_CLI} `{NEON_MODEL}`",
        "fast": f"Hydrogen → {PLANNER_CLI} `{HYDROGEN_MODEL}` + DeepSeek `{DEEPSEEK_MODEL}` (digabung DeepSeek)",
        "image": f"Hydrogen `{HYDROGEN_MODEL}` ({PLANNER_CLI}) untuk prompt & gambar",
    }[mode]
    print(f"Mode: {mode} ({why})\nMesin: {engines}")
    if a.dry_run:
        print(f"[dry-run] Output akan disimpan ke: {out_file}")
        print(f"[dry-run] Profil brand: {', '.join(brand_context(brief)[1]) or 'umum (tidak ada brand disebut)'}")
        print(f"[dry-run] ARIA_ROUTER_API_KEY: {'terisi' if os.environ.get('ARIA_ROUTER_API_KEY') else 'BELUM diisi'}")
        print(f"[dry-run] Foto referensi: {len(collect_refs(a.ref))} file")
        print(f"[dry-run] CLI: {PLANNER_CLI} ({AGY_BIN if PLANNER_CLI == 'agy' else shutil.which('gemini')})")
        return

    notes: list[str] = []
    global KONTEKS
    extra, brand_names = brand_context(brief)
    KONTEKS = KONTEKS + extra
    if brand_names:
        notes.append("Profil brand dipakai: " + ", ".join(brand_names))
    t0 = time.time()
    if mode == "fast":
        body = mode_fast(brief, notes)
    elif mode == "deep":
        body = mode_deep(brief, notes)
    else:
        body = mode_image(brief, notes, out_dir, slug, a.count, collect_refs(a.ref))

    out_dir.mkdir(parents=True, exist_ok=True)
    header = f"# Rencana: {slug}\n\n- Tanggal: {dt.datetime.now():%Y-%m-%d %H:%M}\n- Mode: {mode} ({why})\n- Mesin: {engines}\n- Brief: {brief}\n"
    if notes:
        header += "- Catatan: " + " · ".join(notes) + "\n"
    out_file.write_text(header + "\n" + body)

    preview = re.sub(r"<details>.*", "", body, flags=re.S).strip()
    print(f"Selesai dalam {time.time() - t0:.0f} dtk → {out_file}")
    for n in notes:
        print(f"Catatan: {n}")
    print("\n--- RINGKASAN ---\n" + preview[:1800])
    share_result(out_file, "pdf" if a.private else a.share)


SHARE_MIN_CHARS = int(os.environ.get("PLANNER_SHARE_MIN_CHARS", "3500"))


def share_result(out_file: Path, share: str):
    """Buat link Telegraph (dibaca di dalam Telegram) + PDF untuk hasil yang panjang."""
    if share == "none" or (share == "auto" and out_file.stat().st_size < SHARE_MIN_CHARS):
        return
    cmd = [sys.executable, str(Path(__file__).with_name("md_share.py")), str(out_file)]
    if share == "pdf":
        cmd.append("--pdf-only")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    print("\n--- BAGIKAN ---")
    print((r.stdout or "").strip() or "(tidak ada output)")
    if r.returncode != 0:
        print((r.stderr or "").strip()[-500:])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        print(f"✗ {e}", file=sys.stderr)
        sys.exit(1)
