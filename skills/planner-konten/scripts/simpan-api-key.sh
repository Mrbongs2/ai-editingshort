#!/bin/zsh
# Simpan API key planner tanpa menampilkannya di layar.
#
#   zsh ~/.claude/skills/planner-konten/scripts/simpan-api-key.sh
#
# Key disimpan di ~/.config/planner-konten/.env (izin 600, hanya akun Mac ini):
#   ARIA_ROUTER_API_KEY  (wajib)   — key router DeepSeek dari router.ariaseta.com
#   GEMINI_API_KEY       (tidak perlu jika memakai Antigravity CLI `agy` dengan login Google; hanya untuk PLANNER_CLI=gemini)
# Opsi: --gemini (hanya isi Gemini key)  ·  --with-gemini (ARIA lalu Gemini key)
# Tekan Enter tanpa mengetik apa pun untuk membaca dari clipboard; ketik "-" untuk melewati key opsional.

set -e
DIR="$HOME/.config/planner-konten"
ENV_FILE="$DIR/.env"
mkdir -p "$DIR"
chmod 700 "$DIR"
touch "$ENV_FILE"
chmod 600 "$ENV_FILE"

save_key() {  # $1 = nama variabel, $2 = nilai
  grep -v "^$1=" "$ENV_FILE" > "$ENV_FILE.tmp" || true
  printf '%s=%s\n' "$1" "$2" >> "$ENV_FILE.tmp"
  mv "$ENV_FILE.tmp" "$ENV_FILE"
  chmod 600 "$ENV_FILE"
}

ask() {  # $1 = label → hasil di REPLY_KEY
  local v
  read -s "v?$1 (Enter = dari clipboard, '-' = lewati, tidak tampil): "
  echo
  if [[ -z "$v" ]]; then v="$(pbpaste)"; CLIP_USED=1; fi
  REPLY_KEY="${v//[[:space:]]/}"
}

CLIP_USED=0
if [[ "$1" == "--gemini" ]]; then
  echo "(Langkah ARIA dilewati — hanya mengisi Gemini API key)"
else
echo "== 1/2  ARIA_ROUTER_API_KEY (router DeepSeek, wajib) =="
ask "Tempel key ARIA (sk-...)"
if [[ "$REPLY_KEY" == "-" || ${#REPLY_KEY} -lt 16 ]]; then
  echo "✗ Key ARIA kosong/terlalu pendek. Tidak ada yang disimpan."; exit 1
fi
if [[ "$REPLY_KEY" != sk-* ]]; then
  echo "✗ Key ARIA harus diawali 'sk-'. Yang terbaca bukan key ARIA (cek isi clipboard). Tidak disimpan."; unset REPLY_KEY; exit 1
fi
printf "Menguji key ke router.ariaseta.com (permintaan 1 token)... "
code="$(curl -s -o /dev/null -w '%{http_code}' https://router.ariaseta.com/v1/chat/completions \
  -H "Authorization: Bearer $REPLY_KEY" -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4.1-flash-1017","messages":[{"role":"user","content":"hi"}],"max_tokens":1}')"
if [[ "$code" == "200" ]]; then
  echo "✓ valid"
  save_key ARIA_ROUTER_API_KEY "$REPLY_KEY"
else
  echo "✗ ditolak (HTTP $code). Cek lagi key-nya. Tidak disimpan."; unset REPLY_KEY; exit 1
fi
unset REPLY_KEY
# kosongkan clipboard supaya key ARIA tidak ikut terbaca di langkah berikutnya
if [[ $CLIP_USED -eq 1 ]]; then pbcopy < /dev/null; echo "✓ Clipboard dikosongkan"; fi
CLIP_USED=0
fi

if [[ "$1" != "--gemini" && "$1" != "--with-gemini" ]]; then
  echo "✓ Tersimpan di $ENV_FILE"
  echo "(Gemini memakai login Google lewat Antigravity CLI, jadi Gemini API key tidak diperlukan.)"
  echo "Selesai. Kembali ke chat dan bilang 'sudah'."
  exit 0
fi

echo
echo "== 2/2  GEMINI_API_KEY (hanya untuk PLANNER_CLI=gemini) =="
echo "   Salin Gemini API key dulu (aistudio.google.com/apikey), atau langsung Enter untuk melewati."
ask "Tempel Gemini API key (AIza...)"
if [[ "$REPLY_KEY" == "-" || -z "$REPLY_KEY" || "$REPLY_KEY" != AIza* ]]; then
  echo "↷ Dilewati."
else
  save_key GEMINI_API_KEY "$REPLY_KEY"
  save_key NANOBANANA_GEMINI_API_KEY "$REPLY_KEY"
  echo "✓ Disimpan."
fi
unset REPLY_KEY

[[ $CLIP_USED -eq 1 ]] && pbcopy < /dev/null && echo "✓ Clipboard dikosongkan"
echo "✓ Tersimpan di $ENV_FILE"
echo "Selesai. Kembali ke chat dan bilang 'sudah'."
