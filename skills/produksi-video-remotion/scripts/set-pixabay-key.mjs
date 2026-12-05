// Simpan API key Pixabay ke file .env proyek (tanpa menampilkannya di layar).
//
//   node <folder-skill>/scripts/set-pixabay-key.mjs   (jalankan dari root proyek Remotion)
//
// Cara pakai: buka https://pixabay.com/api/docs/ (login dulu), klik/salin key-mu,
// lalu di terminal ini cukup tekan Enter (key dibaca dari clipboard),
// atau tempel key lalu Enter (yang diketik/ditempel tidak ditampilkan).
// Key diuji ke API Pixabay dulu; kalau valid disimpan sebagai PIXABAY_API_KEY di .env
// (file .env sudah masuk .gitignore dan diberi izin baca hanya untuk akunmu).

import { execFileSync } from "node:child_process";
import { chmodSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { createInterface } from "node:readline";

// .env ditulis di folder tempat perintah dijalankan (root proyek), bukan di folder skill
const root = process.cwd();
const envPath = join(root, ".env");

const askHidden = (question) =>
  new Promise((resolve) => {
    const rl = createInterface({ input: process.stdin, output: process.stdout, terminal: true });
    rl._writeToOutput = (s) => {
      if (s.includes(question)) rl.output.write(s);
    };
    rl.question(question, (answer) => {
      rl.close();
      process.stdout.write("\n");
      resolve(answer.trim());
    });
  });

console.log("1) Buka https://pixabay.com/api/docs/ (login), lalu salin API key-mu.");
const typed = await askHidden("2) Tekan Enter untuk membaca dari clipboard, atau tempel key lalu Enter (tidak tampil): ");

let key = typed;
let fromClipboard = false;
if (!key) {
  key = execFileSync("pbpaste").toString().trim();
  fromClipboard = true;
}

// Format key Pixabay: angka-heksadesimal, mis. 12345678-0a1b2c3d4e5f...
if (!/^\d{5,12}-[0-9a-f]{20,40}$/i.test(key)) {
  console.error("✗ Itu bukan format API key Pixabay (angka-huruf, contoh: 12345678-abc123...). Tidak ada yang disimpan.");
  process.exit(1);
}

process.stdout.write("Menguji key ke Pixabay... ");
const res = await fetch(`https://pixabay.com/api/videos/?key=${encodeURIComponent(key)}&q=hotel&per_page=3`);
if (!res.ok) {
  console.error(`\n✗ Pixabay menolak key ini (HTTP ${res.status}). Cek lagi key-mu. Tidak ada yang disimpan.`);
  process.exit(1);
}
const data = await res.json();
console.log(`✓ valid (${data.totalHits ?? 0} video "hotel" tersedia).`);

// Tulis / perbarui baris PIXABAY_API_KEY di .env tanpa menghapus isi lain
let lines = existsSync(envPath) ? readFileSync(envPath, "utf8").split("\n") : [];
lines = lines.filter((l) => !l.startsWith("PIXABAY_API_KEY=") && l !== "");
lines.push(`PIXABAY_API_KEY=${key}`);
writeFileSync(envPath, lines.join("\n") + "\n");
chmodSync(envPath, 0o600);

if (fromClipboard) execFileSync("pbcopy", { input: "" });
console.log(`✓ Disimpan ke .env${fromClipboard ? " (clipboard sudah dikosongkan)" : ""}.`);
console.log("Selesai. Kembali ke chat dan bilang 'sudah'.");
