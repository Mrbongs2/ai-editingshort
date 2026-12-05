"""
Unduh foto tokoh / bendera dari Wikimedia Commons dan tulis CREDITS.txt (kreator + lisensi).

    python3 wikimedia-fetch.py <folder-output> "huang.jpg=File:Jensen huang stanford 2026-04-09 044.jpg" \
        "flag_us.svg=File:Flag of the United States.svg" [--width 900] [--search "Xi Jinping"]

--search <nama>  : hanya menampilkan kandidat file (judul, ukuran, lisensi, kreator), tanpa mengunduh.
Hanya lisensi bebas yang diterima: Public domain, CC0, CC BY, CC BY-SA (file lain dilewati).
Satu permintaan API untuk semua judul + jeda antar unduhan supaya tidak kena HTTP 429.
"""

import json
import re
import sys
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "RemotionVideoBuilder/1.0 (educational video project)"}
API = "https://commons.wikimedia.org/w/api.php?"
OK_LICENSE = re.compile(r"^(public domain|pd|cc0|cc by(-sa)? [\d.]+)", re.I)


def api(params):
    url = API + urllib.parse.urlencode({**params, "format": "json"})
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA)))


def get(url, tries=4):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA)).read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def clean(html):
    return re.sub(r"<[^>]+>", "", html or "").strip().replace("\n", " ")


def search(term):
    r = api({"action": "query", "generator": "search", "gsrsearch": f"filetype:bitmap {term}", "gsrnamespace": 6,
             "gsrlimit": 8, "prop": "imageinfo", "iiprop": "size|extmetadata"})
    for p in sorted(r.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 0)):
        ii = p["imageinfo"][0]
        m = ii.get("extmetadata", {})
        print(f'{p["title"]} | {ii["width"]}x{ii["height"]} | {m.get("LicenseShortName", {}).get("value")} | {clean(m.get("Artist", {}).get("value"))[:60]}')


def main():
    args = sys.argv[1:]
    if "--search" in args:
        search(args[args.index("--search") + 1])
        return
    width = 900
    if "--width" in args:
        i = args.index("--width")
        width = int(args[i + 1])
        del args[i:i + 2]
    out_dir, pairs = args[0], [a.split("=", 1) for a in args[1:]]
    titles = {t: name for name, t in pairs}
    r = api({"action": "query", "titles": "|".join(titles), "prop": "imageinfo",
             "iiprop": "url|extmetadata", "iiurlwidth": width})
    norm = {n["from"]: n["to"] for n in r["query"].get("normalized", [])}
    pages = {p["title"]: p for p in r["query"]["pages"].values()}
    credits = []
    for t, name in titles.items():
        p = pages.get(norm.get(t, t))
        if not p or "imageinfo" not in p:
            print(f"✗ tidak ditemukan: {t}")
            continue
        ii = p["imageinfo"][0]
        m = ii["extmetadata"]
        lic = m.get("LicenseShortName", {}).get("value", "")
        if not OK_LICENSE.match(lic):
            print(f"✗ dilewati (lisensi {lic}): {t}")
            continue
        url = ii["url"] if name.endswith(".svg") else (ii.get("thumburl") or ii["url"])
        open(f"{out_dir}/{name}", "wb").write(get(url))
        artist = clean(m.get("Artist", {}).get("value"))
        credits.append(f"{name}: {t[5:]} — {artist} — {lic} — {ii['descriptionurl']}")
        print(f"✓ {name} ({lic}, {artist[:40]})")
        time.sleep(1.5)
    with open(f"{out_dir}/CREDITS.txt", "a") as f:
        f.write("\n".join(credits) + "\n")


if __name__ == "__main__":
    main()
