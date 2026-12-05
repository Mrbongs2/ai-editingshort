// Cari video Pixabay per adegan, urutkan klip portrait (9:16) lebih dulu.
//
//   node <folder-skill>/scripts/pixabay-search.mjs '{"hook":["curtain opening"],"kopi":["pouring coffee","pouring tea"]}'
//   node <folder-skill>/scripts/pixabay-search.mjs '<json>' --portrait-only
//
// Key dibaca dari env PIXABAY_API_KEY atau file .env di folder tempat perintah dijalankan
// (isi dengan scripts/set-pixabay-key.mjs). Key tidak pernah dicetak.

import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

const envFile = join(process.cwd(), ".env");
if (!process.env.PIXABAY_API_KEY && existsSync(envFile)) {
  const m = readFileSync(envFile, "utf8").match(/^PIXABAY_API_KEY=(.*)$/m);
  if (m) process.env.PIXABAY_API_KEY = m[1].trim().replace(/^["']|["']$/g, "");
}
const key = process.env.PIXABAY_API_KEY;
if (!key) {
  console.error("Belum ada PIXABAY_API_KEY. Jalankan set-pixabay-key.mjs dari root proyek dulu.");
  process.exit(1);
}

const groups = JSON.parse(process.argv[2] ?? "{}");
const portraitOnly = process.argv.includes("--portrait-only");

for (const [name, queries] of Object.entries(groups)) {
  console.log(`\n== ${name}`);
  for (const q of queries) {
    const res = await fetch(`https://pixabay.com/api/videos/?key=${key}&q=${encodeURIComponent(q)}&per_page=30&safesearch=true`);
    if (!res.ok) {
      console.log(` "${q}": HTTP ${res.status}`);
      continue;
    }
    const data = await res.json();
    const hits = (data.hits ?? []).map((h) => {
      const v = h.videos.large?.url ? h.videos.large : h.videos.medium;
      return { id: h.id, dur: h.duration, w: v.width, h: v.height, url: v.url, page: h.pageURL, user: h.user, tags: h.tags, portrait: v.height > v.width };
    });
    hits.sort((a, b) => Number(b.portrait) - Number(a.portrait));
    console.log(` "${q}" (${data.totalHits} hasil)`);
    for (const h of hits.filter((x) => !portraitOnly || x.portrait).slice(0, 6)) {
      const ai = /ai generated/i.test(h.tags) ? " [AI]" : "";
      console.log(`   ${h.portrait ? "P" : "L"} #${h.id} ${h.dur}s ${h.w}x${h.h}${ai} | ${h.user} | ${h.page}`);
      console.log(`      ${h.url}`);
    }
  }
}
