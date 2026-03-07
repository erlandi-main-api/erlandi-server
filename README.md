# 🤖 Erlandi Server Bot

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-blue?style=flat-square&logo=python">
  <img src="https://img.shields.io/badge/Pyrogram-2.0-green?style=flat-square">
  <img src="https://img.shields.io/badge/Version-v9.4-orange?style=flat-square">
  <img src="https://img.shields.io/badge/License-MIT-red?style=flat-square">
</p>

<p align="center">
  <b>🤖 Mau coba botnya langsung?</b><br>
  <a href="https://t.me/UbuntuOs_bot">
    <img src="https://img.shields.io/badge/Telegram-@UbuntuOs__bot-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white">
  </a>
</p>

---

Bot Telegram multifungsi berbasis **Pyrogram** dengan dukungan multi AI, music downloader, group management, wibu zone, dan banyak tools.

---

## ✨ Fitur

- 🤖 **Multi AI** — Gemini, GPT-5 Nano, Llama, Qwen, DeepSeek dengan auto-rotate API key
- 🌸 **Wibu Zone** — Anime info, manga, waifu, quote anime
- 🎵 **Music Downloader** — Search & download MP3/MP4
- 📥 **Media Downloader** — YouTube, Instagram, TikTok
- 🛠 **Tools** — TTS, translate, weather, speedtest, QR, screenshot, dll
- 👥 **Group Admin** — Kick, ban, mute, warn, antilink, welcome, dll
- ⚙️ **Settings Panel** — Kelola API keys & model AI langsung dari Telegram

---

## 📋 Persyaratan

- Python 3.10+
- `API_ID` dan `API_HASH` dari https://my.telegram.org
- `BOT_TOKEN` dari @BotFather
- Telegram ID kamu dari @userinfobot

---

## 🚀 Cara Deploy

> **bot.sh** adalah script otomatis yang menangani semua kebutuhan menjalankan bot.
>
> | Perintah | Fungsi |
> |----------|--------|
> | `./bot.sh` | Install deps & jalankan bot (default) |
> | `./bot.sh stop` | Hentikan bot |
> | `./bot.sh restart` | Restart bot |
> | `./bot.sh status` | Cek status, PID, CPU, RAM |
> | `./bot.sh log` | Lihat log realtime (Ctrl+C keluar) |
> | `./bot.sh update` | Update yt-dlp & pyrogram |
> | `./bot.sh install` | Install dependencies saja |
> | `./bot.sh clearlog` | Hapus isi file log |
> | `./bot.sh help` | Tampilkan bantuan |

---

### 📱 Termux (Android)

```bash
# 1. Install dependencies sistem
pkg update && pkg install python ffmpeg git -y

# 2. Clone repo
git clone https://github.com/erlandi-main-api/erlandi-server
cd erlandi-server

# 3. Edit konfigurasi
nano bot.py
# Isi API_ID, API_HASH, BOT_TOKEN, OWNER_IDS di baris 13-17

# 4. Beri izin & jalankan (auto install + auto restart)
chmod +x bot.sh
./bot.sh
```

**Kelola bot:**
```bash
./bot.sh           # jalankan bot (install deps otomatis)
./bot.sh stop      # hentikan bot
./bot.sh restart   # restart bot
./bot.sh status    # cek status, PID, CPU, RAM
./bot.sh log       # lihat log realtime (Ctrl+C keluar)
./bot.sh update    # update yt-dlp & pyrogram
./bot.sh clearlog  # hapus isi log
./bot.sh help      # tampilkan bantuan
```

---

### 🖥️ VPS / Linux (Ubuntu/Debian)

```bash
# 1. Update sistem
sudo apt update && sudo apt upgrade -y
sudo apt install python3 python3-pip ffmpeg git screen -y

# 2. Clone repo
git clone https://github.com/erlandi-main-api/erlandi-server
cd erlandi-server

# 3. Edit konfigurasi
nano bot.py
# Isi API_ID, API_HASH, BOT_TOKEN, OWNER_IDS di baris 13-17

# 4. Beri izin & jalankan (auto install + auto restart)
chmod +x bot.sh
./bot.sh
```

