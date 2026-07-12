#!/bin/sh
cd /usr/home/Muoaeess/s/sh1
find . -name "*session-journal*" -delete 2>/dev/null
export BOT_TOKEN=1975187764:AAG1OVyFTxwaFufP2zEmpzUCwuoJugiQbSU
export OWNER_IDS=1348352154
export SHELL_BIN=/bin/sh
export CMD_TIMEOUT=30
exec python3 bot.py > bot.log 2>&1
