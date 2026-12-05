#!/usr/bin/env python3
"""
agy-Gemini (Hydrogen, login Google) menulis daftar shot + prompt siap pakai untuk Google Veo (lewat Google Flow).

  python3 veo_prompt.py "brief video" [--shots 3] [--ref footage/kamar-fajar] [--model gemini-4-hydrogen-high]
                        [--name slug] [--out-dir plans/veo]

Output: plans/veo/<tanggal>-<slug>.json  (dipakai untuk Google Flow, 1 objek per shot)
        plans/veo/<tanggal>-<slug>.md    (ringkasan untuk dibaca / dikirim ke Telegram)
Tidak membuat video dan tidak memakai kredit — hanya menulis prompt.
"""
import argparse, datetime as dt, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".claude" / "skills" / "planner-konten" / "scripts"))
import planner  # noqa: E402  (run_gemini via agy, brand_context, KONTEKS)

REF_EXT = {".png", ".jpg", ".jpeg", ".webp"}

PROMPT = """{konteks}

BRIEF VIDEO:
{brief}

Kamu sutradara video pendek vertikal. Rancang TEPAT {shots} shot untuk Google Veo (tiap klip maksimal 8 detik, rasio 9:16).
{ref_note}
Balas HANYA JSON valid (tanpa teks lain, tanpa ```), bentuk:
{{"judul": "...", "ringkasan": "1-2 kalimat konsep", "shots": [
  {{"no": 1, "durasi": 8, "fungsi": "hook|isi|cta",
    "ref": "nama file foto referensi atau null",
    "veo_prompt": "satu paragraf BAHASA INGGRIS untuk Veo: subjek, aksi, setting, gerak kamera (dolly/pan/handheld/drone), lensa, pencahayaan, mood, gaya sinematik, 'vertical 9:16'. Sertakan baris 'Audio:' (suara ambien/SFX/musik; dialog hanya jika perlu, dalam Bahasa Indonesia). Jangan meminta teks/tulisan di video.",
    "negative": "hal yang harus dihindari (mis. text, watermark, distorted faces, extra limbs)",
    "teks_overlay": "teks Indonesia pendek yang nanti ditambahkan editor (≤ 6 kata) atau null"}}
]}}
Aturan: shot 1 = hook kuat 2 detik pertama; shot terakhir cocok untuk CTA. Tidak ada wajah tokoh nyata/terkenal, merek pihak lain,
atau klaim yang tidak ada di brief."""

REF_NOTE = """FOTO ASLI TERSEDIA: {names}. Untuk shot yang menampilkan tempat/kamar, isi "ref" dengan nama foto paling cocok:
foto itu dipakai sebagai frame awal/ingredient di Flow, jadi veo_prompt harus mempertahankan ruangan, perabot dan warna aslinya
dan hanya menggerakkan kamera / menambah orang, cahaya, suasana."""


def refs_from(items):
    out = []
    for it in items:
        p = Path(it).expanduser()
        out += sorted(f for f in p.iterdir() if f.suffix.lower() in REF_EXT) if p.is_dir() else ([p] if p.exists() else [])
    return out[:12]


def parse_json(txt):
    txt = re.sub(r"^```(?:json)?|```$", "", txt.strip(), flags=re.M).strip()
    m = re.search(r"\{.*\}", txt, flags=re.S)
    return json.loads(m.group(0) if m else txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("brief", nargs="+")
    ap.add_argument("--shots", type=int, default=3)
    ap.add_argument("--ref", nargs="*", default=[])
    ap.add_argument("--model", default=planner.HYDROGEN_MODEL)
    ap.add_argument("--name", default="")
    ap.add_argument("--out-dir", default="plans/veo")
    a = ap.parse_args()
    brief = " ".join(a.brief)
    refs = refs_from(a.ref)
    extra, brands = planner.brand_context(brief)
    prompt = PROMPT.format(konteks=planner.KONTEKS + extra, brief=brief, shots=a.shots,
                           ref_note=REF_NOTE.format(names=", ".join(r.name for r in refs)) if refs else "")
    print(f"Mesin: agy `{a.model}` (login Google) · shot: {a.shots} · foto referensi: {len(refs)}", flush=True)
    raw = planner.run_gemini(a.model, prompt)
    try:
        plan = parse_json(raw)
    except Exception:  # noqa: BLE001 — minta agy memperbaiki JSON sekali
        plan = parse_json(planner.run_gemini(a.model, "Perbaiki jadi JSON valid saja, tanpa teks lain:\n\n" + raw))
    byname = {r.name: r for r in refs}
    for s in plan.get("shots", []):
        r = s.get("ref")
        s["ref_path"] = str(byname[r].resolve()) if r in byname else None
    plan.update({"brief": brief, "mesin": f"agy {a.model}", "brand": brands, "dibuat": dt.datetime.now().isoformat(timespec="minutes")})

    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    stem = f"{dt.datetime.now():%Y%m%d-%H%M}-{planner.slugify(a.name or plan.get('judul') or brief)}"
    jp, mp = out / f"{stem}.json", out / f"{stem}.md"
    jp.write_text(json.dumps(plan, ensure_ascii=False, indent=2))
    md = [f"# {plan.get('judul', 'Rencana Veo')}", "", f"- Mesin: agy `{a.model}` → Google Veo (Google Flow)", f"- Brief: {brief}",
          f"- Konsep: {plan.get('ringkasan', '')}", ""]
    for s in plan.get("shots", []):
        md += [f"## Shot {s.get('no')} · {s.get('fungsi', '')} · {s.get('durasi', 8)} dtk", "",
               f"- Foto referensi: {s.get('ref') or '—'}", f"- Teks overlay: {s.get('teks_overlay') or '—'}", "",
               "```", s.get("veo_prompt", ""), "```", "", f"Hindari: {s.get('negative', '')}", ""]
    mp.write_text("\n".join(md))
    print(f"JSON: {jp}\nMD: {mp}")
    for s in plan.get("shots", []):
        print(f"\n[Shot {s.get('no')}] ref={s.get('ref') or '-'}\n{s.get('veo_prompt', '')[:400]}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        sys.exit(f"✗ {e}")
