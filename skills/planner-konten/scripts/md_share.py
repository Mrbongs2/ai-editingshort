#!/usr/bin/env python3
"""
Ubah file Markdown jadi bentuk yang enak dibaca di Telegram:
  • Telegraph (telegra.ph) → link yang terbuka sebagai Instant View di dalam Telegram (halaman PUBLIK bagi pemegang link)
  • PDF → dokumen privat untuk dilampirkan

  python3 md_share.py plans/hasil.md                 # Telegraph + PDF
  python3 md_share.py plans/hasil.md --pdf-only      # hanya PDF (untuk isi sensitif)
  python3 md_share.py plans/hasil.md --title "Judul"

Output (stdout): baris "TELEGRAPH: <url>" (bisa beberapa kalau dipecah) dan "PDF: <path>".
Token Telegraph dibuat otomatis sekali dan disimpan di ~/.config/planner-konten/telegraph.json (izin 600).
"""

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

CONF = Path.home() / ".config" / "planner-konten" / "telegraph.json"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
TG_API = "https://api.telegra.ph"
ALLOWED = {"a", "aside", "b", "blockquote", "br", "code", "em", "figcaption", "figure", "h3", "h4", "hr", "i", "li", "ol", "p", "pre", "s", "strong", "u", "ul"}
MAP = {"h1": "h3", "h2": "h3", "h3": "h4", "h4": "h4", "h5": "h4", "h6": "h4", "del": "s", "strike": "s"}
VOID = {"br", "hr"}
PAGE_LIMIT = 55_000  # Telegraph membatasi konten ±64 KB per halaman


# ---------- Markdown → HTML ----------

def md_to_html(md_text: str) -> str:
    try:
        import markdown

        return markdown.markdown(md_text, extensions=["tables", "fenced_code", "sane_lists"])
    except ImportError:
        if shutil.which("pandoc"):
            return subprocess.run(["pandoc", "-f", "gfm", "-t", "html"], input=md_text, capture_output=True, text=True).stdout
        raise SystemExit("✗ Butuh python-markdown (pip install markdown) atau pandoc.")


def clean_md(md_text: str) -> str:
    # <details> dari planner tidak didukung Telegraph → jadikan bagian biasa
    t = re.sub(r"<details>\s*<summary>(.*?)</summary>", r"\n### \1\n", md_text, flags=re.S)
    return t.replace("</details>", "")


# ---------- HTML → node Telegraph ----------

class NodeBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root: list = []
        self.stack: list = [{"children": self.root, "tag": None}]
        self.in_table = 0
        self.row: list[str] = []
        self.cell = ""
        self.rows: list[list[str]] = []

    def _push(self, tag: str, attrs: dict | None = None):
        node = {"tag": tag}
        if attrs:
            node["attrs"] = attrs
        node["children"] = []
        self.stack[-1]["children"].append(node)
        self.stack.append(node)

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.in_table += 1
            self.rows = []
            return
        if self.in_table:
            if tag == "tr":
                self.row = []
            elif tag in ("td", "th"):
                self.cell = ""
            return
        t = MAP.get(tag, tag)
        if t not in ALLOWED:
            return
        a = dict(attrs)
        attrs_out = {"href": a["href"]} if t == "a" and a.get("href") else None
        if t in VOID:
            self.stack[-1]["children"].append({"tag": t})
            return
        self._push(t, attrs_out)

    def handle_endtag(self, tag):
        if tag == "table":
            self.in_table -= 1
            self._emit_table()
            return
        if self.in_table:
            if tag in ("td", "th"):
                self.row.append(self.cell.strip())
            elif tag == "tr" and self.row:
                self.rows.append(self.row)
            return
        t = MAP.get(tag, tag)
        if t not in ALLOWED or t in VOID:
            return
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].get("tag") == t:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self.in_table:
            self.cell += data
            return
        if not data.strip() and self.stack[-1].get("tag") in (None, "ul", "ol"):
            return
        self.stack[-1]["children"].append(data)

    def _emit_table(self):
        # Telegraph tidak punya tabel → tiap baris jadi poin "kolom: isi"
        if not self.rows:
            return
        head, body = self.rows[0], self.rows[1:] or []
        ul = {"tag": "ul", "children": []}
        for r in body or [head]:
            parts = [f"{h}: {v}" if body and h else v for h, v in zip(head, r)]
            ul["children"].append({"tag": "li", "children": [" · ".join(p for p in parts if p)]})
        self.stack[-1]["children"].append(ul)


def html_to_nodes(html_text: str) -> list:
    b = NodeBuilder()
    b.feed(html_text)
    return b.root


