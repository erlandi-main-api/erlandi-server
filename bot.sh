#!/bin/sh
# ╔══════════════════════════════════════════════╗
# ║   ShellBot Manager — Hybrid Edition          ║
# ║   Bot (/) + Userbot (.) — Pyrogram Only      ║
# ╚══════════════════════════════════════════════╝

DIR="$(cd "$(dirname "$0")" && pwd)"
BOT="$DIR/bot.py"
PID="$DIR/bot.pid"
LOG="$DIR/bot.log"
ENV="$DIR/.env"

R='\033[0;31m'; G='\033[0;32m'; Y='\033[1;33m'
C='\033[0;36m'; B='\033[1;34m'; N='\033[0m'; BOLD='\033[1m'

ok()    { printf "${G}[OK]${N} %s\n" "$1"; }
info()  { printf "${C}[*]${N} %s\n" "$1"; }
warn()  { printf "${Y}[!]${N} %s\n" "$1"; }
err()   { printf "${R}[X]${N} %s\n" "$1"; exit 1; }
title() { printf "\n${BOLD}${B}--- %s ---${N}\n" "$1"; }

find_python() {
  for bin in python3 python3.12 python3.11 python3.10 python3.9 python; do
    if command -v "$bin" >/dev/null 2>&1; then
      PY=$(command -v "$bin")
      VER=$($PY --version 2>&1)
      ok "Python: $VER"
      return 0
    fi
  done
  for p in /usr/local/bin/python3 /usr/local/bin/python ~/.local/bin/python3; do
    [ -x "$p" ] && PY="$p" && ok "Python: $PY" && return 0
  done
  err "Python3 tidak ditemukan!"
}

load_env() {
  [ -f "$ENV" ] && export $(grep -v '^#' "$ENV" | grep -v '^$' | xargs) 2>/dev/null
}

init_env() {
  [ -f "$ENV" ] && return
  printf "BOT_TOKEN=\nOWNER_IDS=YOUR_TELEGRAM_ID\nSHELL_BIN=/bin/sh\nCMD_TIMEOUT=30\n" > "$ENV"
}

sed_replace() {
  KEY="$1"; VAL="$2"; FILE="$3"
  sed -i '' "s|${KEY}=.*|${KEY}=${VAL}|" "$FILE" 2>/dev/null || \
  sed -i "s|${KEY}=.*|${KEY}=${VAL}|" "$FILE"
}

check_deps() {
  title "Cek & Install Dependencies"
  MISSING=""
  "$PY" -c "import pyrogram" 2>/dev/null || MISSING="$MISSING pyrogram tgcrypto"
  "$PY" -c "import speedtest" 2>/dev/null || MISSING="$MISSING speedtest-cli"

  if [ -n "$MISSING" ]; then
    warn "Paket belum terinstall:$MISSING"
    info "Installing$MISSING ..."
    "$PY" -m pip install $MISSING --break-system-packages --quiet && ok "Semua paket terinstall!" || \
    "$PY" -m pip install $MISSING --quiet && ok "Semua paket terinstall!" || \
    err "Gagal install! Coba manual: pip install pyrogram tgcrypto"
  else
    ok "Semua dependencies sudah terinstall"
  fi
}



configure() {
  title "Konfigurasi Bot"
  init_env
  load_env

  # BOT_TOKEN
  load_env
  if [ -z "$BOT_TOKEN" ]; then
    printf "\n${Y}Masukkan Bot Token (dari @BotFather): ${N}"
    read -r INPUT_BOT_TOKEN
    [ -z "$INPUT_BOT_TOKEN" ] && err "BOT_TOKEN tidak boleh kosong!"
    sed_replace "BOT_TOKEN" "$INPUT_BOT_TOKEN" "$ENV"
    ok "BOT_TOKEN disimpan"
  else
    ok "BOT_TOKEN sudah ada"
  fi

  # OWNER IDS
  load_env
  printf "\n${Y}Masukkan Owner Telegram ID kamu${N}\n"
  printf "  ${C}(lebih dari 1 pisah koma. Enter = pakai default): ${N}"
  read -r INPUT_OWNER
  if [ -n "$INPUT_OWNER" ]; then
    OWNER_IDS="$INPUT_OWNER"
    sed_replace "OWNER_IDS" "$OWNER_IDS" "$ENV"
    ok "Owner IDs: $OWNER_IDS"
  else
    ok "Owner IDs default dipakai"
  fi

  printf "\n${C}[i] Bot Token dari: https://t.me/BotFather${N}\n"
  printf "${C}[i] API Gemini ditambahkan via /apiplus setelah bot jalan${N}\n"
  printf "${C}[i] Dapet API key gratis: https://aistudio.google.com/apikey${N}\n"
  

  load_env
  export BOT_TOKEN OWNER_IDS SHELL_BIN CMD_TIMEOUT
}