**Jalankan di background (tidak mati saat terminal ditutup):**
```bash
# Pakai screen
screen -S erlandi
./bot.sh
# Ctrl+A lalu D untuk detach
# screen -r erlandi untuk kembali

# Atau pakai nohup
nohup ./bot.sh > /dev/null 2>&1 &
```

**Kelola bot:**
```bash
./bot.sh           # jalankan bot (install deps otomatis)
./bot.sh stop      # hentikan bot
./bot.sh restart   # restart bot
./bot.sh status    # cek status, PID, CPU, RAM
./bot.sh log       # lihat log realtime (Ctrl+C keluar)
./bot.sh update    # update yt-dlp & pyrogram
./bot.sh clearlog  # hapus isi log
./bot.sh help      # tampilkan bantuan
```

---

### 🖥️ VPS / Linux (CentOS/RHEL)

```bash
# 1. Install dependencies
sudo yum install python3 python3-pip ffmpeg git screen -y

# 2. Clone repo
git clone https://github.com/erlandi-main-api/erlandi-server
cd erlandi-server

# 3. Edit konfigurasi
nano bot.py
# Isi API_ID, API_HASH, BOT_TOKEN, OWNER_IDS di baris 13-17

# 4. Beri izin & jalankan (auto install + auto restart)
chmod +x bot.sh
./bot.sh
```

**Jalankan di background:**
```bash
screen -S erlandi
./bot.sh
# Ctrl+A lalu D untuk detach
# screen -r erlandi untuk kembali
```

**Kelola bot:**
```bash
./bot.sh           # jalankan bot (install deps otomatis)
./bot.sh stop      # hentikan bot
./bot.sh restart   # restart bot
./bot.sh status    # cek status, PID, CPU, RAM
./bot.sh log       # lihat log realtime (Ctrl+C keluar)
./bot.sh update    # update yt-dlp & pyrogram
./bot.sh clearlog  # hapus isi log
./bot.sh help      # tampilkan bantuan
```

---

### 🍎 macOS

```bash
# 1. Install Homebrew jika belum ada
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 2. Install dependencies
brew install python ffmpeg git

# 3. Clone repo
git clone https://github.com/erlandi-main-api/erlandi-server
cd erlandi-server

# 4. Edit konfigurasi
nano bot.py
# Isi API_ID, API_HASH, BOT_TOKEN, OWNER_IDS di baris 13-17

# 5. Beri izin & jalankan (auto install + auto restart)
chmod +x bot.sh
./bot.sh
```

**Kelola bot:**
```bash
./bot.sh           # jalankan bot (install deps otomatis)
./bot.sh stop      # hentikan bot
./bot.sh restart   # restart bot
./bot.sh status    # cek status, PID, CPU, RAM
./bot.sh log       # lihat log realtime (Ctrl+C keluar)
./bot.sh update    # update yt-dlp & pyrogram
./bot.sh clearlog  # hapus isi log
./bot.sh help      # tampilkan bantuan
```

---

### 🪟 Windows

```bash
# 1. Install Python dari https://python.org (centang Add to PATH)
# 2. Install ffmpeg dari https://ffmpeg.org/download.html, tambahkan ke PATH
# 3. Install Git dari https://git-scm.com

# 4. Clone repo
git clone https://github.com/erlandi-main-api/erlandi-server
cd erlandi-server

# 5. Install packages
pip install -r requirements.txt

# 6. Edit bot.py dengan Notepad/VSCode
# Isi API_ID, API_HASH, BOT_TOKEN, OWNER_IDS

# 7. Jalankan
python bot.py
```

> Di Windows bot.sh tidak bisa dijalankan langsung. Gunakan `python bot.py` atau WSL (Windows Subsystem for Linux).

---

### 🐳 Docker

```bash
# Clone repo
git clone https://github.com/erlandi-main-api/erlandi-server
cd erlandi-server

# Buat file .env
cp .env.example .env
nano .env  # isi semua nilai

# Build & run
docker-compose up -d

# Lihat log
docker-compose logs -f

# Stop
docker-compose down
```

