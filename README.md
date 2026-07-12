<div align="center">

# 🤖 Erlandi Server Bot

### Production-Grade Multi-AI Telegram Bot

[![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square&logo=python)](https://python.org)
[![Pyrogram](https://img.shields.io/badge/Pyrogram-2.0-green?style=flat-square)](https://docs.pyrogram.org)
[![Version](https://img.shields.io/badge/Version-v9.5-orange?style=flat-square)](https://github.com/erlandi-main-api/erlandi-server)
[![License](https://img.shields.io/badge/License-MIT-red?style=flat-square)](LICENSE)
[![Telegram](https://img.shields.io/badge/Try_Bot-@UbuntuOs__bot-2CA5E0?style=flat-square&logo=telegram)](https://t.me/UbuntuOs_bot)

**Enterprise-ready Telegram bot with multi-AI support, image/video generation, media processing, group management, and 200+ features.**

[Features](#-features) • [Installation](#-installation) • [Configuration](#-configuration) • [Commands](#-commands) • [API Setup](#-api-setup)

---

</div>

## 📊 Overview

**Erlandi Server Bot** is a comprehensive Telegram bot built with **Pyrogram** framework, featuring intelligent multi-AI integration, AI image & video generation, automated media processing, advanced group management, and extensive utility tools. Designed for production use with auto-failover, rate limiting, and multi-user support.

### 🎯 Key Highlights

- **🤖 Multi-AI Engine** - 8+ AI models with auto-rotation and failover (Gemini, GPT, Claude, Llama, Qwen, DeepSeek, GPT-X, Claude-X)
- **🎨 AI Image & Video Generation** - Banana AI, Stability AI SDXL, Gemini image gen, video generation
- **🎵 Media Processing** - YouTube, Instagram, TikTok downloader with format conversion
- **🌸 Anime/Manga Database** - Real-time info from MyAnimeList and AniList APIs
- **👥 Group Management** - Complete admin toolkit with anti-spam, welcome messages, warnings, flood control
- **🛠️ 200+ Commands** - TTS, translation, weather, QR codes, screenshots, temp mail, word chain, and more
- **⚙️ Dynamic Configuration** - Manage API keys and settings directly from Telegram
- **🔐 Security First** - 2FA/TOTP manager, encrypted storage, sudo system, rate limiting
- **📦 Easy Deployment** - Docker, Railway, Render, Fly.io, Koyeb, Replit, or manual with automated setup script

### 📈 Statistics

| Metric | Value |
|--------|-------|
| Total Commands | 200+ |
| Lines of Code | 10,700+ |
| Message Handlers | 227+ |
| AI Models Supported | 8+ |
| Deployment Options | 8 (Docker, Railway, Render, Fly.io, Koyeb, Replit, Heroku, Manual) |
| Active Users | Production-ready |
| Uptime | 99.9% (with auto-restart) |

## 🗂️ Features

### 🤖 Multi-AI Integration (8+ Models)

<details>
<summary><b>Click to expand</b></summary>

| AI Model | Provider | Commands | Use Case |
|----------|----------|----------|----------|
| **Gemini 2.5 Flash** | Google | `/ai`, `/ai2`, `/flash` | General chat, vision, long context |
| **GPT** | OpenAI | `/gpt` | Complex tasks, reasoning |
| **GPT-X / Vibe** | OpenAI (custom endpoint) | `/gptx`, `/vibe` | Custom endpoint, configurable model |
| **Claude** | Anthropic | `/claude`, `/cl` | Code, analysis, writing |
| **Claude-X** | Anthropic (custom endpoint) | `/claudex`, `/cx` | Custom endpoint, configurable model |
| **Llama 3.3 70B** | Meta via Cloudflare | `/llama` | Open source, privacy |
| **Qwen 2.5** | Alibaba via Cloudflare | `/qwen` | Multilingual, Asian languages |
| **DeepSeek** | DeepSeek via Cloudflare | `/deepseek` | Code-focused, technical |

**Advanced Features:**
- 🔄 Auto-rotation: Switches API keys when rate limited
- 💾 Session memory: Maintains conversation context per user
- 🎭 Custom personas: Set personality per AI model
- 🔐 Encrypted storage: API keys stored securely
- ⚡ Parallel processing: Multiple requests simultaneously
- 📊 Usage tracking: Monitor API consumption

**Commands:**
- `/ai <text>` — Chat with Gemini 2.5 Flash
- `/gpt <text>` — Chat with GPT
- `/claude <text>` — Chat with Claude
- `/claudex <text>` — Chat with Claude-X (custom endpoint)
- `/gptx <text>` — Chat with GPT-X (custom endpoint)
- `/llama <text>` — Chat with Llama
- `/qwen <text>` — Chat with Qwen
- `/deepseek <text>` — Chat with DeepSeek
- `/ai_person <persona>` — Set global persona
- `/aiclr` — Clear chat history
- `/ailist` — List all AI model status

</details>

### 🛠️ Claude Dev Tools

<details>
<summary><b>Click to expand</b></summary>

Specialized Claude-powered tools for developers — run, debug, generate, and analyze code directly from Telegram.

| Command | Description |
|---------|-------------|
| `/clauderun` | Run & explain code output |
| `/claudefix` | Fix bugs in code |
| `/claudegen` | Generate code from description |
| `/clauderefactor` | Refactor/clean up code |
| `/claudeexplain` | Explain code in detail |
| `/claudeconvert` | Convert code between languages |
| `/claudetest` | Generate unit tests |
| `/claudedoc` | Generate documentation |
| `/claudeoptimize` | Optimize code performance |
| `/claudesql` | Generate/fix SQL queries |
| `/clauderegex` | Generate regex patterns |
| `/claudeapi` | Generate API integration code |

All commands support reply-to-code or inline input.

</details>

### 🎨 AI Image & Video Generation

<details>
<summary><b>Click to expand</b></summary>

**Image Generation:**

| Provider | Command | Description |
|----------|---------|-------------|
| Banana AI | `/banana <prompt>` | Fast AI image generation |
| Banana (img2img) | `/bananaedit <prompt>` | Edit existing image with AI |
| Stability AI SDXL | `/stability <prompt>` | High-quality SDXL generation |
| Stability (img2img) | `/stability2img` | Image-to-image transformation |
| Stability Inpaint | `/stabilityinpaint` | AI inpainting on images |
| Gemini Imagine | `/imagine <prompt>` | Google Gemini image generation |
| Gemini HD | `/genhd <prompt>` | High-definition Gemini images |
| Gemini img+text | `/ai2img <prompt>` | Generate with text overlay |

**Video Generation:**
- `/genvid <prompt>` — AI video generation from text prompt

**Settings & Info:**
- `/imgset` — Configure image generation settings
- `/imginfo` — View current image generation config
- `/bananaset` — Configure Banana AI settings
- `/bananainfo` — View Banana AI config
- `/stabilityinpaint` — Advanced inpainting with mask

</details>

### 🎵 Media Downloader

<details>
<summary><b>Click to expand</b></summary>

**Supported Platforms:**
- 🎥 **YouTube** — Video/audio download, playlist support
- 📸 **Instagram** — Posts, reels, stories, IGTV
- 🎬 **TikTok** — Videos without watermark
- 🎼 **Music Search** — Search and download MP3

**Features:**
- Multiple quality options (144p - 4K)
- Audio extraction (MP3, M4A)
- Thumbnail preview
- Progress tracking

**Commands:**
- `/yt <url>` — Download YouTube
- `/ig <url>` — Download Instagram
- `/tt <url>` — Download TikTok
- `/music <query>` — Search & download music

</details>

### 🌸 Wibu Zone (Anime/Manga)

<details>
<summary><b>Click to expand</b></summary>

**Features:**
- 📺 Anime info from MyAnimeList & AniList
- 📚 Manga info with chapters & status
- 🖼️ Random waifu, neko, kitsune images
- 💬 Anime quotes
- 📅 Airing schedule & current season
- 🏆 Top anime rankings
- 👤 Anime character search

**Commands:**
- `/anime <title>` — Search anime info
- `/manga <title>` — Search manga info
- `/char <name>` — Search anime character
- `/jadwal` — Airing schedule today
- `/season` — Ongoing this season
- `/topanime` — Top anime rankings
- `/aniquote` — Random anime quote
- `/waifu` — Random waifu image
- `/neko` — Random neko image
- `/kitsune` — Random kitsune image

**Adult Content (18+):**
- `/lewd` — Lewd anime image
- `/hentai` — Random hentai
- `/hentailist` — List hentai categories
- `/gifhentai` — Hentai GIF
- `/r34 <query>` — Rule34 search
- `/doujin <query>` — Doujin/nhentai search

</details>

### 👥 Group Management

<details>
<summary><b>Click to expand</b></summary>

**Moderation Tools:**
- ⚔️ Kick, ban, unban members
- 🔇 Mute/unmute with duration support (`/mute 1h`, `/tmute 30m`)
- ⏱️ Temporary ban (`/tban 1d`)
- ⚠️ Warning system with configurable limit & action
- 📌 Pin/unpin messages
- 🗑️ Purge messages (bulk delete)
- 🔗 Anti-link protection
- 🌊 Anti-flood with auto-action
- 🚫 Blacklist words/phrases

**Automation:**
- 👋 Customizable welcome & goodbye messages
- 📝 Auto-filters (keyword → auto-reply)
- 💾 Notes system (save & retrieve with keywords)
- 🔒 Chat locks (lock media, stickers, links, etc.)

**Admin Commands:**
- `/kick` `/ban` `/unban` — Member management
- `/mute` `/unmute` `/tmute` — Silence members
- `/tban <duration>` — Temporary ban
- `/warn` `/warns` `/resetwarn` — Warning system
- `/setwarnlimit` `/warnmode` — Configure warn behavior
- `/promote` `/demote` — Admin management
- `/title <text>` — Set admin title
- `/pin` `/unpin` — Message pinning
- `/purge` `/del` — Message deletion
- `/slowmode <seconds>` — Set slow mode
- `/welcome <text>` — Set welcome message
- `/goodbye <text>` — Set goodbye message
- `/antilink on/off` — Toggle link protection
- `/setflood <limit>` — Set flood limit
- `/addblacklist` `/unblacklist` `/blacklistmode` — Blacklist management
- `/lock` `/unlock` `/locks` — Chat lock system
- `/rules` `/setrules` — Group rules
- `/save` `/get` `/notes` `/clear` — Notes system
- `/filter` `/filters` `/stop` — Auto-filter system

</details>

### 🛠️ Utilities & Tools

<details>
<summary><b>Click to expand</b></summary>

**Communication:**
- 🗣️ Text-to-Speech (`/tts`)
- 🌐 Translation — 100+ languages (`/translate`)
- 📝 Pastebin integration (`/paste`)
- 🔤 Base64 decode (`/decode`)

**Media Tools:**
- 📸 Website screenshots (`/ss`)
- 🎨 Code to image — Carbon style (`/carbon`)
- 🖼️ Sticker maker (`/sticker`)
- 📱 QR code generator (`/qr`)

**Information:**
- 🌤️ Weather forecast (`/weather`)
- 💰 Cryptocurrency prices (`/crypto`)
- 💱 Currency exchange rates (`/kurs`)
- 📰 Latest news (`/news`)
- 🌍 IP lookup & WHOIS (`/ip`, `/whois`)
- 🔎 DNS lookup (`/dns`)
- 👤 GitHub profile & repo info (`/github`, `/ghrepo`)
- 📧 Email validation (`/emailcheck`)
- 👤 Username OSINT (`/username`)

**Misc Tools:**
- 🔗 URL shortener (`/short`)
- 🔓 URL bypass/unshorten (`/bypass`)
- 📧 Temporary email (`/tempmail`)
- 🧮 Calculator (`/calc`)
- 🌐 Network ping (`/netping`)
- ⚡ Speed test (`/speedtest`)
- 🗺️ Maps lookup (`/map`)
- 📖 Wikipedia search (`/wiki`)
- 🤖 AFK mode (`/afk`)

</details>

### 🎭 Fun & Games

<details>
<summary><b>Click to expand</b></summary>

**Fun Commands:**
- 💻 Hacking animation (`/hack`)
- 👋 Slap user (`/slap`)
- 💘 Ship calculator (`/ship`)
- ⭐ Rate anything (`/rate`)
- 🧠 IQ test (`/iq`)
- 🎲 Truth or Dare (`/truth`, `/dare`)
- 🎯 Dice roll (`/dadu`, `/roll`)
- 😂 Random joke (`/joke`)
- 🤣 Random meme (`/meme`)
- 💬 Quote (`/quote`)

**Word Chain Game:**
- `/sambungkata` — Start word chain game in group
- `/sambungkata stop` — End the game
- Auto-validates Indonesian words, tracks score

</details>

### 👑 Owner & Sudo Features

<details>
<summary><b>Click to expand</b></summary>

**System Management:**
- 🔄 Bot restart/update
- 📊 System monitoring
- 🚀 Speed test
- 💾 File management (upload/download)
- 🔧 Shell command execution
- ⏱️ Cron job management
- 📦 Process management (ps, kill)
- 🌍 Environment variable viewer

**User Management:**
- 👥 Sudo user system
- 📢 Broadcast messages
- 🔑 Dynamic token management

**API Management:**
- ⚙️ Settings panel (inline keyboard)
- 🔑 Add/remove/rotate API keys (Gemini, GPT, Claude, Cloudflare)
- 📊 API status monitoring
- 🔄 Auto-select best API

**Commands:**
- `/restart` — Restart bot
- `/update` — Update bot from repo
- `/broadcast <msg>` — Send to all users
- `/addsudo <id>` `/delsudo` `/sudolist` — Sudo management
- `/run <cmd>` — Execute shell command
- `/ls`, `/cd`, `/cat` — File navigation
- `/dl <url>` — Download file
- `/upload` — Upload file (reply)
- `/ps` — List processes
- `/kill <pid>` — Kill process
- `/env` — View environment variables
- `/cron` — Manage cron jobs
- `/cancel` — Cancel running job
- `/speedtest` — Server speed test
- `/addtoken` — Add dynamic token
- `/setsave` — Configure auto-save

</details>

### 🔐 Security Features

<details>
<summary><b>Click to expand</b></summary>

**Authentication:**
- 🔐 2FA/TOTP manager — Store & generate OTP codes
- 👑 Owner verification
- 🛡️ Sudo system
- 🔒 XOR cipher for 2FA secrets storage

**Protection:**
- ⏱️ Rate limiting per user
- 🚫 Flood protection with auto-mute
- 🔗 Anti-spam (links, mentions)
- 📋 Blacklist system

**2FA Commands:**
- `/2fa` — Open 2FA interactive menu
- `/2fa <secret>` — Quick TOTP generate
- Add, delete, list, get OTP codes for multiple accounts per user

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
   - `API_ID` — Your application ID
   - `API_HASH` — Your application hash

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
cp .env.example .env
nano .env  # Fill in your credentials

# Run bot
python3 bot.py
```

### Method 4: Railway.app

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new/template?template=https://github.com/erlandi-main-api/erlandi-server)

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
railway variables set OWNER_IDS=your_telegram_id

# Deploy
railway up
```

### Method 5: Render.com

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/erlandi-main-api/erlandi-server)

```
1. Go to https://render.com → New + → Web Service
2. Connect GitHub repository
3. Configure:
   - Environment: Python 3
   - Build Command: pip install -r requirements.txt
   - Start Command: python3 bot.py
4. Add environment variables: API_ID, API_HASH, BOT_TOKEN, OWNER_IDS
5. Click "Create Web Service"
```

### Method 6: Fly.io

```bash
# Install Fly CLI
curl -L https://fly.io/install.sh | sh

fly auth login
fly launch

fly secrets set API_ID=your_api_id
fly secrets set API_HASH=your_api_hash
fly secrets set BOT_TOKEN=your_bot_token
fly secrets set OWNER_IDS=your_telegram_id

fly deploy
fly logs
```

### Method 7: Koyeb

```
1. Go to https://app.koyeb.com → Create App
2. Select GitHub as source, choose erlandi-server
3. Configure: Type: Worker, Instance: Nano
4. Add env vars: API_ID, API_HASH, BOT_TOKEN, OWNER_IDS
5. Click Deploy
```

### Method 8: Termux (Android)

```bash
pkg update && pkg upgrade
pkg install python git ffmpeg

git clone https://github.com/erlandi-main-api/erlandi-server.git
cd erlandi-server

chmod +x bot.sh
./bot.sh
```

## ⚙️ Configuration

### Environment Variables

Create `.env` file in project root:

```bash
# Required
API_ID=12345678                                    # From my.telegram.org
API_HASH=abcdef1234567890abcdef1234567890          # From my.telegram.org
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz   # From @BotFather
OWNER_IDS=123456789                                # Your Telegram ID

# Optional
SHELL_BIN=/bin/sh
CMD_TIMEOUT=30
```

### bot.sh Configuration

```bash
./bot.sh          # Install deps and run
./bot.sh install  # Install dependencies only
./bot.sh run      # Run without installing
./bot.sh update   # Update bot.py from GitHub
./bot.sh restart  # Restart bot
./bot.sh stop     # Stop bot
./bot.sh status   # Check bot status
./bot.sh config   # Update token/API/owner
./bot.sh logs     # View live logs
```

## 🔑 API Setup Guide

### Gemini API (Google)

```bash
# 1. Get key at: https://aistudio.google.com/apikey
# 2. Add to bot:
/apiplus <your_api_key>

# Manage keys:
/apilist          # List all Gemini keys
/apiset <index>   # Select specific key
/apiauto          # Auto-select best key
```

### GPT API (OpenAI)

```bash
# 1. Get key at: https://platform.openai.com/api-keys
# 2. Add to bot:
/gptplus <sk-...>

# Manage:
/gptlist          # List keys
/gptdel <index>   # Remove key
/gptmodels        # List models
/gptcheck         # Check key validity
```

### Claude API (Anthropic)

```bash
# 1. Get key at: https://console.anthropic.com/
# 2. Add to bot:
/claudeplus <sk-ant-...>

# Manage:
/claudelist       # List keys
/claudedel <idx>  # Remove key
/claudecheck      # Check key validity
/claudemodels     # List models (via /claudexmodel)
```

### Cloudflare Workers AI

```bash
# 1. Visit: https://dash.cloudflare.com/ → Workers & Pages → API Tokens
# 2. Add to bot:
/cfapiplus
# Enter Account ID and API Token

# Enables: Llama, Qwen, DeepSeek
# Manage:
/cfapilist        # List CF accounts
/cfapidel <idx>   # Remove account
```

### API Management Commands

```bash
/ailist           # View all AI status
/apilist          # Gemini key list
/gptlist          # GPT key list
/claudelist       # Claude key list
/cfapilist        # Cloudflare list
```

## 📖 Commands Reference

### 🤖 AI Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/ai <text>` | Chat with Gemini 2.5 Flash | `/ai Explain quantum physics` |
| `/ai2 <text>` | Gemini Flash (lightweight) | `/ai2 Quick question` |
| `/gpt <text>` | Chat with GPT | `/gpt Write a poem` |
| `/gptx <text>` | GPT-X custom endpoint | `/gptx Debug this` |
| `/claude <text>` | Chat with Claude | `/claude Review this code` |
| `/claudex <text>` | Claude-X custom endpoint | `/cx Analyze this` |
| `/llama <text>` | Chat with Llama | `/llama Translate to Spanish` |
| `/qwen <text>` | Chat with Qwen | `/qwen 你好` |
| `/deepseek <text>` | Chat with DeepSeek | `/deepseek Debug this code` |
| `/ai_person <persona>` | Set global AI persona | `/ai_person Be a pirate` |
| `/aiclr` | Clear AI chat history | `/aiclr` |
| `/ailist` | All AI model status | `/ailist` |

### 🛠️ Claude Dev Tools

| Command | Description |
|---------|-------------|
| `/clauderun` | Run & explain code |
| `/claudefix` | Fix bugs in code |
| `/claudegen <desc>` | Generate code from description |
| `/clauderefactor` | Refactor code |
| `/claudeexplain` | Explain code |
| `/claudeconvert <lang>` | Convert code to another language |
| `/claudetest` | Generate unit tests |
| `/claudedoc` | Generate documentation |
| `/claudeoptimize` | Optimize code |
| `/claudesql` | Generate/fix SQL |
| `/clauderegex <desc>` | Generate regex |
| `/claudeapi <desc>` | Generate API integration |

### 🎨 Image & Video Generation

| Command | Description | Example |
|---------|-------------|---------|
| `/imagine <prompt>` | Gemini image generation | `/imagine sunset over mountains` |
| `/banana <prompt>` | Banana AI image | `/banana anime girl` |
| `/bananaedit <prompt>` | Edit image with AI (reply) | Reply image: `/bananaedit add wings` |
| `/stability <prompt>` | Stability AI SDXL | `/stability realistic portrait` |
| `/stability2img <prompt>` | Stability img2img (reply) | Reply image: `/stability2img` |
| `/stabilityinpaint` | AI inpainting (reply) | Reply image: `/stabilityinpaint` |
| `/genhd <prompt>` | Gemini HD image | `/genhd photorealistic cat` |
| `/ai2img <prompt>` | Gemini image + text | `/ai2img neon city` |
| `/genvid <prompt>` | AI video generation | `/genvid flying dragon` |
| `/carbon <code>` | Code to image | `/carbon print("hello")` |

### 🎵 Media Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/yt <url>` | Download YouTube | `/yt https://youtu.be/...` |
| `/ig <url>` | Download Instagram | `/ig https://instagram.com/p/...` |
| `/tt <url>` | Download TikTok | `/tt https://tiktok.com/...` |
| `/music <query>` | Search & download music | `/music Bohemian Rhapsody` |

### 🌸 Anime Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/anime <title>` | Search anime info | `/anime Naruto` |
| `/manga <title>` | Search manga info | `/manga One Piece` |
| `/char <name>` | Anime character info | `/char Luffy` |
| `/jadwal` | Airing schedule | `/jadwal` |
| `/season` | Current season anime | `/season` |
| `/topanime` | Top anime rankings | `/topanime` |
| `/aniquote` | Random anime quote | `/aniquote` |
| `/waifu` | Random waifu image | `/waifu` |
| `/neko` | Random neko image | `/neko` |
| `/r34 <query>` | Rule34 search | `/r34 ...` |
| `/doujin <query>` | Nhentai search | `/doujin ...` |

### 🛠️ Utility Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/tts <text>` | Text to speech | `/tts Hello world` |
| `/translate <text>` | Translate text | `/tr Hola amigo` |
| `/weather <city>` | Weather forecast | `/weather Jakarta` |
| `/ss <url>` | Screenshot website | `/ss https://google.com` |
| `/qr <text>` | Generate QR code | `/qr https://example.com` |
| `/short <url>` | Shorten URL | `/short https://very-long-url.com` |
| `/bypass <url>` | Bypass short URL | `/bypass https://bit.ly/...` |
| `/tempmail` | Generate temp email | `/tempmail` |
| `/calc <expr>` | Calculator | `/calc 2+2*5` |
| `/crypto <coin>` | Crypto price | `/crypto BTC` |
| `/kurs <from> <to>` | Currency exchange | `/kurs USD IDR` |
| `/convert <amount> <from> <to>` | Convert currency | `/convert 100 USD IDR` |
| `/github <user>` | GitHub profile | `/github torvalds` |
| `/ghrepo <keyword>` | Search GitHub repos | `/ghrepo python scraper` |
| `/ip <address>` | IP lookup | `/ip 8.8.8.8` |
| `/whois <domain>` | WHOIS lookup | `/whois google.com` |
| `/dns <domain>` | DNS lookup | `/dns google.com` |
| `/news [topic]` | Latest news | `/news technology` |
| `/wiki <query>` | Wikipedia search | `/wiki python language` |
| `/map <place>` | Maps lookup | `/map Jakarta` |
| `/emailcheck <email>` | Validate email | `/emailcheck test@gmail.com` |
| `/username <user>` | Username OSINT | `/username johndoe` |
| `/paste <text>` | Upload to pastebin | `/paste long text here` |
| `/speedtest` | Speed test | `/speedtest` |
| `/netping <host>` | Network ping | `/netping 8.8.8.8` |
| `/afk [reason]` | Set AFK status | `/afk studying` |

### 🎭 Fun Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/hack <target>` | Hacking animation | `/hack @username` |
| `/ship @u1 @u2` | Ship calculator | `/ship @alice @bob` |
| `/rate` | Random rating | `/rate` |
| `/iq` | IQ test | `/iq` |
| `/truth` | Truth question | `/truth` |
| `/dare` | Dare challenge | `/dare` |
| `/dadu` | Dice roll | `/dadu` |
| `/meme` | Random meme | `/meme` |
| `/joke` | Random joke | `/joke` |
| `/slap` | Slap user (reply) | Reply: `/slap` |
| `/sambungkata` | Start word chain game | `/sambungkata` |

### 👥 Group Admin Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/kick` | Kick member | Reply: `/kick` |
| `/ban` `/unban` | Ban management | Reply: `/ban` |
| `/mute [duration]` | Mute member | Reply: `/mute 1h` |
| `/tmute <duration>` | Temp mute | Reply: `/tmute 30m` |
| `/tban <duration>` | Temp ban | Reply: `/tban 1d` |
| `/warn` `/warns` `/resetwarn` | Warning system | Reply: `/warn` |
| `/setwarnlimit <n>` | Set warn limit | `/setwarnlimit 3` |
| `/warnmode <action>` | Warn action (mute/ban/kick) | `/warnmode ban` |
| `/promote` `/demote` | Admin management | Reply: `/promote` |
| `/title <text>` | Set admin title | Reply: `/title MOD` |
| `/pin` `/unpin` | Message pinning | Reply: `/pin` |
| `/purge` | Bulk delete messages | Reply to start: `/purge` |
| `/slowmode <sec>` | Set slow mode | `/slowmode 10` |
| `/setflood <n>` | Set flood limit | `/setflood 5` |
| `/welcome <text>` | Set welcome message | `/welcome Hi {mention}!` |
| `/goodbye <text>` | Set goodbye message | `/goodbye Bye {name}!` |
| `/antilink on/off` | Toggle anti-link | `/antilink on` |
| `/addblacklist <word>` | Add blacklist word | `/addblacklist spam` |
| `/lock <type>` | Lock chat content | `/lock links` |
| `/rules` | Show group rules | `/rules` |
| `/setrules <text>` | Set group rules | `/setrules Be nice` |
| `/save <name>` | Save note (reply) | Reply: `/save intro` |
| `/get <name>` | Get saved note | `/get intro` |
| `/notes` | List all notes | `/notes` |
| `/filter <word> <reply>` | Add auto-filter | `/filter hello Hi there!` |
| `/filters` | List all filters | `/filters` |

### 👑 Owner Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/restart` | Restart bot | `/restart` |
| `/update` | Update bot | `/update` |
| `/broadcast <msg>` | Broadcast message | `/broadcast Maintenance soon` |
| `/addsudo <id>` | Add sudo user | `/addsudo 123456789` |
| `/run <cmd>` | Execute shell command | `/run uptime` |
| `/ls [path]` | List directory | `/ls /home` |
| `/cd <path>` | Change directory | `/cd /tmp` |
| `/cat <file>` | Read file | `/cat bot.log` |
| `/dl <url>` | Download file | `/dl https://...` |
| `/upload` | Upload file (reply) | Reply: `/upload` |
| `/ps` | List processes | `/ps` |
| `/kill <pid>` | Kill process | `/kill 1234` |
| `/env [var]` | View env variables | `/env BOT_TOKEN` |
| `/cron` | Manage cron jobs | `/cron` |
| `/speedtest` | Server speed test | `/speedtest` |

### 🔐 2FA Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/2fa` | Open 2FA menu | `/2fa` |
| `/2fa <secret>` | Quick TOTP generate | `/2fa JBSWY3DPEHPK3PXP` |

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
│  │         Message Handler (227+ handlers)          │  │
│  └──────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────┘
                     │
        ┌────────────┼──────────────┬────────────┐
        ▼            ▼              ▼            ▼
   ┌────────┐  ┌─────────┐  ┌──────────┐  ┌──────────┐
   │   AI   │  │  Media  │  │  Image   │  │  Admin   │
   │ Engine │  │ Process │  │   Gen    │  │  Tools   │
   └────┬───┘  └────┬────┘  └────┬─────┘  └────┬─────┘
        │           │            │              │
        └───────────┴────────────┴──────────────┘
                            │
                            ▼
        ┌─────────────────────────────────────────┐
        │         External APIs & Services         │
        │  • Gemini, GPT, Claude, Cloudflare AI   │
        │  • Banana AI, Stability AI SDXL          │
        │  • YouTube, Instagram, TikTok            │
        │  • MyAnimeList, AniList                  │
        │  • Weather, Crypto, News APIs            │
        └─────────────────────────────────────────┘
```

### File Structure

```
erlandi-server/
├── bot.py                  # Main bot logic (10,700+ lines, 227+ handlers)
│   ├── AI handlers         # Multi-AI integration (8+ models)
│   ├── Image gen handlers  # Banana, Stability AI, Gemini image
│   ├── Media handlers      # Download & processing
│   ├── Admin handlers      # Group management
│   ├── Utility handlers    # Tools & fun commands
│   └── Owner handlers      # System management
├── bot.sh                  # Automated runner script
├── start_bot.sh            # Quick start script
├── prompt.txt              # AI system prompts
├── scanner/                # Scanner modules
├── requirements.txt        # Python dependencies
├── Dockerfile              # Docker container config
├── docker-compose.yml      # Docker Compose setup
├── Procfile                # Heroku worker config
├── runtime.txt             # Python version spec
├── .env.example            # Environment template
└── README.md               # This documentation
```

### Technology Stack

**Core:**
- Python 3.11+
- Pyrogram 2.0 (Telegram MTProto framework)
- asyncio (Async/await pattern)

**AI Integration:**
- Google Gemini 2.5 Flash API
- OpenAI GPT API
- Anthropic Claude API
- Cloudflare Workers AI (Llama, Qwen, DeepSeek)

**Image Generation:**
- Banana AI API
- Stability AI SDXL API
- Google Gemini Imagen

**Media Processing:**
- yt-dlp (YouTube downloader)
- Pillow (Image processing)
- FFmpeg (Video/audio conversion)

**Data Storage:**
- JSON files (config, 2FA, sessions)
- Environment variables (.env)

**External APIs:**
- MyAnimeList, AniList (Anime/Manga)
- OpenWeatherMap (Weather)
- CoinGecko (Cryptocurrency)
- NewsAPI (News)
- And 20+ more...

## 🐛 Troubleshooting

### Common Issues

#### Bot not responding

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

#### AI commands failing

```bash
# 1. Check API status
# Send to bot: /ailist

# 2. Add more API keys
/apiplus <gemini_key>
/gptplus <openai_key>
/claudeplus <anthropic_key>

# 3. Enable auto-rotation
/apiauto
```

#### Download commands not working

```bash
# Update yt-dlp
pip3 install -U yt-dlp

# Check FFmpeg
ffmpeg -version

# Install FFmpeg (Termux)
pkg install ffmpeg
```

#### Permission errors in groups

```
1. Make bot admin in group
2. Grant: Delete messages, Ban users, Pin messages, Invite users
3. Test: Send /id in group
```

#### FloodWait errors

```
Normal Telegram rate limiting — bot automatically waits and retries.
To reduce: don't spam commands, use /broadcast sparingly.
```

## 📊 Performance

| Metric | Value |
|--------|-------|
| Response Time | < 1s (simple commands) |
| AI Response | 2-8s (depends on model) |
| Image Gen | 5-30s (depends on provider) |
| Download Speed | Up to 10MB/s |
| Memory Usage | 200-400 MB |
| CPU Usage | 5-25% (moderate load) |

## 📈 Changelog

### v9.5 (Current)
- ✨ Added Claude AI integration (`/claude`, `/claudex`)
- ✨ Added 10+ Claude Dev Tools (run, fix, gen, refactor, explain, convert, test, doc, optimize, sql, regex, api)
- ✨ Added Banana AI image generation with img2img support
- ✨ Added Stability AI SDXL image generation + img2img + inpainting
- ✨ Added AI video generation (`/genvid`)
- ✨ Added HD image generation (`/genhd`)
- ✨ Added Temporary Email (`/tempmail`)
- ✨ Added Word Chain Game (`/sambungkata`)
- ✨ Added Scanner module directory
- ✨ Added GPT-X / Vibe custom endpoint mode
- 🔧 Improved API key rotation across all AI providers
- 🔧 Enhanced group management with flood control
- 🔧 Updated Gemini model to 2.5 Flash
- 🐛 Fixed various download issues
- 🐛 Fixed FloodWait handling

### v9.4
- ✨ Added DeepSeek AI support
- ✨ Added 2FA/TOTP manager
- 🔧 Improved API key rotation
- 🐛 Fixed download issues

### v9.3
- ✨ Added Qwen AI support
- ✨ Added settings panel (inline keyboard)
- 🔧 Improved group admin tools

### v9.2
- ✨ Added Llama AI via Cloudflare
- ✨ Added anime/manga search

### v9.0
- 🎉 Major rewrite with Pyrogram 2.0
- ✨ Multi-AI support
- ✨ Enhanced group management
- ✨ Added 50+ utility commands

---

<div align="center">

**⭐ Star this repository if you find it useful!**

**🤖 Try the bot: [@UbuntuOs_bot](https://t.me/UbuntuOs_bot)**

Made with ❤️ by [erlandi-main-api](https://github.com/erlandi-main-api)

[Website](https://erlandi.eu.org) • [GitHub](https://github.com/erlandi-main-api) • [Facebook](https://facebook.com/mr.erlandi) • [Instagram](https://instagram.com/m_erlandi)

**Version 9.5** • **Python 3.11+** • **MIT License**

</div>
