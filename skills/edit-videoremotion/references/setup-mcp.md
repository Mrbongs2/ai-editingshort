# Setup MCP & kunci API untuk /edit-videoremotion

Prinsip: **kunci API hanya disimpan di komputer pengguna** — di konfigurasi MCP (`env`) atau di file `~/.config/edit-videoremotion/.env` (chmod 600). Jangan pernah menulis kunci di SKILL.md, di kode proyek, atau mengirimnya lewat chat. Perintah di bawah memakai `read -s` agar kunci tidak tampil di layar dan tidak masuk riwayat shell.

Setelah menambah/mengubah MCP: **mulai sesi baru** (atau restart app) agar tool-nya muncul. Cek dengan `claude mcp list`.

---

## Lokasi kunci di Mac ini
Semua kunci disimpan di `~/Documents/apikey/` (folder chmod 700, file chmod 600, Documents tidak tersinkron iCloud):
- `pixabay.env` — `PIXABAY_API_KEY` (lokasi lama `~/.config/edit-videoremotion/.env` = symlink ke file ini)
- `pexels.env` — `PEXELS_API_KEY` → simpan/ganti: `zsh ~/Documents/apikey/simpan-pexels-key.sh`
- `unsplash.env` — `UNSPLASH_ACCESS_KEY` → simpan/ganti: `zsh ~/Documents/apikey/simpan-unsplash-key.sh`
- Openverse tidak butuh kunci.

---

## 1. Pixabay (footage & gambar stok gratis)

### Ambil kunci
1. Daftar/masuk gratis di https://pixabay.com
2. Buka https://pixabay.com/api/docs/ — saat sudah login, kunci Anda tertera di bagian parameter `key`.

### Opsi A (disarankan) — Pixabay MCP, berlaku di semua sesi Claude Code
Jalankan di Terminal (zsh):
```bash
read -s "PXK?Tempel Pixabay API key lalu Enter: "; echo
claude mcp add pixabay --scope user --env PIXABAY_API_KEY="$PXK" -- npx -y @hanoak/pixabay-mcp-server
unset PXK
claude mcp list
```
- Kunci tersimpan di `~/.claude.json` di Mac Anda (blok `mcpServers.pixabay.env`), tidak di skill.
- Server ini tidak resmi (bukan buatan Pixabay); ia berhenti dengan pesan jelas bila `PIXABAY_API_KEY` kosong.
- Skill akan mencari tool `mcp__pixabay__*`. Nama tool persisnya dicek saat dimuat.

### Opsi B — cadangan tanpa MCP (dipakai `scripts/pixabay.py`)
```bash
mkdir -p ~/.config/edit-videoremotion
read -s "PXK?Tempel Pixabay API key lalu Enter: "; echo
printf 'PIXABAY_API_KEY=%s\n' "$PXK" >> ~/.config/edit-videoremotion/.env
unset PXK
chmod 600 ~/.config/edit-videoremotion/.env
python3 -I ~/.claude/skills/edit-videoremotion/scripts/pixabay.py check
```
Skrip membaca `PIXABAY_API_KEY` dari environment dulu, lalu dari file `.env` itu.

### Aturan pakai Pixabay
- Unduh file ke `stock/` — jangan hotlink URL Pixabay di video/komposisi.
- Hasil pencarian boleh di-cache maksimal 24 jam; jangan spam request (batas ±100 request/menit).
- Lisensi Pixabay: bebas pakai komersial tanpa atribusi wajib, tapi tidak boleh menjual ulang file mentahnya. Catat sumber di `stock/stock-credits.md`.

---

## 2. ElevenLabs (voiceover default)

### Opsi A — konektor ElevenLabs yang sudah tersambung di akun Claude
Tidak perlu setup: tool `creative_generate_speech`, `creative_list_voices`, `creative_design_voice`, `creative_transcribe_audio` (muat lewat ToolSearch bila deferred).

### Opsi B — ElevenLabs MCP resmi (file audio langsung tersimpan ke disk)
Kunci: https://elevenlabs.io → Settings → API Keys (ada free tier bulanan).
```bash
read -s "ELK?Tempel ElevenLabs API key lalu Enter: "; echo
claude mcp add elevenlabs --scope user \
  --env ELEVENLABS_API_KEY="$ELK" \
  --env ELEVENLABS_MCP_BASE_PATH="$HOME/Movies/edit-videoremotion" \
  -- uvx elevenlabs-mcp
unset ELK
```
- Error `spawn uvx ENOENT` → ganti `uvx` dengan path absolutnya (`which uvx`).
- `ELEVENLABS_MCP_OUTPUT_MODE` mengatur output: file di disk (default), resource MCP, atau keduanya. Cek README resmi untuk nama variabel terbaru.

### Opsi C — API langsung dari skrip (mode Remotion)
Simpan `ELEVENLABS_API_KEY=...` di `~/.config/edit-videoremotion/.env` (cara sama dengan Pixabay opsi B) atau `.env` proyek yang masuk `.gitignore`.

---

## 3. Filesystem MCP & Bash / Command Execution MCP

**Di Claude Code (tab Code app ini / CLI)** keduanya **tidak diperlukan**: Claude sudah punya tool Read/Write/Edit dan Bash bawaan yang bisa menjalankan `ffprobe` & `ffmpeg` langsung. ffmpeg/ffprobe sudah terpasang di `/opt/homebrew/bin`.

