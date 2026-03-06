# 🤖 Erlandi Server Bot — v9.4

Bot Telegram multifungsi berbasis Pyrogram dengan dukungan multi AI, manajemen grup, tools, wibu, dan music downloader.

---

## ✨ Fitur Utama

- 🤖 **Multi AI** — Gemini, GPT-5 Nano, Llama, Qwen, DeepSeek dengan auto-rotate API key
- 🌸 **Wibu Zone** — Anime, manga, waifu, quote anime
- 🎵 **Music Downloader** — Search & download MP3/MP4 via yt-dlp
- 📥 **Media Downloader** — YouTube, Instagram, TikTok
- 🛠 **Tools** — TTS, translate, weather, speedtest, QR, screenshot, dan lainnya
- 👥 **Group Admin** — Kick, ban, mute, warn, antilink, welcome, dan lainnya
- ⚙️ **Settings Panel** — Kelola API keys Gemini/CF/GPT & ganti model langsung dari Telegram

---

## 📋 Persyaratan

- Python 3.10+
- Termux / Linux / VPS
- Package: `pyrogram`, `tgcrypto`, `yt-dlp`, `aiohttp`
- `ffmpeg` untuk konversi audio TTS & music

---

## 🚀 Instalasi

### 1. Siapkan folder

```bash
mkdir -p ~/s/sh1
cp bot.py ~/s/sh1/
cd ~/s/sh1
```

### 2. Install dependencies

```bash
pip install pyrogram tgcrypto yt-dlp aiohttp requests --break-system-packages
```

Di Termux:
```bash
pkg install ffmpeg python
pip install pyrogram tgcrypto yt-dlp aiohttp requests
```

### 3. Set environment variables

```bash
export API_ID=your_api_id
export API_HASH=your_api_hash
export BOT_TOKEN=your_bot_token
export OWNER_ID=your_telegram_id
```

Atau edit langsung di `bot.py` baris 13–17.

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

## ⚙️ Konfigurasi API

Semua API key dikelola lewat panel `/settings` di Telegram (owner only):

- **Gemini API** — Tambah, hapus, cek, ganti key aktif
- **Cloudflare AI** — Tambah account ID + token, kelola akun
- **GPT API** — Tambah, hapus, cek, ganti key aktif
- **Ganti Model** — Pilih versi model untuk setiap AI

File konfigurasi (dibuat otomatis):

| File | Isi |
|------|-----|
| `gemini_apis.json` | Daftar Gemini API keys |
| `cf_apis.json` | Daftar Cloudflare API |
| `gpt_apis.json` | Daftar GPT API keys |
| `config.json` | Model aktif & pengaturan |
| `sudo.json` | Daftar sudo users |

---

## 📱 Daftar Command

### 🤖 AI

| Command | Deskripsi |
|---------|-----------|
| `/ai <tanya>` | Chat dengan Gemini 2.5 Flash |
| `/gpt <tanya>` | Chat dengan GPT-5 Nano |
| `/llama <tanya>` | Chat dengan Llama 3.3 70B |
| `/qwen <tanya>` | Chat dengan Qwen 3 30B |
| `/deepseek <tanya>` | Chat dengan DeepSeek R1 |
| `/aiclr` | Hapus riwayat chat Gemini |
| `/gptclr` | Hapus riwayat chat GPT |
| `/ai_person <persona>` | Set persona untuk semua AI |
| `/gpt_person <persona>` | Set persona khusus GPT |
| `/llama_person <persona>` | Set persona khusus Llama |
| `/qwen_person <persona>` | Set persona khusus Qwen |
| `/deepseek_person <persona>` | Set persona khusus DeepSeek |

> Tambah `s` setelah command untuk jawaban suara: `/ai s jelaskan fotosintesis`
> Reply foto + `/gpt jelaskan ini` untuk analisis gambar
> Reply file kode + `/gpt review ini` untuk review kode

### 🌸 Wibu

| Command | Deskripsi |
|---------|-----------|
| `/anime <judul>` | Info & synopsis anime |
| `/manga <judul>` | Info manga |
| `/waifu [kategori]` | Random waifu image |
| `/quote` | Quote anime random |

Kategori waifu: `waifu`, `maid`, `shinobu`, `megumin`, `uniform`, `oppai`

### 🎵 Music

| Command | Deskripsi |
|---------|-----------|
| `/music <judul>` | Cari lagu & pilih download |
| `/lagu <judul>` | Alias music |

Hasil pencarian muncul sebagai tombol pilihan. Klik untuk download **MP3** atau **MP4**.

### 📥 Download

| Command | Deskripsi |
|---------|-----------|
| `/yt <url>` | Download YouTube (MP3/360p/720p/1080p) |
| `/ig <url>` | Download Instagram |
| `/tt <url>` | Download TikTok |

### 🛠 Tools

| Command | Deskripsi |
|---------|-----------|
| `/tts <teks>` | Text to Speech |
| `/translate <lang> <teks>` | Terjemahkan teks |
| `/weather <kota>` | Info cuaca |
| `/speedtest` | Speed test internet |
| `/ss <url>` | Screenshot website |
| `/qr <teks>` | Generate QR code |
| `/carbon <kode>` | Kode jadi gambar |
| `/paste <teks>` | Upload teks ke Telegraph |
| `/calc <ekspresi>` | Kalkulator |
| `/short <url>` | Shorten URL |
| `/decode <teks>` | Decode base64 |
| `/sticker` | Foto jadi stiker (reply) |
| `/toimg` | Stiker jadi foto (reply) |

