# 🤖 Erlandi Server Bot — v9.4

Bot Telegram multifungsi berbasis Pyrogram dengan dukungan multi AI, manajemen grup, tools, dan fitur wibu.

---

## ✨ Fitur Utama

- 🤖 **Multi AI** — Gemini, GPT-5 Nano, Llama, Qwen, DeepSeek dengan auto-rotate API
- 🌸 **Wibu Zone** — Anime, manga, waifu, quote
- 🎵 **Music Downloader** — Search & download MP3/MP4 via yt-dlp
- 📥 **Media Downloader** — YouTube, Instagram, TikTok
- 🛠 **Tools** — TTS, translate, weather, speedtest, QR, screenshot, dll
- 👥 **Group Admin** — Kick, ban, mute, warn, antilink, welcome, dll
- ⚙️ **Settings Panel** — Kelola API keys Gemini/CF/GPT langsung dari Telegram

---

## 📋 Persyaratan

- Python 3.10+
- pip packages: `pyrogram`, `tgcrypto`, `yt-dlp`, `aiohttp`
- `ffmpeg` (untuk konversi audio)
- `curl`, `dd` (untuk speedtest)

---

## 🚀 Instalasi

### 1. Clone / Upload

```bash
mkdir -p ~/s/sh1
cp bot.py ~/s/sh1/
cd ~/s/sh1
```

### 2. Install dependencies

```bash
pip install pyrogram tgcrypto yt-dlp aiohttp --break-system-packages
apt install ffmpeg -y   # atau yum install ffmpeg
```

### 3. Set environment variables

```bash
export API_ID=your_api_id
export API_HASH=your_api_hash
export BOT_TOKEN=your_bot_token
export OWNER_ID=your_telegram_id
```

Atau edit langsung di `bot.py` baris 13-16.

### 4. Jalankan

```bash
python3 bot.py
```

Atau pakai `bot.sh` untuk auto-restart:

```bash
chmod +x bot.sh
./bot.sh
```

---

## ⚙️ Konfigurasi

### File konfigurasi (otomatis dibuat):
| File | Isi |
|------|-----|
| `gemini_apis.json` | Daftar Gemini API keys |
| `cf_apis.json` | Daftar Cloudflare API |
| `gpt_apis.json` | Daftar GPT API keys |
| `config.json` | Model aktif & pengaturan |
| `sudo.json` | Daftar sudo users |

### Tambah API key:
- **Gemini**: `/apiplus <key>` atau via `/settings`
- **CF AI**: `/cfapiplus <account_id> <token>` atau via `/settings`
- **GPT**: `/gptplus <key>` atau via `/settings`

---

## 📱 Commands Lengkap

### 🤖 AI
| Command | Deskripsi |
|---------|-----------|
| `/ai <tanya>` | Chat dengan Gemini 2.5 Flash |
| `/gpt <tanya>` | Chat dengan GPT-5 Nano |
| `/llama <tanya>` | Chat dengan Llama 3.3 70B |
| `/qwen <tanya>` | Chat dengan Qwen 3 30B |
| `/deepseek <tanya>` | Chat dengan DeepSeek R1 |
| `/aiclr` `/gptclr` | Hapus riwayat chat |
| `/ai_person <persona>` | Set persona untuk semua AI |
| `/gpt_person <persona>` | Set persona khusus GPT |

> Tambah `s` sebelum teks untuk jawaban suara: `/ai s halo`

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
| `/music <judul> - <artis>` | Cari lebih spesifik |

### 🛠 Tools
| Command | Deskripsi |
|---------|-----------|
| `/tts <teks>` | Text to Speech |
| `/translate <lang> <teks>` | Terjemahan |
| `/weather <kota>` | Info cuaca |
| `/speedtest` | Speed test internet |
| `/ss <url>` | Screenshot website |
| `/qr <teks>` | Generate QR code |
| `/carbon <kode>` | Code → gambar |
| `/paste <teks>` | Upload ke Telegraph |
| `/calc <ekspresi>` | Kalkulator |
| `/short <url>` | Shorten URL |
| `/decode <teks>` | Decode base64 |

### 📥 Download
| Command | Deskripsi |
|---------|-----------|
| `/yt <url>` | YouTube (MP3/360p/720p/1080p) |
| `/ig <url>` | Instagram |
| `/tt <url>` | TikTok |

### 🔍 Search
| Command | Deskripsi |
|---------|-----------|
| `/github <user>` | Profil GitHub |
| `/github <user/repo>` | Info repo |
| `/crypto <coin>` | Harga crypto |
| `/kurs <from> <to>` | Kurs mata uang |
| `/ip <IP/domain>` | Info IP |
| `/whois <domain>` | WHOIS lookup |
| `/news [topik]` | Berita terkini |
| `/ml <id> <zone>` | Stats MLBB |
| `/ff <uid>` | Stats Free Fire |

### 🎭 Fun
| Command | Deskripsi |
|---------|-----------|
| `/hack <target>` | Animasi hacking |
| `/ship @user1 @user2` | Ship compatibility |
| `/rate` | Rate random |
| `/iq` | Test IQ random |
| `/truth` | Pertanyaan truth |
| `/dare` | Tantangan dare |
| `/meme` | Random meme |
| `/joke` | Random joke |
| `/slap` | Tampar user (reply) |
| `/afk [alasan]` | Set AFK |

### 👥 Group Admin
| Command | Deskripsi |
|---------|-----------|
| `/kick` | Kick user (reply) |
| `/ban` `/unban` | Ban/unban user |
| `/mute` `/unmute` | Bisukan user |
| `/warn` | Beri peringatan |
| `/warns` | Lihat peringatan |
| `/promote` `/demote` | Atur admin |
| `/pin` `/unpin` | Pin pesan |
| `/purge` | Hapus banyak pesan |
| `/welcome <pesan>` | Set welcome message |
| `/antilink on/off` | Toggle anti link |

### 👑 Owner Only
| Command | Deskripsi |
|---------|-----------|
| `/admin` | Panel status bot |
| `/restart` | Restart bot |
| `/update` | Update bot.py (kirim file) |
| `/broadcast <pesan>` | Kirim ke semua user |
| `/addsudo <id>` | Tambah sudo user |
| `/settings` | Panel pengaturan API & model |
| `/run <cmd>` | Jalankan shell command |

---

## 🔧 Struktur Bot

```
~/s/sh1/
├── bot.py              # File utama
├── bot.sh              # Script runner
├── gemini_apis.json    # Gemini keys
├── cf_apis.json        # CF API
├── gpt_apis.json       # GPT keys
├── config.json         # Konfigurasi
├── sudo.json           # Sudo users
└── bot.log             # Log file
```

---

## 📝 Catatan

- Bot hanya merespons command dengan prefix `/`
- Di grup, bot merespons semua member
- Di PM, semua fitur tersedia
- Owner ID harus diset di environment variable `OWNER_ID`
- Auto-rotate API: jika satu key limit/error, otomatis pindah ke key berikutnya

---

## 🆘 Troubleshooting

**Bot tidak merespons di grup:**
- Pastikan bot sudah di-add sebagai member grup
- Cek log: `tail -f ~/s/sh1/bot.log`

**AI error:**
- Cek status API: `/settings` → Cek Semua API
- Tambah key baru jika semua limit

**Download gagal:**
- Update yt-dlp: `pip install -U yt-dlp`

---

*Erlandi Server Bot v9.4 — Built with Pyrogram & ❤️*
