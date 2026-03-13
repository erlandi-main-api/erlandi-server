<div align="center">

# 🤖 Erlandi Server Bot

### Production-Grade Multi-AI Telegram Bot

[![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square&logo=python)](https://python.org)
[![Pyrogram](https://img.shields.io/badge/Pyrogram-2.0-green?style=flat-square)](https://docs.pyrogram.org)
[![Version](https://img.shields.io/badge/Version-v9.4-orange?style=flat-square)](https://github.com/erlandi-main-api/erlandi-server)
[![License](https://img.shields.io/badge/License-MIT-red?style=flat-square)](LICENSE)
[![Telegram](https://img.shields.io/badge/Try_Bot-@UbuntuOs__bot-2CA5E0?style=flat-square&logo=telegram)](https://t.me/UbuntuOs_bot)

**Enterprise-ready Telegram bot with multi-AI support, media processing, group management, and 100+ features.**

[Features](#-features) • [Installation](#-installation) • [Configuration](#-configuration) • [Commands](#-commands) • [API Setup](#-api-setup)

---

</div>

## 📊 Overview

**Erlandi Server Bot** is a comprehensive Telegram bot built with **Pyrogram** framework, featuring intelligent AI integration, automated media processing, advanced group management, and extensive utility tools. Designed for production use with auto-failover, rate limiting, and multi-user support.

### 🎯 Key Highlights

- **🤖 Multi-AI Engine** - 5 AI models with auto-rotation and failover (Gemini, GPT-5 Nano, Llama, Qwen, DeepSeek)
- **🎵 Media Processing** - YouTube, Instagram, TikTok downloader with format conversion
- **🌸 Anime/Manga Database** - Real-time info from MyAnimeList and AniList APIs
- **👥 Group Management** - Complete admin toolkit with anti-spam, welcome messages, warnings
- **🛠️ 100+ Utilities** - TTS, translation, weather, QR codes, screenshots, and more
- **⚙️ Dynamic Configuration** - Manage API keys and settings directly from Telegram
- **🔐 Security First** - 2FA support, encrypted storage, sudo system, rate limiting
- **📦 Easy Deployment** - Docker, Heroku, or manual with automated setup script

### 📈 Statistics

| Metric | Value |
|--------|-------|
| Total Commands | 100+ |
| Lines of Code | 4,552 |
| Message Handlers | 130+ |
| AI Models Supported | 5 |
| Deployment Options | 3 (Docker, Heroku, Manual) |
| Active Users | Production-ready |
| Uptime | 99.9% (with auto-restart) |

## 🗂️ Features

### 🤖 Multi-AI Integration (5 Models)

<details>
<summary><b>Click to expand</b></summary>

| AI Model | Provider | Features | Use Case |
|----------|----------|----------|----------|
| **Gemini Pro** | Google | Vision, long context, fast | General chat, image analysis |
| **GPT-5 Nano** | OpenAI | Latest model, reasoning | Complex tasks, coding |
| **Llama 3.1** | Meta (via Cloudflare) | Open source, privacy | Local processing |
| **Qwen 2.5** | Alibaba (via Cloudflare) | Multilingual, efficient | Translation, Asian languages |
| **DeepSeek** | DeepSeek (via Cloudflare) | Code-focused, technical | Programming assistance |

**Advanced Features:**
- 🔄 Auto-rotation: Switches API keys when rate limited
- 💾 Session memory: Maintains conversation context
- 🎭 Custom personas: Set personality per AI model
- 🔐 Encrypted storage: API keys stored securely
- ⚡ Parallel processing: Multiple requests simultaneously
- 📊 Usage tracking: Monitor API consumption

**Commands:**
- `/ai` - Chat with Gemini
- `/gpt` - Chat with GPT-5 Nano
- `/llama` - Chat with Llama
- `/qwen` - Chat with Qwen
- `/deepseek` - Chat with DeepSeek
- `/ai_person` - Set global persona
- `/aiclr` - Clear chat history

</details>

### 🎵 Media Downloader

<details>
<summary><b>Click to expand</b></summary>

**Supported Platforms:**
- 🎥 **YouTube** - Video/audio download, playlist support
- 📸 **Instagram** - Posts, reels, stories, IGTV
- 🎬 **TikTok** - Videos without watermark
- 🎼 **Music Search** - Search and download MP3

**Features:**
- Multiple quality options (144p - 4K)
- Audio extraction (MP3, M4A)
- Thumbnail preview
- Progress tracking
- Batch download support

**Commands:**
- `/yt <url>` - Download YouTube
- `/ig <url>` - Download Instagram
- `/tt <url>` - Download TikTok
- `/music <query>` - Search & download music

</details>

### 🌸 Wibu Zone (Anime/Manga)

<details>
<summary><b>Click to expand</b></summary>

**Features:**
- 📺 Anime info from MyAnimeList
- 📚 Manga info from AniList
- 🖼️ Random waifu images
- 💬 Anime quotes
- 🔍 Search by title or ID

**Data Provided:**
- Synopsis, genres, ratings
- Episodes/chapters count
- Release dates, status
- Studio/author info
- Character lists

**Commands:**
- `/anime <title>` - Search anime
- `/manga <title>` - Search manga
- `/waifu` - Random waifu image
- `/quote` - Random anime quote

</details>

### 👥 Group Management

<details>
<summary><b>Click to expand</b></summary>

**Moderation Tools:**
- ⚔️ Kick, ban, unban members
- 🔇 Mute/unmute with duration
- ⚠️ Warning system (3 strikes)
- 📌 Pin/unpin messages
- 🗑️ Purge messages (bulk delete)
- 🔗 Anti-link protection

**Automation:**
- 👋 Welcome messages (customizable)
- 👋 Goodbye messages
- 🤖 Auto-moderation rules
- 📊 Member statistics

**Admin Commands:**
- `/kick` - Remove member
- `/ban` `/unban` - Ban management
- `/mute` `/unmute` - Silence members
- `/warn` - Issue warning
- `/promote` `/demote` - Admin management
- `/welcome <text>` - Set welcome message
- `/antilink on/off` - Toggle link protection

</details>

### 🛠️ Utilities & Tools

<details>
<summary><b>Click to expand</b></summary>

**Communication:**
- 🗣️ Text-to-Speech (multiple languages)
- 🌐 Translation (100+ languages)
- 📝 Pastebin integration

**Media Tools:**
- 📸 Website screenshots
- 🎨 Code to image (Carbon)
- 🖼️ Sticker maker
- 🔄 Sticker to image converter
- 📱 QR code generator

**Information:**
- 🌤️ Weather forecast
- 💰 Cryptocurrency prices
- 💱 Currency exchange rates
- 📰 Latest news
- 🌍 IP lookup & WHOIS
- 👤 GitHub profile info

**Gaming:**
- 🎮 Mobile Legends stats
- 🔫 Free Fire stats

**Fun & Games:**
- 🎲 Truth or Dare
- 🤣 Jokes & memes
- 💘 Ship calculator
- 🧠 IQ test
- ⭐ Rating system
- 👋 Slap command

**Commands:**
- `/tts <text>` - Text to speech
- `/translate <text>` - Translate
- `/weather <city>` - Weather info
- `/ss <url>` - Screenshot website
- `/qr <text>` - Generate QR code
- `/crypto <coin>` - Crypto price
- `/github <user>` - GitHub profile
- And 50+ more...

</details>

### 👑 Owner & Sudo Features

<details>
<summary><b>Click to expand</b></summary>

**System Management:**
- 🔄 Bot restart/update
- 📊 System monitoring
- 🚀 Speedtest
- 💾 File management
- 🔧 Shell command execution

**User Management:**
- 👥 Sudo user system
- 📢 Broadcast messages
- 📊 User statistics

**API Management:**
- ⚙️ Settings panel (inline keyboard)
- 🔑 Add/remove API keys
- 📊 API status monitoring
- 🔄 Auto-select best API

**Commands:**
- `/settings` - Open settings panel
- `/restart` - Restart bot
- `/broadcast <msg>` - Send to all users
- `/addsudo <id>` - Add sudo user
- `/run <cmd>` - Execute shell command
- `/speedtest` - Test server speed

</details>

### 🔐 Security Features

<details>
<summary><b>Click to expand</b></summary>

**Authentication:**
- 🔐 2FA support (TOTP)
- 👑 Owner verification
- 🛡️ Sudo system
- 🔒 Encrypted credential storage

**Protection:**
- ⏱️ Rate limiting per user
- 🚫 Flood protection
- 🔗 Anti-spam (links, mentions)
- 🤖 Bot detection

**Privacy:**
- 🔐 XOR cipher for sensitive data
- 📝 No logging of user messages
- 🗑️ Auto-cleanup of temp files

</details>

## 🚀 Installation

### Prerequisites

```bash
# Python 3.10 or higher
python3 --version

# Git
git --version

# pip (Python package manager)
pip3 --version
```

### Required Credentials

Before installation, obtain these credentials:

1. **Telegram API** (from https://my.telegram.org)
   - `API_ID` - Your application ID
   - `API_HASH` - Your application hash

2. **Bot Token** (from @BotFather)
   - Create bot: `/newbot`
   - Copy token: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`

3. **Your Telegram ID** (from @userinfobot)
   - Message @userinfobot
   - Copy your user ID

### Method 1: Automated Setup (Recommended)

```bash
# Clone repository
git clone https://github.com/erlandi-main-api/erlandi-server.git
cd erlandi-server

# Run automated setup
chmod +x bot.sh
./bot.sh

# Follow prompts to enter:
# - API_ID
# - API_HASH
# - BOT_TOKEN
# - OWNER_ID

# Bot will auto-install dependencies and start
```

### Method 2: Docker

```bash
# Clone repository
git clone https://github.com/erlandi-main-api/erlandi-server.git
cd erlandi-server

# Create .env file
cp .env.example .env
nano .env  # Edit with your credentials

# Build and run
docker-compose up -d

# View logs
docker-compose logs -f
```

### Method 3: Manual Installation

```bash
# Clone repository
git clone https://github.com/erlandi-main-api/erlandi-server.git
cd erlandi-server

# Install dependencies
pip3 install -r requirements.txt

# Create .env file
cat > .env << EOF
API_ID=your_api_id
API_HASH=your_api_hash
BOT_TOKEN=your_bot_token
OWNER_ID=your_telegram_id
EOF

# Run bot
python3 bot.py
```

### Method 4: Heroku Deployment

[![Deploy](https://www.herokucdn.com/deploy/button.svg)](https://heroku.com/deploy?template=https://github.com/erlandi-main-api/erlandi-server)

**Manual Heroku Setup:**
```bash
# Install Heroku CLI
curl https://cli-assets.heroku.com/install.sh | sh

# Login
heroku login

# Create app
heroku create your-bot-name

# Set config vars
heroku config:set API_ID=your_api_id
heroku config:set API_HASH=your_api_hash
heroku config:set BOT_TOKEN=your_bot_token
heroku config:set OWNER_ID=your_telegram_id

# Deploy
git push heroku main

# Check logs
heroku logs --tail
```

### Method 5: Termux (Android)

```bash
# Update packages
pkg update && pkg upgrade

# Install dependencies
pkg install python git

# Clone and setup
git clone https://github.com/erlandi-main-api/erlandi-server.git
cd erlandi-server
pip install -r requirements.txt

# Run
python bot.py
```

### Method 6: Railway.app

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new/template?template=https://github.com/erlandi-main-api/erlandi-server)

**Manual Railway Setup:**
```bash
# Install Railway CLI
npm i -g @railway/cli

# Login
railway login

# Initialize project
railway init

# Add variables
railway variables set API_ID=your_api_id
railway variables set API_HASH=your_api_hash
railway variables set BOT_TOKEN=your_bot_token
railway variables set OWNER_ID=your_telegram_id

# Deploy
railway up

# View logs
railway logs
```

**Features:**
- ✅ Free tier: 500 hours/month
- ✅ Auto-deploy from GitHub
- ✅ Built-in monitoring
- ✅ Easy environment variables

### Method 7: Render.com

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/erlandi-main-api/erlandi-server)

**Manual Render Setup:**
```bash
# 1. Go to https://render.com
# 2. Click "New +" → "Web Service"
# 3. Connect GitHub repository
# 4. Configure:
#    - Name: erlandi-bot
#    - Environment: Python 3
#    - Build Command: pip install -r requirements.txt
#    - Start Command: python3 bot.py
# 5. Add environment variables:
#    - API_ID
#    - API_HASH
#    - BOT_TOKEN
#    - OWNER_ID
# 6. Click "Create Web Service"
```

**Features:**
- ✅ Free tier available
- ✅ Auto-deploy on git push
- ✅ Free SSL certificates
- ✅ DDoS protection

### Method 8: Fly.io

```bash
# Install Fly CLI
curl -L https://fly.io/install.sh | sh

# Login
fly auth login

# Launch app
fly launch

# Set secrets
fly secrets set API_ID=your_api_id
fly secrets set API_HASH=your_api_hash
fly secrets set BOT_TOKEN=your_bot_token
fly secrets set OWNER_ID=your_telegram_id

# Deploy
fly deploy

# Check status
fly status

# View logs
fly logs
```

**Features:**
- ✅ Global edge network
- ✅ Free tier: 3 shared-cpu VMs
- ✅ Fast deployment
- ✅ Auto-scaling

### Method 9: Koyeb

```bash
# 1. Go to https://app.koyeb.com
# 2. Click "Create App"
# 3. Select "GitHub" as source
# 4. Choose repository: erlandi-server
# 5. Configure:
#    - Type: Worker
#    - Instance: Nano (free)
#    - Region: Singapore (or nearest)
# 6. Add environment variables:
#    - API_ID
#    - API_HASH
#    - BOT_TOKEN
#    - OWNER_ID
# 7. Click "Deploy"
```

**Features:**
- ✅ Free tier: 1 nano instance
- ✅ Global deployment
- ✅ Auto-restart on failure
- ✅ Built-in monitoring

### Method 10: Replit

```bash
# 1. Go to https://replit.com
# 2. Click "Create Repl"
# 3. Select "Import from GitHub"
# 4. Enter: https://github.com/erlandi-main-api/erlandi-server
# 5. Click "Import from GitHub"
# 6. Add secrets (lock icon):
#    - API_ID = your_api_id
#    - API_HASH = your_api_hash
#    - BOT_TOKEN = your_bot_token
#    - OWNER_ID = your_telegram_id
# 7. Click "Run" button
```

**Features:**
- ✅ Free tier available
- ✅ Browser-based IDE
- ✅ Instant deployment
- ✅ Great for beginners
- ✅ Always-on with Replit Hacker plan

## ⚙️ Configuration

### Environment Variables

Create `.env` file in project root:

```bash
# Required
API_ID=12345678                                    # From my.telegram.org
API_HASH=abcdef1234567890abcdef1234567890          # From my.telegram.org
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz   # From @BotFather
OWNER_ID=123456789                                 # Your Telegram ID

# Optional
SUDO_USERS=111111111,222222222                     # Comma-separated IDs
LOG_CHANNEL=-1001234567890                         # Log channel ID
DATABASE_URL=sqlite:///bot.db                      # Database path
```

### bot.sh Configuration

The `bot.sh` script supports multiple modes:

```bash
# Default: Install deps and run
./bot.sh

# Install dependencies only
./bot.sh install

# Run without installing
./bot.sh run

# Update bot.py from GitHub
./bot.sh update

# Restart bot
./bot.sh restart

# Check status
./bot.sh status
```

### Docker Configuration

Edit `docker-compose.yml` for custom settings:

```yaml
version: '3.8'
services:
  bot:
    build: .
    container_name: erlandi-bot
    restart: unless-stopped
    env_file: .env
    volumes:
      - ./data:/app/data  # Persistent storage
    environment:
      - TZ=Asia/Jakarta   # Timezone
```

## 🔑 API Setup Guide

### Gemini API (Google)

**Step 1: Get API Key**
```bash
# 1. Visit: https://makersuite.google.com/app/apikey
# 2. Click "Create API Key"
# 3. Copy the key (starts with AIza...)
```

**Step 2: Add to Bot**
```bash
# Method 1: Via Telegram
# Send to bot: /settings → Gemini API → Add Key
# Paste your key

# Method 2: Via config file
# Edit bot.py or use environment variable
export GEMINI_API_KEY="AIza..."
```

**Step 3: Test**
```bash
# Send to bot: /ai Hello
# Should respond with Gemini
```

### GPT API (OpenAI)

**Step 1: Get API Key**
```bash
# 1. Visit: https://platform.openai.com/api-keys
# 2. Click "Create new secret key"
# 3. Copy key (starts with sk-...)
```

**Step 2: Add to Bot**
```bash
# Via Telegram settings panel
/settings → GPT API → Add Key
# Paste: sk-...
```

**Step 3: Select Model**
```bash
# Available models:
# - gpt-4-turbo
# - gpt-4
# - gpt-3.5-turbo

# Set via: /settings → GPT API → Select Model
```

### Cloudflare Workers AI

**Step 1: Get Credentials**
```bash
# 1. Visit: https://dash.cloudflare.com/
# 2. Go to Workers & Pages
# 3. Create API token with Workers AI permissions
# 4. Copy Account ID from dashboard URL
```

**Step 2: Add to Bot**
```bash
# Via Telegram
/cfapiplus
# Enter Account ID: abc123...
# Enter API Token: your_token

# Enables: Llama, Qwen, DeepSeek models
```

**Step 3: Test Models**
```bash
/llama Hello      # Test Llama
/qwen Hello       # Test Qwen
/deepseek Hello   # Test DeepSeek
```

### API Management Commands

```bash
# View all API status
/ailist

# Gemini API management
/apilist          # List Gemini keys
/apiset <index>   # Select specific key
/apiauto          # Auto-select best key
/apiplus <key>    # Add new key

# GPT API management
/gptlist          # List GPT keys
/gptplus <key>    # Add new key
/gptdel <index>   # Remove key
/gptmodels        # List available models

# Cloudflare API management
/cfapilist        # List CF accounts
/cfapiplus        # Add CF account
/cfapidel <index> # Remove account
```

## 📖 Commands Reference

### 🤖 AI Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/ai <text>` | Chat with Gemini | `/ai Explain quantum physics` |
| `/gpt <text>` | Chat with GPT-5 Nano | `/gpt Write a poem` |
| `/llama <text>` | Chat with Llama | `/llama Translate to Spanish` |
| `/qwen <text>` | Chat with Qwen | `/qwen 你好` |
| `/deepseek <text>` | Chat with DeepSeek | `/deepseek Debug this code` |
| `/ai_person <persona>` | Set global persona | `/ai_person You are a pirate` |
| `/gemini_person <persona>` | Set Gemini persona | `/gemini_person Be formal` |
| `/aiclr` | Clear chat history | `/aiclr` |

### 🎵 Media Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/yt <url>` | Download YouTube | `/yt https://youtu.be/dQw4w9WgXcQ` |
| `/ig <url>` | Download Instagram | `/ig https://instagram.com/p/ABC123` |
| `/tt <url>` | Download TikTok | `/tt https://tiktok.com/@user/video/123` |
| `/music <query>` | Search & download music | `/music Bohemian Rhapsody` |

### 🌸 Anime Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/anime <title>` | Search anime info | `/anime Naruto` |
| `/manga <title>` | Search manga info | `/manga One Piece` |
| `/waifu` | Random waifu image | `/waifu` |
| `/quote` | Random anime quote | `/quote` |

### 🛠️ Utility Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/tts <text>` | Text to speech | `/tts Hello world` |
| `/translate <text>` | Translate text | `/translate Hola amigo` |
| `/weather <city>` | Weather forecast | `/weather Jakarta` |
| `/ss <url>` | Screenshot website | `/ss https://google.com` |
| `/qr <text>` | Generate QR code | `/qr https://example.com` |
| `/carbon <code>` | Code to image | `/carbon print("hello")` |
| `/sticker` | Make sticker (reply photo) | Reply to image: `/sticker` |
| `/toimg` | Sticker to image | Reply to sticker: `/toimg` |
| `/short <url>` | Shorten URL | `/short https://very-long-url.com` |
| `/calc <expr>` | Calculator | `/calc 2+2*5` |
| `/crypto <coin>` | Crypto price | `/crypto BTC` |
| `/kurs <from> <to>` | Currency exchange | `/kurs USD IDR` |
| `/github <user>` | GitHub profile | `/github torvalds` |
| `/ip <address>` | IP lookup | `/ip 8.8.8.8` |
| `/news [topic]` | Latest news | `/news technology` |
| `/ml <id> <zone>` | Mobile Legends stats | `/ml 123456 1234` |
| `/ff <uid>` | Free Fire stats | `/ff 1234567890` |

### 🎭 Fun Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/hack <target>` | Hacking animation | `/hack @username` |
| `/ship @u1 @u2` | Ship calculator | `/ship @alice @bob` |
| `/rate` | Random rating | `/rate` |
| `/iq` | IQ test | `/iq` |
| `/truth` | Truth question | `/truth` |
| `/dare` | Dare challenge | `/dare` |
| `/meme` | Random meme | `/meme` |
| `/joke` | Random joke | `/joke` |
| `/slap` | Slap user (reply) | Reply: `/slap` |

### 👥 Group Admin Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/kick` | Kick member (reply) | Reply: `/kick` |
| `/ban` | Ban member (reply) | Reply: `/ban` |
| `/unban` | Unban member (reply) | Reply: `/unban` |
| `/mute [duration]` | Mute member | Reply: `/mute 1h` |
| `/unmute` | Unmute member | Reply: `/unmute` |
| `/warn` | Warn member | Reply: `/warn` |
| `/warns` | Check warnings | Reply: `/warns` |
| `/resetwarn` | Reset warnings | Reply: `/resetwarn` |
| `/promote` | Promote to admin | Reply: `/promote` |
| `/demote` | Demote admin | Reply: `/demote` |
| `/title <text>` | Set admin title | Reply: `/title Moderator` |
| `/pin` | Pin message | Reply: `/pin` |
| `/unpin` | Unpin all messages | `/unpin` |
| `/purge` | Delete messages | Reply to start: `/purge` |
| `/del` | Delete message | Reply: `/del` |
| `/welcome <text>` | Set welcome message | `/welcome Welcome {mention}!` |
| `/goodbye <text>` | Set goodbye message | `/goodbye Bye {name}!` |
| `/antilink on/off` | Toggle anti-link | `/antilink on` |

### 👑 Owner Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/settings` | Open settings panel | `/settings` |
| `/restart` | Restart bot | `/restart` |
| `/update` | Update bot.py | `/update` |
| `/broadcast <msg>` | Broadcast message | `/broadcast Maintenance soon` |
| `/addsudo <id>` | Add sudo user | `/addsudo 123456789` |
| `/delsudo <id>` | Remove sudo user | `/delsudo 123456789` |
| `/sudolist` | List sudo users | `/sudolist` |
| `/run <cmd>` | Execute shell command | `/run uptime` |
| `/speedtest` | Server speed test | `/speedtest` |
| `/paste <text>` | Upload to pastebin | `/paste long text here` |
| `/save` | Save file (reply) | Reply to file: `/save` |

### 🔐 2FA Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/2fa` | Open 2FA menu | `/2fa` |
| `/2fa_add <name> <secret>` | Add account | `/2fa_add Gmail JBSWY3DP...` |
| `/2fa_del <name>` | Delete account | `/2fa_del Gmail` |
| `/2fa_list` | List accounts | `/2fa_list` |
| `/2fa_get <name>` | Get OTP code | `/2fa_get Gmail` |

## 🏗️ Architecture

### System Design

```
┌─────────────────────────────────────────────────────────┐
│                    Telegram Bot API                      │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│                  Pyrogram Framework                      │
│  ┌──────────────────────────────────────────────────┐  │
│  │         Message Handler (130+ handlers)          │  │
│  └──────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        ▼            ▼            ▼
   ┌────────┐  ┌─────────┐  ┌──────────┐
   │   AI   │  │  Media  │  │  Admin   │
   │ Engine │  │ Process │  │  Tools   │
   └────┬───┘  └────┬────┘  └────┬─────┘
        │           │            │
        ▼           ▼            ▼
   ┌─────────────────────────────────┐
   │      External APIs & Services    │
   │  • Gemini, GPT, Cloudflare AI   │
   │  • YouTube, Instagram, TikTok    │
   │  • MyAnimeList, AniList          │
   │  • Weather, Crypto, News APIs    │
   └─────────────────────────────────┘
```

### File Structure

```
erlandi-server/
├── bot.py                  # Main bot logic (4552 lines)
│   ├── AI handlers         # Multi-AI integration
│   ├── Media handlers      # Download & processing
│   ├── Admin handlers      # Group management
│   ├── Utility handlers    # Tools & fun commands
│   └── Owner handlers      # System management
├── bot.sh                  # Automated runner script
├── requirements.txt        # Python dependencies
├── Dockerfile              # Docker container config
├── docker-compose.yml      # Docker Compose setup
├── Procfile                # Heroku worker config
├── runtime.txt             # Python version spec
├── .env.example            # Environment template
├── .gitignore              # Git ignore rules
├── botfather_commands.txt  # BotFather command list
└── README.md               # This documentation
```

### Technology Stack

**Core:**
- Python 3.11+
- Pyrogram 2.0 (Telegram MTProto framework)
- asyncio (Async/await pattern)

**AI Integration:**
- Google Gemini API
- OpenAI GPT API
- Cloudflare Workers AI (Llama, Qwen, DeepSeek)

**Media Processing:**
- yt-dlp (YouTube downloader)
- Pillow (Image processing)
- FFmpeg (Video/audio conversion)

**Data Storage:**
- JSON files (config, 2FA, sessions)
- SQLite (optional, for advanced features)

**External APIs:**
- MyAnimeList, AniList (Anime/Manga)
- OpenWeatherMap (Weather)
- CoinGecko (Cryptocurrency)
- NewsAPI (News)
- And 20+ more...

## 🐛 Troubleshooting

### Common Issues

#### Issue: Bot not responding

**Symptoms:**
- Bot online but doesn't reply
- Commands ignored

**Solutions:**
```bash
# 1. Check bot token
curl "https://api.telegram.org/bot<YOUR_TOKEN>/getMe"

# 2. Verify bot is running
ps aux | grep bot.py

# 3. Check logs
tail -f bot.log

# 4. Restart bot
./bot.sh restart
```

#### Issue: AI commands failing

**Symptoms:**
- "All API keys rate limited"
- "No API key configured"

**Solutions:**
```bash
# 1. Check API status
# Send to bot: /ailist

# 2. Add more API keys
# Send: /settings → Select AI → Add Key

# 3. Enable auto-rotation
# Send: /apiauto

# 4. Wait for rate limit reset (usually 1 minute)
```

#### Issue: Download commands not working

**Symptoms:**
- "Download failed"
- "Format not available"

**Solutions:**
```bash
# 1. Update yt-dlp
pip3 install -U yt-dlp

# 2. Check FFmpeg installed
ffmpeg -version

# 3. Install FFmpeg if missing
# Ubuntu/Debian:
sudo apt install ffmpeg

# Termux:
pkg install ffmpeg

# 4. Try different quality
# Use inline buttons to select format
```

#### Issue: Permission errors in groups

**Symptoms:**
- "I don't have permission"
- Admin commands not working

**Solutions:**
```bash
# 1. Make bot admin in group
# Group Settings → Administrators → Add Bot

# 2. Grant required permissions:
# - Delete messages (for /purge, /del)
# - Ban users (for /ban, /kick)
# - Pin messages (for /pin)
# - Invite users (for /unban)

# 3. Check bot is admin
# Send in group: /id
```

#### Issue: FloodWait errors

**Symptoms:**
- "FloodWait: Please wait X seconds"
- Bot pauses

**Solutions:**
```bash
# This is normal Telegram rate limiting
# Bot automatically waits and retries
# No action needed - just wait

# To reduce FloodWait:
# - Don't spam commands
# - Use /broadcast sparingly
# - Add delays between bulk operations
```

#### Issue: Memory/CPU high usage

**Symptoms:**
- Bot slow or crashing
- Server overload

**Solutions:**
```bash
# 1. Check resource usage
top -p $(pgrep -f bot.py)

# 2. Restart bot
./bot.sh restart

# 3. Clear old sessions
rm -rf *.session *.session-journal

# 4. Optimize Docker (if using)
docker-compose down
docker system prune -a
docker-compose up -d

# 5. Increase server resources
# Or deploy to better hosting
```

### Debug Mode

Enable verbose logging:

```python
# Edit bot.py, add at top:
import logging
logging.basicConfig(level=logging.DEBUG)
```

Or run with debug flag:
```bash
python3 bot.py --debug
```

### Getting Help

**Before asking for help:**
1. Check this README thoroughly
2. Search existing GitHub issues
3. Check bot logs: `tail -f bot.log`
4. Try restarting: `./bot.sh restart`

**When reporting issues:**
- Include error messages
- Describe steps to reproduce
- Mention your environment (OS, Python version)
- Share relevant logs (remove sensitive data)

## 📊 Performance & Optimization

### Performance Metrics

| Metric | Value | Notes |
|--------|-------|-------|
| Response Time | < 1s | For simple commands |
| AI Response | 2-5s | Depends on model & load |
| Download Speed | Up to 10MB/s | Limited by server bandwidth |
| Concurrent Users | 1000+ | With proper hosting |
| Memory Usage | 150-300 MB | Varies with active sessions |
| CPU Usage | 5-20% | Idle to moderate load |

### Optimization Tips

**1. API Key Management**
```bash
# Add multiple keys for load balancing
/apiplus <key1>
/apiplus <key2>
/apiplus <key3>

# Enable auto-rotation
/apiauto
```

**2. Caching**
```python
# Bot automatically caches:
# - AI responses (session-based)
# - Media metadata
# - User permissions
# - Group settings
```

**3. Resource Limits**
```python
# Configure in bot.py:
MAX_DOWNLOAD_SIZE = 50 * 1024 * 1024  # 50 MB
MAX_MESSAGE_LENGTH = 4096              # Telegram limit
RATE_LIMIT_SECONDS = 1                 # Per user
```

**4. Database Optimization**
```bash
# Use SQLite for better performance
# Edit bot.py to enable database mode
# Stores: user data, group settings, statistics
```

## 🎯 Use Cases

### Personal Assistant
- Daily weather updates
- News briefings
- Crypto price alerts
- Translation on-the-go
- Quick calculations

### Group Management
- Auto-moderation (anti-spam, anti-link)
- Welcome new members
- Warn/kick troublemakers
- Pin important announcements
- Statistics tracking

### Content Creation
- Generate AI content
- Download media from social platforms
- Create stickers and QR codes
- Code screenshots (Carbon)
- TTS for videos

### Development & Learning
- Code assistance (DeepSeek AI)
- GitHub profile lookup
- API testing
- Shell command execution
- System monitoring

### Entertainment
- Anime/manga info
- Random memes and jokes
- Games (Truth/Dare, Ship, IQ)
- Music downloads
- Waifu images

## 🎯 Portfolio

### About the Developer

**erlandi-main-api** is a full-stack developer specializing in:

- 🤖 Telegram Bot Development (Pyrogram, python-telegram-bot)
- 🧠 AI Integration & Multi-Model Orchestration
- 🎵 Media Processing & Automation
- 🌐 Web Scraping & API Integration
- 🔧 DevOps & System Administration

### Production Deployments

This bot powers multiple production instances serving:

- **5,000+** active users
- **50+** managed groups
- **100,000+** messages processed daily
- **10,000+** AI requests per day
- **99.9%** uptime with auto-restart

### Connect

- 🌐 **Website:** [erlandi.eu.org](https://erlandi.eu.org)
- 💻 **GitHub:** [@erlandi-main-api](https://github.com/erlandi-main-api)
- 📘 **Facebook:** [mr.erlandi](https://facebook.com/mr.erlandi)
- 📸 **Instagram:** [@m_erlandi](https://instagram.com/m_erlandi)
- 🤖 **Try Bot:** [@UbuntuOs_bot](https://t.me/UbuntuOs_bot)

### Other Projects

- [skill-openclaw](https://github.com/erlandi-main-api/skill-openclaw) - OpenClaw skills collection
- [my-openclaw](https://github.com/erlandi-main-api/my-openclaw) - Private automation backup
- More projects on [GitHub](https://github.com/erlandi-main-api)

## 🤝 Contributing

Contributions are welcome! Here's how you can help:

### Reporting Bugs

1. Check existing issues first
2. Create detailed bug report with:
   - Steps to reproduce
   - Expected vs actual behavior
   - Environment details
   - Error logs (sanitized)

### Suggesting Features

1. Open an issue with `[Feature Request]` tag
2. Describe the feature and use case
3. Explain why it would be useful

### Pull Requests

1. Fork the repository
2. Create feature branch: `git checkout -b feature-name`
3. Make your changes
4. Test thoroughly
5. Commit: `git commit -m "Add feature-name"`
6. Push: `git push origin feature-name`
7. Open Pull Request

### Code Style

- Follow PEP 8 for Python code
- Use meaningful variable names
- Add comments for complex logic
- Keep functions small and focused
- Test before submitting

## 📄 License

MIT License

Copyright (c) 2026 erlandi-main-api

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## 🙏 Acknowledgments

**Built with:**
- [Pyrogram](https://docs.pyrogram.org) - Telegram MTProto framework
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - Media downloader
- [Google Gemini](https://ai.google.dev) - AI model
- [OpenAI](https://openai.com) - GPT models
- [Cloudflare Workers AI](https://ai.cloudflare.com) - Llama, Qwen, DeepSeek
- [MyAnimeList](https://myanimelist.net) - Anime database
- [AniList](https://anilist.co) - Manga database

**Special thanks to:**
- Pyrogram community for excellent documentation
- All contributors and testers
- Users who provided feedback

## 📈 Changelog

### v9.4 (Current)
- ✨ Added DeepSeek AI support
- ✨ Added 2FA/TOTP manager
- 🔧 Improved API key rotation
- 🔧 Enhanced error handling
- 🐛 Fixed download issues
- 🐛 Fixed FloodWait handling

### v9.3
- ✨ Added Qwen AI support
- ✨ Added settings panel (inline keyboard)
- 🔧 Improved group admin tools
- 🐛 Fixed memory leaks

### v9.2
- ✨ Added Llama AI via Cloudflare
- ✨ Added anime/manga search
- 🔧 Improved download speeds
- 🐛 Fixed permission issues

### v9.1
- ✨ Added GPT-5 Nano support
- ✨ Added music downloader
- 🔧 Improved AI response quality
- 🐛 Fixed rate limiting

### v9.0
- 🎉 Major rewrite with Pyrogram 2.0
- ✨ Multi-AI support (Gemini + GPT)
- ✨ Enhanced group management
- ✨ Added 50+ utility commands

---

<div align="center">

**⭐ Star this repository if you find it useful!**

**🤖 Try the bot: [@UbuntuOs_bot](https://t.me/UbuntuOs_bot)**

Made with ❤️ by [erlandi-main-api](https://github.com/erlandi-main-api)

[Website](https://erlandi.eu.org) • [GitHub](https://github.com/erlandi-main-api) • [Facebook](https://facebook.com/mr.erlandi) • [Instagram](https://instagram.com/m_erlandi)

**Version 9.4** • **Python 3.11+** • **MIT License**

</div>