start() {
  if [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null; then
    warn "Bot sudah berjalan (PID $(cat "$PID"))"
    return
  fi
  find_python
  load_env
  export BOT_TOKEN OWNER_IDS SHELL_BIN CMD_TIMEOUT

  info "Menjalankan Bot..."
  nohup "$PY" -u "$BOT" >> "$LOG" 2>&1 &
  echo $! > "$PID"
  sleep 3
  if kill -0 "$(cat "$PID")" 2>/dev/null; then
    ok "Bot berjalan! PID: $(cat "$PID")"
    ok "Log: $LOG"
  else
    err "Bot gagal start! Cek: ./bot.sh logs"
  fi
}

stop() {
  if [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null; then
    kill "$(cat "$PID")" && rm -f "$PID"
    ok "Bot dihentikan."
  else
    warn "Bot tidak sedang berjalan."
    rm -f "$PID"
  fi
}

status() {
  title "Status Hybrid Bot"
  if [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null; then
    ok "Bot RUNNING - PID $(cat "$PID")"
  else
    warn "Bot STOPPED"
  fi
  load_env
  printf "\n"
  printf "  ${C}Owners   :${N} %s\n"    "$OWNER_IDS"
  printf "  ${C}Log      :${N} %s\n"    "$LOG"
  printf "\n${C}-- 5 baris log terakhir:${N}\n"
  tail -5 "$LOG" 2>/dev/null || printf "  (belum ada log)\n"
}

install_cron() {
  find_python
  load_env
  CRON_LINE="* * * * * cd $DIR && . $ENV && export BOT_TOKEN OWNER_IDS SHELL_BIN CMD_TIMEOUT && pgrep -f 'python.*bot.py' > /dev/null 2>&1 || (nohup $PY -u $BOT >> $LOG 2>&1 & echo \$! > $PID)"
  ( crontab -l 2>/dev/null | grep -v "bot.py"; echo "$CRON_LINE" ) | crontab -
  ok "Cron keep-alive terpasang (cek tiap 1 menit)"
}

update_config() {
  title "Update Konfigurasi"
  read -r NEW_TOKEN
  printf "${Y}Owner IDs baru (Enter skip): ${N}"
  read -r NEW_OWNER
  [ -n "$NEW_OWNER" ] && sed_replace "OWNER_IDS" "$NEW_OWNER" "$ENV" && ok "Owner IDs diupdate"
  if [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null; then
    printf "${Y}Restart bot sekarang? (y/n): ${N}"
    read -r DO_RESTART
    [ "$DO_RESTART" = "y" ] && stop && sleep 1 && start
  fi
}

banner() {
  printf "${B}\n  ╔══════════════════════════════════════╗\n"
  printf "  ║   ShellBot — Hybrid Edition          ║\n"
  printf "  ║   Bot (/) + Userbot (.) — Pyrogram   ║\n"
  printf "  ╚══════════════════════════════════════╝\n${N}"
}

CMD="${1:-help}"
case "$CMD" in
  install)
    banner
    title "Instalasi Pertama Kali"
    find_python
    check_deps
    configure
    start
    install_cron
    printf "\n"
    ok "Instalasi selesai! Hybrid Bot sudah berjalan"
    printf "\n${Y}  Langkah selanjutnya:${N}\n"
    printf "  1. Tambah API Gemini : ${G}/apiplus <key>${N} atau ${G}.apiplus <key>${N}\n"
    printf "  2. Cek status        : ${G}./bot.sh status${N}\n"
    printf "  3. Lihat log         : ${G}./bot.sh logs${N}\n"
    printf "  4. Bot prefix        : ${G}/${N} (bot biasa)\n"
    printf "  5. Userbot prefix    : ${G}.${N} (akun kamu)\n\n"
    ;;
  start)
    banner; find_python; check_deps; load_env
    # userbot only - no bot token needed
    start ;;
  stop)    stop ;;
  restart) title "Restart Hybrid Bot"; stop; sleep 1; find_python; load_env; export BOT_TOKEN OWNER_IDS SHELL_BIN CMD_TIMEOUT; start ;;
  status)  status ;;
  logs)    title "Log (50 baris terakhir)"; tail -50 "$LOG" 2>/dev/null || warn "Belum ada log." ;;
  log)     title "Live Log (Ctrl+C keluar)"; tail -f "$LOG" 2>/dev/null || warn "Belum ada log." ;;
  cron)    install_cron ;;
  config)  update_config ;;
  session)
    banner
    find_python
    check_deps
    load_env
    ;;
  *)
    banner
    printf "Penggunaan: ${G}./bot.sh${N} {perintah}\n\n"
    printf "  ${G}install${N}  -- Setup pertama kali (auto install + session)\n"
    printf "  ${G}start${N}    -- Jalankan hybrid bot\n"
    printf "  ${G}stop${N}     -- Hentikan bot\n"
    printf "  ${G}restart${N}  -- Restart bot\n"
    printf "  ${G}status${N}   -- Cek status\n"
    printf "  ${G}logs${N}     -- Lihat 50 baris log\n"
    printf "  ${G}log${N}      -- Live log\n"
    printf "  ${G}cron${N}     -- Pasang ulang cron\n"
    printf "  ${G}config${N}   -- Update token / API / owner ID\n\n"
    printf "${C}Prefix:${N}\n"
    printf "  ${G}/${N}  → Bot biasa (semua orang bisa trigger)\n"
    printf "  ${G}.${N}  → Userbot (hanya akun owner)\n\n"
    ;;
esac