### 🔍 Search & Info

| Command | Deskripsi |
|---------|-----------|
| `/github <user>` | Profil GitHub |
| `/github <user/repo>` | Info repo GitHub |
| `/ghrepo <keyword>` | Cari repo GitHub |
| `/crypto <coin>` | Harga cryptocurrency |
| `/kurs <from> <to>` | Kurs mata uang |
| `/ip <IP/domain>` | Info IP atau domain |
| `/whois <domain>` | WHOIS lookup |
| `/dns <domain>` | Cek DNS records |
| `/news [topik]` | Berita terkini |
| `/map <lokasi>` | Cari lokasi di maps |
| `/username <nama>` | Cek username di semua platform |
| `/emailcheck <email>` | Validasi email |
| `/ml <id> <zone>` | Stats Mobile Legends |
| `/ff <uid>` | Stats Free Fire |

### 🎭 Fun

| Command | Deskripsi |
|---------|-----------|
| `/hack <target>` | Animasi hacking |
| `/ship @user1 @user2` | Ship compatibility dua user |
| `/rate` | Rate user random |
| `/iq` | Test IQ random |
| `/truth` | Pertanyaan truth |
| `/dare` | Tantangan dare |
| `/meme` | Random meme |
| `/joke` | Random joke |
| `/slap` | Tampar user (reply) |
| `/afk [alasan]` | Set status AFK |
| `/afkoff` | Matikan status AFK |

### 👥 Group Admin

| Command | Deskripsi |
|---------|-----------|
| `/kick` | Kick member (reply, butuh admin) |
| `/ban` | Ban member (reply, butuh admin) |
| `/unban` | Unban member |
| `/mute` | Bisukan member (reply, butuh admin) |
| `/unmute` | Aktifkan kembali member |
| `/warn` | Beri peringatan (reply, butuh admin) |
| `/warns` | Lihat peringatan user |
| `/resetwarn` | Reset peringatan |
| `/promote` | Jadikan admin (reply) |
| `/demote` | Cabut admin (reply) |
| `/pin` | Pin pesan (reply, butuh admin) |
| `/unpin` | Unpin pesan |
| `/purge` | Hapus banyak pesan (reply) |
| `/del` | Hapus 1 pesan (reply) |
| `/welcome <pesan>` | Set pesan welcome |
| `/goodbye <pesan>` | Set pesan goodbye |
| `/antilink on/off` | Toggle anti link |
| `/id` | Lihat ID user/grup/pesan |
| `/info` | Info detail user (reply) |

### 👑 Owner & Sudo

| Command | Deskripsi |
|---------|-----------|
| `/admin` | Panel status & info bot |
| `/restart` | Restart bot |
| `/update` | Update bot.py (kirim file .py) |
| `/broadcast <pesan>` | Kirim pesan ke semua user |
| `/addsudo <id>` | Tambah sudo user |
| `/delsudo <id>` | Hapus sudo user |
| `/sudolist` | Lihat daftar sudo |
| `/settings` | Panel kelola API & model AI |
| `/cancel` | Batalkan aksi pending |
| `/r <cmd>` | Jalankan shell command |
| `/ls [path]` | List isi direktori |
| `/cat <file>` | Baca isi file |
| `/ps` | Lihat proses berjalan |
| `/kill <pid>` | Kill proses |
| `/env` | Lihat environment variables |
| `/upload` | Upload file ke server |
| `/alive` | Cek status & uptime bot |
| `/ping` | Cek ping bot |

---

## 🔧 Struktur File

```
~/s/sh1/
├── bot.py              # File utama bot
├── bot.sh              # Script runner & installer
├── gemini_apis.json    # Gemini API keys (auto)
├── cf_apis.json        # Cloudflare API (auto)
├── gpt_apis.json       # GPT API keys (auto)
├── config.json         # Konfigurasi model (auto)
├── sudo.json           # Sudo users (auto)
└── bot.log             # Log file (auto)
```

---

## 📝 Catatan Penting

- Bot merespons command dengan prefix `/`
- Di grup, semua member bisa pakai command user
- Owner ID wajib diset via environment variable `OWNER_ID`
- **Auto-rotate API**: jika satu key limit/error, otomatis pindah ke key berikutnya
- Semua file JSON dibuat otomatis saat pertama kali dijalankan
- Jangan upload file `*.json` ke GitHub karena berisi API key

---

## 🆘 Troubleshooting

**Bot tidak merespons:**
```bash
tail -f ~/s/sh1/bot.log
```

**AI error / semua key limit:**
- Buka `/settings` di Telegram → Cek Semua API
- Tambah key baru lewat panel Settings

**Download gagal:**
```bash
pip install -U yt-dlp
```

**Restart bot:**
```bash
# Via Telegram
/restart

# Via terminal
./bot.sh restart
```

---

*Erlandi Server Bot v9.4 — Built with Pyrogram*
