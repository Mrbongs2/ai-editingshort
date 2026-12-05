#!/usr/bin/env python3
"""Population (mid-2025) and GRDP per capita (2024, Rp thousand) for Indonesia's 38 provinces.

Source: BPS figures as tabulated on Wikipedia ("Provinces of Indonesia",
"List of Indonesian provinces by GDP per capita"), fetched through the Wikipedia API,
because BPS table pages render with JavaScript and fail to fetch.

Usage:  python3 provinces.py OUT_DIR
Writes: OUT_DIR/provinces.json  [{code, name, pop2025, grdp_pc_k}]
"""
import json, os, re, sys, urllib.request

UA = {"User-Agent": "research-script/1.0"}


def wikitext(page):
    url = f"https://en.wikipedia.org/w/api.php?action=parse&page={page}&prop=wikitext&format=json&redirects=1"
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))["parse"]["wikitext"]["*"]


def main(out_dir):
    w = wikitext("Provinces_of_Indonesia")
    t = w[w.find('{| class="wikitable sortable col1center'):]
    t = t[:t.find("\n|}")]
    g = wikitext("List_of_Indonesian_provinces_by_GDP_per_capita")
    gt = g[g.find("{|"):]
    gt = gt[:gt.find("\n|}")]

    grdp = {}
    for row in gt.split("\n|-")[1:]:
        m = re.search(r"\{\{flag\|([^}|]+)[^}]*\}\}.*?\|align=right\| ([\d,]+)", row, re.S)
        if m:
            grdp[m.group(1).strip()] = int(m.group(2).replace(",", ""))

    prov = []
    for row in t.split("\n|-")[1:]:
        code = re.search(r"\{\{code\|(\d\d)\}\}", row)
        if not code:
            continue
        r = re.sub(r"\[\[File:[^\]]*\]\]", "", row)
        r = re.sub(r"\{\{efn\|.*?\}\}", "", r, flags=re.S)
        s = re.search(r"\{\{sort\|([^|]+)\|", r)
        l = re.search(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]", r)
        name = (s.group(1) if s else (l.group(2) or l.group(1))).strip()
        name = re.sub(r" \(province\)", "", name)
        nums = re.search(r"\| ([\d,\.]+) \|\| ([\d,]+) \|\|", r)
        if not nums:
            print("skip row for code", code.group(1), file=sys.stderr)
            continue
        v = grdp.get(name) or grdp.get("Special Region of Yogyakarta" if name == "Yogyakarta" else "-")
        if v is None:
            v = next((v for k, v in grdp.items() if name in k or k in name), None)
        prov.append({"code": code.group(1), "name": name, "pop2025": int(nums.group(2).replace(",", "")), "grdp_pc_k": v})

    os.makedirs(out_dir, exist_ok=True)
    json.dump(prov, open(os.path.join(out_dir, "provinces.json"), "w"), indent=1)
    total = sum(p["pop2025"] for p in prov)
    missing = [p["name"] for p in prov if not p["grdp_pc_k"]]
    print(f"{len(prov)} provinces, total population {total:,}; missing GRDP: {missing or 'none'}")
    if len(prov) != 38 or missing:
        print("WARNING: expected 38 provinces with GRDP; the Wikipedia table layout may have changed.", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
