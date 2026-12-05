#!/usr/bin/env python3
"""Dentist counts by competency from the PDGI certification register, nationally and per branch.

Source: https://sertifikasi.pdgi.or.id/laporan/rekap-dokter-gigi (public report page).
The branch filter is ?q[cabang_pdgi_eq]=<code>; the first two digits of a code are the PDGI
region, mapped to BPS provinces below. Requests are paced (one about every 3 s), so a full run
over ~300 branches takes about 15 minutes: run it in the background.

Usage:  python3 pdgi_counts.py OUT_DIR [--competency "Dokter Gigi Spesialis Ortodonti"] [--limit N]
Writes: OUT_DIR/pdgi_national.json   {as_of, total, competencies: {label: count}}
        OUT_DIR/pdgi_by_branch.json  [{code, name, region, spec, drg}]
        OUT_DIR/pdgi_by_region.json  [{key, region, bps_codes, spec, drg, branches}]
"spec" = the chosen competency (default orthodontics), "drg" = general dentists (code 100).
Competency labels on the page include: Ortodonti, Prostodonsia, Konservasi Gigi, Periodonsia,
Kedokteran Gigi Anak, Bedah Mulut dan Maksilofasial, Penyakit Mulut, Radiologi Kedokteran Gigi.
"""
import argparse, html, json, os, re, sys, time, urllib.request

URL = "https://sertifikasi.pdgi.or.id/laporan/rekap-dokter-gigi"
UA = {"User-Agent": "Mozilla/5.0 (research)"}

# PDGI region prefix -> (label, BPS province codes). Papua branches still follow the old
# 2-province split, so the new Papua provinces are grouped.
REGIONS = {
    "01": ("Aceh", ["11"]), "02": ("Sumatera Utara", ["12"]), "03": ("Sumatera Barat", ["13"]), "04": ("Riau", ["14"]),
    "05": ("Jambi", ["15"]), "06": ("Sumatera Selatan", ["16"]), "07": ("Kep. Bangka Belitung", ["19"]), "08": ("Bengkulu", ["17"]),
    "09": ("Lampung", ["18"]), "10": ("Banten", ["36"]), "11": ("DKI Jakarta", ["31"]), "12": ("Jawa Barat", ["32"]),
    "13": ("Jawa Tengah", ["33"]), "14": ("DI Yogyakarta", ["34"]), "15": ("Jawa Timur", ["35"]), "16": ("Bali", ["51"]),
    "17": ("Nusa Tenggara Barat", ["52"]), "18": ("Nusa Tenggara Timur", ["53"]), "19": ("Kalimantan Barat", ["61"]),
    "20": ("Kalimantan Tengah", ["62"]), "21": ("Kalimantan Selatan", ["63"]), "22": ("Kalimantan Timur", ["64"]),
    "23": ("Sulawesi Selatan", ["73"]), "24": ("Sulawesi Tenggara", ["74"]), "25": ("Sulawesi Tengah", ["72"]),
    "26": ("Gorontalo", ["75"]), "27": ("Sulawesi Utara", ["71"]), "28": ("Maluku", ["81"]),
    "29": ("Papua (4 provinsi)", ["91", "93", "94", "95"]), "30": ("Kepulauan Riau", ["21"]), "31": ("Maluku Utara", ["82"]),
    "32": ("Papua Barat (2 provinsi)", ["92", "96"]), "33": ("Sulawesi Barat", ["76"]), "34": ("Kalimantan Utara", ["65"]),
}


def fetch(url):
    for attempt in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "ignore")
        except Exception as e:
            print(f"retry {attempt + 1}: {e}", file=sys.stderr)
            time.sleep(5)
    return ""


def text_of(page):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page)))


def count(text, label):
    m = re.search(re.escape(label) + r" ([\d.]+)", text)
    return int(m.group(1).replace(".", "")) if m else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--competency", default="Dokter Gigi Spesialis Ortodonti")
    ap.add_argument("--limit", type=int, default=0, help="only the first N branches (for a quick test)")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)

    page = fetch(URL)
    t = text_of(page)
    as_of = (re.search(r"Kompetensi ([\d-]+ [\d:]+)", t) or re.search(r"(\d\d-\d\d-\d{4} \d\d:\d\d)", t))
    labels = re.findall(r"\b\d{3} (Dokter Gigi(?: Spesialis [A-Za-z &]+?)?) ([\d.]+)", t)
    comps = {lab.strip(): int(n.replace(".", "")) for lab, n in labels}
    national = {"as_of": as_of.group(1) if as_of else None,
                "total": sum(comps.values()),  # the page prints no total; it is the sum of its competencies
                "competencies": comps}
    json.dump(national, open(os.path.join(a.out_dir, "pdgi_national.json"), "w"), indent=1, ensure_ascii=False)
    print("national:", national["as_of"], "| total", national["total"], "|", a.competency, count(t, a.competency))

    sel = re.search(r"<select[^>]*cabang_pdgi_eq[^>]*>(.*?)</select>", page, re.S)
    branches = [(c, html.unescape(re.sub(r"\s+", " ", n)).replace("Cabang ", "").strip())
                for c, n in re.findall(r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>', sel.group(1), re.S)] if sel else []
    if a.limit:
        branches = branches[:a.limit]
    print(len(branches), "branches")

    rows = []
    for i, (code, name) in enumerate(branches):
        bt = text_of(fetch(f"{URL}?q%5Bcabang_pdgi_eq%5D={code}"))
        rows.append({"code": code, "name": name, "region": REGIONS.get(code[:2], ("?", []))[0],
                     "spec": count(bt, a.competency), "drg": count(bt, "100 Dokter Gigi")})
        if (i + 1) % 25 == 0:
            print(f"{i + 1}/{len(branches)}", flush=True)
        time.sleep(0.5)
    json.dump(rows, open(os.path.join(a.out_dir, "pdgi_by_branch.json"), "w"), indent=1, ensure_ascii=False)

    regions = []
    for key, (label, codes) in REGIONS.items():
        b = [r for r in rows if r["code"][:2] == key]
        regions.append({"key": key, "region": label, "bps_codes": codes, "branches": len(b),
                        "spec": sum(r["spec"] for r in b), "drg": sum(r["drg"] for r in b)})
    json.dump(regions, open(os.path.join(a.out_dir, "pdgi_by_region.json"), "w"), indent=1, ensure_ascii=False)
    s = sum(r["spec"] for r in rows)
    print(f"done: {a.competency} in branches {s} of national {count(t, a.competency)}; general dentists {sum(r['drg'] for r in rows)}")


if __name__ == "__main__":
    main()