def split_pages(nodes: list) -> list[list]:
    pages, cur, size = [], [], 0
    for n in nodes:
        s = len(json.dumps(n, ensure_ascii=False))
        if cur and size + s > PAGE_LIMIT:
            pages.append(cur)
            cur, size = [], 0
        cur.append(n)
        size += s
    if cur:
        pages.append(cur)
    return pages


# ---------- Telegraph API ----------

def tg_call(method: str, params: dict) -> dict:
    data = urllib.parse.urlencode({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in params.items()}).encode()
    resp = json.load(urllib.request.urlopen(urllib.request.Request(f"{TG_API}/{method}", data=data), timeout=60))
    if not resp.get("ok"):
        raise RuntimeError(f"Telegraph {method}: {resp.get('error')}")
    return resp["result"]


def tg_token() -> str:
    if CONF.exists():
        return json.loads(CONF.read_text())["access_token"]
    acc = tg_call("createAccount", {"short_name": "kontenbot", "author_name": "Konten Bot"})
    CONF.parent.mkdir(parents=True, exist_ok=True)
    CONF.write_text(json.dumps({"access_token": acc["access_token"]}))
    os.chmod(CONF, 0o600)
    return acc["access_token"]


def publish_telegraph(md_text: str, title: str) -> list[str]:
    nodes = html_to_nodes(md_to_html(clean_md(md_text)))
    token = tg_token()
    pages = split_pages(nodes)
    urls = []
    for i, content in enumerate(pages, 1):
        t = title if len(pages) == 1 else f"{title} ({i}/{len(pages)})"
        page = tg_call("createPage", {"access_token": token, "title": t[:256], "author_name": "Konten Bot", "content": content, "return_content": "false"})
        urls.append(page["url"])
    return urls


# ---------- PDF ----------

CSS = """
@page { size: A4; margin: 18mm 16mm; }
body { font-family: -apple-system, 'Helvetica Neue', Arial, sans-serif; font-size: 11pt; line-height: 1.5; color: #1d1d1f; }
h1 { font-size: 20pt; border-bottom: 2px solid #133B3E; padding-bottom: 6px; }
h2 { font-size: 15pt; color: #133B3E; margin-top: 22px; }
h3 { font-size: 12.5pt; color: #2a6f73; }
code, pre { font-family: Menlo, monospace; font-size: 9.5pt; background: #f4f6f6; }
pre { padding: 10px; border-radius: 6px; white-space: pre-wrap; word-break: break-word; }
table { border-collapse: collapse; width: 100%; font-size: 9.5pt; margin: 10px 0; }
th, td { border: 1px solid #cfd8d8; padding: 5px 7px; vertical-align: top; }
th { background: #e8f3f2; }
blockquote { border-left: 4px solid #9ED9D4; margin-left: 0; padding-left: 12px; color: #444; }
"""


def make_pdf(md_text: str, md_path: Path, title: str) -> Path:
    if not Path(CHROME).exists():
        raise RuntimeError("Google Chrome tidak ditemukan untuk membuat PDF.")
    body = md_to_html(clean_md(md_text))
    doc = f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>{html.escape(title)}</title><style>{CSS}</style></head><body>{body}</body></html>"
    pdf = md_path.with_suffix(".pdf")
    with tempfile.TemporaryDirectory() as tmp:
        hp = Path(tmp) / "doc.html"
        hp.write_text(doc, encoding="utf-8")
        r = subprocess.run(
            [CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", hp.as_uri()],
            capture_output=True, text=True, timeout=120,
        )
    if not pdf.exists() or pdf.stat().st_size < 500:
        raise RuntimeError(f"Gagal membuat PDF: {(r.stderr or '')[-300:]}")
    return pdf


def guess_title(md_text: str, path: Path) -> str:
    for line in md_text.splitlines():
        m = re.match(r"^#{1,2}\s+(.+)", line)
        if m and not m.group(1).lower().startswith("rencana:"):
            return re.sub(r"[*_`]", "", m.group(1)).strip()
    return path.stem


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--title", default="")
    ap.add_argument("--pdf-only", action="store_true", help="isi sensitif: jangan publikasikan ke Telegraph")
    ap.add_argument("--telegraph-only", action="store_true")
    a = ap.parse_args()
    p = Path(a.file).resolve()
    md_text = p.read_text(encoding="utf-8")
    title = a.title or guess_title(md_text, p)
    ok = True
    if not a.pdf_only:
        try:
            for u in publish_telegraph(md_text, title):
                print(f"TELEGRAPH: {u}")
        except Exception as e:  # noqa: BLE001
            ok = False
            print(f"TELEGRAPH_GAGAL: {e}", file=sys.stderr)
    if not a.telegraph_only:
        try:
            print(f"PDF: {make_pdf(md_text, p, title)}")
        except Exception as e:  # noqa: BLE001
            ok = False
            print(f"PDF_GAGAL: {e}", file=sys.stderr)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