**Di Claude Desktop (tab Chat)** — tambahkan ke `~/Library/Application Support/Claude/claude_desktop_config.json` (sunting manual, lalu restart Claude Desktop):
```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem",
               "/Users/<anda>/Movies", "/Users/<anda>/Desktop/video-projects"]
    },
    "desktop-commander": {
      "command": "npx",
      "args": ["-y", "@wonderwhy-er/desktop-commander"]
    },
    "pixabay": {
      "command": "npx",
      "args": ["-y", "@hanoak/pixabay-mcp-server"],
      "env": { "PIXABAY_API_KEY": "<tempel kunci di sini, di file lokal Anda>" }
    }
  }
}
```
- **Filesystem MCP** hanya bisa mengakses folder yang Anda daftarkan di `args` — batasi ke folder proyek video.
- **Desktop Commander** bisa menjalankan perintah apa saja (termasuk `ffmpeg`/`ffprobe`). Batasi lewat konfigurasinya (`allowedDirectories`, `blockedCommands`) dan jangan beri akses ke folder sistem.
- Bila `npx` tidak ditemukan oleh app, pakai path absolut (`which npx`).

Bisa juga didaftarkan untuk Claude Code bila memang ingin:
```bash
claude mcp add filesystem --scope user -- npx -y @modelcontextprotocol/server-filesystem "$HOME/Movies"
claude mcp add desktop-commander --scope user -- npx -y @wonderwhy-er/desktop-commander
```

---

## 4. Opsional — VoiceStudio & OpenWhispr

Hanya bila pengguna ingin voiceover/dikte **gratis & lokal**:
- **VoiceStudio**: install dari GitHub Releases / Docker (https://github.com/debpalash/VoiceStudio). Jalankan, lalu buka `http://localhost:<port>/docs` untuk melihat route. Bila memakai kunci, simpan `VOICESTUDIO_URL=http://localhost:<port>` dan `VOICESTUDIO_API_KEY=...` di `~/.config/edit-videoremotion/.env`.
- **OpenWhispr**: app dikte desktop (https://openwhispr.com). Tidak perlu konfigurasi di skill; dipakai pengguna untuk mendiktekan naskah, lalu teksnya ditempel ke chat / `edit-plan.md`.

---

## 5. Cek cepat semua komponen
```bash
command -v ffmpeg ffprobe node npx uvx
claude mcp list
python3 -I ~/.claude/skills/edit-videoremotion/scripts/pixabay.py check
```

---

## Unsplash (foto HD gratis)

### Opsi A (disarankan) — konektor resmi
Sambungkan konektor **Unsplash** (`https://mcp.unsplash.com/mcp`) dari kartu konektor yang ditawarkan Claude atau Settings → Connectors, lalu login akun Unsplash. Tidak perlu menyalin key.

### Opsi B — skrip `scripts/unsplash.py` (perlu Access Key)
1. Login di https://unsplash.com/developers → **Your apps** → **New Application**.
2. Centang semua persetujuan (API Use & Guidelines), isi nama aplikasi (mis. "Video editing pribadi") dan deskripsi singkat.
3. Di halaman aplikasi, salin **Access Key** (bukan Secret key).
4. Simpan: `zsh ~/Documents/apikey/simpan-unsplash-key.sh` (tempel key, Enter — otomatis dites).
- Mode demo: 50 request/jam. Untuk lebih, ajukan "Apply for production" di halaman aplikasi.
- Aturan: picu `download_location` saat mengunduh (skrip sudah melakukannya), cantumkan "Photo by <nama> on Unsplash".

---

## Openverse (foto & audio Creative Commons)
Tidak perlu kunci. `python3 -I ~/.claude/skills/edit-videoremotion/scripts/openverse.py check`.
Akses anonim dibatasi per menit; untuk pemakaian berat Openverse menyediakan pendaftaran OAuth (https://api.openverse.org/v1/#tag/auth) — belum dipakai skrip ini.
Lisensi berbeda per file — lihat kolom `license` dan `attribution_required`.

---

## yt-dlp MCP & Fetch MCP (konten olahraga / klip YouTube CC)

**Tidak wajib di Claude Code**: `scripts/yt_cc.py` sudah memakai yt-dlp terbaru lewat `uvx` (plus
Node sebagai runtime JS yang kini diwajibkan YouTube) dan **memaksa cek lisensi Creative Commons**.
Untuk mengambil halaman berita, Claude Code sudah punya WebFetch dan skill `firecrawl:*`.

Kalau tetap ingin MCP-nya (mis. dipakai juga di Claude Desktop), dengan Claude Code CLI:
```bash
claude mcp add yt-dlp --scope user -- npx -y @kevinwatt/yt-dlp-mcp
claude mcp add fetch --scope user -- uvx mcp-server-fetch
claude mcp list
```
- Mac ini belum punya perintah `claude` (CLI). Alternatif: tambahkan manual ke
  `~/.claude.json` (blok `mcpServers`) atau ke `claude_desktop_config.json` untuk Claude Desktop:
```json
"yt-dlp": { "command": "npx", "args": ["-y", "@kevinwatt/yt-dlp-mcp"] },
"fetch":  { "command": "uvx", "args": ["mcp-server-fetch"] }
```
  lalu mulai sesi baru. Bila `npx`/`uvx` tidak ditemukan oleh app, pakai path absolut
  (`~/.local/bin/npx`, `~/.local/bin/uvx`).
- yt-dlp MCP memanggil yt-dlp sistem: pastikan versinya baru (`uvx --from "yt-dlp[default]" yt-dlp --version`
  sebagai pembanding; yt-dlp di /opt/anaconda3 versi 2026.03.17 sudah diblokir YouTube 403 — update dengan
  `pip install -U "yt-dlp[default]"` di environment itu bila mau dipakai MCP).
- **yt-dlp MCP tidak mengecek lisensi.** Sebelum klip dipakai, jalankan `yt_cc.py check <url>`.