Atau tanpa docker-compose:
```bash
docker build -t erlandi-server .
docker run -d \
  -e API_ID=your_api_id \
  -e API_HASH=your_api_hash \
  -e BOT_TOKEN=your_bot_token \
  -e OWNER_IDS=your_telegram_id \
  --name erlandi-bot \
  --restart unless-stopped \
  erlandi-server
```

---

### ☁️ Heroku

[![Deploy](https://www.herokucdn.com/deploy/button.svg)](https://heroku.com/deploy?template=https://github.com/erlandi-main-api/erlandi-server)

Atau manual:
```bash
# Install Heroku CLI
# Login
heroku login

# Buat app
heroku create nama-app-kamu

# Set environment variables
heroku config:set API_ID=your_api_id
heroku config:set API_HASH=your_api_hash
heroku config:set BOT_TOKEN=your_bot_token
heroku config:set OWNER_IDS=your_telegram_id

# Deploy
git push heroku master

# Aktifkan worker dyno
heroku ps:scale worker=1

# Lihat log
heroku logs --tail
```

---

### ☁️ Railway

1. Fork repo ini
2. Buka https://railway.app → New Project → Deploy from GitHub
3. Pilih repo ini
4. Tambah environment variables:
   - `API_ID`
   - `API_HASH`
   - `BOT_TOKEN`
   - `OWNER_IDS`
5. Deploy otomatis

---

### ☁️ Render

1. Fork repo ini
2. Buka https://render.com → New → Background Worker
3. Connect repo ini
4. Set environment variables
5. Build Command: `pip install -r requirements.txt`
6. Start Command: `python3 bot.py`
7. Deploy

---

### ☁️ Koyeb

1. Fork repo ini
2. Buka https://koyeb.com → Create App → GitHub
3. Pilih repo, set environment variables
4. Run command: `python3 bot.py`
5. Deploy

---

## ⚙️ Konfigurasi

Edit `bot.py` baris 13–17:

```python
API_ID=int(os.environ.get("API_ID",""))        # dari https://my.telegram.org
API_HASH=os.environ.get("API_HASH","")          # dari https://my.telegram.org
BOT_TOKEN=os.environ.get("BOT_TOKEN","")        # dari @BotFather
OWNER_IDS=set(int(x) for x in os.environ.get("OWNER_IDS","").split(",") if x.strip().isdigit())
```

| Variable | Keterangan | Cara Dapat |
|----------|-----------|------------|
| `API_ID` | Telegram App ID | https://my.telegram.org → API Development Tools |
| `API_HASH` | Telegram App Hash | https://my.telegram.org → API Development Tools |
| `BOT_TOKEN` | Token bot Telegram | @BotFather → /newbot |
| `OWNER_IDS` | Telegram ID owner | @userinfobot → /start |

---

## 🔑 Kelola API AI (via Telegram)

Setelah bot jalan, buka Telegram dan kirim `/settings`:

- **Gemini API** — Tambah key dari https://aistudio.google.com
- **Cloudflare AI** — Tambah Account ID + Token dari https://dash.cloudflare.com
- **GPT API** — Tambah key dari https://platform.openai.com
- **Ganti Model** — Pilih versi model tiap AI

---

## 📱 Daftar Command

### 🤖 AI
| Command | Deskripsi |
|---------|-----------|
| `/ai <tanya>` | Chat Gemini 2.5 Flash |
| `/gpt <tanya>` | Chat GPT-5 Nano |
| `/llama <tanya>` | Chat Llama 3.3 70B |
| `/qwen <tanya>` | Chat Qwen 3 30B |
| `/deepseek <tanya>` | Chat DeepSeek R1 |
| `/aiclr` | Hapus riwayat Gemini |
| `/gptclr` | Hapus riwayat GPT |
| `/ai_person <persona>` | Set persona AI |

> Tambah `s` untuk jawaban suara: `/ai s jelaskan ini`

### 🌸 Wibu
| Command | Deskripsi |
|---------|-----------|
| `/anime <judul>` | Info & synopsis anime |
| `/manga <judul>` | Info manga |
| `/waifu [kategori]` | Random waifu image |
| `/quote` | Quote anime random |

### 🎵 Music
| Command | Deskripsi |
|---------|-----------|
| `/music <judul>` | Cari & download lagu |

### 📥 Download
| Command | Deskripsi |
|---------|-----------|
| `/yt <url>` | YouTube MP3/Video |
| `/ig <url>` | Instagram |
| `/tt <url>` | TikTok |

### 🛠 Tools
| Command | Deskripsi |
|---------|-----------|
| `/tts <teks>` | Text to Speech |
| `/translate <lang> <teks>` | Terjemah |
| `/weather <kota>` | Info cuaca |
| `/speedtest` | Speed test |
| `/ss <url>` | Screenshot website |
| `/qr <teks>` | Generate QR |
| `/calc <expr>` | Kalkulator |
| `/short <url>` | Shorten URL |
| `/carbon <kode>` | Kode jadi gambar |
| `/paste <teks>` | Upload ke Telegraph |

### 🔍 Search
| Command | Deskripsi |
|---------|-----------|
| `/github <user>` | Profil GitHub |
| `/crypto <coin>` | Harga crypto |
| `/kurs <from> <to>` | Kurs mata uang |
| `/ip <domain>` | Info IP |
| `/whois <domain>` | WHOIS lookup |
| `/news [topik]` | Berita terkini |
| `/ml <id> <zone>` | Stats MLBB |
| `/ff <uid>` | Stats Free Fire |

### 🎭 Fun
| Command | Deskripsi |
|---------|-----------|
| `/hack <target>` | Animasi hacking |
| `/ship @u1 @u2` | Ship dua user |
| `/rate` | Rate random |
| `/iq` | IQ random |
| `/truth` | Truth question |
| `/dare` | Dare challenge |
| `/meme` | Random meme |
| `/joke` | Random joke |
| `/slap` | Tampar (reply) |
| `/afk [alasan]` | Set AFK |

### 👥 Group Admin
| Command | Deskripsi |
|---------|-----------|
| `/kick` | Kick member |
| `/ban` `/unban` | Ban/unban |
| `/mute` `/unmute` | Bisukan |
| `/warn` | Beri peringatan |
| `/promote` `/demote` | Atur admin |
| `/pin` `/unpin` | Pin pesan |
| `/purge` | Hapus banyak pesan |
| `/welcome <pesan>` | Set welcome |
| `/antilink on/off` | Anti link |

### 👑 Owner
| Command | Deskripsi |
|---------|-----------|
| `/settings` | Panel API & model AI |
| `/restart` | Restart bot |
| `/update` | Update bot.py |
| `/broadcast <pesan>` | Kirim ke semua |
| `/addsudo <id>` | Tambah sudo |
| `/run <cmd>` | Shell command |

---

## 🔧 Struktur File

```
erlandi-server/
├── bot.py                  # File utama bot
├── bot.sh                  # Runner script (Linux/Termux)
├── requirements.txt        # Python dependencies
├── Dockerfile              # Docker image
├── docker-compose.yml      # Docker Compose
├── Procfile                # Heroku worker
├── runtime.txt             # Python version (Heroku)
├── app.json                # Heroku app config
├── .env.example            # Contoh environment variables
├── .gitignore              # Git ignore
├── botfather_commands.txt  # List command untuk BotFather
└── README.md               # Dokumentasi ini
```

---

## 🆘 Troubleshooting

**Bot tidak merespons:**
```bash
# Cek log
tail -f bot.log

# Pastikan BOT_TOKEN benar
# Pastikan bot sudah di-start di Telegram
```

**AI error / semua key limit:**
- Kirim `/settings` → Cek Semua API
- Tambah key baru lewat panel Settings

**Download gagal:**
```bash
pip install -U yt-dlp
```

**FloodWait error:**
- Bot otomatis menunggu, tidak perlu restart

---

## 📄 Lisensi

MIT License — bebas digunakan dan dimodifikasi.

---

*Erlandi Server Bot v9.4 — Built with Pyrogram & ❤️*
