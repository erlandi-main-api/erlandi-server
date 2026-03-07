#!/bin/bash
# ============================================
#  Erlandi Server Bot v9.4 — Runner Script
# ============================================

BOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BOT_FILE="$BOT_DIR/bot.py"
LOG_FILE="$BOT_DIR/bot.log"

# Warna
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

banner() {
    echo -e "${CYAN}"
    echo "  ███████╗██████╗ ██╗      █████╗ ███╗   ██╗██████╗ ██╗"
    echo "  ██╔════╝██╔══██╗██║     ██╔══██╗████╗  ██║██╔══██╗██║"
    echo "  █████╗  ██████╔╝██║     ███████║██╔██╗ ██║██║  ██║██║"
    echo "  ██╔══╝  ██╔══██╗██║     ██╔══██║██║╚██╗██║██║  ██║██║"
    echo "  ███████╗██║  ██║███████╗██║  ██║██║ ╚████║██████╔╝██║"
    echo "  ╚══════╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚═╝  ╚═══╝╚═════╝ ╚═╝"
    echo -e "${NC}"
    echo -e "  ${BLUE}Erlandi Server Bot v9.4${NC} — @UbuntuOs_bot"
    echo ""
}

install_deps() {
    echo -e "${BLUE}📦 Installing Python dependencies...${NC}"
    if command -v pip3 &> /dev/null; then
        pip3 install pyrogram tgcrypto yt-dlp aiohttp requests --break-system-packages -q 2>/dev/null || \
        pip3 install pyrogram tgcrypto yt-dlp aiohttp requests -q
    else
        pip install pyrogram tgcrypto yt-dlp aiohttp requests -q
    fi
    echo -e "${GREEN}✅ Dependencies installed!${NC}"
}

start_bot() {
    echo -e "${BLUE}🤖 Starting bot...${NC}"

    if [ ! -f "$BOT_FILE" ]; then
        echo -e "${RED}❌ bot.py tidak ditemukan di $BOT_DIR${NC}"
        exit 1
    fi

    # Auto-restart loop
    while true; do
        echo -e "${GREEN}▶ Bot starting... $(date '+%Y-%m-%d %H:%M:%S')${NC}" | tee -a "$LOG_FILE"
        python3 "$BOT_FILE" 2>&1 | tee -a "$LOG_FILE"
        EXIT_CODE=$?
        if [ $EXIT_CODE -eq 0 ]; then
            echo -e "${YELLOW}⏹ Bot stopped normally.${NC}"
            break
        fi
        echo -e "${RED}💥 Bot crashed (exit code: $EXIT_CODE), restarting in 5s...${NC}" | tee -a "$LOG_FILE"
        sleep 5
    done
}

stop_bot() {
    echo -e "${BLUE}⏹ Stopping bot...${NC}"
    if pkill -f "python3 $BOT_FILE" 2>/dev/null; then
        echo -e "${GREEN}✅ Bot berhasil dihentikan${NC}"
    else
        echo -e "${YELLOW}⚠️  Bot tidak sedang berjalan${NC}"
    fi
}

show_log() {
    if [ -f "$LOG_FILE" ]; then
        echo -e "${BLUE}📋 Log file: $LOG_FILE${NC}"
        echo -e "${YELLOW}Tekan Ctrl+C untuk keluar${NC}"
        echo ""
        tail -f "$LOG_FILE"
    else
        echo -e "${YELLOW}⚠️  Log file belum ada${NC}"
    fi
}

status_bot() {
    echo -e "${BLUE}📊 Status Bot:${NC}"
    if pgrep -f "python3 $BOT_FILE" > /dev/null; then
        echo -e "${GREEN}✅ Bot sedang berjalan${NC}"
        echo ""
        echo -e "  PID     | Uptime   | CPU% | MEM%"
        echo -e "  --------|----------|------|-----"
        pgrep -f "python3 $BOT_FILE" | while read pid; do
            ps -p $pid --no-headers -o pid,etime,pcpu,pmem 2>/dev/null | \
            awk '{printf "  %-7s | %-8s | %-4s | %s\n", $1, $2, $3, $4}'
        done
    else
        echo -e "${RED}❌ Bot tidak berjalan${NC}"
    fi
    echo ""
    if [ -f "$LOG_FILE" ]; then
        echo -e "${BLUE}📋 Log terakhir:${NC}"
        tail -5 "$LOG_FILE"
    fi
}

update_bot() {
    echo -e "${BLUE}🔄 Updating dependencies...${NC}"
    if command -v pip3 &> /dev/null; then
        pip3 install -U yt-dlp pyrogram --break-system-packages -q 2>/dev/null || \
        pip3 install -U yt-dlp pyrogram -q
    else
        pip install -U yt-dlp pyrogram -q
    fi
    echo -e "${GREEN}✅ Update selesai!${NC}"
}

clear_log() {
    if [ -f "$LOG_FILE" ]; then
        > "$LOG_FILE"
        echo -e "${GREEN}✅ Log berhasil dihapus${NC}"
    else
        echo -e "${YELLOW}⚠️  Log file tidak ada${NC}"
    fi
}

show_help() {
    banner
    echo -e "  ${GREEN}Usage:${NC} ./bot.sh [command]"
    echo ""
    echo -e "  ${YELLOW}Commands:${NC}"
    echo -e "  ${GREEN}  start${NC}    — Install deps & jalankan bot ${YELLOW}(default)${NC}"
    echo -e "  ${GREEN}  stop${NC}     — Hentikan bot"
    echo -e "  ${GREEN}  restart${NC}  — Hentikan lalu jalankan ulang bot"
    echo -e "  ${GREEN}  status${NC}   — Cek status & info bot"
    echo -e "  ${GREEN}  log${NC}      — Lihat log realtime (Ctrl+C untuk keluar)"
    echo -e "  ${GREEN}  update${NC}   — Update yt-dlp & pyrogram ke versi terbaru"
    echo -e "  ${GREEN}  install${NC}  — Install dependencies saja (tanpa jalankan)"
    echo -e "  ${GREEN}  clearlog${NC} — Hapus isi file log"
    echo -e "  ${GREEN}  help${NC}     — Tampilkan bantuan ini"
    echo ""
    echo -e "  ${YELLOW}Contoh:${NC}"
    echo -e "    ./bot.sh             # jalankan bot"
    echo -e "    ./bot.sh stop        # hentikan bot"
    echo -e "    ./bot.sh restart     # restart bot"
    echo -e "    ./bot.sh log         # lihat log"
    echo -e "    ./bot.sh status      # cek status"
    echo ""
}

# Main
case "${1:-start}" in
    start)    banner; install_deps; start_bot ;;
    stop)     stop_bot ;;
    restart)  stop_bot; sleep 2; banner; install_deps; start_bot ;;
    status)   status_bot ;;
    log)      show_log ;;
    update)   update_bot ;;
    install)  install_deps ;;
    clearlog) clear_log ;;
    help|--help|-h) show_help ;;
    *)
        echo -e "${RED}❌ Perintah tidak dikenal: $1${NC}"
        echo -e "Jalankan ${GREEN}./bot.sh help${NC} untuk melihat daftar perintah"
        ;;
esac
