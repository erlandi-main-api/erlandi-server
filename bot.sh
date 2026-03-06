#!/bin/bash
# ============================================
#  Erlandi Server Bot v9.4 — Runner Script
# ============================================

BOT_DIR="$HOME/s/sh1"
BOT_FILE="$BOT_DIR/bot.py"
LOG_FILE="$BOT_DIR/bot.log"
PID_FILE="$BOT_DIR/bot.pid"

# Warna
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

install_deps() {
    echo -e "${BLUE}📦 Installing dependencies...${NC}"
    pip install pyrogram tgcrypto yt-dlp aiohttp requests --break-system-packages -q
    echo -e "${GREEN}✅ Dependencies installed!${NC}"
}

start_bot() {
    echo -e "${BLUE}🤖 Starting Erlandi Server Bot...${NC}"

    # Cek environment variables
    if [ -z "$BOT_TOKEN" ]; then
        echo -e "${RED}❌ BOT_TOKEN belum diset!${NC}"
        echo -e "Jalankan: export BOT_TOKEN=your_token"
        exit 1
    fi
    if [ -z "$OWNER_ID" ]; then
        echo -e "${YELLOW}⚠️  OWNER_ID belum diset, set dulu:${NC}"
        echo -e "export OWNER_ID=your_telegram_id"
        exit 1
    fi

    mkdir -p "$BOT_DIR"

    # Auto-restart loop
    while true; do
        echo -e "${GREEN}▶ Bot starting... $(date)${NC}" | tee -a "$LOG_FILE"
        python3 "$BOT_FILE" 2>&1 | tee -a "$LOG_FILE"
        EXIT_CODE=$?
        if [ $EXIT_CODE -eq 0 ]; then
            echo -e "${YELLOW}⏹ Bot stopped normally.${NC}"
            break
        fi
        echo -e "${RED}💥 Bot crashed (code $EXIT_CODE), restarting in 5s...${NC}" | tee -a "$LOG_FILE"
        sleep 5
    done
}

stop_bot() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        kill "$PID" 2>/dev/null && echo -e "${GREEN}✅ Bot stopped (PID $PID)${NC}"
        rm -f "$PID_FILE"
    else
        pkill -f "python3 $BOT_FILE" && echo -e "${GREEN}✅ Bot stopped${NC}" || echo -e "${YELLOW}⚠️ Bot tidak berjalan${NC}"
    fi
}

show_log() {
    tail -f "$LOG_FILE"
}

status_bot() {
    if pgrep -f "python3 $BOT_FILE" > /dev/null; then
        echo -e "${GREEN}✅ Bot sedang berjalan${NC}"
        pgrep -f "python3 $BOT_FILE" | xargs ps -p --no-headers -o pid,etime,pcpu,pmem 2>/dev/null
    else
        echo -e "${RED}❌ Bot tidak berjalan${NC}"
    fi
}

update_ytdlp() {
    echo -e "${BLUE}🔄 Updating yt-dlp...${NC}"
    pip install -U yt-dlp --break-system-packages -q
    echo -e "${GREEN}✅ yt-dlp updated!${NC}"
}

case "${1:-start}" in
    start)   install_deps; start_bot ;;
    stop)    stop_bot ;;
    restart) stop_bot; sleep 2; install_deps; start_bot ;;
    log)     show_log ;;
    status)  status_bot ;;
    update)  update_ytdlp ;;
    install) install_deps ;;
    *)
        echo -e "${BLUE}Erlandi Server Bot — Runner${NC}"
        echo ""
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  start    — Install deps & jalankan bot (default)"
        echo "  stop     — Hentikan bot"
        echo "  restart  — Restart bot"
        echo "  log      — Lihat log realtime"
        echo "  status   — Cek status bot"
        echo "  update   — Update yt-dlp"
        echo "  install  — Install dependencies saja"
        ;;
esac
