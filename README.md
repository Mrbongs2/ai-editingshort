# AI Editing Short — Claude Code skills

Kumpulan skill Claude Code untuk produksi konten video pendek vertikal (Reels/TikTok/Shorts 9:16) dengan Remotion,
plus planner ide konten dan riset.

| Skill | Fungsi |
|---|---|
| `produksi-video-remotion` | Brief → video 9:16 siap upload (Remotion, ElevenLabs, Pexels/Pixabay, stabilisasi, motion berita) |
| `edit-videoremotion` | Edit video: ffmpeg / Remotion — potong, gabung, 9:16, VO, caption, aset gratis |
| `video-edit3d` | Animasi 3D & motion grafis (peta rute, grafik, low-poly, voxel…) digabung jadi Reels |
| `video-veo3d` | agy-Gemini menulis prompt → Google Veo (Google Flow, login Google) membuat klip realistis, digabung di /edit3d |
| `planner-konten` | Planner ide konten otomatis: Neon (analisis), Hydrogen + DeepSeek (ide cepat), ide gambar, riset pendukung ide lewat OpenAlex; Telegraph + PDF |
| `lemo-opuscar` | Film pendek dalam gaya visual Lemo-Opuscar |
| `research-journalscopus` | Riset literatur → research gap → target jurnal Scopus; analisa pasar |

## Pasang

```bash
git clone https://github.com/Mrbongs2/ai-editingshort.git
mkdir -p ~/.claude/skills && cp -R ai-editingshort/skills/* ~/.claude/skills/
```

`video-edit3d` memakai 11 skill animasi dari
[artemnovitckii/claude-animation-skills](https://github.com/artemnovitckii/claude-animation-skills) (MIT) — pasang terpisah:

```bash
git clone https://github.com/artemnovitckii/claude-animation-skills.git ~/.claude/skill-repos/claude-animation-skills
bash ~/.claude/skill-repos/claude-animation-skills/install.sh
```

## API key

Repo ini **tidak berisi key apa pun**. Key diisi sendiri lewat skrip input tersembunyi dan disimpan di luar repo:

- DeepSeek (router): `zsh skills/planner-konten/scripts/simpan-api-key.sh` → `~/.config/planner-konten/.env`
- Pixabay / Pexels: `node skills/produksi-video-remotion/scripts/set-pixabay-key.mjs` → `.env` proyek
- Gemini: login akun Google lewat Antigravity CLI (`agy`), tanpa API key

`.env` dan file kredensial diabaikan oleh `.gitignore`.

## Lisensi pihak ketiga

`skills/planner-konten/references/openalex-riset.md` memuat panduan OpenAlex dari skill `openalex-guide` karya cyanheads
(Apache-2.0, https://www.apache.org/licenses/LICENSE-2.0).
