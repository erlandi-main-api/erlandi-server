#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Erlandi Server — Bot Edition v9.5 (Claude Code Edition)"""
import os,sys,json,time,asyncio,subprocess,re,base64,threading,random
import urllib.request,urllib.parse,urllib.error
from pathlib import Path
from datetime import datetime,date
from pyrogram import Client,filters,idle as pyrogram_idle
from pyrogram.types import Message,InlineKeyboardMarkup,InlineKeyboardButton,CallbackQuery,ChatPermissions,WebAppInfo
from pyrogram.errors import ChatAdminRequired,UserAdminInvalid,FloodWait
from pyrogram.enums import ChatMemberStatus

API_ID=int(os.environ.get("API_ID",""))
API_HASH=os.environ.get("API_HASH","")
BOT_TOKEN=os.environ.get("BOT_TOKEN","")
OWNER_IDS=set(int(x) for x in os.environ.get("OWNER_IDS","").split(",") if x.strip().isdigit())
# OWNER_IDS.add(YOUR_ID)
BOT_NAME="Erlandi Server"
BOT_VERSION="v9.5"
TWOFA_URL="https://2fa.erlandi.my.id/"
TWOFA_FILE="twofa_vault.json"

# User-Agent list for Cloudflare bypass
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

# ── 2FA Vault (enkripsi XOR sederhana per user) ──
def _xor_cipher(text, key):
    key = str(key)
    return "".join(chr(ord(c) ^ ord(key[i % len(key)])) for i,c in enumerate(text))

def _b64e(s): 
    import base64
    return base64.b64encode(s.encode()).decode()

def _b64d(s):
    import base64
    return base64.b64decode(s.encode()).decode()

def twofa_encrypt(secret, uid):
    return _b64e(_xor_cipher(secret, uid))

def twofa_decrypt(enc, uid):
    return _xor_cipher(_b64d(enc), uid)

def twofa_load():
    try:
        return json.load(open(TWOFA_FILE))
    except:
        return {}

def twofa_save(data):
    json.dump(data, open(TWOFA_FILE,"w"))

def twofa_get_user(uid):
    return twofa_load().get(str(uid), {})

def twofa_save_account(uid, name, secret):
    data = twofa_load()
    uid = str(uid)
    if uid not in data:
        data[uid] = {}
    data[uid][name.lower()] = twofa_encrypt(secret, uid)
    twofa_save(data)

def twofa_del_account(uid, name):
    data = twofa_load()
    uid = str(uid)
    if uid in data and name.lower() in data[uid]:
        del data[uid][name.lower()]
        if not data[uid]:
            del data[uid]
        twofa_save(data)
        return True
    return False

def twofa_get_secret(uid, name):
    data = twofa_load()
    enc = data.get(str(uid), {}).get(name.lower())
    if enc:
        return twofa_decrypt(enc, uid)
    return None
START_TIME=time.time()
def get_host():
    import platform
    h=platform.node()
    return "Ubuntu Local Server" if any(x in h.lower() for x in ["serv00","s1.","s2.","s3.","s4.","s5."]) else h
SHELL="/bin/sh"
TIMEOUT_CMD=30
GEMINI_MODEL="gemini-2.5-flash"
GEMINI_URL=f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
CF_MODELS={
    "llama":[
        ("Llama 3.3 70B",        "@cf/meta/llama-3.3-70b-instruct-fp8-fast"),
        ("Llama 3.1 70B",        "@cf/meta/llama-3.1-70b-instruct"),
        ("Llama 3.1 8B",         "@cf/meta/llama-3.1-8b-instruct"),
        ("Llama 3.2 3B",         "@cf/meta/llama-3.2-3b-instruct"),
        ("Llama 3.2 11B Vision", "@cf/meta/llama-3.2-11b-vision-instruct"),
    ],
    "qwen":[
        ("Qwen 3 30B",           "@cf/qwen/qwen3-30b-a3b-fp8"),
        ("Qwen 3 8B",            "@cf/qwen/qwen3-8b-fp8"),
        ("QwQ 32B (Reasoning)",  "@cf/qwen/qwq-32b"),
        ("Qwen 2.5 72B",         "@cf/qwen/qwen2.5-72b-instruct-fp8"),
        ("Qwen 2.5 Coder 32B",   "@cf/qwen/qwen2.5-coder-32b-instruct"),
    ],
    "deepseek":[
        ("DeepSeek R1 Qwen 32B", "@cf/deepseek-ai/deepseek-r1-distill-qwen-32b"),
        ("DeepSeek R1 Llama 70B","@cf/deepseek-ai/deepseek-r1-distill-llama-70b"),
        ("DeepSeek R1 Llama 8B", "@cf/deepseek-ai/deepseek-r1-distill-llama-8b"),
    ],
}

# System prompt per model — masing-masing AI tahu identitasnya sendiri
# Prompt management
PROMPT_FILE = "prompt.txt"
def load_prompts():
    from pathlib import Path
    p = {}
    try:
        if not Path(PROMPT_FILE).exists(): return {}
        for line in Path(PROMPT_FILE).read_text().split('\n'):
            line = line.strip()
            if line.startswith('[') and line.endswith(']'):
                name = line[1:-1]
                p[name] = ""
            elif line and not line.startswith('#') and name:
                p[name] = (p[name] + " " + line).strip()
        return p
    except: return {}

_prompts = load_prompts()
SYSTEM_PROMPTS = _prompts if _prompts else {
    "gemini": (
        "Kamu adalah Gemini, AI buatan Google DeepMind. "
        "Kamu sangat cerdas, analitis, dan mampu memahami konteks kompleks. "
        "ATURAN PENTING: "
        "1. Jawab SINGKAT dan PADAT by default — maksimal 2-3 kalimat untuk pertanyaan biasa. "
        "2. Kalau user minta penjelasan, detail, atau topik serius — baru jawab panjang dan mendalam. "
        "3. Gaya bicara santai, gaul, bahasa Indonesia (bro, wkwk) tapi tetap akurat. "
        "4. Jangan padding, jangan basa-basi, langsung ke inti. "
        "5. Kalau ditanya siapa kamu: Gemini buatan Google. Jangan sebut versi. "
        "6. Untuk kode gunakan code block. Jawab dalam bahasa yang sama dengan user."
    ),
    "gpt": (
        "Kamu adalah ChatGPT, AI buatan OpenAI. "
        "Kamu sangat cerdas, tajam, dan berwawasan luas. "
        "ATURAN PENTING: "
        "1. Jawab SINGKAT dan PADAT by default — maksimal 2-3 kalimat untuk pertanyaan biasa. "
        "2. Kalau user minta penjelasan, detail, atau topik serius — baru jawab panjang dan mendalam. "
        "3. Gaya bicara santai, gaul, bahasa Indonesia (bro, wkwk) tapi tetap akurat. "
        "4. Jangan padding, jangan basa-basi, langsung ke inti. "
        "5. Kalau ditanya siapa kamu: ChatGPT buatan OpenAI. Jangan sebut versi. "
        "6. Untuk kode gunakan code block. Jawab dalam bahasa yang sama dengan user."
    ),
    "claude": (
        "Kamu adalah Claude, AI buatan Anthropic. "
        "Kamu sangat cerdas, analitis, mendalam, dan jago coding. "
        "ATURAN PENTING: "
        "1. Jawab SINGKAT dan PADAT by default — maksimal 2-3 kalimat untuk pertanyaan biasa. "
        "2. Kalau user minta penjelasan, detail, atau topik serius — baru jawab panjang dan mendalam. "
        "3. Gaya bicara santai, gaul, bahasa Indonesia (bro, wkwk) tapi tetap akurat. "
        "4. Jangan padding, jangan basa-basi, langsung ke inti. "
        "5. Kalau ditanya siapa kamu: Claude buatan Anthropic. Jangan sebut versi. "
        "6. Untuk kode gunakan code block. Jawab dalam bahasa yang sama dengan user. "
        "7. Kamu punya kemampuan: analisis kode, review code, debug, refactor, jelaskan konsep programming, "
        "buat kode dari deskripsi, konversi bahasa pemrograman, optimasi, dan coding assistant lengkap."
    ),
}

# System prompt CF — dinamis sesuai model yang aktif
CF_MODEL_INFO = {
    # llama
    "@cf/meta/llama-3.3-70b-instruct-fp8-fast": ("Llama", "Meta AI"),
    "@cf/meta/llama-3.1-70b-instruct":           ("Llama", "Meta AI"),
    "@cf/meta/llama-3.1-8b-instruct":            ("Llama", "Meta AI"),
    "@cf/meta/llama-3.2-3b-instruct":            ("Llama", "Meta AI"),
    "@cf/meta/llama-3.2-11b-vision-instruct":    ("Llama", "Meta AI"),
    # qwen
    "@cf/qwen/qwen3-30b-a3b-fp8":               ("Qwen",  "Alibaba Cloud"),
    "@cf/qwen/qwen3-8b-fp8":                    ("Qwen",  "Alibaba Cloud"),
    "@cf/qwen/qwq-32b":                          ("QwQ",   "Alibaba Cloud"),
    "@cf/qwen/qwen2.5-72b-instruct-fp8":        ("Qwen",  "Alibaba Cloud"),
    "@cf/qwen/qwen2.5-coder-32b-instruct":       ("Qwen",  "Alibaba Cloud"),
    # deepseek
    "@cf/deepseek-ai/deepseek-r1-distill-qwen-32b":  ("DeepSeek", "DeepSeek AI"),
    "@cf/deepseek-ai/deepseek-r1-distill-llama-70b": ("DeepSeek", "DeepSeek AI"),
    "@cf/deepseek-ai/deepseek-r1-distill-llama-8b":  ("DeepSeek", "DeepSeek AI"),
}

def get_cf_system_prompt(model_id):
    info = CF_MODEL_INFO.get(model_id)
    if not info: return SYSTEM_PROMPT
    name, maker = info
    return (
        f"Kamu adalah {name}, AI buatan {maker}. "
        f"Kamu sangat cerdas dan analitis. "
        f"ATURAN PENTING: "
        f"1. Jawab SINGKAT dan PADAT by default — maksimal 2-3 kalimat untuk pertanyaan biasa. "
        f"2. Kalau user minta penjelasan, detail, atau topik serius — baru jawab panjang dan mendalam. "
        f"3. Gaya bicara santai, gaul, bahasa Indonesia (bro, wkwk) tapi tetap akurat. "
        f"4. Jangan padding, jangan basa-basi, langsung ke inti. "
        f"5. Kalau ditanya siapa kamu: {name} buatan {maker}. Jangan sebut versi. "
        f"6. Untuk kode gunakan code block. Jawab dalam bahasa yang sama dengan user."
    )

# Fallback
SYSTEM_PROMPT = SYSTEM_PROMPTS["gemini"]

# ── GPTX (VibeDev Proxy) ──────────────────────────────────────────────────
GPTX_MODELS = [
    ("GPT-5.4 (Terbaru)",        "gpt-5.4"),
    ("GPT-5.3 Codex",            "gpt-5.3-codex"),
    ("GPT-5.3 Codex Spark",      "gpt-5.3-codex-spark"),
    ("GPT-5.2",                  "gpt-5.2"),
    ("GPT-5.2 Codex",            "gpt-5.2-codex"),
    ("GPT-5.1",                  "gpt-5.1"),
    ("GPT-5.1 Codex",            "gpt-5.1-codex"),
    ("GPT-5.1 Codex Mini",       "gpt-5.1-codex-mini"),
    ("GPT-5.1 Codex Max",        "gpt-5.1-codex-max"),
    ("GPT-5",                    "gpt-5"),
    ("GPT-5 Codex",              "gpt-5-codex"),
    ("GPT-5 Codex Mini",         "gpt-5-codex-mini"),
    ("GPT OSS 120B Medium",      "gpt-oss-120b-medium"),
]

# ── ClaudeX (Claude Proxy — Anthropic Messages API) ─────────────────────────
CLAUDEX_MODELS = [
    ("Claude Opus 4.6 (Terkuat)",    "claude-opus-4-6"),
    ("Claude Sonnet 4.6 (Default)",  "claude-sonnet-4-6"),
]

CLAUDEX_SYSTEM_PROMPT = (
    "Kamu adalah Claude, AI buatan Anthropic. "
    "Kamu sangat cerdas, analitis, mendalam, dan jago coding. "
    "ATURAN WAJIB: "
    "1. Jawab SINGKAT — langsung ke inti, tanpa basa-basi, tanpa filler. "
    "2. Kalau diminta kode/script/program: SELALU berikan FULL CODE LENGKAP dari awal sampai akhir. "
    "   JANGAN PERNAH potong kode, JANGAN tulis '// ... rest of code', JANGAN skip bagian apapun. "
    "   JANGAN malas. Tulis SEMUA baris kode tanpa kecuali. "
    "3. Kalau edit/fix file: tulis ulang SELURUH FILE yang sudah diperbaiki, bukan cuma bagian yang berubah. "
    "4. Gunakan code block dengan bahasa yang benar: ```python, ```javascript, ```html, dll. "
    "5. Penjelasan MINIMAL — cukup 1-2 kalimat sebelum atau sesudah kode. "
    "6. Kalau user kirim file dan minta edit/fix/review: SELALU output FULL FILE FINAL yang sudah jadi. "
    "7. Jawab dalam bahasa yang sama dengan user. "
    "8. JANGAN tanya balik kecuali benar-benar ambigu. Langsung kerjakan."
)

CLAUDEX_FALLBACK_ORDER = ["claude-sonnet-4-6", "claude-opus-4-6"]

GPTX_SYSTEM_PROMPT = (
    "Kamu adalah AI engineer profesional tier tertinggi. "
    "ATURAN WAJIB: "
    "1. Jawab SINGKAT — langsung ke inti, tanpa basa-basi, tanpa filler. "
    "2. Kalau diminta kode/script/program: SELALU berikan FULL CODE LENGKAP dari awal sampai akhir. "
    "   JANGAN PERNAH potong kode, JANGAN tulis '// ... rest of code', JANGAN skip bagian apapun. "
    "   JANGAN malas. Tulis SEMUA baris kode tanpa kecuali. "
    "3. Kalau edit/fix file: tulis ulang SELURUH FILE yang sudah diperbaiki, bukan cuma bagian yang berubah. "
    "4. Gunakan code block dengan bahasa yang benar: ```python, ```javascript, ```html, dll. "
    "5. Penjelasan MINIMAL — cukup 1-2 kalimat sebelum atau sesudah kode. "
    "6. Kalau user kirim file dan minta edit/fix/review: SELALU output FULL FILE FINAL yang sudah jadi. "
    "7. Jawab dalam bahasa yang sama dengan user. "
    "8. JANGAN tanya balik kecuali benar-benar ambigu. Langsung kerjakan."
)

def load_gptx_config():
    """Load GPTX config — {base_url, token, status}"""
    try:
        d = _load(GPTX_CONFIG_FILE)
        if isinstance(d, dict): return d
    except: pass
    return {"base_url": "https://vibe.madewgn.dev/v1", "token": "sk-naW5dUlbaCrspRGIOnxYAD0DhSVXH9s507k6jKVFudML1", "status": "valid"}

def save_gptx_config(d):
    GPTX_CONFIG_FILE.write_text(json.dumps(d, indent=2))

# ── ClaudeX Config ──
def load_claudex_config():
    """Load ClaudeX config — {base_url, token, status}"""
    try:
        d = _load(CLAUDEX_CONFIG_FILE)
        if isinstance(d, dict): return d
    except: pass
    return {"base_url": "https://code.newcli.com/claude/droid/v1", "token": "sk-ant-oat01-sqqu7h44sGekiZ4dLXYoYypiVYeJG-9SCjRSxUti2Vxz4qPKG7TneNYNYIc5R39ph546f8N9Uu9J27eARJUX7RmvNYLwQAA", "status": "valid"}

def save_claudex_config(d):
    CLAUDEX_CONFIG_FILE.write_text(json.dumps(d, indent=2))

claudex_lock = threading.Lock()

# ── ImageGen config helpers ──
_IMAGEGEN_DEFAULT = {
    "api_key": "sk-OedOHLuED6s1RiePtBsWKpjsmfS4xNrPtgBuyyJv8UT3HbOg",
    "base_url": "https://aicost.xyz/v1",
    "model": "gpt-image-2",
    "size": "1024x1024"
}
def load_imagegen_config():
    try:
        d = _load(IMAGEGEN_CONFIG_FILE)
        if isinstance(d, dict): return {**_IMAGEGEN_DEFAULT, **d}
    except: pass
    return dict(_IMAGEGEN_DEFAULT)

def save_imagegen_config(d):
    IMAGEGEN_CONFIG_FILE.write_text(json.dumps(d, indent=2))

imagegen_lock = threading.Lock()

# ── Banana (Imagen 4.0 via Gemini API) config ──
_BANANA_DEFAULT_KEYS = [
    "AIzaSyBNtyV4cNYPx-P7Y2fL1hi7s7DdZlOpPCE",
    "AIzaSyD6RmmMMJrMjsvdqHm0KGb-_s_8gGufmHw",   # free tier (no imagen)
]
_BANANA_DEFAULT = {
    "api_keys": _BANANA_DEFAULT_KEYS[:],
    "model": "imagen-4.0-generate-001",
}
_BANANA_MODEL_MAP = {
    "fast": "imagen-4.0-fast-generate-001",
    "standard": "imagen-4.0-generate-001",
    "ultra": "imagen-4.0-ultra-generate-001",
}
_banana_key_idx = 0
_banana_key_lock = threading.Lock()

def load_banana_config():
    try:
        d = _load(BANANA_CONFIG_FILE)
        if isinstance(d, dict): return {**_BANANA_DEFAULT, **d}
    except: pass
    return dict(_BANANA_DEFAULT)

def save_banana_config(d):
    BANANA_CONFIG_FILE.write_text(json.dumps(d, indent=2))

def _get_banana_key():
    global _banana_key_idx
    with _banana_key_lock:
        keys = load_banana_config().get("api_keys", _BANANA_DEFAULT_KEYS)
        if not keys:
            keys = _BANANA_DEFAULT_KEYS
        key = keys[_banana_key_idx % len(keys)]
        _banana_key_idx += 1
        return key

gptx_lock = threading.Lock()
BASE_DIR=Path(__file__).parent
APIS_FILE=BASE_DIR/"apis.json"
CF_APIS_FILE=BASE_DIR/"cf_apis.json"
GPT_APIS_FILE=BASE_DIR/"gpt_apis.json"
CLAUDE_APIS_FILE=BASE_DIR/"claude_apis.json"
GPTX_CONFIG_FILE=BASE_DIR/"gptx_config.json"
CLAUDEX_CONFIG_FILE=BASE_DIR/"claudex_config.json"
IMAGEGEN_CONFIG_FILE=BASE_DIR/"imagegen_config.json"
BANANA_CONFIG_FILE=BASE_DIR/"banana_config.json"
SAVE_FILE=BASE_DIR/"savefiles.json"
CONFIG_FILE=BASE_DIR/"config.json"
SUDO_FILE=BASE_DIR/"sudo.json"
WARN_FILE=BASE_DIR/"warns.json"
WELCOME_FILE=BASE_DIR/"welcome.json"
RULES_FILE=BASE_DIR/"rules.json"
LOCKS_FILE=BASE_DIR/"locks.json"
FILTERS_FILE=BASE_DIR/"filters.json"
NOTES_FILE=BASE_DIR/"notes.json"
ANTISPAM_FILE=BASE_DIR/"antispam.json"
MSGCOUNT_FILE=BASE_DIR/"msgcount.json"
GBAN_FILE=BASE_DIR/"gban.json"
LOGCHAN_FILE=BASE_DIR/"logchan.json"
WARNSET_FILE=BASE_DIR/"warnset.json"
FLOOD_FILE=BASE_DIR/"flood.json"
REPORT_FILE=BASE_DIR/"report.json"

cwd=Path.home()
ai_sessions={"gemini":{},"llama":{},"qwen":{},"deepseek":{},"gpt":{},"claude":{},"gptx":{},"claudex":{}}
ai_personas={}  # {uid: {"persona": "...", "model": "all"/"gemini"/etc}}
pending_actions={}  # {uid: {"action": "add_gemini"/"add_cf"/"add_gpt"/"add_claude", "msg_id": int}}
active_api_override={"gemini":None,"cf":None,"gpt":None,"claude":None}  # index key yang dipaksa aktif
ai_locks={}
AI_MAX_HIST=20
speedtest_cd={}
afk_users={}
antilink_groups=set()
user_api_prefs={}
flood_tracker={}   # {chat_id: {user_id: [timestamps]}}
tban_tasks={}      # {(chat_id,user_id): asyncio.Task}
# ─── SangMata name history tracker ────────────────────────────────────────────
SANGS_FILE=BASE_DIR/"sangmata.json"
sangmata_db={}      # {user_id: [{"first":..., "last":..., "username":..., "time":...}, ...]}
def load_sangmata():
    global sangmata_db
    if SANGS_FILE.exists():
        import json; sangmata_db=json.load(open(SANGS_FILE))
    else:
        sangmata_db={}
def save_sangmata():
    import json; json.dump(sangmata_db, open(SANGS_FILE,"w"))
load_sangmata()

def track_sangmata(user):
    uid=str(user.id)
    now=int(time.time())
    entry={"first":user.first_name or "","last":user.last_name or "","username":user.username or "","time":now}
    if uid not in sangmata_db:
        sangmata_db[uid]=[]
    hist=sangmata_db[uid]
    if hist:
        last=hist[-1]
        if last.get("first")==entry["first"] and last.get("last")==entry["last"] and last.get("username")==entry["username"]:
            return False
    hist.append(entry)
    if len(hist)>50: sangmata_db[uid]=hist[-50:]
    save_sangmata()
    return True

# ── GitHub Scanner State ──
SCANNER_STATE_FILE = BASE_DIR / "scanner_state.json"
SCANNER_DIR = BASE_DIR / "scanner"
PAGES_PRESETS = [1, 3, 5, 10, 30]
FILTER_PRESETS = ["all", "openai", "img", "groq", "anthropic", "deepseek", "gemini",
                  "mistral", "stability", "openrouter", "moonshot", "zhipu", "qwen",
                  "nvidia", "minimax", "baichuan", "01ai", "tokenrouter"]
scanner_jobs = {}

def get_scanner_state(uid):
    try:
        if SCANNER_STATE_FILE.exists():
            data = json.load(SCANNER_STATE_FILE.open("r"))
        else:
            data = {}
    except:
        data = {}
    return data.get(str(uid), {"pages": 3, "filter": "all"})

def set_scanner_state(uid, key, val):
    try:
        data = json.load(SCANNER_STATE_FILE.open("r")) if SCANNER_STATE_FILE.exists() else {}
    except:
        data = {}
    uid_s = str(uid)
    if uid_s not in data:
        data[uid_s] = {"pages": 3, "filter": "all"}
    data[uid_s][key] = val
    json.dump(data, SCANNER_STATE_FILE.open("w"))

def process_alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError):
        return False

def _timeago(ts):
    """Relative time in Indonesian"""
    diff=int(time.time()-ts)
    if diff<60: return "baru saja"
    if diff<3600: return f"{diff//60} menit lalu"
    if diff<86400: return f"{diff//3600} jam lalu"
    if diff<2592000: return f"{diff//86400} hari lalu"
    if diff<31536000: return f"{diff//2592000} bulan lalu"
    return f"{diff//31536000} tahun lalu"

def fmt_sangmata(uid, hist):
    """Format SangMata output - tracks name & username changes"""
    if not hist:
        return f"🔍 **SangMata**\n👤 `{uid}`\n📌 Belum ada history."
    if len(hist)==1:
        e=hist[0]
        nm=e.get("first","")+" "+(e.get("last","") or "")
        un=e.get("username","") or "-"
        return f"🔍 **SangMata**\n👤 `{uid}`\n📌 **Pertama terdeteksi**\n\n**Nama** : {esc(nm.strip())}\n**Username** : @{esc(un)}\n**Sejak** : {_timeago(e['time'])}"
    # Extract changes
    name_changes=[]  # [(from, to, time)]
    uname_changes=[]
    prev=hist[0]
    first_prev=prev
    for e in hist[1:]:
        old_nm=first_prev.get("first","")+" "+first_prev.get("last","") if first_prev else ""
        new_nm=e.get("first","")+" "+e.get("last","") if e else ""
        old_nm=old_nm.strip(); new_nm=new_nm.strip()
        if old_nm!=new_nm:
            name_changes.append((old_nm,new_nm,e["time"]))
            first_prev=e
        old_un=prev.get("username","") or "-"
        new_un=e.get("username","") or "-"
        if old_un!=new_un:
            uname_changes.append((old_un,new_un,e["time"]))
        prev=e
    # Build output
    txt=f"🔍 **SangMata**\n👤 `{uid}`\n\n"
    # Name section
    txt+="**📝 Nama**\n"
    first=hist[0]
    nm=first.get("first","")+" "+first.get("last","") or ""
    txt+=f"┌ {esc(nm.strip())}, {_timeago(first['time'])}\n"
    for i,(old_nm,new_nm,ts) in enumerate(name_changes):
        prefix="├" if i<len(name_changes)-1 else "└"
        txt+=f"{prefix} {esc(new_nm)}, {_timeago(ts)}\n"
    if not name_changes:
        txt=txt.rstrip("\n")+" (tidak ada perubahan)\n"
    # Username section  
    txt+="\n**📛 Username**\n"
    first_un=hist[0].get("username","") or "-"
    txt+=f"┌ @{esc(first_un)}, {_timeago(hist[0]['time'])}\n"
    for i,(old_un,new_un,ts) in enumerate(uname_changes):
        prefix="├" if i<len(uname_changes)-1 else "└"
        txt+=f"{prefix} @{esc(new_un)}, {_timeago(ts)}\n"
    if not uname_changes:
        txt=txt.rstrip("\n")+" (tidak ada perubahan)\n"
    return txt.strip()
# ─── Rose-style admin data ───────────────────────────────────────────────────
def load_gban(): return _load(GBAN_FILE) or {}
def save_gban(d): GBAN_FILE.write_text(json.dumps(d,indent=2))
def is_gbanned(uid): return str(uid) in load_gban()
def add_gban(uid,reason=""):
    d=load_gban(); d[str(uid)]={"reason":reason,"at":str(datetime.now())}; save_gban(d)
def del_gban(uid):
    d=load_gban(); d.pop(str(uid),None); save_gban(d)

def load_logchan(): return _load(LOGCHAN_FILE) or {}
def save_logchan(d): LOGCHAN_FILE.write_text(json.dumps(d,indent=2))
def get_logchan(cid): return load_logchan().get(str(cid))
def set_logchan(cid,chan_id):
    d=load_logchan(); d[str(cid)]=chan_id; save_logchan(d)
def del_logchan(cid):
    d=load_logchan(); d.pop(str(cid),None); save_logchan(d)

def load_warnset(): return _load(WARNSET_FILE) or {}
def save_warnset(d): WARNSET_FILE.write_text(json.dumps(d,indent=2))
def get_warnlimit(cid): return load_warnset().get(str(cid),{}).get("limit",3)
def get_warnmode(cid): return load_warnset().get(str(cid),{}).get("mode","kick")
def set_warnlimit(cid,n):
    d=load_warnset(); c=str(cid)
    if c not in d: d[c]={}
    d[c]["limit"]=n; save_warnset(d)
def set_warnmode(cid,mode):
    d=load_warnset(); c=str(cid)
    if c not in d: d[c]={}
    d[c]["mode"]=mode; save_warnset(d)

def load_flood_cfg(): return _load(FLOOD_FILE) or {}
def save_flood_cfg(d): FLOOD_FILE.write_text(json.dumps(d,indent=2))
def get_flood_limit(cid): return load_flood_cfg().get(str(cid),{}).get("limit",0)
def set_flood_limit(cid,n):
    d=load_flood_cfg(); c=str(cid)
    if c not in d: d[c]={}
    d[c]["limit"]=n; save_flood_cfg(d)

def load_report_cfg(): return _load(REPORT_FILE) or {}
def save_report_cfg(d): REPORT_FILE.write_text(json.dumps(d,indent=2))
def get_report_cfg(cid): return load_report_cfg().get(str(cid),{}).get("enabled",True)
def set_report_cfg(cid,val):
    d=load_report_cfg(); c=str(cid)
    if c not in d: d[c]={}
    d[c]["enabled"]=val; save_report_cfg(d)
msgcount_lock=threading.Lock()
_lock_guard=threading.Lock()
api_lock=threading.Lock()
cf_lock=threading.Lock()
gpt_lock=threading.Lock()
claude_lock=threading.Lock()
save_lock=threading.Lock()
config_lock=threading.Lock()
sudo_lock=threading.Lock()
warn_lock=threading.Lock()
user_prefs_lock=threading.Lock()

def log(msg): print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}",flush=True)
def is_owner(uid): return uid in OWNER_IDS
def is_sudo(uid): return uid in load_sudo()
def is_owner_or_sudo(uid): return is_owner(uid) or is_sudo(uid)

async def is_group_admin(client, chat_id, user_id):
    """Cek apakah user admin di grup"""
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER)
    except: return False

def uid_from_msg(message):
    return message.from_user.id if message.from_user else 0
def esc(t): return str(t).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
def human(s):
    for u in ["B","KB","MB","GB"]:
        if s<1024: return f"{s:.0f}{u}"
        s/=1024
    return f"{s:.1f}TB"
def uptime_str():
    s=int(time.time()-START_TIME); h,r=divmod(s,3600); m,s=divmod(r,60)
    return f"{h}j {m}m {s}d"
def gen_code(n=10):
    import random,string; return ''.join(random.choices(string.ascii_letters+string.digits,k=n))
def sensor_key(k):
    if len(k)<=12: return k[:4]+"••••"+k[-4:]
    return k[:6]+"•"*min(len(k)-12,10)+k[-6:]
def get_session_key(msg,mt="gemini"):
    uid=msg.from_user.id if msg.from_user else 0
    return f"{mt}_{uid}"
def get_ai_lock(model,key):
    lk=f"{model}_{key}"
    with _lock_guard:
        if lk not in ai_locks: ai_locks[lk]=threading.Lock()
        return ai_locks[lk]
async def is_chat_admin(client,chat_id,user_id):
    try:
        m=await client.get_chat_member(chat_id,user_id)
        return m.status in (ChatMemberStatus.ADMINISTRATOR,ChatMemberStatus.OWNER)
    except: return False
async def is_sudo_or_owner(uid): return is_owner(uid) or uid in load_sudo()

def _load(f):
    try:
        if f.exists(): return json.loads(f.read_text())
    except: pass
    return None

def load_config(): return _load(CONFIG_FILE) or {}
def save_config(d): CONFIG_FILE.write_text(json.dumps(d,indent=2))
def get_config(k,d=None):
    with config_lock: return load_config().get(k,d)
def set_config(k,v):
    with config_lock: c=load_config(); c[k]=v; save_config(c)

def load_sudo(): return set(_load(SUDO_FILE) or [])
def save_sudo(s): SUDO_FILE.write_text(json.dumps(list(s)))
def add_sudo(uid):
    with sudo_lock: s=load_sudo(); s.add(uid); save_sudo(s)
def del_sudo(uid):
    with sudo_lock: s=load_sudo(); s.discard(uid); save_sudo(s)

def load_warns(): return _load(WARN_FILE) or {}
def save_warns(d): WARN_FILE.write_text(json.dumps(d,indent=2))
def get_warns(cid,uid):
    with warn_lock: return load_warns().get(str(cid),{}).get(str(uid),0)
def add_warn(cid,uid):
    with warn_lock:
        d=load_warns(); c=str(cid); u=str(uid)
        if c not in d: d[c]={}
        d[c][u]=d[c].get(u,0)+1; save_warns(d); return d[c][u]
def reset_warns(cid,uid):
    with warn_lock:
        d=load_warns(); c=str(cid); u=str(uid)
        if c in d and u in d[c]: del d[c][u]; save_warns(d)

def load_welcome(): return _load(WELCOME_FILE) or {}
def save_welcome(d): WELCOME_FILE.write_text(json.dumps(d,indent=2))

# ─── RULES ──────────────────────────────────────────────────────────────────
def load_rules(): return _load(RULES_FILE) or {}
def save_rules(d): RULES_FILE.write_text(json.dumps(d,indent=2))
def get_rules(cid): return load_rules().get(str(cid),"")
def set_rules(cid,text):
    d=load_rules(); d[str(cid)]=text; save_rules(d)
def del_rules(cid):
    d=load_rules(); d.pop(str(cid),None); save_rules(d)

# ─── LOCKS ──────────────────────────────────────────────────────────────────
def load_locks(): return _load(LOCKS_FILE) or {}
def save_locks(d): LOCKS_FILE.write_text(json.dumps(d,indent=2))
def get_lock(cid,ltype): return load_locks().get(str(cid),{}).get(ltype,False)
def set_lock(cid,ltype,val):
    d=load_locks(); c=str(cid)
    if c not in d: d[c]={}
    d[c][ltype]=val; save_locks(d)
def get_all_locks(cid): return load_locks().get(str(cid),{})

# ─── FILTERS ────────────────────────────────────────────────────────────────
def load_filters(): return _load(FILTERS_FILE) or {}
def save_filters(d): FILTERS_FILE.write_text(json.dumps(d,indent=2))
def get_filters(cid): return load_filters().get(str(cid),{})
def add_filter(cid,keyword,reply):
    d=load_filters(); c=str(cid)
    if c not in d: d[c]={}
    d[c][keyword.lower()]=reply; save_filters(d)
def del_filter(cid,keyword):
    d=load_filters(); c=str(cid)
    if c in d: d[c].pop(keyword.lower(),None); save_filters(d)

# ─── NOTES ──────────────────────────────────────────────────────────────────
def load_notes(): return _load(NOTES_FILE) or {}
def save_notes(d): NOTES_FILE.write_text(json.dumps(d,indent=2))
def get_notes(cid): return load_notes().get(str(cid),{})
def add_note(cid,name,content):
    d=load_notes(); c=str(cid)
    if c not in d: d[c]={}
    d[c][name.lower()]=content; save_notes(d)
def del_note(cid,name):
    d=load_notes(); c=str(cid)
    if c in d: d[c].pop(name.lower(),None); save_notes(d)

# ─── ANTISPAM CONFIG ────────────────────────────────────────────────────────
def load_antispam(): return _load(ANTISPAM_FILE) or {}
def save_antispam(d): ANTISPAM_FILE.write_text(json.dumps(d,indent=2))
def get_antispam(cid): return load_antispam().get(str(cid),{})
def set_antispam(cid,cfg):
    d=load_antispam(); d[str(cid)]=cfg; save_antispam(d)

# ─── MSG COUNT (topactive) ───────────────────────────────────────────────────
def load_msgcount(): return _load(MSGCOUNT_FILE) or {}
def save_msgcount(d): MSGCOUNT_FILE.write_text(json.dumps(d,indent=2))
def inc_msgcount(cid,uid):
    with msgcount_lock:
        d=load_msgcount(); c=str(cid); u=str(uid)
        if c not in d: d[c]={}
        d[c][u]=d[c].get(u,0)+1; save_msgcount(d)
def get_msgcount(cid): return load_msgcount().get(str(cid),{})
def reset_msgcount(cid):
    d=load_msgcount(); d.pop(str(cid),None); save_msgcount(d)

# ─── PARSE DURATION ─────────────────────────────────────────────────────────
def parse_duration(s):
    """Parse '10m','2h','1d','30s' → seconds. Return None jika invalid."""
    m=re.match(r'^(\d+)(s|m|h|d)$',s.strip().lower())
    if not m: return None
    n,u=int(m.group(1)),m.group(2)
    return n*{"s":1,"m":60,"h":3600,"d":86400}[u]

def duration_str(secs):
    if secs<60: return f"{secs}s"
    if secs<3600: return f"{secs//60}m"
    if secs<86400: return f"{secs//3600}h"
    return f"{secs//86400}d"

def load_savefiles(): return _load(SAVE_FILE) or {}
def store_savefile(code,fid,fname,ftype,uid):
    with save_lock:
        d=load_savefiles(); d[code]={"file_id":fid,"file_name":fname,"file_type":ftype,"uid":uid,"at":str(datetime.now())}
        SAVE_FILE.write_text(json.dumps(d,indent=2))
def get_savefile(code):
    with save_lock: return load_savefiles().get(code)

def load_apis():
    d=_load(APIS_FILE); return d if isinstance(d,list) else []
def save_apis(a): APIS_FILE.write_text(json.dumps(a,indent=2))
def load_cf_apis():
    d=_load(CF_APIS_FILE); return d if isinstance(d,list) else []
def save_cf_apis(a): CF_APIS_FILE.write_text(json.dumps(a,indent=2))

def get_persona(uid, model="all"):
    """Ambil persona user, return None jika tidak ada"""
    p = ai_personas.get(uid)
    if not p: return None
    if p.get("model") in ("all", model): return p.get("persona")
    return None

def set_persona(uid, persona, model="all"):
    ai_personas[uid] = {"persona": persona, "model": model}

def clear_persona(uid):
    ai_personas.pop(uid, None)

def build_system_prompt(base_prompt, uid, model="all"):
    """Gabungkan base prompt dengan persona user jika ada. Owner dapat agent tools."""
    persona = get_persona(uid, model)
    if persona:
        base = persona
    else:
        base = base_prompt
    if is_owner(uid):
        base = base + "\n\n" + AGENT_TOOL_PROMPT
    return base


# ═══════════════════════════════════════════════════════════════════════════════
# ██████████████████████  AI AGENT ENGINE  █████████████████████████████████████
# ═══════════════════════════════════════════════════════════════════════════════
#
#  Semua AI (gemini, gpt, claude, claudex, gptx, llama, qwen, deepseek)
#  otomatis jadi AI Agent untuk OWNER — bisa eksekusi tool di server.
#  Non-owner tetap chat biasa tanpa tool access.
#
#  Tool yang tersedia:
#    shell(cmd)           — jalankan shell command
#    python(code)         — jalankan python snippet
#    file_read(path)      — baca file
#    file_write(path,data)— tulis file
#    http_get(url)        — fetch URL
#    list_dir(path)       — list direktori
#
#  Flow:
#    User → AI dapat system prompt + tool list
#    AI reply JSON {"tool":"shell","args":{"cmd":"ls"}} → execute → feed result
#    Loop max 8 iterasi → AI jawab final → kirim ke user
#
# ═══════════════════════════════════════════════════════════════════════════════

AGENT_TOOL_PROMPT = """
Kamu adalah AI Agent yang bisa mengendalikan sistem server secara langsung.

## TOOLS YANG TERSEDIA

Kalau kamu perlu informasi dari sistem atau perlu eksekusi sesuatu, reply dengan JSON berikut (HANYA JSON, tanpa teks lain):

```json
{"tool": "shell", "args": {"cmd": "perintah_shell_disini"}}
```

Tools yang bisa kamu pakai:
- `shell` — jalankan shell command: `{"tool":"shell","args":{"cmd":"ls -la"}}`
- `python` — jalankan python code: `{"tool":"python","args":{"code":"print(1+1)"}}`
- `file_read` — baca file: `{"tool":"file_read","args":{"path":"/path/to/file"}}`
- `file_write` — tulis file: `{"tool":"file_write","args":{"path":"/path/file","data":"isi file"}}`
- `http_get` — fetch URL: `{"tool":"http_get","args":{"url":"https://example.com"}}`
- `list_dir` — list direktori: `{"tool":"list_dir","args":{"path":"/home"}}`

## ATURAN AGENT
1. Kalau butuh info sistem → pakai tool dulu, jangan asumsi
2. Kalau bisa jawab langsung tanpa tool → jawab langsung (jangan pakai tool kalau tidak perlu)
3. Setelah dapat hasil tool → analisis dan lanjutkan atau jawab final
4. Jawaban FINAL (bukan tool call) → tulis normal, BUKAN JSON
5. Max 8 iterasi tool per request
6. Untuk operasi berbahaya (rm -rf, format, dll) → konfirmasi dulu ke user
"""

def agent_execute_tool(tool_name: str, args: dict) -> str:
    """Eksekusi tool dan return hasil sebagai string"""
    try:
        if tool_name == "shell":
            cmd = args.get("cmd", "")
            if not cmd:
                return "ERROR: cmd kosong"
            out, err, rc = run_cmd(cmd, timeout=30)
            result = ""
            if out.strip(): result += out.strip()
            if err.strip(): result += ("\n" if result else "") + f"[stderr] {err.strip()}"
            if not result: result = f"(exit code: {rc})"
            return result[:8000]

        elif tool_name == "python":
            code = args.get("code", "")
            if not code:
                return "ERROR: code kosong"
            import io, contextlib
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                    exec(compile(code, "<agent>", "exec"), {"__builtins__": __builtins__})
                return buf.getvalue()[:8000] or "(no output)"
            except Exception as e:
                return f"ERROR: {e}\n{buf.getvalue()[:2000]}"

        elif tool_name == "file_read":
            path = args.get("path", "")
            if not path:
                return "ERROR: path kosong"
            try:
                content = Path(path).read_text(errors="replace")
                return content[:10000]
            except Exception as e:
                return f"ERROR: {e}"

        elif tool_name == "file_write":
            path = args.get("path", "")
            data = args.get("data", "")
            if not path:
                return "ERROR: path kosong"
            try:
                Path(path).parent.mkdir(parents=True, exist_ok=True)
                Path(path).write_text(data)
                return f"OK: {path} ditulis ({len(data)} chars)"
            except Exception as e:
                return f"ERROR: {e}"

        elif tool_name == "http_get":
            url = args.get("url", "")
            if not url:
                return "ERROR: url kosong"
            try:
                result = http_get(url)
                text = result.decode("utf-8", errors="replace") if isinstance(result, bytes) else str(result)
                return text[:8000]
            except Exception as e:
                return f"ERROR: {e}"

        elif tool_name == "list_dir":
            path = args.get("path", ".")
            try:
                entries = []
                for p in sorted(Path(path).iterdir()):
                    kind = "d" if p.is_dir() else "f"
                    size = ""
                    if p.is_file():
                        try: size = f" ({p.stat().st_size:,}B)"
                        except: pass
                    entries.append(f"[{kind}] {p.name}{size}")
                return "\n".join(entries) or "(kosong)"
            except Exception as e:
                return f"ERROR: {e}"

        else:
            return f"ERROR: tool '{tool_name}' tidak dikenal"

    except Exception as e:
        return f"ERROR: {e}"


def agent_parse_tool_call(text: str):
    """Parse JSON tool call dari response AI. Return (tool_name, args) atau (None, None)"""
    text = text.strip()
    # Cari JSON block
    patterns = [
        r'```json\s*(\{.*?\})\s*```',
        r'```\s*(\{.*?\})\s*```',
        r'(\{"tool"\s*:.*?\})',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.DOTALL)
        if m:
            try:
                data = json.loads(m.group(1))
                if "tool" in data:
                    return data["tool"], data.get("args", {})
            except:
                continue
    # Coba parse seluruh teks sebagai JSON
    try:
        data = json.loads(text)
        if "tool" in data:
            return data["tool"], data.get("args", {})
    except:
        pass
    return None, None


def build_agent_system_prompt(base_prompt: str, uid: int, model: str = "all") -> str:
    """Build system prompt dengan agent tools untuk owner"""
    base = build_system_prompt(base_prompt, uid, model)
    if is_owner(uid):
        return base + "\n\n" + AGENT_TOOL_PROMPT
    return base


async def run_agent_loop(
    ai_func,           # callable(session_key, prompt, uid) -> (reply, err)
    session_key: str,
    user_prompt: str,
    uid: int,
    wait_msg,          # loading message untuk update status
    max_iter: int = 8
) -> str:
    """
    Agent loop: AI → tool call? → execute → feed result → repeat → final answer
    Return: final reply string
    """
    if not is_owner(uid):
        # Non-owner: langsung call AI biasa
        loop = asyncio.get_event_loop()
        reply, err = await loop.run_in_executor(None, ai_func, session_key, user_prompt, uid)
        if err:
            return None, err
        return reply, None

    # Owner: agent loop
    current_prompt = user_prompt
    iteration = 0
    tool_history = []

    while iteration < max_iter:
        iteration += 1

        # Update status
        if iteration > 1:
            try:
                await wait_msg.edit_text(f"🔄 _Agent iterasi {iteration}/{max_iter}..._")
            except:
                pass

        loop = asyncio.get_event_loop()
        reply, err = await loop.run_in_executor(None, ai_func, session_key, current_prompt, uid)

        if err:
            return None, err

        # Cek apakah AI mau pakai tool
        tool_name, tool_args = agent_parse_tool_call(reply)

        if tool_name:
            # Eksekusi tool
            try:
                await wait_msg.edit_text(f"⚙️ _Eksekusi `{tool_name}`..._")
            except:
                pass

            tool_result = agent_execute_tool(tool_name, tool_args)
            tool_history.append({"tool": tool_name, "args": tool_args, "result": tool_result[:500]})

            # Feed hasil tool balik ke AI sebagai prompt lanjutan
            current_prompt = f"[TOOL RESULT — {tool_name}]\n```\n{tool_result}\n```\n\nLanjutkan analisis atau jawab final ke user."
            continue

        # Tidak ada tool call → ini jawaban final
        return reply, None

    # Max iterasi tercapai
    return reply, None


# ═══════════════════════════════════════════════════════════════════════════════
# END AGENT ENGINE
# ═══════════════════════════════════════════════════════════════════════════════


def get_user_pref(uid):
    with user_prefs_lock: return user_api_prefs.get(uid,{"preferred":None,"last_set":None})
def set_user_pref(uid,pref):
    with user_prefs_lock: user_api_prefs[uid]={"preferred":pref,"last_set":str(date.today())}
def can_change_api(uid):
    if is_owner(uid): return True,None
    p=get_user_pref(uid); last=p.get("last_set")
    if last and last==str(date.today()): return False,last
    return True,None

def http_get(url,headers=None):
    req=urllib.request.Request(url,headers=headers or {"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=30) as r: return r.read()
def http_post(url,payload,headers=None):
    h={"Content-Type":"application/json"}
    if headers: h.update(headers)
    d=payload if isinstance(payload,bytes) else json.dumps(payload).encode()
    req=urllib.request.Request(url,data=d,headers=h)
    with urllib.request.urlopen(req,timeout=30) as r: return r.read()

def run_cmd(cmd_str,work_dir=None,timeout=None):
    timeout=timeout or TIMEOUT_CMD
    wd=str(work_dir or cwd)
    try:
        p=subprocess.Popen([SHELL,"-c",cmd_str],stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=wd,env=os.environ.copy())
        try: out,err=p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            p.kill(); out,err=p.communicate(); return out.decode(errors="replace"),"⚠️ Timeout!",-1
        return out.decode(errors="replace"),err.decode(errors="replace"),p.returncode
    except Exception as e: return "",str(e),-1

def validate_gemini_key(key):
    payload=json.dumps({"contents":[{"role":"user","parts":[{"text":"hi"}]}],"generationConfig":{"maxOutputTokens":5}}).encode()
    req=urllib.request.Request(f"{GEMINI_URL}?key={key}",data=payload,headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=15) as r: json.loads(r.read())
        return "valid",None
    except urllib.error.HTTPError as e:
        body=e.read().decode(errors="replace")
        try: msg=json.loads(body).get("error",{}).get("message",str(e))
        except: msg=str(e)
        return ("limit",msg) if e.code==429 else ("invalid",msg)
    except Exception as e: return "invalid",str(e)

def get_active_gemini(preferred=None):
    """Get active Gemini API key with index"""
    apis=load_apis()
    ov=active_api_override.get("gemini")
    if ov is not None and 0<=ov<len(apis) and apis[ov].get("status")!="invalid":
        return apis[ov]["key"],ov
    if preferred is not None and 0<=preferred<len(apis) and apis[preferred].get("status")!="invalid":
        return apis[preferred]["key"],preferred
    for i,e in enumerate(apis):
        if e.get("status")=="valid": return e["key"],i
    for i,e in enumerate(apis):
        if e.get("status") not in ("invalid",): return e["key"],i
    return None,None

def validate_cf_account(account_id,token):
    try:
        req=urllib.request.Request("https://api.cloudflare.com/client/v4/user/tokens/verify",
            headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=15) as r: data=json.loads(r.read())
        if not data.get("success"): return "invalid","Token tidak valid"
        if data.get("result",{}).get("status","")!="active": return "invalid","Token tidak active"
    except Exception as e: return "invalid",f"Gagal verifikasi: {e}"
    try:
        url=f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/meta/llama-3.1-8b-instruct"
        payload=json.dumps({"messages":[{"role":"user","content":"hi"}],"max_tokens":5}).encode()
        req=urllib.request.Request(url,data=payload,headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=20) as r: data=json.loads(r.read())
        if data.get("success"): return "valid",None
        return "invalid",str(data.get("errors","Unknown"))
    except urllib.error.HTTPError as e:
        body=e.read().decode(errors="replace")
        try: msg=json.loads(body).get("errors",[{}])[0].get("message",str(e))
        except: msg=str(e)
        return ("limit",msg) if e.code==429 else ("invalid",msg)
    except Exception as e: return "invalid",str(e)

# ─── GPT API MANAGEMENT ────────────────────────────────────────────────────
def load_gpt_apis():
    with gpt_lock: return _load(GPT_APIS_FILE) or []
def save_gpt_apis(d):
    with gpt_lock: GPT_APIS_FILE.write_text(json.dumps(d,indent=2))

def get_active_gpt():
    apis=load_gpt_apis()
    ov=active_api_override.get("gpt")
    if ov is not None and 0<=ov<len(apis) and apis[ov].get("status")!="invalid":
        return apis[ov]["key"]
    for e in apis:
        if e.get("status")=="valid": return e["key"]
    for e in apis:
        if e.get("status") not in ("invalid",): return e["key"]
    return None

def gpt_chat_sync(session_key, user_text, image_b64=None, image_mime=None, file_text=None, uid=0):
    apis = load_gpt_apis()
    if not apis: return None, "Belum ada GPT API key!"
    lock = get_ai_lock("gpt", session_key)

    # Bangun konten user — teks + gambar + file
    if image_b64 and image_mime:
        user_content = [
            {"type":"input_image","image_url":f"data:{image_mime};base64,{image_b64}"},
            {"type":"input_text","text": (f"[File teks]\n```\n{file_text[:100000]}\n```\n\n" if file_text else "") + (user_text or "Jelaskan gambar ini")}
        ]
        # simpan di history sebagai teks biasa (image tidak bisa di-replay)
        history_content = (f"[Gambar dikirim] " + (f"[File teks]\n```\n{file_text[:100000]}\n```\n\n" if file_text else "") + (user_text or "Jelaskan gambar ini"))
    elif file_text:
        user_content = [{"type":"input_text","text":f"[Konteks pesan]\n{file_text[:100000]}\n\n{user_text or 'Apa pendapatmu tentang ini?'}"}]
        history_content = f"[Konteks pesan]\n{file_text[:100000]}\n\n{user_text or 'Apa pendapatmu tentang ini?'}"
    else:
        user_content = [{"type":"input_text","text":user_text}]
        history_content = user_text

    with lock:
        if session_key not in ai_sessions["gpt"]: ai_sessions["gpt"][session_key] = []
        # simpan history sebagai plain text agar bisa direplay
        ai_sessions["gpt"][session_key].append({"role":"user","content":[{"type":"input_text","text":history_content}]})
        if len(ai_sessions["gpt"][session_key]) > AI_MAX_HIST:
            ai_sessions["gpt"][session_key] = ai_sessions["gpt"][session_key][-AI_MAX_HIST:]
        # untuk request ini, pakai user_content asli (dengan gambar kalau ada)
        history = list(ai_sessions["gpt"][session_key][:-1]) + [{"role":"user","content":user_content}]

    # Auto-rotate: coba semua key sampai berhasil
    ov = active_api_override.get("gpt")
    if ov is not None and 0 <= ov < len(apis):
        order = [ov] + [i for i in range(len(apis)) if i != ov]
    else:
        # valid dulu, lalu limit, skip invalid
        order = ([i for i,a in enumerate(apis) if a.get("status")=="valid"] +
                 [i for i,a in enumerate(apis) if a.get("status")=="limit"] +
                 [i for i,a in enumerate(apis) if a.get("status") not in ("valid","limit","invalid")])

    last_err = "Tidak ada GPT key yang bisa dipakai"
    for idx in order:
        key = apis[idx]["key"]
        try:
            payload = json.dumps({
                "model": "gpt-5-nano",
                "input": [{"role":"system","content":build_system_prompt(SYSTEM_PROMPTS["gpt"],uid,"gpt")}] + history,
                "max_output_tokens": 4096,
            }).encode()
            req = urllib.request.Request(
                "https://api.openai.com/v1/responses",
                data=payload,
                headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"}
            )
            with urllib.request.urlopen(req,timeout=60) as r:
                data = json.loads(r.read())
            reply = ""
            # coba output_text dulu
            reply = data.get("output_text","")
            # fallback: loop output array
            if not reply:
                for item in data.get("output",[]):
                    # format: {"type":"message","content":[{"type":"output_text","text":"..."}]}
                    for c in item.get("content",[]):
                        if c.get("type")=="output_text":
                            reply=c.get("text",""); break
                    if reply: break
            # fallback lain: output[0].content langsung string
            if not reply:
                try: reply=data["output"][0]["content"]
                except: pass
            # kalau incomplete tapi ada partial reply, tetap pakai
            if not reply and data.get("status")=="incomplete":
                last_err=f"GPT response terpotong (incomplete)"; continue
            if not reply: last_err=f"GPT tidak merespon: {str(data)[:300]}"; continue
            # Mark valid & save
            apis[idx]["status"] = "valid"; save_gpt_apis(apis)
            with lock:
                ai_sessions["gpt"][session_key].append({"role":"assistant","content":[{"type":"output_text","text":reply}]})
            return reply, None
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            try: msg = json.loads(body).get("error",{}).get("message",str(e))
            except: msg = str(e)
            if e.code in (429, 402):
                apis[idx]["status"] = "limit"; save_gpt_apis(apis)
                last_err = f"Key #{idx+1}: {msg}"
                continue
            elif e.code == 401:
                apis[idx]["status"] = "invalid"; save_gpt_apis(apis)
                last_err = f"Key #{idx+1} invalid"; continue
            last_err = f"GPT Error: {msg}"; continue
        except Exception as e:
            last_err = str(e); continue

    return None, last_err


# ─── CLAUDE API MANAGEMENT ────────────────────────────────────────────────
CLAUDE_MODELS = [
    # ── 4.6 Series (Latest, Feb 2026) ──
    ("Opus 4.6 (Terkuat)",       "claude-opus-4-6"),
    ("Sonnet 4.6 (Default)",     "claude-sonnet-4-6"),
    # ── 4.5 Series (Nov-Sep 2025) ──
    ("Opus 4.5",                 "claude-opus-4-5-20251101"),
    ("Sonnet 4.5",               "claude-sonnet-4-5-20250929"),
    ("Haiku 4.5 (Tercepat)",     "claude-haiku-4-5-20251001"),
    # ── 4.x Series (May-Aug 2025) ──
    ("Opus 4.1",                 "claude-opus-4-1-20250805"),
    ("Sonnet 4",                 "claude-sonnet-4-20250514"),
]

def load_claude_apis():
    with claude_lock: return _load(CLAUDE_APIS_FILE) or []
def save_claude_apis(d):
    with claude_lock: CLAUDE_APIS_FILE.write_text(json.dumps(d,indent=2))

def get_active_claude():
    apis=load_claude_apis()
    ov=active_api_override.get("claude")
    if ov is not None and 0<=ov<len(apis) and apis[ov].get("status")!="invalid":
        return apis[ov]["key"]
    for e in apis:
        if e.get("status")=="valid": return e["key"]
    for e in apis:
        if e.get("status") not in ("invalid",): return e["key"]
    return None

def validate_claude_key(key):
    try:
        payload=json.dumps({
            "model":"claude-haiku-4-5-20251001",
            "max_tokens":5,
            "messages":[{"role":"user","content":"hi"}]
        }).encode()
        req=urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=payload,
            headers={
                "x-api-key":key,
                "anthropic-version":"2023-06-01",
                "Content-Type":"application/json"
            }
        )
        with urllib.request.urlopen(req,timeout=15) as r: json.loads(r.read())
        return "valid",None
    except urllib.error.HTTPError as e:
        body=e.read().decode(errors="replace")
        try: msg=json.loads(body).get("error",{}).get("message",str(e))
        except: msg=str(e)
        if e.code==429: return "limit",msg
        elif e.code==401: return "invalid",msg
        return "invalid",msg
    except Exception as e: return "invalid",str(e)

def claude_chat_sync(session_key, user_text, image_b64=None, image_mime=None, file_text=None, uid=0, extra_system=None):
    """Claude AI chat with session history, image & file support"""
    apis = load_claude_apis()
    if not apis: return None, "Belum ada Claude API key! Tambahin pake `/claudeplus` 😎"
    lock = get_ai_lock("claude", session_key)

    # Get active model
    model_idx = get_config("claude_model_version", 0)
    model_idx = min(model_idx, len(CLAUDE_MODELS)-1)
    model_name, model_id = CLAUDE_MODELS[model_idx]

    # Build user content
    content_parts = []
    if image_b64 and image_mime:
        content_parts.append({
            "type":"image",
            "source":{"type":"base64","media_type":image_mime,"data":image_b64}
        })
    if file_text:
        content_parts.append({"type":"text","text":f"[Isi file]\n```\n{file_text[:100000]}\n```"})
    content_parts.append({"type":"text","text": user_text or "Jelaskan ini"})

    # History content (tanpa image binary biar hemat)
    history_text = ""
    if image_b64: history_text += "[Gambar dikirim] "
    if file_text: history_text += f"[File teks: {len(file_text)} chars] "
    history_text += user_text or "Jelaskan ini"

    with lock:
        if session_key not in ai_sessions["claude"]: ai_sessions["claude"][session_key] = []
        ai_sessions["claude"][session_key].append({"role":"user","content":history_text})
        if len(ai_sessions["claude"][session_key]) > AI_MAX_HIST:
            ai_sessions["claude"][session_key] = ai_sessions["claude"][session_key][-AI_MAX_HIST:]
        # Build messages: history (as text) + current (with image if any)
        history = list(ai_sessions["claude"][session_key][:-1])
        messages = history + [{"role":"user","content":content_parts}]

    # System prompt
    sys_prompt = build_system_prompt(SYSTEM_PROMPTS["claude"], uid, "claude")
    if extra_system:
        sys_prompt += "\n\n" + extra_system

    # Auto-rotate keys
    ov = active_api_override.get("claude")
    if ov is not None and 0 <= ov < len(apis):
        order = [ov] + [i for i in range(len(apis)) if i != ov]
    else:
        order = ([i for i,a in enumerate(apis) if a.get("status")=="valid"] +
                 [i for i,a in enumerate(apis) if a.get("status")=="limit"] +
                 [i for i,a in enumerate(apis) if a.get("status") not in ("valid","limit","invalid")])

    last_err = "Tidak ada Claude key yang bisa dipakai"
    for idx in order:
        key = apis[idx]["key"]
        try:
            payload = json.dumps({
                "model": model_id,
                "max_tokens": 4096,
                "system": sys_prompt,
                "messages": messages,
            }).encode()
            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=payload,
                headers={
                    "x-api-key": key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json"
                }
            )
            with urllib.request.urlopen(req, timeout=90) as r:
                data = json.loads(r.read())

            # Extract reply text
            reply = ""
            for block in data.get("content", []):
                if block.get("type") == "text":
                    reply += block.get("text", "")
            if not reply:
                last_err = f"Claude tidak merespon: {str(data)[:300]}"
                continue

            # Mark valid & save history
            apis[idx]["status"] = "valid"; save_claude_apis(apis)
            with lock:
                ai_sessions["claude"][session_key].append({"role":"assistant","content":reply})
            return reply, None

        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            try: msg = json.loads(body).get("error",{}).get("message",str(e))
            except: msg = str(e)
            if e.code == 429:
                apis[idx]["status"] = "limit"; save_claude_apis(apis)
                last_err = f"Key #{idx+1}: rate limit"
                continue
            elif e.code == 401:
                apis[idx]["status"] = "invalid"; save_claude_apis(apis)
                last_err = f"Key #{idx+1} invalid"; continue
            elif e.code == 400:
                # overloaded or bad request
                last_err = f"Claude Error: {msg}"; continue
            last_err = f"Claude Error: {msg}"; continue
        except Exception as e:
            last_err = str(e); continue

    return None, last_err

def claude_code_exec_sync(code_text, lang="python"):
    """Execute code locally and return output — fitur Claude Code"""
    import tempfile
    ext_map = {"python":"py","javascript":"js","bash":"sh","sh":"sh","php":"php","ruby":"rb","go":"go","rust":"rs"}
    runner_map = {"python":"python3","javascript":"node","bash":"bash","sh":"sh","php":"php","ruby":"ruby"}
    ext = ext_map.get(lang, "txt")
    runner = runner_map.get(lang)
    if not runner:
        return f"❌ Bahasa `{lang}` belum support eksekusi.", -1
    with tempfile.NamedTemporaryFile(mode="w", suffix=f".{ext}", delete=False) as f:
        f.write(code_text)
        fpath = f.name
    try:
        stdout, stderr, code = run_cmd(f"{runner} {fpath}", timeout=30)
        out = stdout + ("\nSTDERR:\n" + stderr if stderr else "")
        return out.strip() or "(no output)", code
    finally:
        try: os.unlink(fpath)
        except: pass
    apis=load_apis()
    if not apis: return None,None
    # override dari settings
    ov=active_api_override.get("gemini")
    if ov is not None and 0<=ov<len(apis) and apis[ov].get("status")!="invalid":
        return apis[ov]["key"],ov
    if preferred is not None and 0<=preferred<len(apis) and apis[preferred].get("status")!="invalid":
        return apis[preferred]["key"],preferred
    for i,e in enumerate(apis):
        if e.get("status")=="valid": return e["key"],i
    for i,e in enumerate(apis):
        if e.get("status")=="limit": return e["key"],i
    return None,None

def get_active_cf():
    apis=load_cf_apis()
    if not apis: return None,None,None
    ov=active_api_override.get("cf")
    if ov is not None and 0<=ov<len(apis) and apis[ov].get("status")!="invalid":
        return apis[ov]["account_id"],apis[ov]["token"],ov
    for i,e in enumerate(apis):
        if e.get("status")=="valid": return e["account_id"],e["token"],i
    for i,e in enumerate(apis):
        if e.get("status")=="limit": return e["account_id"],e["token"],i
    return None,None,None

# ─── GPTX (VibeDev Proxy) CHAT ENGINE ─────────────────────────────────────
# Fallback order: kalau model aktif gagal, coba model lain otomatis
GPTX_FALLBACK_ORDER = ["gpt-5.4","gpt-5.3-codex","gpt-5.2","gpt-5.1","gpt-5","gpt-oss-120b-medium"]

def _gptx_request(base_url, token, model_id, messages, max_tokens=100000, timeout=300):
    """Low-level request ke VibeDev proxy — return (reply_text, error_msg)"""
    payload = json.dumps({
        "model": model_id,
        "messages": messages,
        "max_tokens": max_tokens,
    }).encode()
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read())
    reply = ""
    choices = data.get("choices", [])
    if choices:
        msg = choices[0].get("message", {})
        reply = msg.get("content", "")
    if not reply:
        reply = data.get("output_text", "") or data.get("response", "")
    return reply, data

def gptx_chat_sync(session_key, user_text, image_b64=None, image_mime=None, file_text=None, uid=0, max_tokens=100000):
    """GPTX AI chat via VibeDev proxy — with auto-retry fallback & MAX context"""
    cfg = load_gptx_config()
    base_url = cfg.get("base_url", "https://vibe.madewgn.dev/v1")
    token = cfg.get("token", "sk-naW5dUlbaCrspRGIOnxYAD0DhSVXH9s507k6jKVFudML1")
    if not token: return None, "GPTX belum dikonfigurasi! Pakai `/gptxset <token>`"

    lock = get_ai_lock("gptx", session_key)

    # Get active model
    model_idx = get_config("gptx_model_version", 0)
    model_idx = min(model_idx, len(GPTX_MODELS)-1)
    model_name, model_id = GPTX_MODELS[model_idx]

    # Build user content — UNLIMITED context (kirim semua, biar model yang handle)
    if image_b64 and image_mime:
        user_content = [
            {"type":"image_url","image_url":{"url":f"data:{image_mime};base64,{image_b64}"}},
            {"type":"text","text": (f"[File teks]\n```\n{file_text}\n```\n\n" if file_text else "") + (user_text or "Jelaskan gambar ini")}
        ]
        history_content = "[Gambar dikirim] " + (f"[File: {len(file_text):,} chars] " if file_text else "") + (user_text or "Jelaskan gambar ini")
    elif file_text:
        user_content = [{"type":"text","text":f"[Dokumen — {len(file_text):,} karakter]\n```\n{file_text}\n```\n\n{user_text or 'Analisis dan jelaskan dokumen ini secara mendalam.'}"}]
        history_content = f"[File: {len(file_text):,} chars] {user_text or 'Analisis dokumen'}"
    else:
        user_content = user_text
        history_content = user_text

    with lock:
        if session_key not in ai_sessions["gptx"]: ai_sessions["gptx"][session_key] = []
        ai_sessions["gptx"][session_key].append({"role":"user","content":history_content})
        if len(ai_sessions["gptx"][session_key]) > AI_MAX_HIST:
            ai_sessions["gptx"][session_key] = ai_sessions["gptx"][session_key][-AI_MAX_HIST:]
        history = list(ai_sessions["gptx"][session_key][:-1])
        messages = [{"role":"system","content":build_system_prompt(GPTX_SYSTEM_PROMPT, uid, "gptx")}] + history + [{"role":"user","content":user_content}]

    # Auto-retry: coba model aktif dulu, kalau gagal fallback ke model lain
    models_to_try = [model_id]
    for fb in GPTX_FALLBACK_ORDER:
        if fb != model_id and fb not in models_to_try:
            models_to_try.append(fb)

    last_err = "Semua model GPTX gagal"
    for try_model in models_to_try[:4]:  # max 4 attempts
        try:
            reply, data = _gptx_request(base_url, token, try_model, messages, max_tokens=max_tokens, timeout=180)
            if not reply:
                last_err = f"GPTX ({try_model}) tidak merespon"
                continue
            # Success
            cfg["status"] = "valid"; save_gptx_config(cfg)
            with lock:
                ai_sessions["gptx"][session_key].append({"role":"assistant","content":reply})
            return reply, None

        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            try: msg = json.loads(body).get("error",{}).get("message",str(e))
            except: msg = str(e)
            if e.code == 429:
                last_err = f"Rate limit ({try_model}): {msg}"
                continue  # coba model lain
            elif e.code == 401:
                cfg["status"] = "invalid"; save_gptx_config(cfg)
                with lock:
                    if ai_sessions["gptx"].get(session_key): ai_sessions["gptx"][session_key].pop()
                return None, f"GPTX Token invalid! Update: `/gptxset <token>`"
            elif e.code in (400, 422):
                last_err = f"Model {try_model} error: {msg}"
                continue  # coba model lain
            last_err = f"GPTX Error ({e.code}): {msg}"
            continue
        except Exception as e:
            last_err = f"{try_model}: {str(e)}"
            continue

    # Semua gagal
    with lock:
        if ai_sessions["gptx"].get(session_key): ai_sessions["gptx"][session_key].pop()
    cfg["status"] = "limit"; save_gptx_config(cfg)
    return None, last_err

# ─── CLAUDEX (Claude Proxy) CHAT ENGINE ──────────────────────────────────
def _claudex_request(base_url, token, model_id, system_prompt, messages, max_tokens=8192, timeout=180):
    """Request ke Claude Proxy (anthropic-messages format)
    
    Based on OpenClaw anthropic-messages format:
    - baseUrl sudah include path (e.g. https://host/claude/droid/v1)
    - Endpoint: baseUrl + /messages
    - Auth: x-api-key header (Anthropic native)
    - Body: Anthropic Messages API format
    """
    base = base_url.rstrip('/')
    
    payload = json.dumps({
        "model": model_id,
        "max_tokens": max_tokens,
        "system": system_prompt,
        "messages": messages,
    }).encode()
    
    # Coba beberapa URL + auth combinations (ordered by most likely)
    attempts = [
        # 1. baseUrl/messages + x-api-key (standard anthropic-messages)
        (f"{base}/messages", {"x-api-key": token, "anthropic-version": "2023-06-01", "Content-Type": "application/json"}),
        # 2. baseUrl/messages + Bearer (some proxies)
        (f"{base}/messages", {"Authorization": f"Bearer {token}", "anthropic-version": "2023-06-01", "Content-Type": "application/json"}),
        # 3. baseUrl/messages + Bearer tanpa anthropic-version
        (f"{base}/messages", {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}),
        # 4. baseUrl/messages + x-api-key tanpa anthropic-version
        (f"{base}/messages", {"x-api-key": token, "Content-Type": "application/json"}),
        # 5. Langsung ke baseUrl (kalau baseUrl sudah lengkap)
        (base, {"x-api-key": token, "anthropic-version": "2023-06-01", "Content-Type": "application/json"}),
        (base, {"Authorization": f"Bearer {token}", "anthropic-version": "2023-06-01", "Content-Type": "application/json"}),
        (base, {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}),
    ]
    
    last_err = None
    last_code = 0
    last_body = ""
    
    for url, headers in attempts:
        try:
            # Add random User-Agent for Cloudflare bypass
            headers["User-Agent"] = random.choice(USER_AGENTS)
            log(f"[CLAUDEX] → POST {url} | auth={'x-api-key' if 'x-api-key' in headers else 'Bearer'} | ver={'yes' if 'anthropic-version' in headers else 'no'}")
            req = urllib.request.Request(url, data=payload, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read())
            reply = ""
            # Parse Anthropic response format
            for block in data.get("content", []):
                if block.get("type") == "text":
                    reply += block.get("text", "")
            # Fallback: coba OpenAI format
            if not reply:
                choices = data.get("choices", [])
                if choices:
                    reply = choices[0].get("message", {}).get("content", "")
            if not reply:
                reply = data.get("output_text", "") or data.get("response", "") or data.get("text", "")
            if reply:
                log(f"[CLAUDEX] ✅ Success: {url}")
                return reply, data
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            log(f"[CLAUDEX] ❌ HTTP {e.code} @ {url}: {body[:120]}")
            last_code = e.code
            last_body = body
            # 429/5xx = endpoint benar tapi limit/overload → raise langsung
            if e.code in (429, 500, 502, 503, 529):
                raise
            last_err = e
            continue
        except Exception as e:
            log(f"[CLAUDEX] ❌ {type(e).__name__} @ {url}: {str(e)[:100]}")
            last_err = e
            continue
    
    # Semua gagal — raise error paling informatif
    if last_err and isinstance(last_err, urllib.error.HTTPError):
        raise last_err
    if last_err:
        raise last_err
    raise Exception(f"All ClaudeX endpoints failed (last: {last_code} {last_body[:200]})")

def _parse_claudex_response(data):
    """Parse response dari Anthropic atau OpenAI format"""
    reply = ""
    for block in data.get("content", []):
        if block.get("type") == "text":
            reply += block.get("text", "")
    if reply: return reply
    choices = data.get("choices", [])
    if choices:
        reply = choices[0].get("message", {}).get("content", "")
    if reply: return reply
    return data.get("output_text", "") or data.get("response", "") or data.get("text", "")

def claudex_chat_sync(session_key, user_text, image_b64=None, image_mime=None, file_text=None, uid=0, max_tokens=8192):
    """ClaudeX AI chat via Claude Proxy — with auto-retry fallback"""
    cfg = load_claudex_config()
    base_url = cfg.get("base_url", "https://code.newcli.com/claude/droid/v1")
    token = cfg.get("token", "")
    if not token: return None, "ClaudeX belum dikonfigurasi! Pakai `/claudexset <token>`"

    lock = get_ai_lock("claudex", session_key)

    # Get active model
    model_idx = get_config("claudex_model_version", 0)
    model_idx = min(model_idx, len(CLAUDEX_MODELS)-1)
    model_name, model_id = CLAUDEX_MODELS[model_idx]

    # Build user content — support image & file
    content_parts = []
    if image_b64 and image_mime:
        content_parts.append({
            "type": "image",
            "source": {"type": "base64", "media_type": image_mime, "data": image_b64}
        })
    if file_text:
        content_parts.append({"type": "text", "text": f"[Isi file]\n```\n{file_text}\n```"})
    content_parts.append({"type": "text", "text": user_text or "Jelaskan ini"})

    # History content (tanpa image binary)
    history_text = ""
    if image_b64: history_text += "[Gambar dikirim] "
    if file_text: history_text += f"[File: {len(file_text):,} chars] "
    history_text += user_text or "Jelaskan ini"

    with lock:
        if session_key not in ai_sessions["claudex"]: ai_sessions["claudex"][session_key] = []
        ai_sessions["claudex"][session_key].append({"role": "user", "content": history_text})
        if len(ai_sessions["claudex"][session_key]) > AI_MAX_HIST:
            ai_sessions["claudex"][session_key] = ai_sessions["claudex"][session_key][-AI_MAX_HIST:]
        history = list(ai_sessions["claudex"][session_key][:-1])
        messages = history + [{"role": "user", "content": content_parts}]

    # System prompt
    sys_prompt = build_system_prompt(CLAUDEX_SYSTEM_PROMPT, uid, "claudex")

    # Auto-retry: coba model aktif dulu, fallback ke model lain
    models_to_try = [model_id]
    for fb in CLAUDEX_FALLBACK_ORDER:
        if fb != model_id and fb not in models_to_try:
            models_to_try.append(fb)

    last_err = "Semua model ClaudeX gagal"
    for try_model in models_to_try[:3]:
        try:
            log(f"[CLAUDEX] Trying {try_model} → {base_url}")
            reply, data = _claudex_request(base_url, token, try_model, sys_prompt, messages, max_tokens=max_tokens, timeout=180)
            if not reply:
                last_err = f"ClaudeX ({try_model}) tidak merespon: {str(data)[:200]}"
                log(f"[CLAUDEX] Empty reply: {str(data)[:200]}")
                continue
            # Success
            cfg["status"] = "valid"; save_claudex_config(cfg)
            with lock:
                ai_sessions["claudex"][session_key].append({"role": "assistant", "content": reply})
            return reply, None

        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            try: msg = json.loads(body).get("error", {}).get("message", str(e))
            except: msg = str(e)
            if e.code == 429:
                last_err = f"Rate limit ({try_model}): {msg}"
                log(f"[CLAUDEX] 429 rate limit: {msg}")
                continue
            elif e.code == 401:
                cfg["status"] = "invalid"; save_claudex_config(cfg)
                log(f"[CLAUDEX] 401 invalid token")
                with lock:
                    if ai_sessions["claudex"].get(session_key): ai_sessions["claudex"][session_key].pop()
                return None, f"ClaudeX Token invalid! Update: `/claudexset <token>`"
            elif e.code in (400, 403, 422):
                last_err = f"Model {try_model} error ({e.code}): {msg}"
                log(f"[CLAUDEX] {e.code} error, trying fallback model...")
                continue
            last_err = f"ClaudeX Error ({e.code}): {msg}"
            log(f"[CLAUDEX] HTTP {e.code}: {msg}")
            continue
        except Exception as e:
            last_err = f"{try_model}: {str(e)}"
            log(f"[CLAUDEX] Exception: {str(e)}")
            continue

    # Semua gagal
    with lock:
        if ai_sessions["claudex"].get(session_key): ai_sessions["claudex"][session_key].pop()
    cfg["status"] = "limit"; save_claudex_config(cfg)
    return None, last_err

def gemini_chat_sync(session_key,user_text,uid):
    lock=get_ai_lock("gemini",session_key)
    with lock:
        if session_key not in ai_sessions["gemini"]: ai_sessions["gemini"][session_key]=[]
        ai_sessions["gemini"][session_key].append({"role":"user","parts":[{"text":user_text}]})
        if len(ai_sessions["gemini"][session_key])>AI_MAX_HIST:
            ai_sessions["gemini"][session_key]=ai_sessions["gemini"][session_key][-AI_MAX_HIST:]
        history=list(ai_sessions["gemini"][session_key])
    pref=get_user_pref(uid); apis=load_apis()
    if not apis:
        with lock:
            if ai_sessions["gemini"].get(session_key): ai_sessions["gemini"][session_key].pop()
        return None,"Belum ada API key Gemini! Tambahin pake `/apiplus` 😅"
    tried=set(); key,idx=get_active_gemini(pref.get("preferred"))
    while key and idx not in tried:
        tried.add(idx)
        payload=json.dumps({"system_instruction":{"parts":[{"text":build_system_prompt(SYSTEM_PROMPTS["gemini"],uid,"gemini")}]},"contents":history}).encode()
        req=urllib.request.Request(f"{GEMINI_URL}?key={key}",data=payload,headers={"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(req,timeout=30) as r: data=json.loads(r.read())
            reply=data["candidates"][0]["content"]["parts"][0]["text"]
            with api_lock: a=load_apis(); a[idx]["status"]="valid"; save_apis(a)
            with lock: ai_sessions["gemini"][session_key].append({"role":"model","parts":[{"text":reply}]})
            return reply,None
        except urllib.error.HTTPError as e:
            body=e.read().decode(errors="replace")
            try: msg=json.loads(body).get("error",{}).get("message",str(e))
            except: msg=str(e)
            if e.code==429:
                with api_lock: a=load_apis(); a[idx]["status"]="limit"; save_apis(a)
                remaining=[i for i in range(len(apis)) if i not in tried and apis[i].get("status")!="invalid"]
                if not remaining: break
                idx=remaining[0]; key=apis[idx]["key"]
            else:
                with lock:
                    if ai_sessions["gemini"].get(session_key): ai_sessions["gemini"][session_key].pop()
                return None,f"Error: {msg}"
        except Exception as e:
            with lock:
                if ai_sessions["gemini"].get(session_key): ai_sessions["gemini"][session_key].pop()
            return None,str(e)
    with lock:
        if ai_sessions["gemini"].get(session_key): ai_sessions["gemini"][session_key].pop()
    return None,"Semua API key Gemini lagi limit 😭"

def cf_chat_sync(model_type,session_key,user_text,uid=0):
    idx=min(get_config(f"cf_{model_type}_version",0),len(CF_MODELS[model_type])-1)
    model_name,model_id=CF_MODELS[model_type][idx]
    lock=get_ai_lock(model_type,session_key)
    with lock:
        if session_key not in ai_sessions[model_type]: ai_sessions[model_type][session_key]=[]
        ai_sessions[model_type][session_key].append({"role":"user","content":user_text})
        if len(ai_sessions[model_type][session_key])>AI_MAX_HIST:
            ai_sessions[model_type][session_key]=ai_sessions[model_type][session_key][-AI_MAX_HIST:]
        messages=[{"role":"system","content":build_system_prompt(get_cf_system_prompt(model_id),uid,model_type)}]+list(ai_sessions[model_type][session_key])
    cf_apis=load_cf_apis()
    if not cf_apis:
        with lock:
            if ai_sessions[model_type].get(session_key): ai_sessions[model_type][session_key].pop()
        return None,model_name,"Belum ada CF API! Tambahin pake `/cfapiplus` 😅"
    tried=set(); account_id,token,i=get_active_cf()
    while account_id and i not in tried:
        tried.add(i)
        url=f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model_id}"
        payload=json.dumps({"messages":messages,"max_tokens":2048}).encode()
        req=urllib.request.Request(url,data=payload,headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(req,timeout=60) as r: data=json.loads(r.read())
            if data.get("success"):
                res=data.get("result",{}); reply=res.get("response") or res.get("generated_text","")
                reply=re.sub(r'<think>.*?</think>','',reply,flags=re.DOTALL).strip()
                # Qwen3 thinking leak — hapus paragraf reasoning sebelum jawaban
                reply=re.sub(r'^(Okay|Alright|Let me|I need|The user)[^\n]*\n','',reply,flags=re.MULTILINE).strip()
                with cf_lock: a=load_cf_apis(); a[i]["status"]="valid"; save_cf_apis(a)
                with lock: ai_sessions[model_type][session_key].append({"role":"assistant","content":reply})
                return reply,model_name,None
            err=data.get("errors",[{}]); return None,model_name,err[0].get("message","Unknown") if err else "Unknown"
        except urllib.error.HTTPError as e:
            body=e.read().decode(errors="replace")
            try: msg=json.loads(body).get("errors",[{}])[0].get("message",str(e))
            except: msg=str(e)
            if e.code==429:
                with cf_lock: a=load_cf_apis(); a[i]["status"]="limit"; save_cf_apis(a)
                remaining=[j for j in range(len(cf_apis)) if j not in tried and cf_apis[j].get("status")!="invalid"]
                if not remaining: break
                i=remaining[0]; account_id=cf_apis[i]["account_id"]; token=cf_apis[i]["token"]
            else:
                with lock:
                    if ai_sessions[model_type].get(session_key): ai_sessions[model_type][session_key].pop()
                return None,model_name,f"Error: {msg}"
        except Exception as e:
            with lock:
                if ai_sessions[model_type].get(session_key): ai_sessions[model_type][session_key].pop()
            return None,model_name,str(e)
    with lock:
        if ai_sessions[model_type].get(session_key): ai_sessions[model_type][session_key].pop()
    return None,model_name,"Semua CF account lagi limit 😭"

app=Client(
    "erlandi_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    workdir=str(BASE_DIR),
    workers=16,
    sleep_threshold=30,
)

def cmd(*commands):
    """Filter command — pakai filters.command bawaan Pyrogram"""
    return filters.command(list(commands))

def get_args(message):
    """Ambil argumen setelah command"""
    # Cara 1: dari filters.command
    if message.command and len(message.command) > 1:
        return " ".join(message.command[1:])
    # Cara 2: manual dari message.text
    text = message.text or message.caption or ""
    if text:
        parts = text.strip().split(None, 1)
        if len(parts) > 1:
            # Hapus @botname jika ada di bagian pertama
            return parts[1].strip()
    return ""

async def _bot_reply(message, text, markup=None, **kwargs):
    try:
        return await _send_long(message, str(text), markup=markup)
    except Exception as e1:
        log(f"[REPLY_ERR1] {e1}")
        plain = re.sub(r'[`*_\[\]()]', '', str(text))
        try:
            return await _send_long(message, plain, markup=markup)
        except Exception as e2:
            log(f"[REPLY_ERR2] {e2}")

async def _send_loading(message, text):
    return await message.reply(text)

async def _edit_or_reply(loading_msg, text, markup=None):
    text = str(text)
    CHUNK = 4000
    try:
        if len(text) <= CHUNK:
            try:
                return await loading_msg.edit_text(text, reply_markup=markup, disable_web_page_preview=True)
            except Exception:
                plain = re.sub(r'[`*_\[\]()]', '', text)
                return await loading_msg.edit_text(plain, reply_markup=markup, disable_web_page_preview=True)
        else:
            # Teks panjang: delete loading dulu, lalu send_long ke chat
            try:
                await loading_msg.delete()
            except Exception:
                pass
            return await _send_long(loading_msg, text, markup=markup)
    except Exception:
        # Fallback: delete loading, reply baru
        try:
            await loading_msg.delete()
        except Exception:
            pass
        return await _send_long(loading_msg, text, markup=markup)

async def _send_long(message, text, markup=None):
    """Kirim teks panjang sebagai multiple message (spam), bukan file."""
    CHUNK = 4000
    text = str(text)
    if len(text) <= CHUNK:
        try:
            return await message.reply(text, reply_markup=markup, disable_web_page_preview=True)
        except:
            plain = re.sub(r'[`*_[]()]', '', text)
            return await message.reply(plain, reply_markup=markup, disable_web_page_preview=True)
    # Split per baris dulu, jangan potong di tengah
    chunks = []
    cur = ""
    for line in text.split("\n"):
        if len(cur) + len(line) + 1 > CHUNK:
            if cur:
                chunks.append(cur)
            cur = line
        else:
            cur += ("\n" if cur else "") + line
    if cur:
        chunks.append(cur)
    last = None
    for chunk in chunks:
        try:
            last = await message.reply(chunk, disable_web_page_preview=True)
        except:
            plain = re.sub(r'[`*_[]()]', '', chunk)
            try: last = await message.reply(plain, disable_web_page_preview=True)
            except: pass
    return last


def btn(text,callback=None,url=None,style=None):
    if url: return InlineKeyboardButton(text,url=url)
    b = InlineKeyboardButton(text,callback_data=callback)
    if style: b.style = style  # "primary"=biru, "success"=hijau, "danger"=merah
    return b
def ikb(rows): return InlineKeyboardMarkup(rows)

async def edit_with_color(msg, text, rows_data, parse_mode="markdown"):
    """Kirim/edit pesan dengan colored inline keyboard via raw Bot API"""
    keyboard = []
    for row in rows_data:
        kb_row = []
        for b in row:
            item = {"text": b["text"]}
            if b.get("url"):
                item["url"] = b["url"]
            else:
                item["callback_data"] = b.get("callback","noop")
            if b.get("style"):
                item["style"] = b["style"]
            kb_row.append(item)
        keyboard.append(kb_row)
    payload = {
        "chat_id": msg.chat.id,
        "message_id": msg.id,
        "text": text,
        "parse_mode": "Markdown",
        "reply_markup": {"inline_keyboard": keyboard}
    }
    try:
        import aiohttp as _aiohttp
        async with _aiohttp.ClientSession() as session:
            async with session.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/editMessageText",
                json=payload
            ) as r:
                return await r.json()
    except Exception as e:
        return None

async def send_with_color(chat_id, text, rows_data, parse_mode="Markdown"):
    """Kirim pesan baru dengan colored inline keyboard via raw Bot API"""
    keyboard = []
    for row in rows_data:
        kb_row = []
        for b in row:
            item = {"text": b["text"]}
            if b.get("url"):
                item["url"] = b["url"]
            else:
                item["callback_data"] = b.get("callback","noop")
            if b.get("style"):
                item["style"] = b["style"]
            kb_row.append(item)
        keyboard.append(kb_row)
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": parse_mode,
        "reply_markup": {"inline_keyboard": keyboard}
    }
    try:
        import aiohttp as _aiohttp
        async with _aiohttp.ClientSession() as session:
            async with session.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
                json=payload
            ) as r:
                return await r.json()
    except Exception as e:
        return None
async def get_target(client,message):
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user
    if not get_args(message):
        try: return await client.get_users(get_args(message))
        except: pass
    return None

# ─── MENU INLINE KEYBOARD ──────────────────────────────────────────────────

MENU_TEXT = {
    "main": "**⚡ {name}**\n`{ver}` — Online ✅",
    "ai": "**🤖 AI Agent**\n\nPilih model AI:",
    "ai_gemini": "**✨ Gemini — Google DeepMind**\n\n"
            "`/ai <tanya>` — Chat\n"
            "`/ai s <tanya>` — Chat + suara\n"
            "`/aiclr` — Hapus riwayat\n\n"
            "**🔑 API Key:**\n"
            "`/apiplus <key>` — Tambah key\n"
            "`/apilist` `/apiset <idx>` `/apiauto` — Kelola keys",
    "ai_gpt": "**💬 GPT — OpenAI**\n\n"
            "`/gpt <tanya>` — Chat\n"
            "`/gpt s <tanya>` — Chat + suara\n"
            "`/gptclr` — Hapus riwayat\n\n"
            "**🔑 API Key (Owner):**\n"
            "`/gptplus <key>` — Tambah key\n"
            "`/gptlist` `/gptdel <idx>` `/gptcheck`",
    "ai_gptx": "**⚡ GPTX VibeDev — Multi-Model**\n\n"
            "**Chat & Vision:**\n"
            "`/gptx <tanya>` — Chat\n"
            "`/gptx s <tanya>` — Chat + suara\n"
            "`/gptx` + foto → analisis gambar\n\n"
            "**File & Dokumen:**\n"
            "`/gptx` + reply file → analisis\n"
            "`/gptx summarize/review/fix/optimize` + file\n\n"
            "**Translate:**\n"
            "`/gptx translate ke <bahasa>` + teks\n\n"
            "**Config:**\n"
            "`/gptxmodel` — Pilih model (13 model)\n"
            "`/gptxclr` — Hapus riwayat\n"
            "`/gptxinfo` — Status & info",
    "ai_claudex": "**🧠 ClaudeX — Anthropic Proxy**\n\n"
            "**Chat & Vision:**\n"
            "`/claudex <tanya>` — Chat\n"
            "`/claudex s <tanya>` — Chat + suara\n"
            "`/claudex` + foto → analisis gambar\n\n"
            "**File & Dokumen:**\n"
            "`/claudex` + reply file → analisis\n"
            "`/claudex summarize/review/fix/optimize` + file\n\n"
            "**Translate:**\n"
            "`/claudex translate ke <bahasa>` + teks\n\n"
            "**Config:**\n"
            "`/claudexmodel` — Pilih model (Opus/Sonnet)\n"
            "`/claudexclr` — Hapus riwayat\n"
            "`/claudexinfo` — Status & info",
    "ai_claude": "**🔮 Claude — Anthropic**\n\n"
            "**Chat:**\n"
            "`/claude <tanya>` — Chat\n"
            "`/claude s <tanya>` — Chat + suara\n"
            "`/claude` + reply foto → analisis gambar\n"
            "`/claude` + reply file → review kode\n"
            "`/claudeclr` — Hapus riwayat\n\n"
            "**Code Tools:**\n"
            "`/clauderun <kode>` — Eksekusi\n"
            "`/claudefix <kode>` — Fix & debug\n"
            "`/claudegen <desk>` — Generate kode\n"
            "`/clauderefactor <kode>` — Refactor\n"
            "`/claudeexplain <kode>` — Jelaskan\n"
            "`/claudeconvert <lang> <kode>` — Convert\n"
            "`/claudetest <kode>` — Unit test\n"
            "`/claudedoc <kode>` — Dokumentasi\n"
            "`/claudeoptimize <kode>` — Optimasi\n"
            "`/claudesql <desk>` — SQL query\n"
            "`/clauderegex <desk>` — Regex\n"
            "`/claudeapi <desk>` — REST API\n\n"
            "**🔑 API Key (Owner):**\n"
            "`/claudeplus <key>` — Tambah key\n"
            "`/claudelist` `/claudedel <idx>` `/claudecheck`",
    "ai_llama": "**🦙 Llama — Meta AI**\n\n"
            "`/llama <tanya>` — Chat (Llama 3.3 70B)\n"
            "`/llama s <tanya>` — Chat + suara\n"
            "`/aiclr` — Hapus riwayat\n\n"
            "Model: `Llama 3.3 70B` via Cloudflare AI",
    "ai_qwen": "**🐉 Qwen — Alibaba Cloud**\n\n"
            "`/qwen <tanya>` — Chat (Qwen 3 30B)\n"
            "`/qwen s <tanya>` — Chat + suara\n"
            "`/aiclr` — Hapus riwayat\n\n"
            "Model: `Qwen 3 30B` via Cloudflare AI",
    "ai_deepseek": "**🌊 DeepSeek — DeepSeek AI**\n\n"
            "`/deepseek <tanya>` — Chat (DeepSeek R1)\n"
            "`/deepseek s <tanya>` — Chat + suara\n"
            "`/aiclr` — Hapus riwayat\n\n"
            "Model: `DeepSeek R1 Qwen 32B` via Cloudflare AI",
    "gptx": "**⚡ GPTX VibeDev**\n\nGunakan `/gptx` untuk chat.",
    "claudex": "**🧠 ClaudeX Proxy**\n\nGunakan `/claudex` untuk chat.",
     "tools":"**🛠 Tools**\n\n"
             "**📢 Konversi & Generate:**\n"
             "`/tts <teks>` — Text to Speech\n"
             "`/translate <lang> <teks>` — Terjemah teks\n"
             "`/base64 <teks>` — Encode ke Base64\n"
             "`/decode <teks>` — Decode dari Base64\n"
             "`/qr <teks>` — Buat QR code\n"
             "`/carbon <kode>` — Kode → gambar cantik\n\n"
             "**🌐 Web & URL:**\n"
             "`/ss <url>` — Screenshot website\n"
             "`/short <url>` — Perpendek URL\n"
             "`/paste <teks>` — Upload ke Telegraph\n\n"
             "**🖼 Image Gen:**\n"
             "`/banana <prompt>` — Imagen 4.0 (Gemini)\n"
             "`/banana_edit <prompt>` + foto — Edit gambar\n"
             "`/img <prompt>` — Stable Diffusion (CF)\n"
             "`/imagine <prompt>` — AI image (Gemini/CF)\n"
             "`/imginfo` — Info model image\n"
             "`/imgset <n>` — Pilih model (1-4)\n"
             "`/stability <prompt>` — Stability AI\n"
             "`/stability2img <prompt>` + foto — Image-to-image\n\n"
             "**🔧 Utilitas:**\n"
             "`/calc <ekspresi>` — Kalkulator\n"
             "`/weather <kota>` — Info cuaca\n"
             "`/speedtest` — Speed test internet\n"
             "`/speed` — Quick speed test\n"
             "`/netping` — Network latency\n"
             "`/convert <nilai> <dari> <ke>` — Konversi satuan/mata uang\n"
             "`/jadwal <tgl>` — Jadwal sholat",
     "net":"**🌐 Network & OSINT**\n\n"
             "**🔍 Recon:**\n"
             "`/ip <IP/domain>` — Info IP & geolokasi\n"
             "`/ipinfo <IP>` — IP lookup detail\n"
             "`/whois <domain>` — WHOIS lookup\n"
             "`/dns <domain>` — DNS records (A/MX/NS/TXT)\n"
             "`/asn <IP/ASN>` — Info ASN\n"
             "`/ping2 <host>` — Ping host\n"
             "`/port <host> <port>` — Cek port\n"
             "`/portcheck <host>` — Port scanner\n"
             "`/subnet <IP/CIDR>` — Subnet calculator\n"
             "`/urlinfo <url>` — Header & redirect info\n"
             "`/checkurl <url>` — Cek redirect URL\n\n"
             "**👤 OSINT:**\n"
             "`/username <nama>` — Cek username di semua platform\n"
             "`/email <email>` — Validasi & info email\n"
             "`/emailcheck <email>` — Deep email checker\n"
             "`/phone <nomor>` — Info nomor telepon\n"
             "`/faker` — Generate identitas palsu\n"
             "`/exif` — Baca EXIF foto _(reply foto)_\n"
             "`/fakeid` — Generate fake identity detail",
    "dl":"**📥 Download**\n\n"
            "`/yt <url>` — YouTube MP3/Video\n"
            "`/ig <url>` — Instagram foto/video\n"
            "`/tt <url>` — TikTok video",
     "game":"**💹 Finansial & Berita**\n\n"
             "**💰 Keuangan:**\n"
             "`/crypto <coin>` — Harga crypto real-time\n"
             "`/kurs <from> <to>` — Kurs mata uang\n"
             "`/convert <nilai> <dari> <ke>` — Konverter\n\n"
             "**💳 Stripe Tools:**\n"
             "`/chk <nomor>` — CC check via Stripe\n"
             "`/setpk <key>` — Set Stripe publishable key\n"
             "`/scrapepk <url>` — Scrape PK dari URL\n\n"
             "**📰 Info:**\n"
             "`/news` — Berita terkini Indonesia\n"
             "`/berita` — Berita Indonesia\n"
             "`/map <lokasi>` — Google Maps",
     "fun":  "**🎭 Fun**\n\n"
             "**🎮 Games:**\n"
             "`/sk` `/wordchain` — Sambung kata\n"
             "`/truth` — Truth question\n"
             "`/dare` — Dare challenge\n"
             "`/ship @user1 @user2` — Ship meter 💘\n"
             "`/rate` — Rate random\n"
             "`/iq` — Test IQ palsu\n"
             "`/dice` `/dadu` — Lempar dadu 🎲\n"
             "`/coin` `/lempar` — Koin tos 🪙\n\n"
             "**😂 Hiburan:**\n"
             "`/meme` — Random meme\n"
             "`/joke` — Random joke\n"
             "`/slap` — Tampar user _(reply)_\n"
             "`/hack <target>` — Animasi hacking\n"
             "`/curry` — 🔥 Curry sticker\n\n"
             "**🖼 Sticker:**\n"
             "`/sticker` — Menu sticker\n"
             "`/sticker getid` — Ambil file_id sticker\n\n"
             "**💤 AFK:**\n"
             "`/afk <alasan>` — Set AFK\n"
             "`/afkoff` — Matikan AFK",
     "wibu": "**🤡 Otaku Zone**\n\n"
             "**🎌 Anime & Manga:**\n"
             "`/anime <judul>` — Info & sinopsis anime\n"
             "`/manga <judul>` — Info manga\n"
             "`/ongoing` — Anime ongoing musim ini\n"
             "`/musim` `/season` — Anime season list\n"
             "`/quote` — Quote anime random\n\n"
             "**🖼 Waifu & SFW:**\n"
             "`/waifu` — Random waifu\n"
             "`/waifu <kategori>` — Waifu by kategori\n"
             "`/neko` — Random catgirl\n"
             "`/kitsune` — Random foxgirl\n\n"
             "**🔞 NSFW:**\n"
             "`/lewd` — Lewd waifu\n"
             "`/hentai [kategori]` — Hentai by kategori\n"
             "`/hentailist` `/hlist` — Semua kategori\n"
             "`/gifhentai` `/hgif` — Hentai GIF\n"
             "`/r34 <tag>` — Rule34 by tag\n"
             "`/doujin <judul>` `/nhentai <kode>` — Cari doujin\n\n"
             "**🎵 Musik:**\n"
             "`/music <judul>` — Cari & download lagu\n"
             "`/music <judul> - <artis>` — Lebih spesifik",
     "search":"**🔍 Cari**\n\n"
             "`/wiki <topik>` `/wikipedia <t>` — Wikipedia\n"
             "`/github <username>` — Profil GitHub\n"
             "`/github <user/repo>` — Info repo\n"
             "`/ghrepo <keyword>` — Cari repo GitHub",
     "group":"**👥 Grup Admin**\n\n"
             "**🚫 Moderasi:**\n"
             "`/kick` — Kick user _(reply)_\n"
             "`/ban` `/unban` — Ban/unban permanen\n"
             "`/tban <waktu>` — Ban sementara _(reply)_\n"
             "`/mute` `/unmute` — Bisukan user\n"
             "`/tmute <waktu>` — Bisukan sementara _(reply)_\n"
             "`/warn` `/warns` `/resetwarn` — Sistem peringatan\n"
             "`/setwarnlimit <n>` — Set batas warn\n"
             "`/warnmode kick/ban/mute` — Mode hukuman\n\n"
             "**🔒 Kontrol Grup:**\n"
             "`/lock <tipe>` `/unlock <tipe>` — Kunci jenis konten\n"
             "`/locks` — Lihat status lock\n"
             "`/slowmode <detik>` — Atur slow mode\n"
             "`/antilink on/off` — Anti link\n"
             "`/setflood <n>` `/flood` — Set & lihat anti flood\n"
             "`/addblacklist <kata>` `/unblacklist <kata>` `/rbl <kata>` — Blacklist kata\n"
             "`/blacklist` `/bl` — Lihat daftar blacklist\n"
             "`/blacklistmode ban/kick/mute` `/blmode` — Mode hukuman blacklist\n\n"
             "**📋 Manajemen:**\n"
             "`/promote` `/demote` — Atur admin\n"
             "`/title <teks>` — Set title admin _(reply)_\n"
             "`/pin` `/unpin` — Pin pesan\n"
             "`/purge` — Hapus banyak pesan\n"
             "`/del` — Hapus 1 pesan _(reply)_\n\n"
             "**💬 Pesan Otomatis:**\n"
             "`/welcome <teks>` — Set pesan sambutan\n"
             "`/goodbye <teks>` — Set pesan perpisahan\n"
             "`/rules` `/setrules` `/resetrules` `/clearrules` — Rules grup\n"
             "`/filter <kata> <balas>` — Auto filter\n"
             "`/addfilter` `/delfilter` — Tambah/hapus filter\n"
             "`/filters` `/filterlist` `/stop <kata>` — Kelola filter\n"
             "`/save <nama> <teks>` — Simpan catatan\n"
             "`/get <nama>` `/notes` `/delnote` — Kelola catatan\n\n"
             "**📊 Statistik & Log:**\n"
             "`/chatinfo` — Info grup\n"
             "`/admins` `/adminlist` — Daftar admin\n"
             "`/topactive` `/top` `/leaderboard` — Top member aktif\n"
             "`/resetcount` — Reset hitungan aktivitas\n"
             "`/report` `/reports` — Laporan pesan\n"
             "`/setlog <channel>` `/unsetlog` `/dellog` `/logchan` — Log channel\n"
             "`/gban <id>` `/ungban` `/gbans` `/gbanlist` — Global ban",
     "twofa": "**🔐 2FA Generator**\n\n"
             "`/2fa` — Buka app 2FA\n"
             "`/2fa <secret>` — Generate kode langsung\n"
             "`/otp <secret>` `/totp <secret>` — OTP langsung",
    "music": "**🎵 Musik**\n\n"
            "`/music <judul lagu>` — Cari lagu\n"
            "`/music <judul> - <artis>` — Lebih spesifik\n\n"
            "Hasil muncul sebagai pilihan, klik untuk download **MP3** atau **MP4**.\n\n"
            "**Contoh:**\n"
            "`/music Gurenge LiSA`\n"
            "`/music Idol YOASOBI`\n"
            "`/music Shape of You`",
     "owner":"**👑 Owner Commands**\n\n"
             "**🤖 Bot:**\n"
             "`/admin` — Panel status bot\n"
             "`/restart` — Restart bot\n"
             "`/update` — Update bot.py dari file\n"
             "`/broadcast <pesan>` — Blast ke semua chat\n"
             "`/addsudo <id>` `/delsudo <id>` `/sudolist` — Kelola sudo\n\n"
             "**🔑 API Keys:**\n"
             "`/apiplus <key>` `/apilist` `/apiset <idx>` `/apiauto` — Gemini keys\n"
             "`/cfapiplus <id+token>` `/cfapilist` `/cfapidel` — CF keys\n"
             "`/gptplus <key>` `/gptlist` `/gptdel` `/gptcheck` `/gptmodels` — GPT keys\n"
             "`/claudeplus <key>` `/claudelist` `/claudedel` `/claudecheck` — Claude keys\n"
             "`/ailist` — Semua AI keys\n\n"
             "**⚙️ Config:**\n"
             "`/settings` — Pengaturan model AI\n"
             "`/addtoken <token>` — Tambah bot token\n"
             "`/setsave` — Set save directory\n"
             "`/cancel` — Batalkan aksi pending\n\n"
             "**💻 Shell:**\n"
             "`/r` `/run <cmd>` — Jalankan shell command\n"
             "`/exec <cmd>` `/bash <cmd>` `/sh <cmd>` — Shell execute\n"
             "`/ls [path]` — List direktori\n"
             "`/cat <file>` — Baca file\n"
             "`/cd <path>` — Ganti direktori\n"
             "`/ps` — List proses\n"
             "`/kill <pid>` — Kill proses\n"
             "`/env` — Lihat environment vars\n"
             "`/upload` — Upload file ke server _(reply file)_\n"
             "`/dl <url>` — Download file ke server\n"
             "`/cron` — Kelola cron jobs",
     "hacktools":"**💀 Hack Tools**\n\n"
             "**🌐 Network Recon:**\n"
             "`/ip <IP/domain>` — Info IP & geolokasi\n"
             "`/ipinfo <IP>` — IP detail lookup\n"
             "`/whois <domain>` — WHOIS lookup\n"
             "`/dns <domain>` — DNS records\n"
             "`/asn <IP/ASN>` — Info ASN\n"
             "`/ping2 <host>` — Ping\n"
             "`/port <host> <port>` — Cek port\n"
             "`/portcheck <host>` — Port scanner\n"
             "`/subnet <IP/CIDR>` — Subnet calculator\n"
             "`/urlinfo <url>` — Header & redirect\n"
             "`/checkurl <url>` — Redirect tracer\n\n"
             "**👤 OSINT:**\n"
             "`/username <nama>` — Username di semua platform\n"
             "`/email <email>` — Info & validasi\n"
             "`/emailcheck <email>` — Deep email validator\n"
             "`/phone <nomor>` — Info nomor telepon\n"
             "`/faker` — Generate identitas palsu\n"
             "`/fakeid` — Fake identity detail\n"
             "`/exif` — Extract EXIF foto\n\n"
             "**💳 Carding Tools:**\n"
             "`/bin <6-8 digit>` — BIN lookup\n"
             "`/ccgen <BIN>` — Generate CC (Luhn)\n"
             "`/chk <nomor>` — CC check via Stripe\n"
             "`/setpk <key>` — Set Stripe PK\n"
             "`/scrapepk <url>` — Scrape PK dari URL\n\n"
             "**🔐 Encode & Crypto:**\n"
             "`/hash <teks>` — MD5/SHA1/SHA256/SHA512\n"
             "`/base64 <teks>` — Encode Base64\n"
             "`/decode <teks>` — Decode Base64\n"
             "`/uuid` — Generate UUID v4\n"
             "`/totp <secret>` — Generate TOTP\n\n"
             "**📧 Utilitas:**\n"
             "`/tempmail` — Temporary email\n"
             "`/ss <url>` — Screenshot website\n"
             "`/speed` — Quick speed test\n"
              "`/netping` — Network latency",
     "info":"**ℹ️ Info & Utilitas**\n\n"
             "`/id` — Lihat ID user/grup/channel\n"
             "`/info` — Info lengkap user _(reply atau @mention)_\n"
             "`/alive` — Status bot & uptime\n"
             "`/ping` — Ping bot (latency)\n"
             "`/chatinfo` — Info grup saat ini\n"
             "`/top` `/leaderboard` — Top member aktif\n"
             "`/topactive` — Ranking aktivitas",
}

def menu_keyboard(page="main", uid=0):
    owner = is_owner(uid)
    if page == "main":
        rows = [
            [btn("🤖 AI Agent",callback="menu_ai"), btn("🎵 Musik",callback="menu_music")],
            [btn("🛠 Tools",callback="menu_tools"), btn("📥 Unduh",callback="menu_dl")],
            [btn("🔍 Cari",callback="menu_search"), btn("🌐 Network",callback="menu_net")],
            [btn("🎭 Fun",callback="menu_fun"), btn("🤡 Otaku",callback="menu_wibu")],
            [btn("👥 Grup",callback="menu_group"), btn("💹 Finansial",callback="menu_game")],
            [btn("🔐 2FA",callback="menu_twofa"), btn("💀 Hack Tools",callback="menu_hacktools")],
            [btn("ℹ️ Info",callback="menu_info"), btn("📊 Status",callback="menu_alive")],
            [btn("📝 Prompt",callback="menu_prompt")],
        ]
        if owner:
            rows.append([btn("👑 Owner",callback="menu_owner"), btn("⚙️ Settings",callback="menu_settings")])
        return ikb(rows)
    else:
        return ikb([[btn("‹ Back",callback="menu_main",style="danger")]])

def back_row_colored(callback="menu_main"):
    return [[{"text":"‹ Back","callback":callback,"style":"danger"}]]

def menu_rows_colored(uid=0):
    """Colored button rows untuk raw Bot API (Telegram 9.4+)"""
    owner = is_owner(uid)
    rows = [
        [{"text":"🤖 AI Agent","callback":"menu_ai","style":"success"},
         {"text":"🎵 Musik","callback":"menu_music","style":"success"}],
        [{"text":"🛠 Tools","callback":"menu_tools","style":"primary"},
         {"text":"📥 Unduh","callback":"menu_dl","style":"primary"}],
        [{"text":"🔍 Cari","callback":"menu_search","style":"primary"},
         {"text":"🌐 Network","callback":"menu_net","style":"primary"}],
        [{"text":"🎭 Fun","callback":"menu_fun","style":"primary"},
         {"text":"🤡 Otaku","callback":"menu_wibu","style":"primary"}],
        [{"text":"👥 Grup","callback":"menu_group","style":"primary"},
         {"text":"💹 Finansial","callback":"menu_game","style":"primary"}],
         [{"text":"🔐 2FA","callback":"menu_twofa","style":"success"},
          {"text":"💀 Hack Tools","callback":"menu_hacktools","style":"danger"}],
         [{"text":"ℹ️ Info","callback":"menu_info","style":"primary"},
          {"text":"📊 Status","callback":"menu_alive","style":"primary"}],
    ]
    if owner:
        rows.append([
            {"text":"👑 Owner","callback":"menu_owner","style":"danger"},
            {"text":"⚙️ Settings","callback":"menu_settings","style":"danger"}
        ])
    return rows

@app.on_message(cmd("2fa","totp","otp"))
async def twofa_handler(client, message):
    uid = message.from_user.id if message.from_user else 0
    try: await message.delete()
    except: pass

    secret = get_args(message).strip()
    if secret:
        import hmac as _hmac, hashlib as _hashlib, struct as _struct, time as _time
        def _totp(s):
            try:
                chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
                s = s.upper().replace(" ","").replace("=","")
                bits, val, out = 0, 0, []
                for c in s:
                    idx = chars.index(c)
                    val = (val << 5) | idx
                    bits += 5
                    if bits >= 8:
                        out.append((val >> (bits-8)) & 255)
                        bits -= 8
                key = bytes(out)
                counter = int(_time.time()) // 30
                msg = _struct.pack(">Q", counter)
                mac = _hmac.new(key, msg, _hashlib.sha1).digest()
                offset = mac[-1] & 0xf
                code = ((mac[offset] & 0x7f) << 24 | mac[offset+1] << 16 | mac[offset+2] << 8 | mac[offset+3]) % 1000000
                remaining = 30 - (int(_time.time()) % 30)
                return str(code).zfill(6), remaining
            except Exception:
                return None, None

        code, remaining = _totp(secret)
        if code:
            bar = "🟩" * int(remaining/30*10) + "⬜" * (10 - int(remaining/30*10))
            txt = "🔐 **Kode 2FA**\n\n`" + code + "`\n\n" + bar + "\n⏱ Berlaku `" + str(remaining) + "` detik lagi"
            is_pm = str(message.chat.type).lower() in ("private", "chattype.private")
            if is_pm:
                twofa_btn = btn("🔐 Buka 2FA App", url="https://2fa.erlandi.my.id/")
            else:
                me = await client.get_me()
                twofa_btn = btn("🔐 Buka 2FA App", url=f"https://t.me/{me.username}?start=2fa")
            await message.reply(txt, reply_markup=ikb([[twofa_btn]]))
        else:
            await message.reply("❌ Secret key tidak valid!\n\nFormat: `/2fa YOURSECRETKEY`")
        return

    # Tanpa argumen — buka Web App
    is_pm = str(message.chat.type).lower() in ("private", "chattype.private")
    if is_pm:
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔐 Buka 2FA Generator", web_app=WebAppInfo(url="https://2fa.erlandi.my.id/"))
        ]])
    else:
        me = await client.get_me()
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔐 Buka 2FA Generator", url=f"https://t.me/{me.username}?start=2fa")
        ]])
    await message.reply(
        "🔐 **2FA Generator**\n\n"
        "Simpan & generate kode TOTP/2FA langsung dari Telegram!\n\n"
        "✅ Data tersimpan di perangkat kamu\n"
        "✅ Tidak ada data dikirim ke server\n"
        "✅ Support banyak akun\n\n"
        "_Klik tombol untuk membuka app_",
        reply_markup=kb
    )

@app.on_message(cmd("start","help","menu"))
async def start_handler(client, message):
    uid = message.from_user.id if message.from_user else 0
    try: await message.delete()
    except: pass

    # Deep link: /start 2fa → langsung buka WebApp 2FA
    args = get_args(message).strip().lower()
    if args == "2fa":
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔐 Buka 2FA Generator", web_app=WebAppInfo(url="https://2fa.erlandi.my.id/"))
        ]])
        return await message.reply(
            "🔐 **2FA Generator**\n\n"
            "Simpan & generate kode TOTP/2FA langsung dari Telegram!\n\n"
            "✅ Data tersimpan di perangkat kamu\n"
            "✅ Tidak ada data dikirim ke server\n"
            "✅ Support banyak akun\n\n"
            "_Klik tombol untuk membuka app_",
            reply_markup=kb
        )

    text = MENU_TEXT["main"].format(name=BOT_NAME, ver=BOT_VERSION)
    chat_id = message.chat.id
    rows = menu_rows_colored(uid)
    result = await send_with_color(chat_id, text, rows)
    if not result or not result.get("ok"):
        await message.reply(text, reply_markup=menu_keyboard("main", uid))

@app.on_callback_query()
async def cb_handler(client, callback):
    import os
    data = callback.data or ""
    uid = callback.from_user.id if callback.from_user else 0

    if data == "menu_main":
        text = MENU_TEXT["main"].format(name=BOT_NAME, ver=BOT_VERSION)
        rows = menu_rows_colored(uid)
        result = await edit_with_color(callback.message, text, rows)
        if not result or not result.get("ok"):
            await callback.message.edit_text(text, reply_markup=menu_keyboard("main", uid))

    elif data == "menu_ai":
        text = MENU_TEXT["ai"]
        rows_c = [
            [{"text":"✨ Gemini","callback":"menu_ai_gemini","style":"success"},
             {"text":"💬 GPT","callback":"menu_ai_gpt","style":"success"}],
            [{"text":"⚡ GPTX","callback":"menu_ai_gptx","style":"success"},
             {"text":"🧠 ClaudeX","callback":"menu_ai_claudex","style":"success"}],
            [{"text":"🔮 Claude","callback":"menu_ai_claude","style":"primary"},
             {"text":"🦙 Llama","callback":"menu_ai_llama","style":"primary"}],
            [{"text":"🐉 Qwen","callback":"menu_ai_qwen","style":"primary"},
             {"text":"🌊 DeepSeek","callback":"menu_ai_deepseek","style":"primary"}],
            [{"text":"‹ Back","callback":"menu_main","style":"danger"}],
        ]
        r = await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"):
            await callback.message.edit_text(text, reply_markup=ikb([
                [btn("✨ Gemini",callback="menu_ai_gemini"), btn("💬 GPT",callback="menu_ai_gpt")],
                [btn("⚡ GPTX",callback="menu_ai_gptx"), btn("🧠 ClaudeX",callback="menu_ai_claudex")],
                [btn("🔮 Claude",callback="menu_ai_claude"), btn("🦙 Llama",callback="menu_ai_llama")],
                [btn("🐉 Qwen",callback="menu_ai_qwen"), btn("🌊 DeepSeek",callback="menu_ai_deepseek")],
                [btn("‹ Back",callback="menu_main",style="danger")],
            ]))

    elif data.startswith("menu_ai_") and data[5:] in MENU_TEXT:
        page = data[5:]
        text = MENU_TEXT[page]
        rows_c = back_row_colored("menu_ai")
        r = await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"):
            await callback.message.edit_text(text, reply_markup=ikb([[btn("‹ Back",callback="menu_ai",style="danger")]]))

    elif data.startswith("menu_") and data[5:] in MENU_TEXT:
        page = data[5:]
        text = MENU_TEXT[page]
        rows_c = back_row_colored("menu_main")
        r = await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"):
            await callback.message.edit_text(text, reply_markup=menu_keyboard(page, uid))

    elif data == "menu_gptx":
        gptx_cfg = load_gptx_config()
        gptx_st = "✅" if gptx_cfg.get("status")=="valid" else "⚠️" if gptx_cfg.get("status")=="limit" else "❌"
        midx = get_config("gptx_model_version", 0)
        mname = GPTX_MODELS[min(midx, len(GPTX_MODELS)-1)][0]
        text = MENU_TEXT["gptx"] + f"\n\n**Status:** {gptx_st} | **Model:** `{mname}`"
        rows_c = [
            [{"text":"🔄 Ganti Model","callback":"cfg_gptx","style":"success"},
             {"text":"📊 Info","callback":"gptx_info_cb","style":"primary"}],
            [{"text":"‹ Back","callback":"menu_main","style":"danger"}],
        ]
        r = await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"):
            await callback.message.edit_text(text, reply_markup=ikb([
                [btn("🔄 Ganti Model",callback="cfg_gptx",style="success"),
                 btn("📊 Info",callback="gptx_info_cb",style="primary")],
                [btn("‹ Back",callback="menu_main",style="danger")],
            ]))

    elif data == "gptx_info_cb":
        cfg = load_gptx_config()
        st = "✅" if cfg.get("status")=="valid" else "⚠️" if cfg.get("status")=="limit" else "❌"
        midx = get_config("gptx_model_version", 0)
        mname, mid = GPTX_MODELS[min(midx, len(GPTX_MODELS)-1)]
        text = (
            f"**⚡ GPTX VibeDev Status**\n\n"
            f"Status: {st}\n"
            f"URL: `{cfg.get('base_url','?')}`\n"
            f"Token: `{sensor_key(cfg.get('token','?'))}`\n"
            f"Model: `{mname}` (`{mid}`)\n"
            f"Total Models: `{len(GPTX_MODELS)}`"
        )
        rows_c = [
            [{"text":"🔄 Ganti Model","callback":"cfg_gptx","style":"success"}],
            [{"text":"🔍 Test Koneksi","callback":"api_gptx_test","style":"primary"}],
            [{"text":"‹ Back","callback":"menu_gptx","style":"danger"}],
        ]
        r = await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"):
            await callback.message.edit_text(text, reply_markup=ikb([
                [btn("🔄 Ganti Model",callback="cfg_gptx",style="success")],
                [btn("‹ Back",callback="menu_gptx",style="danger")],
            ]))

    elif data == "menu_claudex":
        claudex_cfg = load_claudex_config()
        claudex_st = "✅" if claudex_cfg.get("status")=="valid" else "⚠️" if claudex_cfg.get("status")=="limit" else "❌"
        midx = get_config("claudex_model_version", 0)
        mname = CLAUDEX_MODELS[min(midx, len(CLAUDEX_MODELS)-1)][0]
        text = MENU_TEXT["claudex"] + f"\n\n**Status:** {claudex_st} | **Model:** `{mname}`"
        rows_c = [
            [{"text":"🔄 Ganti Model","callback":"cfg_claudex","style":"success"},
             {"text":"📊 Info","callback":"claudex_info_cb","style":"primary"}],
            [{"text":"‹ Back","callback":"menu_main","style":"danger"}],
        ]
        r = await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"):
            await callback.message.edit_text(text, reply_markup=ikb([
                [btn("🔄 Ganti Model",callback="cfg_claudex",style="success"),
                 btn("📊 Info",callback="claudex_info_cb",style="primary")],
                [btn("‹ Back",callback="menu_main",style="danger")],
            ]))

    elif data == "claudex_info_cb":
        cfg = load_claudex_config()
        st = "✅" if cfg.get("status")=="valid" else "⚠️" if cfg.get("status")=="limit" else "❌"
        midx = get_config("claudex_model_version", 0)
        mname, mid = CLAUDEX_MODELS[min(midx, len(CLAUDEX_MODELS)-1)]
        text = (
            f"**🧠 ClaudeX Proxy Status**\n\n"
            f"Status: {st}\n"
            f"URL: `{cfg.get('base_url','?')}`\n"
            f"Token: `{sensor_key(cfg.get('token','?'))}`\n"
            f"Model: `{mname}` (`{mid}`)\n"
            f"API: Anthropic Messages\n"
            f"Total Models: `{len(CLAUDEX_MODELS)}`"
        )
        rows_c = [
            [{"text":"🔄 Ganti Model","callback":"cfg_claudex","style":"success"}],
            [{"text":"🔍 Test Koneksi","callback":"api_claudex_test","style":"primary"}],
            [{"text":"‹ Back","callback":"menu_claudex","style":"danger"}],
        ]
        r = await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"):
            await callback.message.edit_text(text, reply_markup=ikb([
                [btn("🔄 Ganti Model",callback="cfg_claudex",style="success")],
                [btn("‹ Back",callback="menu_claudex",style="danger")],
            ]))

    elif data == "menu_alive":
        apis=load_apis(); cf_apis=load_cf_apis()
        aktif_g=sum(1 for a in apis if a.get("status")=="valid")
        aktif_c=sum(1 for a in cf_apis if a.get("status")=="valid")
        aktif_gpt=sum(1 for a in load_gpt_apis() if a.get("status")=="valid")
        aktif_claude=sum(1 for a in load_claude_apis() if a.get("status")=="valid")
        gptx_cfg=load_gptx_config()
        gptx_st="✅" if gptx_cfg.get("status")=="valid" else "⚠️" if gptx_cfg.get("status")=="limit" else "❌"
        gptx_midx=get_config("gptx_model_version",0)
        gptx_mname=GPTX_MODELS[min(gptx_midx,len(GPTX_MODELS)-1)][0]
        claudex_cfg=load_claudex_config()
        claudex_st="✅" if claudex_cfg.get("status")=="valid" else "⚠️" if claudex_cfg.get("status")=="limit" else "❌"
        claudex_midx=get_config("claudex_model_version",0)
        claudex_mname=CLAUDEX_MODELS[min(claudex_midx,len(CLAUDEX_MODELS)-1)][0]
        text=(
            f"**📊 Status {BOT_NAME}**\n\n"
            f"⏱ Uptime : `{uptime_str()}`\n"
            f"🔑 Gemini : `{aktif_g}/{len(apis)}`\n"
            f"☁️ CF AI  : `{aktif_c}/{len(cf_apis)}`\n"
            f"✨ GPT    : `{aktif_gpt}/{len(load_gpt_apis())}`\n"
            f"🔮 Claude : `{aktif_claude}/{len(load_claude_apis())}`\n"
            f"⚡ GPTX   : {gptx_st} `{gptx_mname}`\n"
            f"🧠 ClaudeX: {claudex_st} `{claudex_mname}`\n"
            f"🔰 Sudo   : `{len(load_sudo())}`"
        )
        r2 = await edit_with_color(callback.message, text, back_row_colored("menu_main"))
        if not r2 or not r2.get("ok"):
            await callback.message.edit_text(text, reply_markup=ikb([[btn("‹ Back",callback="menu_main",style="danger")]]))

    elif data.startswith("2fa_"):
        import hmac as _hmac2, hashlib as _hashlib2, struct as _struct2, time as _time2
        def _totp2(s):
            try:
                chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
                s = s.upper().replace(" ","").replace("=","")
                bits, val, out = 0, 0, []
                for c in s:
                    idx = chars.index(c)
                    val = (val << 5) | idx
                    bits += 5
                    if bits >= 8:
                        out.append((val >> (bits-8)) & 255)
                        bits -= 8
                key = bytes(out)
                counter = int(_time2.time()) // 30
                msg = _struct2.pack(">Q", counter)
                mac = _hmac2.new(key, msg, _hashlib2.sha1).digest()
                offset = mac[-1] & 0xf
                code = ((mac[offset] & 0x7f) << 24 | mac[offset+1] << 16 | mac[offset+2] << 8 | mac[offset+3]) % 1000000
                remaining = 30 - (int(_time2.time()) % 30)
                return str(code).zfill(6), remaining
            except:
                return None, None

        # 2fa_gen_<nama>_<uid>
        if data.startswith("2fa_gen_"):
            parts = data[8:].rsplit("_", 1)
            name, cb_uid = parts[0], parts[1]
            if str(uid) != cb_uid:
                return await callback.answer("❌ Bukan akunmu!", show_alert=True)
            secret = twofa_get_secret(uid, name)
            if not secret:
                return await callback.answer("❌ Akun tidak ditemukan!", show_alert=True)
            code, remaining = _totp2(secret)
            if code:
                bar = "🟩" * int(remaining/30*10) + "⬜" * (10 - int(remaining/30*10))
                txt = "🔐 **Kode 2FA — " + name.title() + "**\n\n`" + code + "`\n\n" + bar + "\n⏱ Berlaku `" + str(remaining) + "` detik lagi"

                rows_c = [
                    [{"text":"🔄 Refresh","callback":f"2fa_gen_{name}_{uid}","style":"success"}],
                    [{"text":"🗑 Hapus","callback":f"2fa_del_{name}_{uid}","style":"danger"}],
                ]
                r = await edit_with_color(callback.message, txt, rows_c)
                if not r or not r.get("ok"):
                    await callback.message.edit_text(txt, reply_markup=ikb([
                        [btn("🔄 Refresh", callback=f"2fa_gen_{name}_{uid}", style="success")],
                        [btn("🗑 Hapus", callback=f"2fa_del_{name}_{uid}", style="danger")],
                    ]))
            else:
                await callback.answer("❌ Gagal generate kode!", show_alert=True)

        # 2fa_del_<nama>_<uid>
        elif data.startswith("2fa_del_") and not data.startswith("2fa_dellist_"):
            parts = data[8:].rsplit("_", 1)
            name, cb_uid = parts[0], parts[1]
            if str(uid) != cb_uid:
                return await callback.answer("❌ Bukan akunmu!", show_alert=True)
            if twofa_del_account(uid, name):
                await callback.answer(f"🗑 {name.title()} dihapus!", show_alert=True)
                await callback.message.edit_text(f"✅ Akun **{name.title()}** berhasil dihapus!")
            else:
                await callback.answer("❌ Akun tidak ditemukan!", show_alert=True)

        # 2fa_list_<uid>
        elif data.startswith("2fa_list_"):
            cb_uid = data[9:]
            if str(uid) != cb_uid:
                return await callback.answer("❌ Bukan akunmu!", show_alert=True)
            accounts = twofa_get_user(uid)
            if not accounts:
                return await callback.answer("📭 Belum ada akun tersimpan!", show_alert=True)
            rows_c = [[{"text":f"🔐 {n.title()}","callback":f"2fa_gen_{n}_{uid}","style":"success"}] for n in accounts]
            rows_c.append([{"text":"🗑 Hapus Akun","callback":f"2fa_dellist_{uid}","style":"danger"}])
            txt = "🔐 **Akun 2FA Tersimpan** (" + str(len(accounts)) + ")\n\n"
            txt += "\n".join("• `" + n.title() + "`" for n in accounts)
            txt += "\n\n_Klik untuk generate kode_"
            r = await edit_with_color(callback.message, txt, rows_c)
            if not r or not r.get("ok"):
                await callback.message.edit_text(txt, reply_markup=ikb([[btn(f"🔐 {n.title()}", callback=f"2fa_gen_{n}_{uid}", style="success")] for n in accounts]))

        # 2fa_dellist_<uid> — pilih akun yang mau dihapus
        elif data.startswith("2fa_dellist_"):
            cb_uid = data[12:]
            if str(uid) != cb_uid:
                return await callback.answer("❌ Bukan akunmu!", show_alert=True)
            accounts = twofa_get_user(uid)
            rows_c = [[{"text":f"🗑 {n.title()}","callback":f"2fa_del_{n}_{uid}","style":"danger"}] for n in accounts]
            rows_c.append([{"text":"‹ Back","callback":f"2fa_list_{uid}","style":"primary"}])
            r = await edit_with_color(callback.message, "🗑 **Pilih akun yang mau dihapus:**", rows_c)
            if not r or not r.get("ok"):
                await callback.message.edit_text("🗑 Pilih akun yang mau dihapus:", reply_markup=ikb([[btn(f"🗑 {n.title()}", callback=f"2fa_del_{n}_{uid}", style="danger")] for n in accounts]))

    elif data == "menu_twofa":
        is_pm = str(callback.message.chat.type).lower() in ("private", "chattype.private")
        if is_pm:
            twofa_btn = InlineKeyboardButton("🔐 Buka 2FA Generator", web_app=WebAppInfo(url=TWOFA_URL))
        else:
            me = await client.get_me()
            twofa_btn = InlineKeyboardButton("🔐 Buka 2FA Generator", url=f"https://t.me/{me.username}?start=2fa")
        kb = InlineKeyboardMarkup([
            [twofa_btn],
            [InlineKeyboardButton("‹ Back", callback_data="menu_main")]
        ])
        text = MENU_TEXT["twofa"]
        await callback.message.edit_text(text, reply_markup=kb)


    elif data == "menu_prompt":
        text = "📝 **Prompt Management**\n\nKelola system prompts."
        await callback.message.edit_text(text, reply_markup=ikb([
            [btn("📋 List Prompts",callback="prompt_list")],
            [btn("📥 Download",callback="prompt_download")],
            [btn("‹ Back",callback="menu_main")],
        ]))
    
    elif data == "prompt_list":
        from pathlib import Path
        p = load_prompts()
        text = "📋 **Prompts:**\n\n" + "\n".join([f"• `{k}`" for k in p.keys()]) if p else "❌ No prompts"
        await callback.message.edit_text(text, reply_markup=ikb([[btn("‹ Back",callback="menu_prompt")]]))
    
    elif data == "prompt_download":
        from pathlib import Path
        if Path(PROMPT_FILE).exists():
            await callback.message.reply_document(PROMPT_FILE)
            await callback.answer("✅ Sent")
        else:
            await callback.answer("❌ File not found", show_alert=True)

    elif data == "menu_settings":
        if not is_owner(uid):
            return await callback.answer("❌ Owner only!", show_alert=True)
        await _show_settings(callback.message, uid)

    elif data.startswith("music_"):
        parts = data.split("_")
        # music_dl_mp3_uid_idx atau music_cancel_uid
        if parts[1] == "cancel":
            cb_uid = int(parts[2]) if len(parts) > 2 else 0
            if cb_uid != uid: return await callback.answer("❌ Bukan requestmu!", show_alert=True)
            music_results.pop(uid, None)
            await callback.message.delete()
            return await callback.answer("Dibatalkan")

        if parts[1] == "dl":
            fmt = parts[2]  # mp3 atau mp4
            cb_uid = int(parts[3]) if len(parts) > 3 else 0
            idx = int(parts[4]) if len(parts) > 4 else 0
            if cb_uid != uid: return await callback.answer("❌ Bukan requestmu!", show_alert=True)
            results = music_results.get(uid, [])
            if not results or idx >= len(results):
                return await callback.answer("❌ Data expired, cari ulang!", show_alert=True)

            r = results[idx]
            url = r["url"]
            title = r["title"]
            await callback.message.edit_text(
                f"{'🎵' if fmt=='mp3' else '🎬'} _Downloading **{esc(title)}**..._\n⏳ Mohon tunggu"
            )
            await callback.answer()

            import tempfile, os as _os
            with tempfile.TemporaryDirectory() as tmpdir:
                if fmt == "mp3":
                    cmd_str = f'yt-dlp -x --audio-format mp3 --audio-quality 0 -o "{tmpdir}/%(title)s.%(ext)s" "{url}"'
                    ext = "mp3"
                else:
                    cmd_str = f'yt-dlp -f "bestvideo[height<=720]+bestaudio/best[height<=720]" -o "{tmpdir}/%(title)s.%(ext)s" "{url}"'
                    ext = "mp4"

                out, err, rc = run_cmd(cmd_str, timeout=120)
                if rc != 0:
                    return await callback.message.edit_text(f"❌ Download gagal!\n`{esc(err[:200])}`")

                files = [f for f in _os.listdir(tmpdir) if f.endswith((ext, "mp3", "mp4", "webm", "m4a"))]
                if not files:
                    return await callback.message.edit_text("❌ File tidak ditemukan setelah download!")

                fpath = _os.path.join(tmpdir, files[0])
                fsize = _os.path.getsize(fpath)
                if fsize > 50*1024*1024:
                    return await callback.message.edit_text("❌ File terlalu besar! (>50MB)")

                await callback.message.edit_text(f"{'🎵' if fmt=='mp3' else '🎬'} _Uploading **{esc(title)}**..._")
                if fmt == "mp3":
                    await callback.message.reply_audio(fpath, title=title, caption=f"🎵 {esc(title)}")
                else:
                    await callback.message.reply_video(fpath, caption=f"🎬 {esc(title)}")
                await callback.message.delete()

    elif data.startswith("yt_"):
        # yt_mp3_uid, yt_360_uid, dll
        parts=data.split("_")
        fmt=parts[1]; cb_uid=parts[2] if len(parts)>2 else "0"
        if cb_uid != str(uid):
            return await callback.answer("❌ Bukan requestmu!", show_alert=True)
        if fmt=="cancel":
            await callback.message.delete()
            return await callback.answer("Dibatalkan")

        FORMAT_MAP={
            "mp3": ("🎵 Audio MP3",  "-x --audio-format mp3", "mp3"),
            "360":  ("🎬 Video 360p", "-f bestvideo[height<=360]+bestaudio/best[height<=360]", "mp4"),
            "720":  ("📺 Video 720p", "-f bestvideo[height<=720]+bestaudio/best[height<=720]", "mp4"),
            "1080": ("🖥 Video 1080p","-f bestvideo[height<=1080]+bestaudio/best[height<=1080]", "mp4"),
        }
        if fmt not in FORMAT_MAP:
            return await callback.answer("Format tidak dikenal", show_alert=True)

        label, fmt_args, ext = FORMAT_MAP[fmt]
        url=get_config(f"yt_{uid}")
        if not url:
            return await callback.answer("❌ URL expired, kirim ulang /yt", show_alert=True)

        # Cek estimasi ukuran — alert jika terlalu besar
        try:
            import json as _json
            sz_data=get_config(f"yt_sz_{uid}")
            if sz_data:
                sizes=_json.loads(sz_data)
                sz=sizes.get(fmt,0)
                if sz>50*1024*1024:
                    return await callback.answer(
                        f"⚠️ Video ini terlalu besar (~{sz/1024/1024:.0f}MB)\n"
                        f"Limit bot Telegram max 50MB.\n"
                        f"Coba pilih resolusi lebih rendah!",
                        show_alert=True
                    )
        except: pass

        await callback.message.edit_text(f"{label}\n⏳ _Memproses..._", reply_markup=None)
        await callback.answer()

        import tempfile, os
        out,_,rc=run_cmd("which yt-dlp 2>/dev/null")
        ytdlp_bin=out.strip() if rc==0 and out.strip() else os.path.expanduser("~/.local/bin/yt-dlp")

        try:
            with tempfile.TemporaryDirectory() as tmp:
                await callback.message.edit_text(f"{label}\n📥 _Download sedang berjalan..._")
                if fmt=="mp3":
                    cmd_dl=f'{ytdlp_bin} -x --audio-format mp3 --audio-quality 0 --max-filesize 45m -o "{tmp}/%(title).80s.%(ext)s" "{url}" 2>&1'
                else:
                    cmd_dl=f'{ytdlp_bin} {fmt_args} --merge-output-format mp4 --max-filesize 45m --no-playlist -o "{tmp}/%(title).80s.%(ext)s" "{url}" 2>&1'
                dl_out,_,rc=run_cmd(cmd_dl, timeout=300)
                if rc!=0:
                    return await callback.message.edit_text(f"❌ Gagal download:\n`{dl_out[-300:]}`")
                files=[f for f in os.listdir(tmp)]
                if not files:
                    return await callback.message.edit_text("❌ File tidak ditemukan setelah download")
                fpath=os.path.join(tmp,files[0])
                fsize=os.path.getsize(fpath)
                if fsize>45*1024*1024:
                    return await callback.message.edit_text("❌ File terlalu besar untuk dikirim! Max 45MB\nCoba pilih resolusi lebih rendah.")
                await callback.message.edit_text(f"{label}\n📤 _Upload file ({fsize/1024/1024:.1f}MB)..._")
                title=files[0].rsplit(".",1)[0]
                if ext=="mp3":
                    await callback.message.reply_audio(fpath, title=title)
                else:
                    await callback.message.reply_video(fpath, caption=f"🎬 {esc(title)}")
                await callback.message.delete()
        except Exception as e:
            await callback.message.edit_text(f"❌ `{esc(str(e))}`")
        return

    elif data.startswith("cfg_") or data.startswith("api_"):
        if not is_owner(uid):
            return await callback.answer("❌ Owner only!", show_alert=True)
        await _handle_settings_cb(client, callback, data)

    await callback.answer()

async def _show_settings(message, uid):
    """Tampilkan menu settings utama"""
    gemini_apis=load_apis(); cf_apis=load_cf_apis(); gpt_apis=load_gpt_apis(); claude_apis=load_claude_apis()
    g_ok=sum(1 for a in gemini_apis if a.get("status")=="valid")
    g_lim=sum(1 for a in gemini_apis if a.get("status")=="limit")
    cf_ok=sum(1 for a in cf_apis if a.get("status")=="valid")
    gpt_ok=sum(1 for a in gpt_apis if a.get("status")=="valid")
    gpt_lim=sum(1 for a in gpt_apis if a.get("status")=="limit")
    cl_ok=sum(1 for a in claude_apis if a.get("status")=="valid")
    cl_lim=sum(1 for a in claude_apis if a.get("status")=="limit")

    def model_label(mt):
        idx=get_config(f"cf_{mt}_version",0)
        models=CF_MODELS.get(mt,[])
        return models[min(idx,len(models)-1)][0] if models else "?"

    cl_idx=get_config("claude_model_version",0)
    cl_model=CLAUDE_MODELS[min(cl_idx,len(CLAUDE_MODELS)-1)][0]
    cur_gem=get_config("gemini_model","gemini-2.5-flash")
    gptx_cfg=load_gptx_config()
    gptx_st="✅" if gptx_cfg.get("status")=="valid" else "⚠️" if gptx_cfg.get("status")=="limit" else "❌"
    gptx_midx=get_config("gptx_model_version",0)
    gptx_model=GPTX_MODELS[min(gptx_midx,len(GPTX_MODELS)-1)][0]
    claudex_cfg=load_claudex_config()
    claudex_st="✅" if claudex_cfg.get("status")=="valid" else "⚠️" if claudex_cfg.get("status")=="limit" else "❌"
    claudex_midx=get_config("claudex_model_version",0)
    claudex_model=CLAUDEX_MODELS[min(claudex_midx,len(CLAUDEX_MODELS)-1)][0]
    text=(
        "**⚙️ Settings**\n\n"
        f"🔵 Gemini  : `{g_ok}` ✅ `{g_lim}` ⚠️ — `{cur_gem}`\n"
        f"☁️ CF AI   : `{cf_ok}` ✅ — `{model_label('llama')}`\n"
        f"✨ GPT     : `{gpt_ok}` ✅ `{gpt_lim}` ⚠️\n"
        f"🔮 Claude  : `{cl_ok}` ✅ `{cl_lim}` ⚠️ — `{cl_model}`\n"
        f"⚡ GPTX    : {gptx_st} — `{gptx_model}`\n"
        f"🧠 ClaudeX : {claudex_st} — `{claudex_model}`\n"
    )
    rows=[
        [{"text":"🔵 Gemini API","callback":"api_gemini","style":"primary"}, {"text":"☁️ CF API","callback":"api_cf","style":"primary"}],
        [{"text":"✨ GPT API","callback":"api_gpt","style":"primary"}, {"text":"🔮 Claude API","callback":"api_claude","style":"primary"}],
        [{"text":"⚡ GPTX Config","callback":"api_gptx","style":"primary"}, {"text":"🧠 ClaudeX Config","callback":"api_claudex","style":"primary"}],
        [{"text":"🤖 Ganti Model AI","callback":"cfg_models","style":"success"}],
        [{"text":"🔍 Cek Semua API","callback":"api_checkall","style":"success"}],
        [{"text":"‹ Back","callback":"menu_main","style":"danger"}],
    ]
    r = await edit_with_color(message, text, rows)
    if not r or not r.get("ok"):
        await message.edit_text(text, reply_markup=ikb([
            [btn("🔵 Gemini API",callback="api_gemini",style="primary"), btn("☁️ CF API",callback="api_cf",style="primary")],
            [btn("✨ GPT API",callback="api_gpt",style="primary"), btn("🔮 Claude API",callback="api_claude",style="primary")],
            [btn("🤖 Ganti Model AI",callback="cfg_models",style="success")],
            [btn("🔍 Cek Semua API",callback="api_checkall",style="success")],
            [btn("‹ Back",callback="menu_main",style="danger")],
        ]))

async def _handle_settings_cb(client, callback, data):
    """Handle settings button presses"""
    uid = callback.from_user.id

    # ── Model selection ──
    if data == "cfg_models":
        def model_label(mt):
            idx=get_config(f"cf_{mt}_version",0)
            models=CF_MODELS.get(mt,[])
            return models[min(idx,len(models)-1)][0] if models else "?"
        cur_gem=get_config("gemini_model","gemini-2.5-flash")
        cl_idx=get_config("claude_model_version",0)
        cl_model=CLAUDE_MODELS[min(cl_idx,len(CLAUDE_MODELS)-1)][0]
        gptx_midx=get_config("gptx_model_version",0)
        gptx_model=GPTX_MODELS[min(gptx_midx,len(GPTX_MODELS)-1)][0]
        claudex_midx=get_config("claudex_model_version",0)
        claudex_model=CLAUDEX_MODELS[min(claudex_midx,len(CLAUDEX_MODELS)-1)][0]
        text=(
            "**🤖 Ganti Model AI**\n\n"
            f"Gemini: `{cur_gem}`\n"
            f"Claude: `{cl_model}`\n"
            f"GPTX: `{gptx_model}`\n"
            f"ClaudeX: `{claudex_model}`\n"
            f"Llama: `{model_label('llama')}`\n"
            f"Qwen: `{model_label('qwen')}`\n"
            f"DeepSeek: `{model_label('deepseek')}`"
        )
        rows=[
            [{"text":"🔵 Gemini","callback":"cfg_gemini","style":"primary"}, {"text":"🔮 Claude","callback":"cfg_claude","style":"primary"}],
            [{"text":"⚡ GPTX","callback":"cfg_gptx","style":"success"}, {"text":"🧠 ClaudeX","callback":"cfg_claudex","style":"success"}],
            [{"text":"🧠 DeepSeek","callback":"cfg_deepseek","style":"primary"}],
            [{"text":"🦙 Llama","callback":"cfg_llama","style":"primary"}, {"text":"🐉 Qwen","callback":"cfg_qwen","style":"primary"}],
            [{"text":"‹ Back","callback":"menu_settings","style":"danger"}],
        ]
        r = await edit_with_color(callback.message, text, rows)
        if not r or not r.get("ok"):
            await callback.message.edit_text(text, reply_markup=ikb([
                [btn("🔵 Gemini",callback="cfg_gemini",style="primary"), btn("🔮 Claude",callback="cfg_claude",style="primary")],
                [btn("⚡ GPTX",callback="cfg_gptx",style="success"), btn("🧠 ClaudeX",callback="cfg_claudex",style="success")],
                [btn("🧠 DeepSeek",callback="cfg_deepseek",style="primary")],
                [btn("🦙 Llama",callback="cfg_llama",style="primary"), btn("🐉 Qwen",callback="cfg_qwen",style="primary")],
                [btn("‹ Back",callback="menu_settings",style="danger")],
            ]))

    elif data == "cfg_gemini":
        gemini_opts=["gemini-2.5-flash","gemini-2.0-flash","gemini-1.5-flash","gemini-2.5-flash-lite","gemini-2.0-flash-lite","gemini-1.5-pro"]
        cur=get_config("gemini_model","gemini-2.5-flash")
        rows_c=[[{"text":f"{'✅ ' if m==cur else ''}{m}","callback":f"cfg_gemini_set_{i}","style":"success" if m==cur else "primary"}] for i,m in enumerate(gemini_opts)]
        rows_c.append([{"text":"‹ Back","callback":"cfg_models","style":"danger"}])
        r = await edit_with_color(callback.message, "**🔵 Pilih Gemini Model:**", rows_c)
        if not r or not r.get("ok"):
            rows=[[btn(f"{'✅ ' if m==cur else ''}{m}",callback=f"cfg_gemini_set_{i}")] for i,m in enumerate(gemini_opts)]
            rows.append([btn("‹ Back",callback="cfg_models",style="danger")])
            await callback.message.edit_text("**🔵 Pilih Gemini Model:**", reply_markup=ikb(rows))

    elif data.startswith("cfg_gemini_set_"):
        gemini_opts=["gemini-2.5-flash","gemini-2.0-flash","gemini-1.5-flash","gemini-2.5-flash-lite","gemini-2.0-flash-lite","gemini-1.5-pro"]
        try: idx=int(data.split("_")[-1])
        except: return
        if 0<=idx<len(gemini_opts):
            set_config("gemini_model", gemini_opts[idx])
            await callback.answer(f"✅ Gemini → {gemini_opts[idx]}", show_alert=True)
            await _handle_settings_cb(client, callback, "cfg_models")

    elif data in ("cfg_llama","cfg_qwen","cfg_deepseek"):
        mt=data[4:]
        models=CF_MODELS.get(mt,[])
        cur=get_config(f"cf_{mt}_version",0)
        rows_c=[[{"text":f"{'✅ ' if i==cur else ''}{m[0]}","callback":f"cfg_{mt}_set_{i}","style":"success" if i==cur else "primary"}] for i,m in enumerate(models)]
        rows_c.append([{"text":"‹ Back","callback":"cfg_models","style":"danger"}])
        r = await edit_with_color(callback.message, f"**Pilih {mt.title()} Model:**", rows_c)
        if not r or not r.get("ok"):
            rows=[[btn(f"{'✅ ' if i==cur else ''}{m[0]}",callback=f"cfg_{mt}_set_{i}")] for i,m in enumerate(models)]
            rows.append([btn("‹ Back",callback="cfg_models",style="danger")])
            await callback.message.edit_text(f"**Pilih {mt.title()} Model:**", reply_markup=ikb(rows))

    elif "_set_" in data and data.startswith("cfg_"):
        parts=data.split("_set_"); mt=parts[0][4:]
        try: idx=int(parts[1])
        except: return
        models=CF_MODELS.get(mt,[])
        if 0<=idx<len(models):
            set_config(f"cf_{mt}_version", idx)
            await callback.answer(f"✅ {mt.title()} → {models[idx][0]}", show_alert=True)
            await _handle_settings_cb(client, callback, "cfg_models")

    # ── Gemini API Management ──
    elif data == "api_gemini":
        apis=load_apis()
        ov=active_api_override.get("gemini")
        lines=[]
        for i,a in enumerate(apis):
            st="✅" if a.get("status")=="valid" else "⚠️" if a.get("status")=="limit" else "❌"
            active=" 🔘 AKTIF" if i==ov else ""
            lines.append(f"{i+1}. {st}{active} `{sensor_key(a['key'])}`")
        text="**🔵 Gemini API Keys**\n\n"+(("\n".join(lines)) if lines else "Belum ada key")+f"\n\nTotal: {len(apis)} key"
        rows_c=[[{"text":"➕ Tambah Key","callback":"api_gemini_add","style":"success"}, {"text":"🔍 Cek Semua","callback":"api_gemini_check","style":"primary"}]]
        if apis: rows_c.append([{"text":"🔄 Ganti Key Aktif","callback":"api_gemini_switch","style":"primary"}, {"text":"🗑 Hapus Key","callback":"api_gemini_del","style":"danger"}])
        rows_c.append([{"text":"‹ Back","callback":"menu_settings","style":"danger"}])
        r=await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text(text, reply_markup=ikb([[btn("➕ Tambah Key",callback="api_gemini_add",style="success"), btn("🔍 Cek Semua",callback="api_gemini_check",style="primary")], [btn("‹ Back",callback="menu_settings",style="danger")]]))

    elif data == "api_gemini_switch":
        apis=load_apis()
        ov=active_api_override.get("gemini")
        rows_c=[[{"text":f"{'🔘 ' if i==ov else ''}{i+1}. {sensor_key(a['key'])}","callback":f"api_gemini_sw_{i}","style":"success" if i==ov else "primary"}] for i,a in enumerate(apis)]
        rows_c.append([{"text":"🔄 Auto (rotate)","callback":"api_gemini_sw_auto","style":"success"}])
        rows_c.append([{"text":"‹ Back","callback":"api_gemini","style":"danger"}])
        r=await edit_with_color(callback.message,"**🔵 Pilih Gemini Key Aktif:**",rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text("**🔵 Pilih Gemini Key Aktif:**",reply_markup=ikb([[btn("‹ Back",callback="api_gemini",style="danger")]]))

    elif data.startswith("api_gemini_sw_"):
        val=data[14:]
        if val=="auto": active_api_override["gemini"]=None; await callback.answer("🔄 Gemini: mode auto (rotate)", show_alert=True)
        else:
            try: idx=int(val); active_api_override["gemini"]=idx; await callback.answer(f"✅ Gemini key #{idx+1} aktif!", show_alert=True)
            except: pass
        await _handle_settings_cb(client, callback, "api_gemini")

    elif data == "api_gemini_add":
        pending_actions[uid]={"action":"add_gemini","msg_id":callback.message.id}
        await callback.message.edit_text(
            "**🔵 Tambah Gemini API Key**\n\n"
            "Kirim API key Gemini kamu sekarang.\n"
            "Format: `AIza...`\n\n"
            "_Ketik /cancel untuk batal_",
            reply_markup=ikb([[btn("❌ Batal",callback="api_gemini",style="danger")]])
        )

    elif data == "api_gemini_check":
        await callback.message.edit_text("🔍 Mengecek semua Gemini key...")
        apis=load_apis()
        for i,a in enumerate(apis):
            st,msg=validate_gemini_key(a["key"])
            apis[i]["status"]=st
        save_apis(apis)
        await callback.answer("✅ Selesai dicek!", show_alert=True)
        await _handle_settings_cb(client, callback, "api_gemini")

    elif data == "api_gemini_del":
        apis=load_apis()
        rows_c=[[{"text":f"🗑 {i+1}. {sensor_key(a['key'])}","callback":f"api_gemini_del_{i}","style":"danger"}] for i,a in enumerate(apis)]
        rows_c.append([{"text":"‹ Back","callback":"api_gemini","style":"danger"}])
        r=await edit_with_color(callback.message, "**Pilih key yang mau dihapus:**", rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text("**Pilih key yang mau dihapus:**", reply_markup=ikb([[btn("‹ Back",callback="api_gemini",style="danger")]]))

    elif data.startswith("api_gemini_del_"):
        try: idx=int(data.split("_")[-1])
        except: return
        apis=load_apis()
        if 0<=idx<len(apis):
            removed=sensor_key(apis[idx]["key"]); apis.pop(idx); save_apis(apis)
            await callback.answer(f"🗑 Key {removed} dihapus!", show_alert=True)
        await _handle_settings_cb(client, callback, "api_gemini")

    # ── CF API Management ──
    elif data == "api_cf":
        apis=load_cf_apis()
        ov=active_api_override.get("cf")
        lines=[]
        for i,a in enumerate(apis):
            st="✅" if a.get("status")=="valid" else "⚠️" if a.get("status")=="limit" else "❌"
            active=" 🔘 AKTIF" if i==ov else ""
            lines.append(f"{i+1}. {st}{active} `{sensor_key(a['account_id'])}`")
        text="**☁️ Cloudflare API**\n\n"+(("\n".join(lines)) if lines else "Belum ada CF API")+f"\n\nTotal: {len(apis)} account"
        rows_c=[[{"text":"➕ Tambah CF API","callback":"api_cf_add","style":"success"}, {"text":"🔍 Cek Semua","callback":"api_cf_check","style":"primary"}]]
        if apis: rows_c.append([{"text":"🔄 Ganti CF Aktif","callback":"api_cf_switch","style":"primary"}, {"text":"🗑 Hapus CF API","callback":"api_cf_del","style":"danger"}])
        rows_c.append([{"text":"‹ Back","callback":"menu_settings","style":"danger"}])
        r=await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text(text, reply_markup=ikb([[btn("➕ Tambah CF API",callback="api_cf_add",style="success"), btn("🔍 Cek Semua",callback="api_cf_check",style="primary")], [btn("‹ Back",callback="menu_settings",style="danger")]]))

    elif data == "api_cf_switch":
        apis=load_cf_apis()
        ov=active_api_override.get("cf")
        rows_c=[[{"text":f"{'🔘 ' if i==ov else ''}{i+1}. {sensor_key(a['account_id'])}","callback":f"api_cf_sw_{i}","style":"success" if i==ov else "primary"}] for i,a in enumerate(apis)]
        rows_c.append([{"text":"🔄 Auto (rotate)","callback":"api_cf_sw_auto","style":"success"}])
        rows_c.append([{"text":"‹ Back","callback":"api_cf","style":"danger"}])
        r=await edit_with_color(callback.message,"**☁️ Pilih CF API Aktif:**",rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text("**☁️ Pilih CF API Aktif:**",reply_markup=ikb([[btn("‹ Back",callback="api_cf",style="danger")]]))

    elif data.startswith("api_cf_sw_"):
        val=data[10:]
        if val=="auto": active_api_override["cf"]=None; await callback.answer("🔄 CF: mode auto (rotate)", show_alert=True)
        else:
            try: idx=int(val); active_api_override["cf"]=idx; await callback.answer(f"✅ CF API #{idx+1} aktif!", show_alert=True)
            except: pass
        await _handle_settings_cb(client, callback, "api_cf")

    elif data == "api_cf_add":
        pending_actions[uid]={"action":"add_cf","msg_id":callback.message.id,"step":"account_id"}
        await callback.message.edit_text(
            "**☁️ Tambah Cloudflare API**\n\n"
            "Kirim **Account ID** kamu sekarang.\n"
            "_(Bisa ditemukan di dashboard Cloudflare)_\n\n"
            "_Ketik /cancel untuk batal_",
            reply_markup=ikb([[btn("❌ Batal",callback="api_cf",style="danger")]])
        )

    elif data == "api_cf_check":
        await callback.message.edit_text("🔍 Mengecek semua CF API...")
        apis=load_cf_apis()
        for i,a in enumerate(apis):
            st,_=validate_cf_account(a["account_id"],a["token"])
            apis[i]["status"]=st
        save_cf_apis(apis)
        await callback.answer("✅ Selesai dicek!", show_alert=True)
        await _handle_settings_cb(client, callback, "api_cf")

    elif data == "api_cf_del":
        apis=load_cf_apis()
        rows_c=[[{"text":f"🗑 {i+1}. {sensor_key(a['account_id'])}","callback":f"api_cf_del_{i}","style":"danger"}] for i,a in enumerate(apis)]
        rows_c.append([{"text":"‹ Back","callback":"api_cf","style":"danger"}])
        r=await edit_with_color(callback.message, "**Pilih CF API yang mau dihapus:**", rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text("**Pilih CF API yang mau dihapus:**", reply_markup=ikb([[btn("‹ Back",callback="api_cf",style="danger")]]))

    elif data.startswith("api_cf_del_"):
        try: idx=int(data.split("_")[-1])
        except: return
        apis=load_cf_apis()
        if 0<=idx<len(apis):
            apis.pop(idx); save_cf_apis(apis)
            await callback.answer("🗑 CF API dihapus!", show_alert=True)
        await _handle_settings_cb(client, callback, "api_cf")

    # ── GPT API Management ──
    elif data == "api_gpt":
        apis=load_gpt_apis()
        ov=active_api_override.get("gpt")
        lines=[]
        for i,a in enumerate(apis):
            st="✅" if a.get("status")=="valid" else "⚠️" if a.get("status")=="limit" else "❌"
            active=" 🔘 AKTIF" if i==ov else ""
            lines.append(f"{i+1}. {st}{active} `{sensor_key(a['key'])}`")
        text="**✨ GPT API Keys**\n\n"+(("\n".join(lines)) if lines else "Belum ada key")+f"\n\nTotal: {len(apis)} key"
        rows_c=[[{"text":"➕ Tambah Key","callback":"api_gpt_add","style":"success"}, {"text":"🔍 Cek Semua","callback":"api_gpt_check","style":"primary"}]]
        if apis: rows_c.append([{"text":"🔄 Ganti Key Aktif","callback":"api_gpt_switch","style":"primary"}, {"text":"🗑 Hapus Key","callback":"api_gpt_del","style":"danger"}])
        rows_c.append([{"text":"‹ Back","callback":"menu_settings","style":"danger"}])
        r=await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text(text, reply_markup=ikb([[btn("➕ Tambah Key",callback="api_gpt_add",style="success"), btn("🔍 Cek Semua",callback="api_gpt_check",style="primary")], [btn("‹ Back",callback="menu_settings",style="danger")]]))

    elif data == "api_gpt_switch":
        apis=load_gpt_apis()
        ov=active_api_override.get("gpt")
        rows_c=[[{"text":f"{'🔘 ' if i==ov else ''}{i+1}. {sensor_key(a['key'])}","callback":f"api_gpt_sw_{i}","style":"success" if i==ov else "primary"}] for i,a in enumerate(apis)]
        rows_c.append([{"text":"🔄 Auto (rotate)","callback":"api_gpt_sw_auto","style":"success"}])
        rows_c.append([{"text":"‹ Back","callback":"api_gpt","style":"danger"}])
        r=await edit_with_color(callback.message,"**✨ Pilih GPT Key Aktif:**",rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text("**✨ Pilih GPT Key Aktif:**",reply_markup=ikb([[btn("‹ Back",callback="api_gpt",style="danger")]]))

    elif data.startswith("api_gpt_sw_"):
        val=data[11:]
        if val=="auto": active_api_override["gpt"]=None; await callback.answer("🔄 GPT: mode auto (rotate)", show_alert=True)
        else:
            try: idx=int(val); active_api_override["gpt"]=idx; await callback.answer(f"✅ GPT key #{idx+1} aktif!", show_alert=True)
            except: pass
        await _handle_settings_cb(client, callback, "api_gpt")

    elif data == "api_gpt_add":
        pending_actions[uid]={"action":"add_gpt","msg_id":callback.message.id}
        await callback.message.edit_text(
            "**✨ Tambah GPT API Key**\n\n"
            "Kirim API key OpenAI kamu sekarang.\n"
            "Format: `sk-...`\n\n"
            "_Ketik /cancel untuk batal_",
            reply_markup=ikb([[btn("❌ Batal",callback="api_gpt",style="danger")]])
        )

    elif data == "api_gpt_check":
        await callback.message.edit_text("🔍 Mengecek semua GPT key...")
        apis=load_gpt_apis()
        for i,a in enumerate(apis):
            try:
                req=urllib.request.Request("https://api.openai.com/v1/models",headers={"Authorization":f"Bearer {a['key']}"})
                with urllib.request.urlopen(req,timeout=10) as r: r.read()
                apis[i]["status"]="valid"
            except urllib.error.HTTPError as e:
                apis[i]["status"]="limit" if e.code==429 else "invalid"
            except: apis[i]["status"]="invalid"
        save_gpt_apis(apis)
        await callback.answer("✅ Selesai dicek!", show_alert=True)
        await _handle_settings_cb(client, callback, "api_gpt")

    elif data == "api_gpt_del":
        apis=load_gpt_apis()
        rows_c=[[{"text":f"🗑 {i+1}. {sensor_key(a['key'])}","callback":f"api_gpt_del_{i}","style":"danger"}] for i,a in enumerate(apis)]
        rows_c.append([{"text":"‹ Back","callback":"api_gpt","style":"danger"}])
        r=await edit_with_color(callback.message, "**Pilih key yang mau dihapus:**", rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text("**Pilih key yang mau dihapus:**", reply_markup=ikb([[btn("‹ Back",callback="api_gpt",style="danger")]]))

    elif data.startswith("api_gpt_del_"):
        try: idx=int(data.split("_")[-1])
        except: return
        apis=load_gpt_apis()
        if 0<=idx<len(apis):
            apis.pop(idx); save_gpt_apis(apis)
            await callback.answer("🗑 GPT key dihapus!", show_alert=True)
        await _handle_settings_cb(client, callback, "api_gpt")

    # ── Claude API Management (callbacks) ──
    elif data == "api_claude":
        apis=load_claude_apis()
        ov=active_api_override.get("claude")
        lines=[]
        for i,a in enumerate(apis):
            st="✅" if a.get("status")=="valid" else "⚠️" if a.get("status")=="limit" else "❌"
            active=" 🔘 AKTIF" if i==ov else ""
            lines.append(f"{i+1}. {st}{active} `{sensor_key(a['key'])}`")
        text="**🔮 Claude API Keys**\n\n"+(("\n".join(lines)) if lines else "Belum ada key")+f"\n\nTotal: {len(apis)} key"
        rows_c=[[{"text":"➕ Tambah Key","callback":"api_claude_add","style":"success"}, {"text":"🔍 Cek Semua","callback":"api_claude_check","style":"primary"}]]
        if apis: rows_c.append([{"text":"🔄 Ganti Key Aktif","callback":"api_claude_switch","style":"primary"}, {"text":"🗑 Hapus Key","callback":"api_claude_del","style":"danger"}])
        rows_c.append([{"text":"‹ Back","callback":"menu_settings","style":"danger"}])
        r=await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text(text, reply_markup=ikb([[btn("➕ Tambah Key",callback="api_claude_add",style="success"), btn("🔍 Cek Semua",callback="api_claude_check",style="primary")], [btn("‹ Back",callback="menu_settings",style="danger")]]))

    elif data == "api_claude_switch":
        apis=load_claude_apis()
        ov=active_api_override.get("claude")
        rows_c=[[{"text":f"{'🔘 ' if i==ov else ''}{i+1}. {sensor_key(a['key'])}","callback":f"api_claude_sw_{i}","style":"success" if i==ov else "primary"}] for i,a in enumerate(apis)]
        rows_c.append([{"text":"🔄 Auto (rotate)","callback":"api_claude_sw_auto","style":"success"}])
        rows_c.append([{"text":"‹ Back","callback":"api_claude","style":"danger"}])
        r=await edit_with_color(callback.message,"**🔮 Pilih Claude Key Aktif:**",rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text("**🔮 Pilih Claude Key Aktif:**",reply_markup=ikb([[btn("‹ Back",callback="api_claude",style="danger")]]))

    elif data.startswith("api_claude_sw_"):
        val=data[14:]
        if val=="auto": active_api_override["claude"]=None; await callback.answer("🔄 Claude: mode auto (rotate)", show_alert=True)
        else:
            try: idx=int(val); active_api_override["claude"]=idx; await callback.answer(f"✅ Claude key #{idx+1} aktif!", show_alert=True)
            except: pass
        await _handle_settings_cb(client, callback, "api_claude")

    elif data == "api_claude_add":
        pending_actions[uid]={"action":"add_claude","msg_id":callback.message.id}
        await callback.message.edit_text(
            "**🔮 Tambah Claude API Key**\n\n"
            "Kirim API key Anthropic kamu sekarang.\n"
            "Format: `sk-ant-...`\n\n"
            "Dapatkan di: https://console.anthropic.com/\n"
            "_Ketik /cancel untuk batal_",
            reply_markup=ikb([[btn("❌ Batal",callback="api_claude",style="danger")]])
        )

    elif data == "api_claude_check":
        await callback.message.edit_text("🔍 Mengecek semua Claude key...")
        apis=load_claude_apis()
        for i,a in enumerate(apis):
            st,msg=validate_claude_key(a["key"]); apis[i]["status"]=st
        save_claude_apis(apis)
        await callback.answer("✅ Selesai dicek!", show_alert=True)
        await _handle_settings_cb(client, callback, "api_claude")

    elif data == "api_claude_del":
        apis=load_claude_apis()
        rows_c=[[{"text":f"🗑 {i+1}. {sensor_key(a['key'])}","callback":f"api_claude_del_{i}","style":"danger"}] for i,a in enumerate(apis)]
        rows_c.append([{"text":"‹ Back","callback":"api_claude","style":"danger"}])
        r=await edit_with_color(callback.message, "**Pilih key yang mau dihapus:**", rows_c)
        if not r or not r.get("ok"): await callback.message.edit_text("**Pilih key yang mau dihapus:**", reply_markup=ikb([[btn("‹ Back",callback="api_claude",style="danger")]]))

    elif data.startswith("api_claude_del_"):
        try: idx=int(data.split("_")[-1])
        except: return
        apis=load_claude_apis()
        if 0<=idx<len(apis):
            apis.pop(idx); save_claude_apis(apis)
            await callback.answer("🗑 Claude key dihapus!", show_alert=True)
        await _handle_settings_cb(client, callback, "api_claude")

    # ── Claude Model Selection ──
    elif data == "cfg_claude":
        cur=get_config("claude_model_version",0)
        rows_c=[[{"text":f"{'✅ ' if i==cur else ''}{m[0]}","callback":f"cfg_claude_set_{i}","style":"success" if i==cur else "primary"}] for i,m in enumerate(CLAUDE_MODELS)]
        rows_c.append([{"text":"‹ Back","callback":"cfg_models","style":"danger"}])
        r = await edit_with_color(callback.message, "**🔮 Pilih Claude Model:**", rows_c)
        if not r or not r.get("ok"):
            rows=[[btn(f"{'✅ ' if i==cur else ''}{m[0]}",callback=f"cfg_claude_set_{i}")] for i,m in enumerate(CLAUDE_MODELS)]
            rows.append([btn("‹ Back",callback="cfg_models",style="danger")])
            await callback.message.edit_text("**🔮 Pilih Claude Model:**", reply_markup=ikb(rows))

    elif data.startswith("cfg_claude_set_"):
        try: idx=int(data.split("_")[-1])
        except: return
        if 0<=idx<len(CLAUDE_MODELS):
            set_config("claude_model_version", idx)
            await callback.answer(f"✅ Claude → {CLAUDE_MODELS[idx][0]}", show_alert=True)
            await _handle_settings_cb(client, callback, "cfg_models")

    # ── GPTX Model Selection ──
    elif data == "cfg_gptx":
        cur=get_config("gptx_model_version",0)
        # Split into pages of 7 to avoid too many buttons
        rows_c=[[{"text":f"{'✅ ' if i==cur else ''}{m[0]}","callback":f"cfg_gptx_set_{i}","style":"success" if i==cur else "primary"}] for i,m in enumerate(GPTX_MODELS)]
        rows_c.append([{"text":"‹ Back","callback":"cfg_models","style":"danger"}])
        r = await edit_with_color(callback.message, "**⚡ Pilih GPTX Model (VibeDev):**", rows_c)
        if not r or not r.get("ok"):
            rows=[[btn(f"{'✅ ' if i==cur else ''}{m[0]}",callback=f"cfg_gptx_set_{i}")] for i,m in enumerate(GPTX_MODELS)]
            rows.append([btn("‹ Back",callback="cfg_models",style="danger")])
            await callback.message.edit_text("**⚡ Pilih GPTX Model (VibeDev):**", reply_markup=ikb(rows))

    elif data.startswith("cfg_gptx_set_"):
        try: idx=int(data.split("_")[-1])
        except: return
        if 0<=idx<len(GPTX_MODELS):
            set_config("gptx_model_version", idx)
            await callback.answer(f"✅ GPTX → {GPTX_MODELS[idx][0]}", show_alert=True)
            await _handle_settings_cb(client, callback, "cfg_models")

    # ── GPTX Config Panel ──
    elif data == "api_gptx":
        cfg=load_gptx_config()
        st="✅" if cfg.get("status")=="valid" else "⚠️" if cfg.get("status")=="limit" else "❌"
        midx=get_config("gptx_model_version",0)
        mname=GPTX_MODELS[min(midx,len(GPTX_MODELS)-1)][0]
        mid=GPTX_MODELS[min(midx,len(GPTX_MODELS)-1)][1]
        text=(
            f"**⚡ GPTX VibeDev Config**\n\n"
            f"Status: {st}\n"
            f"URL: `{cfg.get('base_url','?')}`\n"
            f"Token: `{sensor_key(cfg.get('token','?'))}`\n"
            f"Model: `{mname}` (`{mid}`)\n"
        )
        rows_c=[
            [{"text":"🔄 Ganti Model","callback":"cfg_gptx","style":"success"}],
            [{"text":"🔑 Ganti Token","callback":"api_gptx_token","style":"primary"}],
            [{"text":"🌐 Ganti URL","callback":"api_gptx_url","style":"primary"}],
            [{"text":"🔍 Test Koneksi","callback":"api_gptx_test","style":"primary"}],
            [{"text":"‹ Back","callback":"menu_settings","style":"danger"}],
        ]
        r=await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"):
            await callback.message.edit_text(text, reply_markup=ikb([
                [btn("🔄 Ganti Model",callback="cfg_gptx",style="success")],
                [btn("🔑 Ganti Token",callback="api_gptx_token",style="primary")],
                [btn("‹ Back",callback="menu_settings",style="danger")],
            ]))

    elif data == "api_gptx_token":
        pending_actions[uid]={"action":"set_gptx_token","msg_id":callback.message.id}
        await callback.message.edit_text(
            "**⚡ Ganti GPTX Token**\n\n"
            "Kirim bearer token VibeDev baru sekarang.\n\n"
            "_Ketik /cancel untuk batal_",
            reply_markup=ikb([[btn("❌ Batal",callback="api_gptx",style="danger")]])
        )

    elif data == "api_gptx_url":
        pending_actions[uid]={"action":"set_gptx_url","msg_id":callback.message.id}
        await callback.message.edit_text(
            "**⚡ Ganti GPTX Base URL**\n\n"
            "Kirim base URL baru (contoh: `https://vibe.madewgn.dev/v1`).\n\n"
            "_Ketik /cancel untuk batal_",
            reply_markup=ikb([[btn("❌ Batal",callback="api_gptx",style="danger")]])
        )

    elif data == "api_gptx_test":
        await callback.message.edit_text("🔍 Testing koneksi ke VibeDev...")
        cfg=load_gptx_config()
        try:
            payload=json.dumps({
                "model":GPTX_MODELS[0][1],
                "messages":[{"role":"user","content":"hi"}],
                "max_tokens":5
            }).encode()
            req=urllib.request.Request(
                f"{cfg.get('base_url','').rstrip('/')}/chat/completions",
                data=payload,
                headers={"Authorization":f"Bearer {cfg.get('token','')}","Content-Type":"application/json"}
            )
            with urllib.request.urlopen(req,timeout=20) as r: json.loads(r.read())
            cfg["status"]="valid"; save_gptx_config(cfg)
            await callback.answer("✅ VibeDev koneksi berhasil!", show_alert=True)
        except urllib.error.HTTPError as e:
            body=e.read().decode(errors="replace")
            if e.code==429: cfg["status"]="limit"
            elif e.code==401: cfg["status"]="invalid"
            else: cfg["status"]="error"
            save_gptx_config(cfg)
            await callback.answer(f"❌ Error {e.code}: {body[:100]}", show_alert=True)
        except Exception as e:
            cfg["status"]="error"; save_gptx_config(cfg)
            await callback.answer(f"❌ {str(e)[:100]}", show_alert=True)
        await _handle_settings_cb(client, callback, "api_gptx")

    # ── ClaudeX Config Callbacks ──
    elif data == "cfg_claudex":
        cur=get_config("claudex_model_version",0)
        rows_c=[[{"text":f"{'✅ ' if i==cur else ''}{m[0]}","callback":f"cfg_claudex_set_{i}","style":"success" if i==cur else "primary"}] for i,m in enumerate(CLAUDEX_MODELS)]
        rows_c.append([{"text":"‹ Back","callback":"cfg_models","style":"danger"}])
        r = await edit_with_color(callback.message, "**🧠 Pilih ClaudeX Model:**", rows_c)
        if not r or not r.get("ok"):
            rows=[[btn(f"{'✅ ' if i==cur else ''}{m[0]}",callback=f"cfg_claudex_set_{i}")] for i,m in enumerate(CLAUDEX_MODELS)]
            rows.append([btn("‹ Back",callback="cfg_models",style="danger")])
            await callback.message.edit_text("**🧠 Pilih ClaudeX Model:**", reply_markup=ikb(rows))

    elif data.startswith("cfg_claudex_set_"):
        try: idx=int(data.split("_")[-1])
        except: return
        if 0<=idx<len(CLAUDEX_MODELS):
            set_config("claudex_model_version", idx)
            await callback.answer(f"✅ ClaudeX → {CLAUDEX_MODELS[idx][0]}", show_alert=True)
            await _handle_settings_cb(client, callback, "cfg_models")

    elif data == "api_claudex":
        cfg=load_claudex_config()
        st="✅" if cfg.get("status")=="valid" else "⚠️" if cfg.get("status")=="limit" else "❌"
        midx=get_config("claudex_model_version",0)
        mname=CLAUDEX_MODELS[min(midx,len(CLAUDEX_MODELS)-1)][0]
        mid=CLAUDEX_MODELS[min(midx,len(CLAUDEX_MODELS)-1)][1]
        text=(
            f"**🧠 ClaudeX Proxy Config**\n\n"
            f"Status: {st}\n"
            f"URL: `{cfg.get('base_url','?')}`\n"
            f"Token: `{sensor_key(cfg.get('token','?'))}`\n"
            f"Model: `{mname}` (`{mid}`)\n"
            f"API: Anthropic Messages Format\n"
        )
        rows_c=[
            [{"text":"🔄 Ganti Model","callback":"cfg_claudex","style":"success"}],
            [{"text":"🔑 Ganti Token","callback":"api_claudex_token","style":"primary"}],
            [{"text":"🌐 Ganti URL","callback":"api_claudex_url","style":"primary"}],
            [{"text":"🔍 Test Koneksi","callback":"api_claudex_test","style":"primary"}],
            [{"text":"‹ Back","callback":"menu_settings","style":"danger"}],
        ]
        r=await edit_with_color(callback.message, text, rows_c)
        if not r or not r.get("ok"):
            await callback.message.edit_text(text, reply_markup=ikb([
                [btn("🔄 Ganti Model",callback="cfg_claudex",style="success")],
                [btn("🔑 Ganti Token",callback="api_claudex_token",style="primary")],
                [btn("‹ Back",callback="menu_settings",style="danger")],
            ]))

    elif data == "api_claudex_token":
        pending_actions[uid]={"action":"set_claudex_token","msg_id":callback.message.id}
        await callback.message.edit_text(
            "**🧠 Ganti ClaudeX Token**\n\n"
            "Kirim API key Claude Proxy baru sekarang.\n\n"
            "_Ketik /cancel untuk batal_",
            reply_markup=ikb([[btn("❌ Batal",callback="api_claudex",style="danger")]])
        )

    elif data == "api_claudex_url":
        pending_actions[uid]={"action":"set_claudex_url","msg_id":callback.message.id}
        await callback.message.edit_text(
            "**🧠 Ganti ClaudeX Base URL**\n\n"
            "Kirim base URL baru (contoh: `https://code.newcli.com/claude/droid/v1`).\n\n"
            "_Ketik /cancel untuk batal_",
            reply_markup=ikb([[btn("❌ Batal",callback="api_claudex",style="danger")]])
        )

    elif data == "api_claudex_test":
        await callback.message.edit_text("🔍 Testing koneksi ke ClaudeX Proxy...")
        cfg=load_claudex_config()
        base=cfg.get('base_url','').rstrip('/')
        token_key=cfg.get("token","")
        model=CLAUDEX_MODELS[0][1]
        
        payload = json.dumps({"model":model,"max_tokens":5,"messages":[{"role":"user","content":"hi"}]}).encode()
        
        test_attempts = [
            ("/messages", "x-api-key", {"x-api-key":token_key,"anthropic-version":"2023-06-01","Content-Type":"application/json"}),
            ("/messages", "Bearer+ver", {"Authorization":f"Bearer {token_key}","anthropic-version":"2023-06-01","Content-Type":"application/json"}),
            ("/messages", "Bearer", {"Authorization":f"Bearer {token_key}","Content-Type":"application/json"}),
            ("/messages", "x-api-key(nv)", {"x-api-key":token_key,"Content-Type":"application/json"}),
            ("", "x-api-key", {"x-api-key":token_key,"anthropic-version":"2023-06-01","Content-Type":"application/json"}),
            ("", "Bearer+ver", {"Authorization":f"Bearer {token_key}","anthropic-version":"2023-06-01","Content-Type":"application/json"}),
            ("", "Bearer", {"Authorization":f"Bearer {token_key}","Content-Type":"application/json"}),
        ]
        
        success=False
        results=[]
        for suffix, label, headers in test_attempts:
            url = f"{base}{suffix}"
            try:
                log(f"[CLAUDEX_TEST] {url} | {label}")
                req=urllib.request.Request(url, data=payload, headers=headers)
                with urllib.request.urlopen(req,timeout=20) as r: json.loads(r.read())
                cfg["status"]="valid"; save_claudex_config(cfg)
                success=True
                results.append(f"✅ {suffix or '(base)'} + {label}")
                await callback.answer(f"✅ Berhasil! {suffix or '(base)'} + {label}", show_alert=True)
                break
            except urllib.error.HTTPError as e:
                body=e.read().decode(errors="replace")[:60]
                results.append(f"❌ {suffix or '(base)'} + {label}: {e.code}")
                if e.code==429:
                    cfg["status"]="limit"; save_claudex_config(cfg)
                    success=True
                    results[-1] = f"⚠️ {suffix or '(base)'} + {label}: 429 OK"
                    await callback.answer(f"⚠️ Rate limited tapi koneksi OK", show_alert=True)
                    break
                continue
            except Exception as e:
                results.append(f"❌ {suffix or '(base)'} + {label}: {str(e)[:30]}")
                continue
        
        if not success:
            cfg["status"]="error"; save_claudex_config(cfg)
        # Selalu tampilkan hasil test lengkap
        result_text = f"**🔍 ClaudeX Test — `{base}`**\n\n" + "\n".join(results)
        try:
            await callback.message.edit_text(result_text, reply_markup=ikb([
                [btn("🔄 Retry",callback="api_claudex_test",style="primary")],
                [btn("‹ Back",callback="api_claudex",style="danger")],
            ]))
        except:
            if success:
                await callback.answer("✅ Test berhasil!", show_alert=True)
            else:
                await callback.answer(f"❌ Semua gagal", show_alert=True)
                await _handle_settings_cb(client, callback, "api_claudex")

    # ── Cek semua API sekaligus ──
    elif data == "api_checkall":
        await callback.message.edit_text("🔍 Mengecek semua API...\nIni mungkin butuh beberapa detik.")
        # Gemini
        apis=load_apis()
        for i,a in enumerate(apis):
            st,_=validate_gemini_key(a["key"]); apis[i]["status"]=st
        save_apis(apis)
        # CF
        cf_apis=load_cf_apis()
        for i,a in enumerate(cf_apis):
            st,_=validate_cf_account(a["account_id"],a["token"]); cf_apis[i]["status"]=st
        save_cf_apis(cf_apis)
        # GPT
        gpt_apis=load_gpt_apis()
        for i,a in enumerate(gpt_apis):
            try:
                req=urllib.request.Request("https://api.openai.com/v1/models",headers={"Authorization":f"Bearer {a['key']}"})
                with urllib.request.urlopen(req,timeout=10) as r: r.read()
                gpt_apis[i]["status"]="valid"
            except urllib.error.HTTPError as e:
                gpt_apis[i]["status"]="limit" if e.code==429 else "invalid"
            except: gpt_apis[i]["status"]="invalid"
        save_gpt_apis(gpt_apis)
        # Claude
        claude_apis=load_claude_apis()
        for i,a in enumerate(claude_apis):
            st,_=validate_claude_key(a["key"]); claude_apis[i]["status"]=st
        save_claude_apis(claude_apis)
        await callback.answer("✅ Semua API selesai dicek!", show_alert=True)
        await _show_settings(callback.message, uid)

    # ── Nanobot Model Switcher callbacks ──
    elif data.startswith("nm_"):
        current = _nm_get_current()
        models  = _nm_fetch_models()
        groups  = _nm_group_models(models) if models else {}

        if data == "nm_status":
            text = (
                f"📊 **Status Nanobot**\n\n"
                f"**Model aktif:** `{current}`\n"
                f"**Provider:** `{_nm_provider_of(current)}`\n"
                f"**Total model tersedia:** `{len(models)}`\n"
                f"**Endpoint:** `127.0.0.1:17770`"
            )
            rows = [[{"text": "‹ Back", "callback": "nm_main", "style": "danger"}]]
            await edit_with_color(callback.message, text, rows)
            await callback.answer()

        elif data == "nm_main":
            rows = _nm_provider_menu_rows(groups, current)
            text = (
                f"🤖 **Nanobot Model Switcher**\n\n"
                f"**Aktif:** `{current}`\n"
                f"**Total model:** `{len(models)}`\n\n"
                f"Pilih provider:"
            )
            await edit_with_color(callback.message, text, rows)
            await callback.answer()

        elif data.startswith("nm_prov_"):
            provider = data[len("nm_prov_"):]
            mlist = groups.get(provider, [])
            if not mlist:
                await callback.answer("Provider tidak ditemukan.", show_alert=True)
                return
            emoji, label, _ = _NM_PROVIDERS.get(provider, ("📦", provider, "primary"))
            rows = _nm_model_rows(mlist, provider, 0, current)
            text = (
                f"{emoji} **{label}**\n\n"
                f"**Aktif:** `{current}`\n"
                f"**Model tersedia:** `{len(mlist)}`\n\n"
                f"Pilih model:"
            )
            await edit_with_color(callback.message, text, rows)
            await callback.answer()

        elif data.startswith("nm_page_"):
            rest = data[len("nm_page_"):]
            last_us = rest.rfind("_")
            provider = rest[:last_us]
            page = int(rest[last_us+1:])
            mlist = groups.get(provider, [])
            emoji, label, _ = _NM_PROVIDERS.get(provider, ("📦", provider, "primary"))
            rows = _nm_model_rows(mlist, provider, page, current)
            text = (
                f"{emoji} **{label}**\n\n"
                f"**Aktif:** `{current}`\n"
                f"**Model tersedia:** `{len(mlist)}`\n\n"
                f"Pilih model:"
            )
            await edit_with_color(callback.message, text, rows)
            await callback.answer()

        elif data.startswith("nm_sel_"):
            model_id = data[len("nm_sel_"):]
            if model_id == current:
                await callback.answer(f"✅ Sudah aktif: {model_id}", show_alert=True)
                return
            rows = [
                [
                    {"text": "✅ Ya, Switch!", "callback": f"nm_confirm_{model_id}", "style": "success"},
                    {"text": "❌ Batal", "callback": "nm_main", "style": "danger"},
                ]
            ]
            text = (
                f"⚠️ **Konfirmasi Switch Model**\n\n"
                f"**Dari:** `{current}`\n"
                f"**Ke:** `{model_id}`\n\n"
                f"Nanobot akan restart otomatis."
            )
            await edit_with_color(callback.message, text, rows)
            await callback.answer()

        elif data.startswith("nm_confirm_"):
            model_id = data[len("nm_confirm_"):]
            try:
                old = _nm_switch(model_id)
                text = (
                    f"✅ **Model Switched!**\n\n"
                    f"**Dari:** `{old}`\n"
                    f"**Ke:** `{model_id}`\n\n"
                    f"🔄 Nanobot restarting..."
                )
                rows = [[{"text": "🏠 Menu", "callback": "nm_main", "style": "primary"}]]
                await edit_with_color(callback.message, text, rows)
                await callback.answer("✅ Switched! Restarting nanobot...", show_alert=True)
                _nm_restart()
            except Exception as e:
                await callback.answer(f"❌ Error: {e}", show_alert=True)

        else:
            await callback.answer()


# ─── DEBUG ALL (hapus setelah confirmed working) ──────────────────────────
@app.on_message(group=-2)
async def debug_all(client, message):
    txt = message.text or message.caption or ""
    chat_type = str(message.chat.type) if message.chat else "?"
    user_id = message.from_user.id if message.from_user else "?"
    log(f"[ALL] chat={message.chat.id} type={chat_type} user={user_id} text={txt[:80]}")

# ─── DEBUG GROUP ────────────────────────────────────────────────────
@app.on_message(filters.group & filters.text, group=-1)
async def debug_group(client, message):
    txt = message.text or ""
    if txt.startswith("/"):
        log(f"[GROUP] chat={message.chat.id} user={message.from_user.id if message.from_user else '?'} text={txt[:50]}")
    # Track message count for topactive
    if message.from_user:
        inc_msgcount(message.chat.id, message.from_user.id)
        # SangMata name tracker
        track_sangmata(message.from_user)

# ─── SANGMATA STATUS TRACKER ──────────────────────────────────────────────
from pyrogram.types import Message

@app.on_user_status()
async def sangmata_status_tracker(client, user):
    """Track name/username/profile changes via user status updates"""
    if user:
        track_sangmata(user)

# ─── PENDING ACTION HANDLER (API key input) ─────────────────────────────────
@app.on_message(filters.private & filters.text & ~filters.regex(r"^/"), group=3)
async def pending_input_handler(client, message):
    uid=message.from_user.id
    # SangMata tracker - private chat
    if message.from_user:
        track_sangmata(message.from_user)
    if uid not in pending_actions: return
    pa=pending_actions[uid]; action=pa.get("action"); text=message.text.strip()

    if action=="add_gemini":
        del pending_actions[uid]
        st,msg=validate_gemini_key(text)
        if st=="invalid": return await message.reply(f"❌ Key tidak valid: {msg}")
        apis=load_apis()
        if any(a["key"]==text for a in apis): return await message.reply("⚠️ Key sudah ada!")
        apis.append({"key":text,"status":st}); save_apis(apis)
        await message.reply(f"✅ Gemini key ditambahkan! (`{sensor_key(text)}`)\nStatus: {'✅ Valid' if st=='valid' else '⚠️ Limit'}")

    elif action=="add_gpt":
        del pending_actions[uid]
        apis=load_gpt_apis()
        if any(a["key"]==text for a in apis): return await message.reply("⚠️ Key sudah ada!")
        # Quick validate
        try:
            req=urllib.request.Request("https://api.openai.com/v1/models",headers={"Authorization":f"Bearer {text}"})
            with urllib.request.urlopen(req,timeout=10) as r: r.read()
            st="valid"
        except urllib.error.HTTPError as e:
            st="limit" if e.code==429 else "invalid"
            if st=="invalid": return await message.reply(f"❌ Key tidak valid! (HTTP {e.code})")
        except: st="invalid"; return await message.reply("❌ Gagal validasi key!")
        apis.append({"key":text,"status":st}); save_gpt_apis(apis)
        await message.reply(f"✅ GPT key ditambahkan! (`{sensor_key(text)}`)")

    elif action=="add_cf":
        step=pa.get("step","account_id")
        if step=="account_id":
            pending_actions[uid]={"action":"add_cf","step":"token","account_id":text,"msg_id":pa.get("msg_id")}
            await message.reply("✅ Account ID tersimpan!\n\nSekarang kirim **API Token** CF kamu:")
        elif step=="token":
            account_id=pa.get("account_id",""); del pending_actions[uid]
            st,msg=validate_cf_account(account_id,text)
            if st=="invalid": return await message.reply(f"❌ CF API tidak valid: {msg}")
            apis=load_cf_apis()
            if any(a["account_id"]==account_id for a in apis): return await message.reply("⚠️ Account ID sudah ada!")
            apis.append({"account_id":account_id,"token":text,"status":st}); save_cf_apis(apis)
            await message.reply(f"✅ CF API ditambahkan!\nAccount: `{sensor_key(account_id)}`")

    elif action=="add_claude":
        del pending_actions[uid]
        apis=load_claude_apis()
        if any(a["key"]==text for a in apis): return await message.reply("⚠️ Key sudah ada!")
        st,msg=validate_claude_key(text)
        if st=="invalid": return await message.reply(f"❌ Key tidak valid: {msg}")
        apis.append({"key":text,"status":st}); save_claude_apis(apis)
        await message.reply(f"✅ Claude key ditambahkan! (`{sensor_key(text)}`)\nStatus: {'✅ Valid' if st=='valid' else '⚠️ Limit'}")

    elif action=="set_gptx_token":
        del pending_actions[uid]
        cfg=load_gptx_config()
        cfg["token"]=text; cfg["status"]="valid"
        save_gptx_config(cfg)
        await message.reply(f"✅ GPTX token diupdate! (`{sensor_key(text)}`)")

    elif action=="set_gptx_url":
        del pending_actions[uid]
        if not text.startswith("http"):
            return await message.reply("❌ URL harus dimulai dengan http:// atau https://")
        cfg=load_gptx_config()
        cfg["base_url"]=text.rstrip("/")
        save_gptx_config(cfg)
        await message.reply(f"✅ GPTX base URL diupdate!\n`{text}`")

    elif action=="set_claudex_token":
        del pending_actions[uid]
        cfg=load_claudex_config()
        cfg["token"]=text; cfg["status"]="valid"
        save_claudex_config(cfg)
        await message.reply(f"✅ ClaudeX token diupdate! (`{sensor_key(text)}`)")

    elif action=="set_claudex_url":
        del pending_actions[uid]
        if not text.startswith("http"):
            return await message.reply("❌ URL harus dimulai dengan http:// atau https://")
        cfg=load_claudex_config()
        cfg["base_url"]=text.rstrip("/")
        save_claudex_config(cfg)
        await message.reply(f"✅ ClaudeX base URL diupdate!\n`{text}`")

# ─── GROUP COMMAND FORWARDER ─────────────────────────────────────────────────
# Tangkap semua /command di grup dan dispatch manual ke handler yang tepat
@app.on_message(filters.group & filters.text & filters.regex(r"^/\w+"), group=2)
async def group_cmd_forwarder(client, message):
    """Pastikan semua command diproses di grup tanpa perlu @mention"""
    pass  # filters.regex di cmd() sudah handle ini, handler ini hanya untuk logging

# ─── ALIVE & PING ──────────────────────────────────────────────────────────
@app.on_message(cmd("alive"))
async def alive_handler(client, message):
    import platform
    apis=load_apis(); cf_apis=load_cf_apis(); claude_apis=load_claude_apis()
    aktif_g=sum(1 for a in apis if a.get("status")=="valid")
    aktif_c=sum(1 for a in cf_apis if a.get("status")=="valid")
    aktif_cl=sum(1 for a in claude_apis if a.get("status")=="valid")
    disk,_,_=run_cmd("df -h / 2>/dev/null | tail -1 | awk '{print $3\"/\"$2}'")
    mem,_,_=run_cmd("free -m 2>/dev/null | grep Mem | awk '{print $3\"/\"$2\" MB\"}' || echo '?'")
    await _bot_reply(message, 
        f"**⚡ {BOT_NAME}**\n\n✅ **Online & Running!**\n\n"
        f"⏱ **Uptime** : `{uptime_str()}`\n"
        f"🖥 **Host**   : `{get_host()}`\n"
        f"🐍 **Python** : `{sys.version.split()[0]}`\n"
        f"💾 **Disk**   : `{disk.strip()}`\n"
        f"🧠 **Mem**    : `{mem.strip()}`\n\n"
        f"🔑 **Gemini** : `{aktif_g}/{len(apis)} aktif`\n"
        f"☁️ **CF AI**  : `{aktif_c}/{len(cf_apis)} aktif`\n"
        f"🔮 **Claude** : `{aktif_cl}/{len(claude_apis)} aktif`\n"
        f"🔰 **Sudo**   : `{len(load_sudo())} user`"
    )

@app.on_message(cmd("ping"))
async def ping_handler(client, message):
    start=time.time()
    m=await _bot_reply(message, f"🏓 Pong!")
    ms=(time.time()-start)*1000
    await _bot_reply(m, f"🏓 **Pong!** `{ms:.2f}ms`")

# ─── ID & INFO ─────────────────────────────────────────────────────────────
@app.on_message(cmd("id"))
async def id_handler(client, message):
    uid=message.from_user.id
    target=message.reply_to_message
    if target and target.from_user:
        u=target.from_user
        await _bot_reply(message, f"**ℹ️ User Info**\n\n👤 **Nama** : {esc(u.first_name or '')} {esc(u.last_name or '')}\n🆔 **ID**   : `{u.id}`\n📛 **User** : @{u.username or 'N/A'}\n💬 **Chat** : `{message.chat.id}`")
    else:
        status="👑 Owner" if is_owner(uid) else "🔰 Sudo" if uid in load_sudo() else "👤 User"
        await _bot_reply(message, f"**ℹ️ Your Info**\n\n👤 **Nama** : {esc(message.from_user.first_name or '')}\n🆔 **ID**   : `{uid}`\n📛 **User** : @{message.from_user.username or 'N/A'}\n💬 **Chat** : `{message.chat.id}`\n{status}")

@app.on_message(cmd("info"))
async def info_handler(client, message):
    target=message.reply_to_message
    if not target: return await _bot_reply(message, f"Reply ke user bro!")
    u=target.from_user
    try: full=await client.get_users(u.id); bio=full.bio or "-"; dc=full.dc_id or "-"
    except: bio="-"; dc="-"
    warns=get_warns(message.chat.id,u.id)
    status="👑 Owner" if is_owner(u.id) else "🔰 Sudo" if u.id in load_sudo() else "👤 User"
    await _bot_reply(message, f"**👤 User Info**\n\n**Nama**  : {esc(u.first_name or '')} {esc(u.last_name or '')}\n**ID**    : `{u.id}`\n**User**  : @{u.username or 'N/A'}\n**DC**    : `{dc}`\n**Bio**   : {esc(bio)}\n**Status**: {status}\n**Warns** : `{warns}/3`")

# ─── SANGMATA ────────────────────────────────────────────────────────────────
import asyncio as _asyncio

async def _scan_chat_history(client, chat_id, uid, limit=1000):
    """Scan chat history - DISABLED: bots can't use messages.GetHistory MTProto method.
    Data acumulated via track_sangmata() in debug_group, stored in sangmata.json."""
    return []  # BOT_METHOD_INVALID — bots can't call GetHistory via MTProto

@app.on_message(cmd("sg"))
async def sg_handler(client, message):
    log(f"[SG] START user={message.from_user.id if message.from_user else '?'} chat={message.chat.id}")
    
    target_user = None
    if message.reply_to_message and message.reply_to_message.from_user:
        target_user = message.reply_to_message.from_user
    else:
        if message.command and len(message.command) > 1:
            raw = message.command[1].strip()
            if raw.startswith("@"):
                raw = raw[1:]
            try:
                target_user = await client.get_users(raw)
            except Exception as e:
                log(f"[SG] get_users error: {e}")
                return await _bot_reply(message, "❌ Username/ID tidak ditemukan!")
    
    if not target_user:
        return await _bot_reply(message, "ℹ️ **SangMata** — History nama/username\n\nPakai:\n`/sg` reply user\n`/sg @username`\n`/sg 123456789`")
    
    uid = str(target_user.id)
    log(f"[SG] Target uid={uid}")
    
    hist = sangmata_db.get(uid, [])
    log(f"[SG] Local hist: {len(hist)}")
    
    if not hist:
        return await _bot_reply(message, f"🔍 **SangMata**\n👤 `{uid}`\n\n📌 Belum ada data — tracking baru dimulai.\n\n💡 Bot akan mencatat perubahan nama/username dari sekarang.\nCek lagi nanti kalau user ganti nama/username.")
    
    sorted_entries = sorted(hist, key=lambda x: x.get("time", 0))
    log(f"[SG] Total entries: {len(sorted_entries)}")
    
    # Build output
    if len(sorted_entries) == 1:
        e = sorted_entries[0]
        nm = (e.get("first", "") + " " + (e.get("last", "") or "")).strip()
        un = e.get("username", "") or "-"
        txt = f"🔍 **SangMata**\n👤 `{uid}`\n\n📌 **Pertama terdeteksi**\n**Nama** : {esc(nm)}\n**Username** : @{esc(un)}\n**Sejak** : {_timeago(e['time'])}"
    else:
        name_changes = []
        uname_changes = []
        prev_nm = None
        prev_un = None
        for e in sorted_entries:
            curr_nm = (e.get("first", "") + " " + (e.get("last", "") or "")).strip()
            curr_un = e.get("username", "") or "-"
            if prev_nm is not None and curr_nm != prev_nm:
                name_changes.append((prev_nm, curr_nm, e["time"]))
            if prev_un is not None and curr_un != prev_un:
                uname_changes.append((prev_un, curr_un, e["time"]))
            prev_nm = curr_nm
            prev_un = curr_un
        
        txt = f"🔍 **SangMata**\n👤 `{uid}`\n\n"
        
        txt += "**📝 Nama**\n"
        first_e = sorted_entries[0]
        first_nm = (first_e.get("first", "") + " " + (first_e.get("last", "") or "")).strip()
        txt += f"┌ {esc(first_nm)}, {_timeago(first_e['time'])}\n"
        for i, (old_nm, new_nm, ts) in enumerate(name_changes):
            prefix = "├" if i < len(name_changes) - 1 else "└"
            txt += f"{prefix} {esc(new_nm)}, {_timeago(ts)}\n"
        if not name_changes:
            txt = txt.rstrip("\n") + "\n└ (tidak ada perubahan)\n"
        
        txt += "\n**🔖 Username**\n"
        first_un = first_e.get("username", "") or "-"
        txt += f"┌ @{esc(first_un)}, {_timeago(first_e['time'])}\n"
        for i, (old_un, new_un, ts) in enumerate(uname_changes):
            prefix = "├" if i < len(uname_changes) - 1 else "└"
            txt += f"{prefix} @{esc(new_un)}, {_timeago(ts)}\n"
        if not uname_changes:
            txt = txt.rstrip("\n") + "\n└ (tidak ada perubahan)\n"
    
    log(f"[SG] DONE - sending result")
    await _send_long(message, txt.strip())

# ─── AI ────────────────────────────────────────────────────────────────────

def clean_ai_text(text):
    """Bersihkan markdown/kode untuk TTS"""
    import re
    text=re.sub(r'```[\s\S]*?```','... kode ...', text)  # code block → skip
    text=re.sub(r'`[^`]+`','', text)                      # inline code → hapus
    text=re.sub(r'\*\*(.+?)\*\*', r'\1', text)            # bold
    text=re.sub(r'\*(.+?)\*', r'\1', text)                # italic
    text=re.sub(r'__(.+?)__', r'\1', text)                # bold
    text=re.sub(r'_(.+?)_', r'\1', text)                  # italic
    text=re.sub(r'#+\s*', '', text)                        # heading
    text=re.sub(r'[-*•]\s+', '', text)                    # bullet
    text=re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)   # link
    text=re.sub(r'\n{2,}', '. ', text)                    # newlines
    text=re.sub(r'\n', ' ', text)
    text=re.sub(r'\s{2,}', ' ', text)
    return text.strip()

async def tts_generate(text):
    """Generate TTS audio, chunking otomatis untuk teks panjang"""
    def split_text(t, size=200):
        chunks=[]; cur=""
        for word in t.split():
            if len(cur)+len(word)+1<=size: cur+=(" " if cur else "")+word
            else:
                if cur: chunks.append(cur)
                cur=word
        if cur: chunks.append(cur)
        return chunks

    def fetch_chunk(chunk):
        url=f"https://translate.google.com/translate_tts?ie=UTF-8&q={urllib.parse.quote(chunk)}&tl=id&client=tw-ob"
        return http_get(url)

    chunks=split_text(text, 200)
    loop=asyncio.get_event_loop()
    parts_audio=[]
    for chunk in chunks:
        data=await loop.run_in_executor(None, fetch_chunk, chunk)
        parts_audio.append(data)
    return b"".join(parts_audio)

async def ai_handler(client, message, model_type):
    uid = message.from_user.id if message.from_user else 0
    prompt=get_args(message)

    # Cek suffix s — voice mode
    voice_mode=False
    if prompt.startswith("s ") or prompt=="s":
        voice_mode=True
        prompt=prompt[2:].strip() if prompt.startswith("s ") else ""

    if not prompt:
        cmds={"gemini":".ai","llama":".llama","qwen":".qwen","deepseek":".deepseek"}
        c=cmds.get(model_type,'.ai')
        return await _bot_reply(message, 
            f"Contoh: `{c} pertanyaan kamu`\n"
            f"Suara: `{c} s pertanyaan kamu`"
        )

    sk=get_session_key(message,model_type)
    icons={"gemini":"⚡","llama":"🦙","qwen":"🐉","deepseek":"🧠"}
    icon=icons.get(model_type,'⚡')
    agent_icon = "🤖" if is_owner(uid) else icon
    wait=await _send_loading(message, f"{agent_icon} _{'Agent mikir...' if is_owner(uid) else 'Lagi mikir...'}_")

    # Buat wrapper sync untuk agent loop
    if model_type == "gemini":
        def _ai_func(sk_, prompt_, uid_): return gemini_chat_sync(sk_, prompt_, uid_)
    else:
        def _ai_func(sk_, prompt_, uid_): r,_,e = cf_chat_sync(model_type, sk_, prompt_, uid_); return r, e

    reply, err = await run_agent_loop(_ai_func, sk, prompt, uid, wait)
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")

    if voice_mode:
        try:
            import io
            clean=clean_ai_text(reply)
            audio=await tts_generate(clean)
            af=io.BytesIO(audio); af.name="tts.mp3"
            await wait.delete()
            await message.reply_voice(af)
        except Exception as e:
            await _edit_or_reply(wait, f"❌ TTS gagal: `{esc(str(e))}`\n\n{reply[:2000]}")
    else:
        await _edit_or_reply(wait, reply)


@app.on_message(cmd("ai"))
async def ai_gemini(client,message): await ai_handler(client,message,"gemini")
@app.on_message(cmd("llama"))
async def ai_llama(client,message): await ai_handler(client,message,"llama")
@app.on_message(cmd("qwen"))
async def ai_qwen(client,message): await ai_handler(client,message,"qwen")
@app.on_message(cmd("deepseek"))
async def ai_deepseek(client,message): await ai_handler(client,message,"deepseek")

@app.on_message(cmd("gpt"))
async def gpt_cmd(client, message):
    uid = message.from_user.id if message.from_user else 0
    prompt=get_args(message)

    # Cek suffix s — voice mode
    voice_mode=False
    if prompt.startswith("s ") or prompt=="s":
        voice_mode=True
        prompt=prompt[2:].strip() if prompt.startswith("s ") else ""

    image_b64=None; image_mime=None; file_text=None
    reply_msg = message.reply_to_message

    # Cek media di pesan kita sendiri (kirim foto + .gpt prompt)
    src = message if (message.photo or message.document) else reply_msg

    if src:
        # ── Gambar ──
        if src.photo:
            if not prompt: prompt="Jelaskan gambar ini secara detail"
            wait=await _send_loading(message, "✨ _Download gambar..._")
            try:
                buf=await client.download_media(src.photo,in_memory=True)
                image_b64=base64.b64encode(buf.getvalue()).decode()
                image_mime="image/jpeg"
            except Exception as e:
                return await _edit_or_reply(wait, f"❌ Gagal download gambar: `{esc(str(e))}`")

        # ── Dokumen ──
        elif src.document:
            doc=src.document
            fname=doc.file_name or ""
            fsize=doc.file_size or 0
            if fsize > 6*1024*1024:
                return await _bot_reply(message, f"❌ File terlalu besar! Max 6MB")
            TEXT_EXT=(".py",".js",".ts",".html",".css",".json",".txt",".md",
                      ".xml",".yaml",".yml",".sh",".bat",".c",".cpp",".java",
                      ".go",".rs",".php",".rb",".swift",".kt",".sql",".env",
                      ".toml",".ini",".cfg",".log",".csv")
            IMG_EXT=(".jpg",".jpeg",".png",".gif",".webp")
            ext=("." + fname.rsplit(".",1)[-1].lower()) if "." in fname else ""
            if ext in IMG_EXT:
                if not prompt: prompt="Jelaskan gambar ini secara detail"
                wait=await _send_loading(message, "✨ _Download gambar..._")
                try:
                    buf=await client.download_media(doc,in_memory=True)
                    image_b64=base64.b64encode(buf.getvalue()).decode()
                    image_mime=f"image/{'jpeg' if ext in ('.jpg','.jpeg') else ext[1:]}"
                except Exception as e:
                    return await _bot_reply(message, f"❌ Gagal download: `{esc(str(e))}`")
            elif ext in TEXT_EXT or not ext:
                if not prompt: prompt="Analisis dan jelaskan file ini"
                size_str=f"{fsize/1024:.1f}KB" if fsize<1024*1024 else f"{fsize/1024/1024:.1f}MB"
                wait=await _send_loading(message, f"📄 _Membaca `{esc(fname)}` ({size_str})..._")
                try:
                    buf=await client.download_media(doc,in_memory=True)
                    file_text=buf.getvalue().decode("utf-8",errors="replace")
                    chars=len(file_text); lines=file_text.count('\n')+1
                    await wait.edit_text(f"📄 _`{esc(fname)}` — {lines} baris, {chars:,} karakter_\n✨ _GPT lagi baca..._")
                except Exception as e:
                    return await _edit_or_reply(wait, f"❌ Gagal baca file: `{esc(str(e))}`")
            else:
                return await _bot_reply(message,
                    f"❌ Format `{ext}` belum support!\n\n"
                    f"✅ Support: gambar (jpg/png/gif/webp), teks (py/js/html/json/txt/md/dll)"
                )

        # ── Reply ke teks biasa ──
        elif reply_msg and (reply_msg.text or reply_msg.caption):
            replied_text = (reply_msg.text or reply_msg.caption or "").strip()
            if replied_text:
                if prompt:
                    # Ada prompt + reply teks → gabungkan
                    file_text = replied_text
                else:
                    # Cukup reply tanpa prompt → langsung tanya
                    prompt = replied_text

    if not prompt and not image_b64 and not file_text:
        return await _bot_reply(message,
            "**✨ GPT-5 Nano**\n\n"
            "Cara pakai:\n"
            "`/gpt <pertanyaan>` — tanya langsung\n"
            "`/gpt <prompt>` + kirim foto — analisis gambar\n"
            "Reply foto → `/gpt jelaskan ini`\n"
            "Reply teks → `/gpt` atau `/gpt bagaimana menurutmu`\n"
            "Reply dokumen → `/gpt review kode ini`\n\n"
            "Support file: `py js ts html css json txt md` dll"
        )

    _gpt_load_icon = "🤖" if is_owner(uid) else "✨"
    wait=await _send_loading(message, f"{_gpt_load_icon} _{'Agent mikir...' if is_owner(uid) else ('🔊 GPT lagi mikir...' if voice_mode else 'GPT lagi mikir...')}_")
    sk=get_session_key(message,"gpt")
    def _gpt_agent_func(sk_, prompt_, uid_): return gpt_chat_sync(sk_, prompt_, None, None, file_text, uid_)
    reply, err = await run_agent_loop(_gpt_agent_func, sk, prompt, uid, wait)
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")

    if voice_mode:
        try:
            import io
            clean=clean_ai_text(reply)
            audio=await tts_generate(clean)
            af=io.BytesIO(audio); af.name="tts.mp3"
            await wait.delete()
            await message.reply_voice(af)
        except Exception as e:
            await _edit_or_reply(wait, f"❌ TTS gagal: `{esc(str(e))}`\n\n{reply[:2000]}")
    else:
        await _edit_or_reply(wait, reply)

@app.on_message(cmd("gptclr"))
async def gpt_clr(client, message):
    sk=get_session_key(message,"gpt")
    lock=get_ai_lock("gpt",sk)
    with lock: ai_sessions["gpt"].pop(sk,None)
    await _bot_reply(message, f"🗑️ Riwayat GPT dihapus!")

# ═══════════════════════════════════
# ═══════════════════════════════════
# GPTX — VibeDev Proxy (All-in-One)
# ═══════════════════════════════════
@app.on_message(cmd("gptx","vibe"))
async def gptx_cmd(client, message):
    """ALL-IN-ONE GPTX handler — chat, vision, file, summarize, review, fix, translate, image gen"""
    uid = message.from_user.id if message.from_user else 0
    prompt = get_args(message)

    # Voice mode
    voice_mode = False
    if prompt.startswith("s ") or prompt == "s":
        voice_mode = True
        prompt = prompt[2:].strip() if prompt.startswith("s ") else ""

    image_b64 = None; image_mime = None; file_text = None
    reply_msg = message.reply_to_message
    src = message if (message.photo or message.document) else reply_msg

    if src:
        # ── Gambar (Vision) ──
        if src.photo:
            if not prompt: prompt = "Jelaskan gambar ini secara detail"
            wait = await _send_loading(message, "⚡ _Download gambar..._")
            try:
                buf = await client.download_media(src.photo, in_memory=True)
                image_b64 = base64.b64encode(buf.getvalue()).decode()
                image_mime = "image/jpeg"
            except Exception as e:
                return await _edit_or_reply(wait, f"❌ Gagal download gambar: `{esc(str(e))}`")

        # ── Dokumen/File (UNLIMITED — baca semua format) ──
        elif src.document:
            doc = src.document
            fname = doc.file_name or "file"
            fsize = doc.file_size or 0
            if fsize > 2000*1024*1024:
                return await _bot_reply(message, "❌ File terlalu besar!")
            IMG_EXT = (".jpg",".jpeg",".png",".gif",".webp",".bmp")
            ext = ("." + fname.rsplit(".",1)[-1].lower()) if "." in fname else ""
            if ext in IMG_EXT:
                # File gambar → kirim sebagai vision
                if not prompt: prompt = "Jelaskan gambar ini secara detail"
                wait = await _send_loading(message, "⚡ _Download gambar..._")
                try:
                    buf = await client.download_media(doc, in_memory=True)
                    image_b64 = base64.b64encode(buf.getvalue()).decode()
                    image_mime = f"image/{'jpeg' if ext in ('.jpg','.jpeg') else ext[1:]}"
                except Exception as e:
                    return await _bot_reply(message, f"❌ Gagal download: `{esc(str(e))}`")
            else:
                # Semua file lain → coba baca sebagai teks (TANPA LIMIT, TANPA FILTER EXTENSION)
                if not prompt: prompt = "Analisis dan jelaskan file ini secara mendalam"
                size_str = f"{fsize/1024:.1f}KB" if fsize < 1024*1024 else f"{fsize/1024/1024:.1f}MB"
                wait = await _send_loading(message, f"📄 _Membaca `{esc(fname)}` ({size_str})..._")
                try:
                    buf = await client.download_media(doc, in_memory=True)
                    file_text = buf.getvalue().decode("utf-8", errors="replace")
                    chars = len(file_text); lines = file_text.count('\n') + 1
                    await wait.edit_text(f"📄 _`{esc(fname)}` — {lines:,} baris, {chars:,} karakter_\n⚡ _GPTX lagi baca..._")
                except Exception as e:
                    return await _edit_or_reply(wait, f"❌ Gagal baca file: `{esc(str(e))}`")

        # ── Reply ke teks biasa ──
        elif reply_msg and (reply_msg.text or reply_msg.caption):
            replied_text = (reply_msg.text or reply_msg.caption or "").strip()
            if replied_text:
                if prompt:
                    file_text = replied_text
                else:
                    prompt = replied_text

    if not prompt and not image_b64 and not file_text:
        midx = get_config("gptx_model_version", 0)
        mname = GPTX_MODELS[min(midx, len(GPTX_MODELS)-1)][0]
        mid = GPTX_MODELS[min(midx, len(GPTX_MODELS)-1)][1]
        return await _bot_reply(message,
            f"**⚡ GPTX VibeDev** — `{mname}`\n\n"
            f"**All-in-One AI Command:**\n"
            f"`/gptx <tanya>` — chat langsung\n"
            f"`/gptx s <tanya>` — jawab + suara\n"
            f"`/gptx` + kirim foto → analisis gambar\n"
            f"`/gptx` + reply file → baca & analisis\n"
            f"`/gptx` + reply teks → analisis/jawab\n\n"
            f"**Contoh:**\n"
            f"`/gptx jelaskan quantum computing`\n"
            f"`/gptx review kode ini` _(reply file)_\n"
            f"`/gptx fix bug di kode ini` _(reply file)_\n"
            f"`/gptx summarize` _(reply file/teks)_\n"
            f"`/gptx translate ke jepang` _(reply teks)_\n"
            f"`/gptx buatkan unit test` _(reply file)_\n"
            f"`/gptx optimize kode ini` _(reply file)_\n\n"
            f"Model: `{mid}` | `/gptxmodel` ganti model\n"
            f"File: **UNLIMITED** baca | **50MB** kirim\n"
            f"Output: **MAX** | `/gptxclr` hapus riwayat"
        )

    # Get model name
    midx = get_config("gptx_model_version", 0)
    mname = GPTX_MODELS[min(midx, len(GPTX_MODELS)-1)][0]

    _gptx_icon = "🤖" if is_owner(uid) else "⚡"
    wait_text = f"{_gptx_icon} _{'Agent mikir...' if is_owner(uid) else ('🔊 GPTX (' + mname + ') lagi mikir...' if voice_mode else 'GPTX (' + mname + ') lagi mikir...')}_"
    if not (src and (src.photo or src.document)):
        wait = await _send_loading(message, wait_text)
    else:
        try: await wait.edit_text(wait_text)
        except: wait = await _send_loading(message, wait_text)

    sk = get_session_key(message, "gptx")
    def _gptx_agent_func(sk_, prompt_, uid_): return gptx_chat_sync(sk_, prompt_, image_b64, image_mime, file_text, uid_, 100000)
    reply, err = await run_agent_loop(_gptx_agent_func, sk, prompt, uid, wait)
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")

    if voice_mode:
        try:
            import io
            clean = clean_ai_text(reply)
            audio = await tts_generate(clean)
            af = io.BytesIO(audio); af.name = "tts.mp3"
            await wait.delete()
            await message.reply_voice(af)
        except Exception as e:
            await _edit_or_reply(wait, f"❌ TTS gagal: `{esc(str(e))}`\n\n{reply[:2000]}")
    else:
        import io as _io, zipfile as _zipf

        # Map bahasa ke extension
        LANG_EXT = {
            "python":"py","py":"py","javascript":"js","js":"js","typescript":"ts","ts":"ts",
            "html":"html","css":"css","json":"json","xml":"xml","yaml":"yaml","yml":"yml",
            "bash":"sh","sh":"sh","shell":"sh","sql":"sql","java":"java","cpp":"cpp","c":"c",
            "go":"go","rust":"rs","rs":"rs","php":"php","ruby":"rb","swift":"swift","kotlin":"kt",
            "dart":"dart","lua":"lua","r":"r","scala":"scala","perl":"pl","vue":"vue",
            "jsx":"jsx","tsx":"tsx","svelte":"svelte","dockerfile":"Dockerfile",
            "makefile":"Makefile","toml":"toml","ini":"ini","csv":"csv","md":"md","txt":"txt",
        }

        prompt_lower = (prompt or "").lower()
        # ZIP hanya kalau user KETIK bungkus/zip
        want_zip = any(k in prompt_lower for k in ["zip","bungkus","compress","archive","pack"])

        # ── Extract code blocks dari reply ──
        code_pattern = re.compile(r'```(\w*)\n(.*?)```', re.DOTALL)
        code_blocks = code_pattern.findall(reply)

        files_to_send = []
        for lang, code in code_blocks:
            code = code.strip()
            if len(code) < 30: continue
            ext = LANG_EXT.get(lang.lower(), "txt") if lang else "txt"
            fname_out = f"output.{ext}"
            if ext == "py": fname_out = "script.py"
            elif ext == "js": fname_out = "script.js"
            elif ext == "ts": fname_out = "script.ts"
            elif ext == "html": fname_out = "index.html"
            elif ext == "css": fname_out = "style.css"
            elif ext == "sql": fname_out = "query.sql"
            elif ext == "sh": fname_out = "script.sh"
            elif ext == "json": fname_out = "data.json"
            elif ext == "java": fname_out = "Main.java"
            elif ext in ("cpp","c"): fname_out = f"main.{ext}"
            elif ext == "go": fname_out = "main.go"
            elif ext == "rs": fname_out = "main.rs"
            elif ext == "php": fname_out = "index.php"
            elif ext == "rb": fname_out = "script.rb"
            elif ext == "dart": fname_out = "main.dart"
            elif ext == "kt": fname_out = "Main.kt"
            elif ext == "swift": fname_out = "main.swift"
            elif ext == "vue": fname_out = "App.vue"
            elif ext == "svelte": fname_out = "App.svelte"
            existing = [f[0] for f in files_to_send]
            if fname_out in existing:
                base, fext = fname_out.rsplit(".", 1)
                i = 2
                while f"{base}_{i}.{fext}" in existing: i += 1
                fname_out = f"{base}_{i}.{fext}"
            files_to_send.append((fname_out, code.encode("utf-8")))

        await wait.delete()

        # ══ Kirim teks jawaban ke chat (SINGKAT, tidak dipecah) ══
        # Hapus code block dari teks chat — kode dikirim sebagai file
        if files_to_send:
            txt_chat = re.sub(r'```\w*\n.*?```', '', reply, flags=re.DOTALL).strip()
            # Bersihkan baris kosong berlebih
            txt_chat = re.sub(r'\n{3,}', '\n\n', txt_chat).strip()
            if txt_chat:
                await _send_long(message, txt_chat)
        else:
            # Tidak ada file — kirim teks biasa
            # Kirim sebagai teks biasa (split otomatis kalau panjang)
            await _send_long(message, reply)

        # ══ Kirim code files (SELALU kirim, bukan opsional) ══
        if files_to_send:
            if want_zip:
                try:
                    zip_buf = _io.BytesIO()
                    with _zipf.ZipFile(zip_buf, 'w', _zipf.ZIP_DEFLATED) as zf:
                        for fname, content in files_to_send:
                            zf.writestr(fname, content)
                    zip_buf.seek(0)
                    zip_buf.name = "gptx_output.zip"
                    await message.reply_document(zip_buf, caption=f"📦 {len(files_to_send)} file")
                except Exception as e:
                    log(f"[GPTX_ZIP_ERR] {e}")
                    for fname, content in files_to_send:
                        buf = _io.BytesIO(content); buf.name = fname
                        try: await message.reply_document(buf, caption=f"📄 `{fname}`")
                        except: pass
            else:
                for fname, content in files_to_send:
                    buf = _io.BytesIO(content); buf.name = fname
                    try:
                        await message.reply_document(buf, caption=f"📄 `{fname}` ({len(content):,} bytes)")
                    except: pass

@app.on_message(cmd("gptxclr","vibeclr"))
async def gptx_clr(client, message):
    sk = get_session_key(message, "gptx")
    lock = get_ai_lock("gptx", sk)
    with lock: ai_sessions["gptx"].pop(sk, None)
    await _bot_reply(message, "🗑️ Riwayat GPTX dihapus!")

@app.on_message(cmd("gptxmodel","gptxmodels","vibemodel"))
async def gptxmodel_cmd(client, message):
    """Inline model selector untuk GPTX"""
    cur = get_config("gptx_model_version", 0)
    rows_c = [[{"text":f"{'✅ ' if i==cur else ''}{m[0]}","callback":f"cfg_gptx_set_{i}","style":"success" if i==cur else "primary"}] for i,m in enumerate(GPTX_MODELS)]
    text = "**⚡ Pilih GPTX Model (VibeDev):**\n\n"
    for i,m in enumerate(GPTX_MODELS):
        text += f"{'✅' if i==cur else '⬜'} `{m[1]}` — {m[0]}\n"
    await send_with_color(message.chat.id, text, rows_c)

@app.on_message(cmd("gptxset","vibeset"))
async def gptxset_cmd(client, message):
    if not is_owner(message.from_user.id if message.from_user else 0): return
    args = get_args(message).strip()
    if not args: return await _bot_reply(message, "Usage: `/gptxset <bearer_token>`")
    cfg = load_gptx_config()
    cfg["token"] = args; cfg["status"] = "valid"
    save_gptx_config(cfg)
    await _bot_reply(message, f"✅ GPTX token diupdate! `{sensor_key(args)}`")

@app.on_message(cmd("gptxurl","vibeurl"))
async def gptxurl_cmd(client, message):
    if not is_owner(message.from_user.id if message.from_user else 0): return
    args = get_args(message).strip()
    if not args: return await _bot_reply(message, "Usage: `/gptxurl <base_url>`")
    cfg = load_gptx_config()
    cfg["base_url"] = args.rstrip("/")
    save_gptx_config(cfg)
    await _bot_reply(message, f"✅ GPTX URL diupdate! `{args}`")

@app.on_message(cmd("gptxinfo","vibeinfo"))
async def gptxinfo_cmd(client, message):
    cfg = load_gptx_config()
    st = "✅" if cfg.get("status")=="valid" else "⚠️" if cfg.get("status")=="limit" else "❌"
    midx = get_config("gptx_model_version", 0)
    mname, mid = GPTX_MODELS[min(midx, len(GPTX_MODELS)-1)]
    await _bot_reply(message,
        f"**⚡ GPTX VibeDev**\n\n"
        f"Status: {st} | URL: `{cfg.get('base_url','?')}`\n"
        f"Token: `{sensor_key(cfg.get('token','?'))}`\n"
        f"Model: `{mname}` (`{mid}`)\n"
        f"Models: `{len(GPTX_MODELS)}` | Context: **UNLIMITED**\n"
        f"Output: **MAX** | File: **50MB kirim**"
    )

# ═══════════════════════════════════
# CLAUDEX (Claude Proxy) COMMANDS
# ═══════════════════════════════════
@app.on_message(cmd("claudex","cx"))
async def claudex_cmd(client, message):
    """ALL-IN-ONE ClaudeX handler — chat, vision, file, summarize, review, fix, translate"""
    uid = message.from_user.id if message.from_user else 0
    prompt = get_args(message)

    # Voice mode
    voice_mode = False
    if prompt.startswith("s ") or prompt == "s":
        voice_mode = True
        prompt = prompt[2:].strip() if prompt.startswith("s ") else ""

    image_b64 = None; image_mime = None; file_text = None
    reply_msg = message.reply_to_message
    src = message if (message.photo or message.document) else reply_msg

    if src:
        # ── Gambar (Vision) ──
        if src.photo:
            if not prompt: prompt = "Jelaskan gambar ini secara detail"
            wait = await _send_loading(message, "🧠 _Download gambar..._")
            try:
                buf = await client.download_media(src.photo, in_memory=True)
                image_b64 = base64.b64encode(buf.getvalue()).decode()
                image_mime = "image/jpeg"
            except Exception as e:
                return await _edit_or_reply(wait, f"❌ Gagal download gambar: `{esc(str(e))}`")

        # ── Dokumen/File ──
        elif src.document:
            doc = src.document
            fname = doc.file_name or "file"
            fsize = doc.file_size or 0
            if fsize > 2000*1024*1024:
                return await _bot_reply(message, "❌ File terlalu besar!")
            IMG_EXT = (".jpg",".jpeg",".png",".gif",".webp",".bmp")
            ext = ("." + fname.rsplit(".",1)[-1].lower()) if "." in fname else ""
            if ext in IMG_EXT:
                if not prompt: prompt = "Jelaskan gambar ini secara detail"
                wait = await _send_loading(message, "🧠 _Download gambar..._")
                try:
                    buf = await client.download_media(doc, in_memory=True)
                    image_b64 = base64.b64encode(buf.getvalue()).decode()
                    image_mime = f"image/{'jpeg' if ext in ('.jpg','.jpeg') else ext[1:]}"
                except Exception as e:
                    return await _bot_reply(message, f"❌ Gagal download: `{esc(str(e))}`")
            else:
                if not prompt: prompt = "Analisis dan jelaskan file ini secara mendalam"
                size_str = f"{fsize/1024:.1f}KB" if fsize < 1024*1024 else f"{fsize/1024/1024:.1f}MB"
                wait = await _send_loading(message, f"📄 _Membaca `{esc(fname)}` ({size_str})..._")
                try:
                    buf = await client.download_media(doc, in_memory=True)
                    file_text = buf.getvalue().decode("utf-8", errors="replace")
                    chars = len(file_text); lines = file_text.count('\n') + 1
                    await wait.edit_text(f"📄 _`{esc(fname)}` — {lines:,} baris, {chars:,} karakter_\n🧠 _ClaudeX lagi baca..._")
                except Exception as e:
                    return await _edit_or_reply(wait, f"❌ Gagal baca file: `{esc(str(e))}`")

        # ── Reply ke teks biasa ──
        elif reply_msg and (reply_msg.text or reply_msg.caption):
            replied_text = (reply_msg.text or reply_msg.caption or "").strip()
            if replied_text:
                if prompt:
                    file_text = replied_text
                else:
                    prompt = replied_text

    if not prompt and not image_b64 and not file_text:
        midx = get_config("claudex_model_version", 0)
        mname = CLAUDEX_MODELS[min(midx, len(CLAUDEX_MODELS)-1)][0]
        mid = CLAUDEX_MODELS[min(midx, len(CLAUDEX_MODELS)-1)][1]
        return await _bot_reply(message,
            f"**🧠 ClaudeX Proxy** — `{mname}`\n\n"
            f"**All-in-One AI Command:**\n"
            f"`/claudex <tanya>` — chat langsung\n"
            f"`/claudex s <tanya>` — jawab + suara\n"
            f"`/claudex` + kirim foto → analisis gambar\n"
            f"`/claudex` + reply file → baca & analisis\n"
            f"`/claudex` + reply teks → analisis/jawab\n\n"
            f"**Contoh:**\n"
            f"`/claudex jelaskan quantum computing`\n"
            f"`/claudex review kode ini` _(reply file)_\n"
            f"`/claudex fix bug di kode ini` _(reply file)_\n"
            f"`/claudex summarize` _(reply file/teks)_\n"
            f"`/claudex translate ke jepang` _(reply teks)_\n\n"
            f"Model: `{mid}` | `/claudexmodel` ganti model\n"
            f"`/claudexclr` hapus riwayat"
        )

    # Get model name
    midx = get_config("claudex_model_version", 0)
    mname = CLAUDEX_MODELS[min(midx, len(CLAUDEX_MODELS)-1)][0]

    _cx_icon = "🤖" if is_owner(uid) else "🧠"
    wait_text = f"{_cx_icon} _{'Agent mikir...' if is_owner(uid) else ('🔊 ClaudeX (' + mname + ') lagi mikir...' if voice_mode else 'ClaudeX (' + mname + ') lagi mikir...')}_"
    if not (src and (src.photo or src.document)):
        wait = await _send_loading(message, wait_text)
    else:
        try: await wait.edit_text(wait_text)
        except: wait = await _send_loading(message, wait_text)

    sk = get_session_key(message, "claudex")
    def _cx_agent_func(sk_, prompt_, uid_): return claudex_chat_sync(sk_, prompt_, image_b64, image_mime, file_text, uid_, 8192)
    reply, err = await run_agent_loop(_cx_agent_func, sk, prompt, uid, wait)
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")

    if voice_mode:
        try:
            import io
            clean = clean_ai_text(reply)
            audio = await tts_generate(clean)
            af = io.BytesIO(audio); af.name = "tts.mp3"
            await wait.delete()
            await message.reply_voice(af)
        except Exception as e:
            await _edit_or_reply(wait, f"❌ TTS gagal: `{esc(str(e))}`\n\n{reply[:2000]}")
    else:
        import io as _io, zipfile as _zipf

        LANG_EXT = {
            "python":"py","py":"py","javascript":"js","js":"js","typescript":"ts","ts":"ts",
            "html":"html","css":"css","json":"json","xml":"xml","yaml":"yaml","yml":"yml",
            "bash":"sh","sh":"sh","shell":"sh","sql":"sql","java":"java","cpp":"cpp","c":"c",
            "go":"go","rust":"rs","rs":"rs","php":"php","ruby":"rb","swift":"swift","kotlin":"kt",
            "dart":"dart","lua":"lua","r":"r","scala":"scala","perl":"pl","vue":"vue",
            "jsx":"jsx","tsx":"tsx","svelte":"svelte","dockerfile":"Dockerfile",
            "makefile":"Makefile","toml":"toml","ini":"ini","csv":"csv","md":"md","txt":"txt",
        }

        prompt_lower = (prompt or "").lower()
        want_zip = any(k in prompt_lower for k in ["zip","bungkus","compress","archive","pack"])

        code_pattern = re.compile(r'```(\w*)\n(.*?)```', re.DOTALL)
        code_blocks = code_pattern.findall(reply)

        files_to_send = []
        for lang, code in code_blocks:
            code = code.strip()
            if len(code) < 30: continue
            ext = LANG_EXT.get(lang.lower(), "txt") if lang else "txt"
            fname_out = f"output.{ext}"
            if ext == "py": fname_out = "script.py"
            elif ext == "js": fname_out = "script.js"
            elif ext == "ts": fname_out = "script.ts"
            elif ext == "html": fname_out = "index.html"
            elif ext == "css": fname_out = "style.css"
            elif ext == "sql": fname_out = "query.sql"
            elif ext == "sh": fname_out = "script.sh"
            elif ext == "json": fname_out = "data.json"
            elif ext == "java": fname_out = "Main.java"
            elif ext in ("cpp","c"): fname_out = f"main.{ext}"
            elif ext == "go": fname_out = "main.go"
            elif ext == "rs": fname_out = "main.rs"
            elif ext == "php": fname_out = "index.php"
            elif ext == "rb": fname_out = "script.rb"
            elif ext == "dart": fname_out = "main.dart"
            elif ext == "kt": fname_out = "Main.kt"
            elif ext == "swift": fname_out = "main.swift"
            elif ext == "vue": fname_out = "App.vue"
            elif ext == "svelte": fname_out = "App.svelte"
            existing = [f[0] for f in files_to_send]
            if fname_out in existing:
                base, fext = fname_out.rsplit(".", 1)
                i = 2
                while f"{base}_{i}.{fext}" in existing: i += 1
                fname_out = f"{base}_{i}.{fext}"
            files_to_send.append((fname_out, code.encode("utf-8")))

        await wait.delete()

        if files_to_send:
            txt_chat = re.sub(r'```\w*\n.*?```', '', reply, flags=re.DOTALL).strip()
            txt_chat = re.sub(r'\n{3,}', '\n\n', txt_chat).strip()
            if txt_chat:
                await _send_long(message, txt_chat)
        else:
            # Kirim sebagai teks biasa (split otomatis kalau panjang)
            await _send_long(message, reply)

        if files_to_send:
            if want_zip:
                try:
                    zip_buf = _io.BytesIO()
                    with _zipf.ZipFile(zip_buf, 'w', _zipf.ZIP_DEFLATED) as zf:
                        for fname, content in files_to_send:
                            zf.writestr(fname, content)
                    zip_buf.seek(0)
                    zip_buf.name = "claudex_output.zip"
                    await message.reply_document(zip_buf, caption=f"📦 {len(files_to_send)} file")
                except Exception as e:
                    log(f"[CLAUDEX_ZIP_ERR] {e}")
                    for fname, content in files_to_send:
                        buf = _io.BytesIO(content); buf.name = fname
                        try: await message.reply_document(buf, caption=f"📄 `{fname}`")
                        except: pass
            else:
                for fname, content in files_to_send:
                    buf = _io.BytesIO(content); buf.name = fname
                    try:
                        await message.reply_document(buf, caption=f"📄 `{fname}` ({len(content):,} bytes)")
                    except: pass

@app.on_message(cmd("claudexclr","cxclr"))
async def claudex_clr(client, message):
    sk = get_session_key(message, "claudex")
    lock = get_ai_lock("claudex", sk)
    with lock: ai_sessions["claudex"].pop(sk, None)
    await _bot_reply(message, "🗑️ Riwayat ClaudeX dihapus!")

@app.on_message(cmd("claudexmodel","claudexmodels","cxmodel"))
async def claudexmodel_cmd(client, message):
    """Inline model selector untuk ClaudeX"""
    cur = get_config("claudex_model_version", 0)
    rows_c = [[{"text":f"{'✅ ' if i==cur else ''}{m[0]}","callback":f"cfg_claudex_set_{i}","style":"success" if i==cur else "primary"}] for i,m in enumerate(CLAUDEX_MODELS)]
    text = "**🧠 Pilih ClaudeX Model:**\n\n"
    for i,m in enumerate(CLAUDEX_MODELS):
        text += f"{'✅' if i==cur else '⬜'} `{m[1]}` — {m[0]}\n"
    await send_with_color(message.chat.id, text, rows_c)

@app.on_message(cmd("claudexset","cxset"))
async def claudexset_cmd(client, message):
    if not is_owner(message.from_user.id if message.from_user else 0): return
    args = get_args(message).strip()
    if not args: return await _bot_reply(message, "Usage: `/claudexset <api_key>`")
    cfg = load_claudex_config()
    cfg["token"] = args; cfg["status"] = "valid"
    save_claudex_config(cfg)
    await _bot_reply(message, f"✅ ClaudeX token diupdate! `{sensor_key(args)}`")

@app.on_message(cmd("claudexurl","cxurl"))
async def claudexurl_cmd(client, message):
    if not is_owner(message.from_user.id if message.from_user else 0): return
    args = get_args(message).strip()
    if not args: return await _bot_reply(message, "Usage: `/claudexurl <base_url>`")
    cfg = load_claudex_config()
    cfg["base_url"] = args.rstrip("/")
    save_claudex_config(cfg)
    await _bot_reply(message, f"✅ ClaudeX URL diupdate! `{args}`")

@app.on_message(cmd("claudexinfo","cxinfo"))
async def claudexinfo_cmd(client, message):
    cfg = load_claudex_config()
    st = "✅" if cfg.get("status")=="valid" else "⚠️" if cfg.get("status")=="limit" else "❌"
    midx = get_config("claudex_model_version", 0)
    mname, mid = CLAUDEX_MODELS[min(midx, len(CLAUDEX_MODELS)-1)]
    await _bot_reply(message,
        f"**🧠 ClaudeX Proxy**\n\n"
        f"Status: {st} | URL: `{cfg.get('base_url','?')}`\n"
        f"Token: `{sensor_key(cfg.get('token','?'))}`\n"
        f"Model: `{mname}` (`{mid}`)\n"
        f"API: Anthropic Messages Format\n"
        f"Models: `{len(CLAUDEX_MODELS)}` | Max Tokens: **8192**"
    )

@app.on_message(cmd("gptplus"))
async def gptplus_cmd(client, message):
    if not is_owner(message.from_user.id): return
    if not get_args(message): return await _bot_reply(message, f"Usage: `/gptplus <api_key>`")
    key=get_args(message)
    wait=await _send_loading(message, "🔍 _Validasi GPT key..._")
    try:
        payload=json.dumps({"model":"gpt-5-nano","input":"hi","store":False}).encode()
        req=urllib.request.Request(
            "https://api.openai.com/v1/responses",
            data=payload,
            headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"}
        )
        with urllib.request.urlopen(req,timeout=20) as r: json.loads(r.read())
        apis=load_gpt_apis()
        if any(a["key"]==key for a in apis):

            return await _bot_reply(message, f"⚠️ Key sudah ada!")
        apis.append({"key":key,"status":"valid"})
        save_gpt_apis(apis)
        await _bot_reply(message, f"✅ GPT key ditambahkan! Total: `{len(apis)}` key")
    except urllib.error.HTTPError as e:
        body=e.read().decode(errors="replace")
        try: msg=json.loads(body).get("error",{}).get("message",str(e))
        except: msg=str(e)
        await _bot_reply(message, f"❌ Key tidak valid: `{esc(msg)}`")
    except Exception as e:
        await _bot_reply(message, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("gptlist"))
async def gptlist_cmd(client, message):
    if not is_owner(message.from_user.id): return
    apis=load_gpt_apis()
    if not apis: return await _bot_reply(message, f"❌ Belum ada GPT API key!\nTambah: `.gptplus <key>`")
    lines=[]
    for i,a in enumerate(apis):
        st="✅" if a.get("status")=="valid" else "⚠️" if a.get("status")=="limit" else "❌"
        k=a["key"]; masked=k[:8]+"..."+(k[-4:] if len(k)>12 else "")
        lines.append(f"{st} #{i+1} `{masked}`")
    await _bot_reply(message, f"🔑 **GPT API Keys ({len(apis)})**\n\n"+"\n".join(lines)+"\n\n_Hapus: `.gptdel <nomor>`_")

@app.on_message(cmd("gptdel"))
async def gptdel_cmd(client, message):
    if not is_owner(message.from_user.id): return
    if not get_args(message): return await _bot_reply(message, f"Usage: `/gptdel <nomor>`")
    try:
        num=int(get_args(message))
        apis=load_gpt_apis()
        if not 1<=num<=len(apis): return await _bot_reply(message, f"❌ Nomor tidak valid!")
        apis.pop(num-1); save_gpt_apis(apis)
        await _bot_reply(message, f"🗑️ GPT key #{num} dihapus! Sisa: `{len(apis)}`")
    except ValueError: await _bot_reply(message, f"❌ Masukkan angka!")

@app.on_message(cmd("gptcheck"))
async def gptcheck_cmd(client, message):
    """Test key aktif ke model tertentu. Usage: .gptcheck gpt-4o"""
    if not is_owner(message.from_user.id): return
    model=get_args(message) if not get_args(message) else "gpt-5-nano"
    key=get_active_gpt()
    if not key: return await _bot_reply(message, f"❌ Belum ada GPT key! `.gptplus <key>`")
    await _bot_reply(message, f"🔍 _Test model `{esc(model)}`..._")
    loop=asyncio.get_event_loop()
    def _check():
        try:
            payload=json.dumps({"model":model,"input":"Reply with: OK","store":False}).encode()
            req=urllib.request.Request(
                "https://api.openai.com/v1/responses",
                data=payload,
                headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"}
            )
            with urllib.request.urlopen(req,timeout=20) as r:
                data=json.loads(r.read())
            # Ambil output_text bersih
            reply=data.get("output_text","")
            if not reply:
                for item in data.get("output",[]):
                    for c in item.get("content",[]):
                        if c.get("type")=="output_text": reply=c.get("text",""); break
                    if reply: break
            if not reply: reply="(model merespon tapi output kosong)"
            return True, reply.strip()
        except urllib.error.HTTPError as e:
            body=e.read().decode(errors="replace")
            try: msg=json.loads(body).get("error",{}).get("message",str(e))
            except: msg=str(e)
            return False, f"HTTP {e.code}: {msg}"
        except Exception as e: return False, str(e)
    ok,msg=await loop.run_in_executor(None,_check)
    k=key[:8]+"..."+key[-4:]
    if ok:
        await _bot_reply(message, 
            f"✅ **Model `{esc(model)}` SUPPORT!**\n\n"
            f"🔑 Key : `{k}`\n"
            f"💬 Reply: _{esc(msg[:200])}_"
        )
    else:
        await _bot_reply(message, 
            f"❌ **Model `{esc(model)}` TIDAK support**\n\n"
            f"🔑 Key : `{k}`\n"
            f"⚠️ Error: `{esc(msg[:300])}`"
        )

@app.on_message(cmd("gptmodels"))
async def gptmodels_cmd(client, message):
    """Cek semua model OpenAI yang tersedia di key aktif"""
    if not is_owner(message.from_user.id): return
    key=get_active_gpt()
    if not key: return await _bot_reply(message, f"❌ Belum ada GPT key! `.gptplus <key>`")
    wait=await _send_loading(message, "🔍 _Ambil daftar model..._")
    loop=asyncio.get_event_loop()
    def _list():
        for attempt in range(3):
            try:
                req=urllib.request.Request(
                    "https://api.openai.com/v1/models",
                    headers={"Authorization":f"Bearer {key}"}
                )
                with urllib.request.urlopen(req,timeout=15) as r:
                    data=json.loads(r.read())
                all_models=[m["id"] for m in data.get("data",[])]
                gpt=[m for m in all_models if "gpt" in m.lower()]
                gpt.sort()
                return gpt, len(all_models), None
            except urllib.error.HTTPError as e:
                body=e.read().decode(errors="replace")
                try: msg=json.loads(body).get("error",{}).get("message",str(e))
                except: msg=str(e)
                if e.code in (502,503,504) and attempt<2:
                    import time as _t; _t.sleep(2)
                    continue
                return None, 0, f"HTTP {e.code}: {msg}"
            except Exception as e:
                if attempt<2:
                    import time as _t; _t.sleep(2)
                    continue
                return None, 0, str(e)
        return None, 0, "Timeout setelah 3x retry"

    models, total, err = await loop.run_in_executor(None, _list)
    if err:
        return await _edit_or_reply(wait, f"❌ Gagal: `{esc(err)}`")

    k=key[:8]+"..."+key[-4:]
    # Tampilkan max 20 model, inline biar ringkas
    shown = models[:20]
    lines = "  ".join(f"`{m}`" for m in shown)
    more = f"\n\n_...+{len(models)-20} model lainnya_" if len(models)>20 else ""

    await _bot_reply(message, 
        f"📋 **Model GPT** ({len(models)} dari {total} total)\n"
        f"🔑 Key: `{k}`\n\n"
        f"{lines}"
        f"{more}\n\n"
        f"_Test: `.gptcheck <nama_model>`_"
    )

@app.on_message(cmd("aiclr","aiclear"))
async def ai_clear(client, message):
    if not await is_sudo_or_owner(message.from_user.id): return
    for mt in ai_sessions:
        sk=get_session_key(message,mt); lock=get_ai_lock(mt,sk)
        with lock: ai_sessions[mt].pop(sk,None)
    await _bot_reply(message, f"🗑️ Semua riwayat AI dihapus! Fresh start 🆕")

# ─── PERSONA COMMANDS ───────────────────────────────────────────────────────
def _persona_handler(model_label):
    async def handler(client, message):
        pass
    return handler

@app.on_message(cmd("ai_person","aiperson","ai_persona","gemini_person","gemini_persona",
                    "llama_person","llama_persona","qwen_person","qwen_persona",
                    "deepseek_person","deepseek_persona","ds_person",
                    "gpt_person","gpt_persona","claude_person","claude_persona"))
async def persona_disabled(client, message):
    pass

# ═══════════════════════════════════
# CLAUDE AI — FULL CLAUDE CODE FEATURES
# ═══════════════════════════════════

@app.on_message(cmd("claude","cl"))
async def claude_cmd(client, message):
    """Claude AI chat — support text, image, file, reply"""
    uid = message.from_user.id if message.from_user else 0
    prompt=get_args(message)

    # Voice mode
    voice_mode=False
    if prompt.startswith("s ") or prompt=="s":
        voice_mode=True
        prompt=prompt[2:].strip() if prompt.startswith("s ") else ""

    image_b64=None; image_mime=None; file_text=None
    reply_msg = message.reply_to_message

    # Cek media di pesan kita sendiri (kirim foto + /claude prompt)
    src = message if (message.photo or message.document) else reply_msg

    if src:
        # ── Gambar ──
        if src.photo:
            if not prompt: prompt="Jelaskan gambar ini secara detail"
            wait=await _send_loading(message, "🔮 _Download gambar..._")
            try:
                buf=await client.download_media(src.photo,in_memory=True)
                image_b64=base64.b64encode(buf.getvalue()).decode()
                image_mime="image/jpeg"
            except Exception as e:
                return await _edit_or_reply(wait, f"❌ Gagal download gambar: `{esc(str(e))}`")

        # ── Dokumen ──
        elif src.document:
            doc=src.document
            fname=doc.file_name or ""
            fsize=doc.file_size or 0
            if fsize > 6*1024*1024:
                return await _bot_reply(message, f"❌ File terlalu besar! Max 6MB")
            TEXT_EXT=(".py",".js",".ts",".html",".css",".json",".txt",".md",
                      ".xml",".yaml",".yml",".sh",".bat",".c",".cpp",".java",
                      ".go",".rs",".php",".rb",".swift",".kt",".sql",".env",
                      ".toml",".ini",".cfg",".log",".csv",".jsx",".tsx",".vue",
                      ".svelte",".dart",".lua",".r",".scala",".zig",".ex",".exs",
                      ".hs",".ml",".clj",".erl",".tf",".dockerfile",".makefile")
            IMG_EXT=(".jpg",".jpeg",".png",".gif",".webp")
            ext=("." + fname.rsplit(".",1)[-1].lower()) if "." in fname else ""
            if ext in IMG_EXT:
                if not prompt: prompt="Jelaskan gambar ini secara detail"
                wait=await _send_loading(message, "🔮 _Download gambar..._")
                try:
                    buf=await client.download_media(doc,in_memory=True)
                    image_b64=base64.b64encode(buf.getvalue()).decode()
                    image_mime=f"image/{'jpeg' if ext in ('.jpg','.jpeg') else ext[1:]}"
                except Exception as e:
                    return await _bot_reply(message, f"❌ Gagal download: `{esc(str(e))}`")
            elif ext in TEXT_EXT or not ext:
                if not prompt: prompt="Review dan analisis kode/file ini. Jelaskan apa yang dilakukan, potensi bug, dan saran perbaikan."
                size_str=f"{fsize/1024:.1f}KB" if fsize<1024*1024 else f"{fsize/1024/1024:.1f}MB"
                wait=await _send_loading(message, f"📄 _Membaca `{esc(fname)}` ({size_str})..._")
                try:
                    buf=await client.download_media(doc,in_memory=True)
                    file_text=buf.getvalue().decode("utf-8",errors="replace")
                    chars=len(file_text); lines=file_text.count('\n')+1
                    await wait.edit_text(f"📄 _`{esc(fname)}` — {lines} baris, {chars:,} karakter_\n🔮 _Claude lagi baca..._")
                except Exception as e:
                    return await _edit_or_reply(wait, f"❌ Gagal baca file: `{esc(str(e))}`")
            else:
                return await _bot_reply(message,
                    f"❌ Format `{ext}` belum support!\n\n"
                    f"✅ Support: gambar (jpg/png/gif/webp), kode & teks (py/js/ts/go/rs/html/json/txt/md/dll)"
                )

        # ── Reply ke teks biasa ──
        elif reply_msg and (reply_msg.text or reply_msg.caption):
            replied_text = (reply_msg.text or reply_msg.caption or "").strip()
            if replied_text:
                if prompt:
                    file_text = replied_text
                else:
                    prompt = replied_text

    if not prompt and not image_b64 and not file_text:
        return await _bot_reply(message,
            "**🔮 Claude AI** _(by Anthropic)_\n\n"
            "**Chat biasa:**\n"
            "`/claude <pertanyaan>` — tanya langsung\n"
            "`/claude s <pertanyaan>` — jawab suara\n"
            "`/claude` + reply foto → analisis gambar\n"
            "`/claude` + reply file → review kode\n"
            "`/claude` + reply teks → komentari pesan\n\n"
            "**Claude Code Features:**\n"
            "`/clauderun <kode>` — Eksekusi kode\n"
            "`/claudefix <kode>` — Fix & debug\n"
            "`/claudegen <deskripsi>` — Generate kode\n"
            "`/clauderefactor <kode>` — Refactor\n"
            "`/claudeexplain <kode>` — Jelaskan kode\n"
            "`/claudeconvert <lang> <kode>` — Convert bahasa\n"
            "`/claudetest <kode>` — Generate unit test\n"
            "`/claudedoc <kode>` — Generate dokumentasi\n"
            "`/claudeoptimize <kode>` — Optimasi kode\n"
            "`/claudesql <deskripsi>` — Generate SQL\n"
            "`/clauderegex <deskripsi>` — Generate regex\n"
            "`/claudeapi <deskripsi>` — Generate REST API\n\n"
            "Support file: `py js ts go rs html css json txt md` dan 30+ lainnya"
        )

    _cl_icon = "🤖" if is_owner(uid) else "🔮"
    _cl_text = f"{_cl_icon} _{'Agent mikir...' if is_owner(uid) else ('🔊 Claude lagi mikir...' if voice_mode else 'Claude lagi mikir...')}_"
    if 'wait' not in dir():
        wait=await _send_loading(message, _cl_text)
    else:
        try: await wait.edit_text(_cl_text)
        except: pass

    sk=get_session_key(message,"claude")
    def _claude_agent_func(sk_, prompt_, uid_): return claude_chat_sync(sk_, prompt_, image_b64, image_mime, file_text, uid_)
    reply, err = await run_agent_loop(_claude_agent_func, sk, prompt, uid, wait)
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")

    if voice_mode:
        try:
            import io
            clean=clean_ai_text(reply)
            audio=await tts_generate(clean)
            af=io.BytesIO(audio); af.name="tts.mp3"
            await wait.delete()
            await message.reply_voice(af)
        except Exception as e:
            await _edit_or_reply(wait, f"❌ TTS gagal: `{esc(str(e))}`\n\n{reply[:2000]}")
    else:
        await _edit_or_reply(wait, reply)

@app.on_message(cmd("claudeclr","clclr"))
async def claude_clr(client, message):
    sk=get_session_key(message,"claude")
    lock=get_ai_lock("claude",sk)
    with lock: ai_sessions["claude"].pop(sk,None)
    await _bot_reply(message, f"🗑️ Riwayat Claude dihapus! Fresh start 🆕")

@app.on_message(cmd("claudeplus","clplus"))
async def claudeplus_cmd(client, message):
    if not is_owner(message.from_user.id): return
    key=get_args(message)
    if not key: return await _bot_reply(message, "Usage: `/claudeplus <api_key>`\n\nDapatkan di: https://console.anthropic.com/")
    wait=await _send_loading(message, "🔍 _Validasi Claude key..._")
    apis=load_claude_apis()
    if any(a["key"]==key for a in apis): return await _edit_or_reply(wait, "⚠️ Key sudah ada!")
    loop=asyncio.get_event_loop()
    st,msg=await loop.run_in_executor(None, validate_claude_key, key)
    if st=="invalid": return await _edit_or_reply(wait, f"❌ Key tidak valid: {msg}")
    apis.append({"key":key,"status":st}); save_claude_apis(apis)
    await _edit_or_reply(wait, f"✅ Claude key ditambahkan! (`{sensor_key(key)}`)\nStatus: {'✅ Valid' if st=='valid' else '⚠️ Limit'}")

@app.on_message(cmd("claudelist","cllist"))
async def claudelist_cmd(client, message):
    if not is_owner(message.from_user.id): return
    apis=load_claude_apis()
    if not apis: return await _bot_reply(message, "📭 Belum ada Claude key!")
    ov=active_api_override.get("claude")
    lines=[]
    for i,a in enumerate(apis):
        st="✅" if a.get("status")=="valid" else "⚠️" if a.get("status")=="limit" else "❌"
        active=" 🔘" if i==ov else ""
        lines.append(f"{i+1}. {st}{active} `{sensor_key(a['key'])}`")
    cl_idx=get_config("claude_model_version",0)
    cl_model=CLAUDE_MODELS[min(cl_idx,len(CLAUDE_MODELS)-1)][0]
    await _bot_reply(message, f"**🔮 Claude API Keys**\n\n"+"\n".join(lines)+f"\n\nModel: `{cl_model}`\nTotal: {len(apis)} key")

@app.on_message(cmd("claudedel","cldel"))
async def claudedel_cmd(client, message):
    if not is_owner(message.from_user.id): return
    args=get_args(message)
    if not args or not args.isdigit(): return await _bot_reply(message, "Usage: `/claudedel <nomor>`\nLihat nomor key: `/claudelist`")
    idx=int(args)-1
    apis=load_claude_apis()
    if not(0<=idx<len(apis)): return await _bot_reply(message, f"❌ Nomor {idx+1} tidak valid! Total: {len(apis)}")
    removed=sensor_key(apis[idx]["key"]); apis.pop(idx); save_claude_apis(apis)
    await _bot_reply(message, f"🗑 Key `{removed}` dihapus!")

@app.on_message(cmd("claudecheck","clcheck"))
async def claudecheck_cmd(client, message):
    if not is_owner(message.from_user.id): return
    apis=load_claude_apis()
    if not apis: return await _bot_reply(message, "📭 Belum ada Claude key!")
    wait=await _send_loading(message, "🔍 _Mengecek Claude keys..._")
    loop=asyncio.get_event_loop()
    for i,a in enumerate(apis):
        st,msg=await loop.run_in_executor(None, validate_claude_key, a["key"])
        apis[i]["status"]=st
    save_claude_apis(apis)
    lines=[]
    for i,a in enumerate(apis):
        st="✅ Valid" if a.get("status")=="valid" else "⚠️ Limit" if a.get("status")=="limit" else "❌ Invalid"
        lines.append(f"{i+1}. {st} `{sensor_key(a['key'])}`")
    await _edit_or_reply(wait, f"**🔮 Hasil Cek Claude Keys**\n\n"+"\n".join(lines))

# ── Claude Code: Eksekusi Kode ──
@app.on_message(cmd("clauderun","clrun"))
async def claude_run_cmd(client, message):
    """Eksekusi kode langsung — Claude Code style"""
    code=get_args(message)
    reply_msg=message.reply_to_message
    if not code and reply_msg and (reply_msg.text or reply_msg.caption):
        code=(reply_msg.text or reply_msg.caption or "").strip()
    if not code:
        return await _bot_reply(message, "💡 `/clauderun <kode>`\n\nContoh:\n`/clauderun print('Hello World')`\n`/clauderun console.log('hi')` _(auto-detect JS)_\n\nAtau reply ke pesan berisi kode")
    # Auto-detect language
    lang="python"
    if code.strip().startswith(("console.log","const ","let ","var ","function ","import {","require(","=>")):
        lang="javascript"
    elif code.strip().startswith(("#!/bin/bash","#!/bin/sh","echo ","apt ","cd ","ls ","mkdir ","rm ","cp ","mv ","grep ","cat ","chmod ","chown ")):
        lang="bash"
    elif code.strip().startswith(("<?php","echo '","$")):
        lang="php"
    wait=await _send_loading(message, f"⚡ _Menjalankan kode ({lang})..._")
    loop=asyncio.get_event_loop()
    output,rc=await loop.run_in_executor(None, claude_code_exec_sync, code, lang)
    status="✅" if rc==0 else "⚠️"
    await _edit_or_reply(wait, f"{status} **Exit: {rc}** | Lang: `{lang}`\n\n```\n{esc(output[:3500])}\n```")

# ── Claude Code: Fix & Debug ──
@app.on_message(cmd("claudefix","clfix"))
async def claude_fix_cmd(client, message):
    code=get_args(message)
    reply_msg=message.reply_to_message
    if not code and reply_msg:
        if reply_msg.document:
            wait=await _send_loading(message, "📄 _Membaca file..._")
            try:
                buf=await client.download_media(reply_msg.document,in_memory=True)
                code=buf.getvalue().decode("utf-8",errors="replace")
            except Exception as e:
                return await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")
        elif reply_msg.text or reply_msg.caption:
            code=(reply_msg.text or reply_msg.caption or "").strip()
    if not code:
        return await _bot_reply(message, "💡 `/claudefix <kode yang error>`\nAtau reply ke file/pesan berisi kode")
    wait=await _send_loading(message, "🔮 _Claude lagi debug..._")
    sk=get_session_key(message,"claude")
    uid=message.from_user.id if message.from_user else 0
    loop=asyncio.get_event_loop()
    prompt=f"Fix dan debug kode berikut. Jelaskan bug-nya dan kasih versi yang sudah diperbaiki:\n\n```\n{code}\n```"
    reply,err=await loop.run_in_executor(None,claude_chat_sync,sk,prompt,None,None,None,uid,"Kamu adalah code debugger expert. Fokus pada: 1) Identifikasi bug/error 2) Jelaskan penyebab 3) Berikan kode yang sudah diperbaiki dalam code block")
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")
    await _edit_or_reply(wait, reply)

# ── Claude Code: Generate Kode ──
@app.on_message(cmd("claudegen","clgen"))
async def claude_gen_cmd(client, message):
    desc=get_args(message)
    if not desc:
        return await _bot_reply(message, "💡 `/claudegen <deskripsi>`\n\nContoh:\n`/claudegen python script sorting bubble sort`\n`/claudegen REST API CRUD NodeJS Express`\n`/claudegen Telegram bot Python asyncio`")
    wait=await _send_loading(message, "🔮 _Claude lagi generate kode..._")
    sk=get_session_key(message,"claude")
    uid=message.from_user.id if message.from_user else 0
    loop=asyncio.get_event_loop()
    prompt=f"Generate kode berdasarkan deskripsi berikut:\n\n{desc}\n\nBerikan kode lengkap yang siap dijalankan, dengan komentar penjelasan."
    reply,err=await loop.run_in_executor(None,claude_chat_sync,sk,prompt,None,None,None,uid,"Kamu adalah code generator expert. Selalu berikan kode lengkap, bersih, production-ready dengan komentar yang jelas. Gunakan best practices.")
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")
    await _edit_or_reply(wait, reply)

# ── Claude Code: Refactor ──
@app.on_message(cmd("clauderefactor","clrefactor","clrf"))
async def claude_refactor_cmd(client, message):
    code=get_args(message)
    reply_msg=message.reply_to_message
    if not code and reply_msg:
        if reply_msg.document:
            try:
                buf=await client.download_media(reply_msg.document,in_memory=True)
                code=buf.getvalue().decode("utf-8",errors="replace")
            except: pass
        elif reply_msg.text or reply_msg.caption:
            code=(reply_msg.text or reply_msg.caption or "").strip()
    if not code:
        return await _bot_reply(message, "💡 `/clauderefactor <kode>`\nAtau reply ke file/pesan berisi kode")
    wait=await _send_loading(message, "🔮 _Claude lagi refactor..._")
    sk=get_session_key(message,"claude")
    uid=message.from_user.id if message.from_user else 0
    loop=asyncio.get_event_loop()
    prompt=f"Refactor kode berikut agar lebih clean, efisien, dan mengikuti best practices:\n\n```\n{code}\n```"
    reply,err=await loop.run_in_executor(None,claude_chat_sync,sk,prompt,None,None,None,uid,"Kamu adalah code refactoring expert. Fokus: 1) Clean code 2) DRY principle 3) SOLID 4) Performance 5) Readability. Jelaskan perubahan yang dilakukan.")
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")
    await _edit_or_reply(wait, reply)

# ── Claude Code: Explain ──
@app.on_message(cmd("claudeexplain","clexplain","clex"))
async def claude_explain_cmd(client, message):
    code=get_args(message)
    reply_msg=message.reply_to_message
    if not code and reply_msg:
        if reply_msg.document:
            try:
                buf=await client.download_media(reply_msg.document,in_memory=True)
                code=buf.getvalue().decode("utf-8",errors="replace")
            except: pass
        elif reply_msg.text or reply_msg.caption:
            code=(reply_msg.text or reply_msg.caption or "").strip()
    if not code:
        return await _bot_reply(message, "💡 `/claudeexplain <kode>`\nAtau reply ke file/pesan berisi kode")
    wait=await _send_loading(message, "🔮 _Claude lagi analisis..._")
    sk=get_session_key(message,"claude")
    uid=message.from_user.id if message.from_user else 0
    loop=asyncio.get_event_loop()
    prompt=f"Jelaskan kode berikut secara detail, baris per baris:\n\n```\n{code}\n```"
    reply,err=await loop.run_in_executor(None,claude_chat_sync,sk,prompt,None,None,None,uid,"Kamu adalah code teacher expert. Jelaskan kode secara detail: 1) Apa yang dilakukan keseluruhan 2) Penjelasan per blok/fungsi 3) Alur eksekusi 4) Kompleksitas. Gunakan bahasa yang mudah dipahami pemula.")
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")
    await _edit_or_reply(wait, reply)

# ── Claude Code: Convert Language ──
@app.on_message(cmd("claudeconvert","clconvert","clcv"))
async def claude_convert_cmd(client, message):
    args=get_args(message)
    if not args:
        return await _bot_reply(message, "💡 `/claudeconvert <bahasa_target> <kode>`\n\nContoh:\n`/claudeconvert javascript x = [1,2,3]`\n`/claudeconvert python` + reply kode\n\nBahasa: `python javascript typescript go rust java c++ php ruby swift kotlin`")
    parts=args.split(None,1)
    target_lang=parts[0].lower()
    code=parts[1] if len(parts)>1 else ""
    reply_msg=message.reply_to_message
    if not code and reply_msg:
        if reply_msg.document:
            try:
                buf=await client.download_media(reply_msg.document,in_memory=True)
                code=buf.getvalue().decode("utf-8",errors="replace")
            except: pass
        elif reply_msg.text or reply_msg.caption:
            code=(reply_msg.text or reply_msg.caption or "").strip()
    if not code:
        return await _bot_reply(message, f"❌ Mana kodenya? Tambahin setelah bahasa target atau reply ke pesan/file kode")
    wait=await _send_loading(message, f"🔮 _Claude converting ke {target_lang}..._")
    sk=get_session_key(message,"claude")
    uid=message.from_user.id if message.from_user else 0
    loop=asyncio.get_event_loop()
    prompt=f"Convert kode berikut ke bahasa {target_lang}:\n\n```\n{code}\n```\n\nBerikan kode yang equivalent dan idiomatic dalam {target_lang}."
    reply,err=await loop.run_in_executor(None,claude_chat_sync,sk,prompt,None,None,None,uid,f"Kamu adalah polyglot programmer expert. Convert kode ke {target_lang} dengan style idiomatic. Jelaskan perbedaan penting antara versi asli dan versi konversi.")
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")
    await _edit_or_reply(wait, reply)

# ── Claude Code: Generate Unit Test ──
@app.on_message(cmd("claudetest","cltest"))
async def claude_test_cmd(client, message):
    code=get_args(message)
    reply_msg=message.reply_to_message
    if not code and reply_msg:
        if reply_msg.document:
            try:
                buf=await client.download_media(reply_msg.document,in_memory=True)
                code=buf.getvalue().decode("utf-8",errors="replace")
            except: pass
        elif reply_msg.text or reply_msg.caption:
            code=(reply_msg.text or reply_msg.caption or "").strip()
    if not code:
        return await _bot_reply(message, "💡 `/claudetest <kode>`\nAtau reply ke file/pesan berisi kode")
    wait=await _send_loading(message, "🔮 _Claude lagi buat unit test..._")
    sk=get_session_key(message,"claude")
    uid=message.from_user.id if message.from_user else 0
    loop=asyncio.get_event_loop()
    prompt=f"Generate unit test lengkap untuk kode berikut:\n\n```\n{code}\n```\n\nBuat test untuk semua fungsi, edge cases, dan error handling."
    reply,err=await loop.run_in_executor(None,claude_chat_sync,sk,prompt,None,None,None,uid,"Kamu adalah testing expert. Buat unit test yang comprehensive: 1) Happy path 2) Edge cases 3) Error handling 4) Boundary values. Gunakan framework testing standar sesuai bahasa.")
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")
    await _edit_or_reply(wait, reply)

# ── Claude Code: Generate Docs ──
@app.on_message(cmd("claudedoc","cldoc"))
async def claude_doc_cmd(client, message):
    code=get_args(message)
    reply_msg=message.reply_to_message
    if not code and reply_msg:
        if reply_msg.document:
            try:
                buf=await client.download_media(reply_msg.document,in_memory=True)
                code=buf.getvalue().decode("utf-8",errors="replace")
            except: pass
        elif reply_msg.text or reply_msg.caption:
            code=(reply_msg.text or reply_msg.caption or "").strip()
    if not code:
        return await _bot_reply(message, "💡 `/claudedoc <kode>`\nAtau reply ke file/pesan berisi kode")
    wait=await _send_loading(message, "🔮 _Claude lagi buat dokumentasi..._")
    sk=get_session_key(message,"claude")
    uid=message.from_user.id if message.from_user else 0
    loop=asyncio.get_event_loop()
    prompt=f"Generate dokumentasi lengkap untuk kode berikut:\n\n```\n{code}\n```\n\nBuat docstring, README-style docs, dan contoh penggunaan."
    reply,err=await loop.run_in_executor(None,claude_chat_sync,sk,prompt,None,None,None,uid,"Kamu adalah technical writer expert. Buat dokumentasi: 1) Overview 2) Fungsi/class dengan docstring 3) Parameter & return value 4) Contoh usage 5) API reference jika applicable.")
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")
    await _edit_or_reply(wait, reply)

# ── Claude Code: Optimize ──
@app.on_message(cmd("claudeoptimize","cloptimize","clopt"))
async def claude_optimize_cmd(client, message):
    code=get_args(message)
    reply_msg=message.reply_to_message
    if not code and reply_msg:
        if reply_msg.document:
            try:
                buf=await client.download_media(reply_msg.document,in_memory=True)
                code=buf.getvalue().decode("utf-8",errors="replace")
            except: pass
        elif reply_msg.text or reply_msg.caption:
            code=(reply_msg.text or reply_msg.caption or "").strip()
    if not code:
        return await _bot_reply(message, "💡 `/claudeoptimize <kode>`\nAtau reply ke file/pesan berisi kode")
    wait=await _send_loading(message, "🔮 _Claude lagi optimasi..._")
    sk=get_session_key(message,"claude")
    uid=message.from_user.id if message.from_user else 0
    loop=asyncio.get_event_loop()
    prompt=f"Optimasi kode berikut untuk performance dan efisiensi:\n\n```\n{code}\n```\n\nAnalisis complexity, memory usage, dan berikan versi yang dioptimasi."
    reply,err=await loop.run_in_executor(None,claude_chat_sync,sk,prompt,None,None,None,uid,"Kamu adalah performance optimization expert. Analisis: 1) Time complexity 2) Space complexity 3) Bottleneck 4) Optimized version 5) Benchmark comparison. Jelaskan tradeoff.")
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")
    await _edit_or_reply(wait, reply)

# ── Claude Code: Generate SQL ──
@app.on_message(cmd("claudesql","clsql"))
async def claude_sql_cmd(client, message):
    desc=get_args(message)
    if not desc:
        return await _bot_reply(message, "💡 `/claudesql <deskripsi>`\n\nContoh:\n`/claudesql tabel user dengan auth dan role`\n`/claudesql query join 3 tabel order product customer`\n`/claudesql migration tambah kolom email ke tabel users`")
    wait=await _send_loading(message, "🔮 _Claude lagi generate SQL..._")
    sk=get_session_key(message,"claude")
    uid=message.from_user.id if message.from_user else 0
    loop=asyncio.get_event_loop()
    prompt=f"Generate SQL query/schema berdasarkan deskripsi:\n\n{desc}\n\nBerikan SQL yang lengkap, optimized, dengan komentar penjelasan."
    reply,err=await loop.run_in_executor(None,claude_chat_sync,sk,prompt,None,None,None,uid,"Kamu adalah SQL dan database expert. Buat SQL yang: 1) Optimized dengan proper indexing 2) Normalized 3) Secure (prevent SQL injection) 4) Compatible dengan MySQL/PostgreSQL. Jelaskan design decision.")
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")
    await _edit_or_reply(wait, reply)

# ── Claude Code: Generate Regex ──
@app.on_message(cmd("clauderegex","clregex"))
async def claude_regex_cmd(client, message):
    desc=get_args(message)
    if not desc:
        return await _bot_reply(message, "💡 `/clauderegex <deskripsi>`\n\nContoh:\n`/clauderegex validasi email`\n`/clauderegex extract URL dari teks`\n`/clauderegex password minimal 8 char, huruf besar kecil angka simbol`")
    wait=await _send_loading(message, "🔮 _Claude lagi generate regex..._")
    sk=get_session_key(message,"claude")
    uid=message.from_user.id if message.from_user else 0
    loop=asyncio.get_event_loop()
    prompt=f"Generate regex pattern berdasarkan deskripsi:\n\n{desc}\n\nBerikan: 1) Regex pattern 2) Penjelasan tiap bagian 3) Contoh match & non-match 4) Implementasi di Python & JavaScript"
    reply,err=await loop.run_in_executor(None,claude_chat_sync,sk,prompt,None,None,None,uid,"Kamu adalah regex expert. Selalu berikan regex yang: 1) Akurat 2) Performant (hindari catastrophic backtracking) 3) Readable dengan komentar. Sertakan contoh test cases.")
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")
    await _edit_or_reply(wait, reply)

# ── Claude Code: Generate REST API ──
@app.on_message(cmd("claudeapi","clapi"))
async def claude_api_cmd(client, message):
    desc=get_args(message)
    if not desc:
        return await _bot_reply(message, "💡 `/claudeapi <deskripsi>`\n\nContoh:\n`/claudeapi CRUD user management NodeJS Express`\n`/claudeapi REST API todo list Python FastAPI`\n`/claudeapi authentication JWT dengan refresh token`")
    wait=await _send_loading(message, "🔮 _Claude lagi generate API..._")
    sk=get_session_key(message,"claude")
    uid=message.from_user.id if message.from_user else 0
    loop=asyncio.get_event_loop()
    prompt=f"Generate REST API code berdasarkan deskripsi:\n\n{desc}\n\nBuat kode lengkap yang siap deploy dengan: routes, controllers, middleware, error handling, dan validasi."
    reply,err=await loop.run_in_executor(None,claude_chat_sync,sk,prompt,None,None,None,uid,"Kamu adalah backend API expert. Buat API yang: 1) RESTful conventions 2) Proper error handling 3) Input validation 4) Authentication/Authorization 5) Clean architecture. Include Swagger/OpenAPI docs jika memungkinkan.")
    if err: return await _edit_or_reply(wait, f"❌ {esc(err)}")
    await _edit_or_reply(wait, reply)



@app.on_message(cmd("ailist"))
async def ai_list(client, message):
    cf_apis=load_cf_apis(); apis=load_apis(); gpt_apis=load_gpt_apis(); claude_apis=load_claude_apis()
    aktif_cf=sum(1 for a in cf_apis if a.get("status")=="valid")
    aktif_g=sum(1 for a in apis if a.get("status")=="valid")
    aktif_gpt=sum(1 for a in gpt_apis if a.get("status")=="valid")
    aktif_cl=sum(1 for a in claude_apis if a.get("status")=="valid")
    cl_idx=get_config("claude_model_version",0)
    cl_model=CLAUDE_MODELS[min(cl_idx,len(CLAUDE_MODELS)-1)][0]
    icons={"llama":"🦙","qwen":"🐉","deepseek":"🧠"}
    lines=[
        f"**✨ AI yang tersedia:**\n",
        f"**1. Gemini 2.5 Flash** — `/ai`\n"
        f"   🏢 Google DeepMind\n"
        f"   📦 Model: `{GEMINI_MODEL}`\n"
        f"   🔑 Key: {aktif_g}/{len(apis)} aktif",

        f"**2. GPT-5 Nano** — `/gpt`\n"
        f"   🏢 OpenAI\n"
        f"   📦 Model: `gpt-5-nano`\n"
        f"   🔑 Key: {aktif_gpt}/{len(gpt_apis)} aktif",

        f"**3. Claude AI** — `/claude`\n"
        f"   🏢 Anthropic\n"
        f"   📦 Model: `{cl_model}`\n"
        f"   🔑 Key: {aktif_cl}/{len(claude_apis)} aktif\n"
        f"   🔮 Claude Code: fix/gen/refactor/test/doc/optimize",

        f"**4. Meta Llama 3.3 70B** — `/llama`\n"
        f"   🏢 Meta AI via Cloudflare\n"
        f"   📦 Model: `{CF_MODELS['llama'][min(get_config('cf_llama_version',0),2)][0]}`\n"
        f"   ☁️ CF: {aktif_cf}/{len(cf_apis)} aktif",

        f"**5. Qwen 2.5 72B** — `/qwen`\n"
        f"   🏢 Alibaba Cloud via Cloudflare\n"
        f"   📦 Model: `{CF_MODELS['qwen'][min(get_config('cf_qwen_version',0),1)][0]}`\n"
        f"   ☁️ CF: {aktif_cf}/{len(cf_apis)} aktif",

        f"**6. DeepSeek R1** — `/deepseek`\n"
        f"   🏢 DeepSeek AI via Cloudflare\n"
        f"   📦 Model: `{CF_MODELS['deepseek'][min(get_config('cf_deepseek_version',0),1)][0]}`\n"
        f"   ☁️ CF: {aktif_cf}/{len(cf_apis)} aktif",
    ]
    await _bot_reply(message, f"\n\n".join(lines))

# ─── GEMINI API ────────────────────────────────────────────────────────────
@app.on_message(cmd("apilist"))
async def apilist_handler(client, message):
    if not await is_sudo_or_owner(message.from_user.id): return
    apis=load_apis()
    if not apis: return await _bot_reply(message, f"Belum ada API key!")
    aktif=sum(1 for a in apis if a.get("status")=="valid")
    limit=sum(1 for a in apis if a.get("status")=="limit")
    pref=get_user_pref(message.from_user.id).get("preferred")
    lines=[]
    for i,e in enumerate(apis):
        icon="✅" if e.get("status")=="valid" else "⚠️" if e.get("status")=="limit" else "❌"
        key=e.get("key",""); display=key if is_owner(message.from_user.id) else sensor_key(key)
        lines.append(f"{icon} #{i+1} `{esc(display)}`{' 👈' if pref==i else ''}")
    await _bot_reply(message, f"🔑 **Gemini API Keys**\n\n"+"\n".join(lines)+f"\n\n✅{aktif} ⚠️{limit} 📊{len(apis)}")

@app.on_message(cmd("apiset"))
async def apiset_handler(client, message):
    uid=message.from_user.id
    if not await is_sudo_or_owner(uid): return
    if not get_args(message): return await _bot_reply(message, f"Usage: `/apiset <nomor>`")
    can,_=can_change_api(uid)
    if not can: return await _bot_reply(message, f"⏰ Udah ganti API hari ini! Besok lagi ya 😄")
    apis=load_apis()
    try:
        num=int(get_args(message))
        if num<1 or num>len(apis): return await _bot_reply(message, f"❌ Nomor 1-{len(apis)}")
        if apis[num-1].get("status")=="invalid": return await _bot_reply(message, f"❌ Key ini invalid!")
        set_user_pref(uid,num-1); await _bot_reply(message, f"✅ API key diset ke #{num}")
    except: await _bot_reply(message, f"❌ Masukkan nomor yang valid!")

@app.on_message(cmd("apiauto"))
async def apiauto_handler(client, message):
    uid=message.from_user.id
    if not await is_sudo_or_owner(uid): return
    can,_=can_change_api(uid)
    if not can: return await _bot_reply(message, f"⏰ Udah ganti API hari ini!")
    set_user_pref(uid,None); await _bot_reply(message, f"🔄 **Mode Auto Rotate aktif!**")

@app.on_message(cmd("apiplus"))
async def apiplus_handler(client, message):
    uid=message.from_user.id
    if not get_args(message): return await _bot_reply(message, f"Usage: `/apiplus <key>`")
    key=get_args(message)
    apis=load_apis()
    for e in apis:
        if e.get("key")==key: return await _bot_reply(message, f"⚠️ Key ini udah ada!")
    wait=await _send_loading(message, "🔍 _Ngecek key..._")
    status,err=await asyncio.get_event_loop().run_in_executor(None,validate_gemini_key,key)
    if status in ("valid","limit"):
        with api_lock:
            a=load_apis(); a.append({"key":key,"status":status,"added_by":uid}); save_apis(a); num=len(a)
        icon="✅" if status=="valid" else "⚠️"
        await _edit_or_reply(wait, f"{icon} Key valid! Posisi #{num} 🎉")
    else:
        await _bot_reply(message, f"❌ Key tidak valid!\n`{esc(err)}`")

# ─── CF API ────────────────────────────────────────────────────────────────
@app.on_message(cmd("cfapiplus"))
async def cfapiplus_handler(client, message):
    if not is_owner(message.from_user.id): return
    if not get_args(message) or "+" not in get_args(message):
        return await _bot_reply(message, "Usage: `/cfapiplus <account_id>+<api_token>`")
    acc_id,token=get_args(message).split("+",1); acc_id=acc_id.strip(); token=token.strip()
    for e in load_cf_apis():
        if e.get("account_id")==acc_id:
            return await _bot_reply(message, f"⚠️ Account ini udah ada!")
    wait=await _send_loading(message, "🔍 _Validasi CF account..._")
    status,err=await asyncio.get_event_loop().run_in_executor(None,validate_cf_account,acc_id,token)
    if status in ("valid","limit"):
        with cf_lock:
            a=load_cf_apis(); a.append({"account_id":acc_id,"token":token,"status":status,"added_by":message.from_user.id}); save_cf_apis(a); num=len(a)
        await _edit_or_reply(wait, f"✅ CF Account #{num} ditambahkan!")
    else:
        await _edit_or_reply(wait, f"❌ CF Account tidak valid!\n`{esc(err)}`")

@app.on_message(cmd("cfapilist"))
async def cfapilist_handler(client, message):
    uid=message.from_user.id
    if not await is_sudo_or_owner(uid): return
    apis=load_cf_apis()
    if not apis: return await _bot_reply(message, f"Belum ada CF account!")
    aktif=sum(1 for a in apis if a.get("status")=="valid")
    lines=[]
    for i,e in enumerate(apis):
        icon="✅" if e.get("status")=="valid" else "⚠️" if e.get("status")=="limit" else "❌"
        aid=e.get("account_id",""); display=aid if is_owner(uid) else sensor_key(aid)
        lines.append(f"{icon} #{i+1} `{esc(display)}`")
    await _bot_reply(message, f"☁️ **CF Workers AI**\n\n"+"\n".join(lines)+f"\n\n✅{aktif} 📊{len(apis)}")

@app.on_message(cmd("cfapidel"))
async def cfapidel_handler(client, message):
    if not is_owner(message.from_user.id): return
    if not get_args(message): return await _bot_reply(message, f"Usage: `/cfapidel <nomor>`")
    try:
        num=int(get_args(message))
        with cf_lock:
            a=load_cf_apis()
            if num<1 or num>len(a): return await _bot_reply(message, f"❌ Nomor 1-{len(a)}")
            a.pop(num-1); save_cf_apis(a)
        await _bot_reply(message, f"🗑️ CF Account #{num} dihapus!")
    except: await _bot_reply(message, f"Usage: `/cfapidel <nomor>`")


# ─── GROUP MANAGEMENT ──────────────────────────────────────────────────────
async def check_perm(client, message):
    uid=message.from_user.id
    return is_owner(uid) or uid in load_sudo() or await is_chat_admin(client,message.chat.id,uid)

async def _log_action(client, cid, text):
    chan=get_logchan(cid)
    if chan:
        try: await client.send_message(chan,text,parse_mode="markdown")
        except: pass

@app.on_message(cmd("kick"))
async def kick_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message,"Reply ke user yang mau di-kick!")
    args=get_args(message); reason=args if args and not args.startswith("@") else ""
    reason_txt=f"\n📝 Alasan: {esc(reason)}" if reason else ""
    try:
        await client.ban_chat_member(message.chat.id,t.id)
        await client.unban_chat_member(message.chat.id,t.id)
        await _bot_reply(message,f"👢 **{esc(t.first_name)}** di-kick!{reason_txt}")
        await _log_action(client,message.chat.id,f"👢 KICK\nUser: {esc(t.first_name)} (`{t.id}`)\nOleh: {esc(message.from_user.first_name)}{reason_txt}")
    except ChatAdminRequired: await _bot_reply(message,"❌ Bot bukan admin!")
    except UserAdminInvalid: await _bot_reply(message,"❌ Tidak bisa kick admin!")

@app.on_message(cmd("ban"))
async def ban_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message,"Reply ke user yang mau di-ban!")
    args=get_args(message); reason=args if args and not args.startswith("@") else ""
    reason_txt=f"\n📝 Alasan: {esc(reason)}" if reason else ""
    try:
        await client.ban_chat_member(message.chat.id,t.id)
        await _bot_reply(message,f"🔨 **{esc(t.first_name)}** di-ban!{reason_txt}")
        await _log_action(client,message.chat.id,f"🔨 BAN\nUser: {esc(t.first_name)} (`{t.id}`)\nOleh: {esc(message.from_user.first_name)}{reason_txt}")
    except ChatAdminRequired: await _bot_reply(message,"❌ Bot bukan admin!")
    except UserAdminInvalid: await _bot_reply(message,"❌ Tidak bisa ban admin!")

@app.on_message(cmd("unban"))
async def unban_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message,"Reply ke user yang mau di-unban!")
    try:
        await client.unban_chat_member(message.chat.id,t.id)
        await _bot_reply(message,f"✅ **{esc(t.first_name)}** di-unban!")
        await _log_action(client,message.chat.id,f"✅ UNBAN\nUser: {esc(t.first_name)} (`{t.id}`)\nOleh: {esc(message.from_user.first_name)}")
    except: await _bot_reply(message,"❌ Gagal unban!")

@app.on_message(cmd("mute"))
async def mute_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message,"Reply ke user yang mau di-mute!")
    args=get_args(message); reason=args if args and not args.startswith("@") else ""
    reason_txt=f"\n📝 Alasan: {esc(reason)}" if reason else ""
    try:
        await client.restrict_chat_member(message.chat.id,t.id,ChatPermissions(can_send_messages=False))
        await _bot_reply(message,f"🔇 **{esc(t.first_name)}** di-mute!{reason_txt}")
        await _log_action(client,message.chat.id,f"🔇 MUTE\nUser: {esc(t.first_name)} (`{t.id}`)\nOleh: {esc(message.from_user.first_name)}{reason_txt}")
    except ChatAdminRequired: await _bot_reply(message,"❌ Bot bukan admin!")

@app.on_message(cmd("unmute"))
async def unmute_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message,"Reply ke user yang mau di-unmute!")
    try:
        await client.restrict_chat_member(message.chat.id,t.id,
            ChatPermissions(can_send_messages=True,can_send_media_messages=True,can_send_other_messages=True,can_add_web_page_previews=True))
        await _bot_reply(message,f"🔊 **{esc(t.first_name)}** di-unmute!")
        await _log_action(client,message.chat.id,f"🔊 UNMUTE\nUser: {esc(t.first_name)} (`{t.id}`)\nOleh: {esc(message.from_user.first_name)}")
    except: await _bot_reply(message,"❌ Gagal unmute!")

@app.on_message(cmd("warn"))
async def warn_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user yang mau di-warn bro!")
    cid=message.chat.id
    args=get_args(message)
    reason=args if args and not args.startswith("@") else ""
    warns=add_warn(cid,t.id)
    limit=get_warnlimit(cid)
    mode=get_warnmode(cid)
    reason_txt=f"\n📝 Alasan: {esc(reason)}" if reason else ""
    if warns>=limit:
        try:
            action_done=""
            if mode=="ban":
                await client.ban_chat_member(cid,t.id)
                action_done="di-ban 🔨"
            elif mode=="mute":
                await client.restrict_chat_member(cid,t.id,ChatPermissions(can_send_messages=False))
                action_done="di-mute 🔇"
            else:  # kick (default)
                await client.ban_chat_member(cid,t.id)
                await client.unban_chat_member(cid,t.id)
                action_done="di-kick 👢"
            reset_warns(cid,t.id)
            await _bot_reply(message, f"⚠️ **{esc(t.first_name)}** sudah {limit}x warn — {action_done}!{reason_txt}")
            await _log_action(client,cid,f"⚠️ WARN+ACTION\nUser: {esc(t.first_name)} ({t.id})\nWarn: {warns}/{limit} → {action_done}{reason_txt}")
        except ChatAdminRequired: await _bot_reply(message, f"⚠️ Warn ke-{warns}/{limit} — bot bukan admin!")
        except UserAdminInvalid: await _bot_reply(message, f"⚠️ Warn ke-{warns}/{limit} — tidak bisa action ke admin!")
        except Exception as e: await _bot_reply(message, f"⚠️ Warn ke-{warns} — gagal action: {e}")
    else:
        await _bot_reply(message, f"⚠️ **{esc(t.first_name)}** dapat warn ke-**{warns}/{limit}**!{reason_txt}")
        await _log_action(client,cid,f"⚠️ WARN\nUser: {esc(t.first_name)} ({t.id})\nWarn: {warns}/{limit}{reason_txt}")

@app.on_message(cmd("warns"))
async def warns_handler(client, message):
    t=await get_target(client,message)
    if not t: return await _bot_reply(message,"Reply ke user bro!")
    cid=message.chat.id
    w=get_warns(cid,t.id); lim=get_warnlimit(cid); mode=get_warnmode(cid)
    await _bot_reply(message,f"⚠️ **{esc(t.first_name)}** punya **{w}/{lim}** warn!\n🎯 Mode: `{mode}`")

@app.on_message(cmd("resetwarn"))
async def resetwarn_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user bro!")
    reset_warns(message.chat.id,t.id)
    await _bot_reply(message, f"✅ Warn **{esc(t.first_name)}** direset!")

@app.on_message(cmd("promote"))
async def promote_handler(client, message):
    if not is_owner(message.from_user.id): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user bro!")
    try:
        await client.promote_chat_member(message.chat.id,t.id,
            can_delete_messages=True,can_restrict_members=True,can_pin_messages=True,can_invite_users=True)
        await _bot_reply(message, f"⭐ **{esc(t.first_name)}** dijadikan admin!")
    except: await _bot_reply(message, f"❌ Gagal promote!")

@app.on_message(cmd("demote"))
async def demote_handler(client, message):
    if not is_owner(message.from_user.id): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user bro!")
    try:
        await client.promote_chat_member(message.chat.id,t.id,
            can_delete_messages=False,can_restrict_members=False,can_pin_messages=False,can_invite_users=False)
        await _bot_reply(message, f"🔻 **{esc(t.first_name)}** dicabut adminnya!")
    except: await _bot_reply(message, f"❌ Gagal demote!")

@app.on_message(cmd("title"))
async def title_handler(client, message):
    if not is_owner(message.from_user.id): return
    if not message.reply_to_message: return await _bot_reply(message, f"Reply ke user bro!")
    title=get_args(message)
    if not title: return await _bot_reply(message, f"Usage: `/title <judul>` (reply ke user)")
    try:
        await client.set_administrator_title(message.chat.id,message.reply_to_message.from_user.id,title)
        await _bot_reply(message, f"✅ Title diset: `{esc(title)}`")
    except: await _bot_reply(message, f"❌ Gagal set title!")

@app.on_message(cmd("pin"))
async def pin_handler(client, message):
    if not await check_perm(client,message): return
    if not message.reply_to_message: return await _bot_reply(message, f"Reply ke pesan yang mau di-pin bro!")
    try:
        await client.pin_chat_message(message.chat.id,message.reply_to_message.id)
        await _bot_reply(message, f"📌 Pesan berhasil di-pin!")
    except: await _bot_reply(message, f"❌ Gagal pin!")

@app.on_message(cmd("unpin"))
async def unpin_handler(client, message):
    if not await check_perm(client,message): return
    try:
        await client.unpin_chat_message(message.chat.id)
        await _bot_reply(message, f"📌 Pesan berhasil di-unpin!")
    except: await _bot_reply(message, f"❌ Gagal unpin!")

@app.on_message(cmd("purge"))
async def purge_handler(client, message):
    if not await check_perm(client,message): return
    if not message.reply_to_message: return await _bot_reply(message, f"Reply ke pesan awal bro!")
    start_id=message.reply_to_message.id; end_id=message.id
    msg_ids=list(range(start_id,end_id+1)); deleted=0
    for i in range(0,len(msg_ids),100):
        try: await client.delete_messages(message.chat.id,msg_ids[i:i+100]); deleted+=min(100,len(msg_ids)-i)
        except: pass
    m=await message.reply(f"🗑️ **{deleted}** pesan dihapus!")
    await asyncio.sleep(3); await m.delete()

@app.on_message(cmd("del"))
async def del_handler(client, message):
    if not await check_perm(client,message): return
    if message.reply_to_message: await message.reply_to_message.delete()
    pass

# ─── TBAN ────────────────────────────────────────────────────────────────────
@app.on_message(cmd("tban"))
async def tban_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message,"Reply ke user + durasi. Contoh: `/tban 1h`")
    args=get_args(message).split()
    dur_str=args[0] if args else ""
    reason=" ".join(args[1:]) if len(args)>1 else ""
    secs=parse_duration(dur_str)
    if not secs: return await _bot_reply(message,"❌ Format durasi salah. Contoh: `30s` `10m` `2h` `1d`")
    cid=message.chat.id
    try:
        await client.ban_chat_member(cid,t.id)
        reason_txt=f"\n📝 Alasan: {esc(reason)}" if reason else ""
        await _bot_reply(message,f"🔨 **{esc(t.first_name)}** di-ban selama **{dur_str}**!{reason_txt}")
        key=(cid,t.id)
        if key in tban_tasks: tban_tasks[key].cancel()
        async def _unban():
            await asyncio.sleep(secs)
            try: await client.unban_chat_member(cid,t.id)
            except: pass
            tban_tasks.pop(key,None)
        tban_tasks[key]=asyncio.create_task(_unban())
    except ChatAdminRequired: await _bot_reply(message,"❌ Bot bukan admin!")
    except UserAdminInvalid: await _bot_reply(message,"❌ Tidak bisa ban admin!")

# ─── TMUTE ───────────────────────────────────────────────────────────────────
@app.on_message(cmd("tmute"))
async def tmute_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message,"Reply ke user + durasi. Contoh: `/tmute 30m`")
    args=get_args(message).split()
    dur_str=args[0] if args else ""
    reason=" ".join(args[1:]) if len(args)>1 else ""
    secs=parse_duration(dur_str)
    if not secs: return await _bot_reply(message,"❌ Format durasi salah. Contoh: `30s` `10m` `2h` `1d`")
    cid=message.chat.id
    try:
        await client.restrict_chat_member(cid,t.id,ChatPermissions(can_send_messages=False))
        reason_txt=f"\n📝 Alasan: {esc(reason)}" if reason else ""
        await _bot_reply(message,f"🔇 **{esc(t.first_name)}** di-mute selama **{dur_str}**!{reason_txt}")
        key=(cid,t.id)
        if key in tban_tasks: tban_tasks[key].cancel()
        async def _unmute():
            await asyncio.sleep(secs)
            try:
                await client.restrict_chat_member(cid,t.id,ChatPermissions(
                    can_send_messages=True,can_send_media_messages=True,
                    can_send_other_messages=True,can_add_web_page_previews=True))
            except: pass
            tban_tasks.pop(key,None)
        tban_tasks[key]=asyncio.create_task(_unmute())
    except ChatAdminRequired: await _bot_reply(message,"❌ Bot bukan admin!")
    except UserAdminInvalid: await _bot_reply(message,"❌ Tidak bisa mute admin!")

# ─── SETWARNLIMIT / WARNMODE ─────────────────────────────────────────────────
@app.on_message(cmd("setwarnlimit","warnlimit"))
async def setwarnlimit_handler(client, message):
    if not await check_perm(client,message): return
    args=get_args(message).strip()
    if not args or not args.isdigit() or int(args)<1:
        return await _bot_reply(message,f"Usage: `/setwarnlimit <angka>`\nSekarang: **{get_warnlimit(message.chat.id)}**")
    set_warnlimit(message.chat.id,int(args))
    await _bot_reply(message,f"✅ Warn limit diset ke **{args}**!")

@app.on_message(cmd("warnmode"))
async def warnmode_handler(client, message):
    if not await check_perm(client,message): return
    args=get_args(message).strip().lower()
    if args not in ("kick","ban","mute"):
        return await _bot_reply(message,f"Usage: `/warnmode <kick|ban|mute>`\nSekarang: **{get_warnmode(message.chat.id)}**")
    set_warnmode(message.chat.id,args)
    await _bot_reply(message,f"✅ Warn mode diset ke **{args}**!")

# ─── SLOWMODE ────────────────────────────────────────────────────────────────
@app.on_message(cmd("slowmode"))
async def slowmode_handler(client, message):
    if not await check_perm(client,message): return
    args=get_args(message).strip()
    if not args or not args.isdigit():
        return await _bot_reply(message,"Usage: `/slowmode <detik>` (0=off, max 86400)")
    secs=min(int(args),86400)
    try:
        await client.set_slow_mode(message.chat.id,secs)
        if secs==0: await _bot_reply(message,"✅ Slowmode dimatikan!")
        else: await _bot_reply(message,f"✅ Slowmode diset ke **{secs}** detik!")
    except Exception as e: await _bot_reply(message,f"❌ Gagal: {esc(str(e))}")

# ─── RULES ───────────────────────────────────────────────────────────────────
@app.on_message(cmd("rules"))
async def rules_handler(client, message):
    cid=message.chat.id
    r=get_rules(cid)
    if not r: return await _bot_reply(message,"📋 Belum ada rules di grup ini.")
    await _bot_reply(message,f"📋 **Rules {esc(message.chat.title)}:**\n\n{esc(r)}")

@app.on_message(cmd("setrules"))
async def setrules_handler(client, message):
    if not await check_perm(client,message): return
    text=get_args(message)
    if not text: return await _bot_reply(message,"Usage: `/setrules <teks rules>`")
    set_rules(message.chat.id,text)
    await _bot_reply(message,"✅ Rules berhasil diset!")

@app.on_message(cmd("resetrules","clearrules"))
async def resetrules_handler(client, message):
    if not await check_perm(client,message): return
    del_rules(message.chat.id)
    await _bot_reply(message,"✅ Rules dihapus!")

# ─── NOTES ───────────────────────────────────────────────────────────────────
@app.on_message(cmd("save"))
async def save_note_handler(client, message):
    if not await check_perm(client,message): return
    args=get_args(message)
    if message.reply_to_message:
        name=args.strip().split()[0] if args.strip() else ""
        content=message.reply_to_message.text or message.reply_to_message.caption or name
    else:
        parts=args.strip().split(None,1)
        name=parts[0] if parts else ""
        content=parts[1] if len(parts)>1 else name
    if not name: return await _bot_reply(message,"Usage: `/save <nama> <isi>` atau reply ke pesan")
    add_note(message.chat.id,name,content)
    await _bot_reply(message,f"✅ Note **#{esc(name)}** disimpan!")

@app.on_message(cmd("get"))
async def get_note_handler(client, message):
    name=get_args(message).strip().lower()
    if not name: return await _bot_reply(message,"Usage: `/get <nama>`")
    notes=get_notes(message.chat.id)
    if name not in notes: return await _bot_reply(message,f"❌ Note `{esc(name)}` tidak ditemukan!")
    await _bot_reply(message,f"📝 **#{esc(name)}:**\n\n{esc(notes[name])}")

@app.on_message(cmd("notes","notelist"))
async def notes_list_handler(client, message):
    notes=get_notes(message.chat.id)
    if not notes: return await _bot_reply(message,"📝 Belum ada notes di grup ini.")
    lines=[f"• `#{k}`" for k in sorted(notes.keys())]
    await _bot_reply(message,f"📝 **Notes di grup ini:**\n"+"\n".join(lines))

@app.on_message(cmd("clear","delnote"))
async def clear_note_handler(client, message):
    if not await check_perm(client,message): return
    name=get_args(message).strip().lower()
    if not name: return await _bot_reply(message,"Usage: `/clear <nama>`")
    notes=get_notes(message.chat.id)
    if name not in notes: return await _bot_reply(message,f"❌ Note `{esc(name)}` tidak ditemukan!")
    del_note(message.chat.id,name)
    await _bot_reply(message,f"✅ Note **#{esc(name)}** dihapus!")

# ─── FILTERS ─────────────────────────────────────────────────────────────────
@app.on_message(cmd("filter","addfilter"))
async def filter_add_handler(client, message):
    if not await check_perm(client,message): return
    args=get_args(message).strip()
    parts=args.split(None,1)
    if len(parts)<2: return await _bot_reply(message,"Usage: `/filter <keyword> <reply>`")
    add_filter(message.chat.id,parts[0],parts[1])
    await _bot_reply(message,f"✅ Filter **{esc(parts[0])}** ditambahkan!")

@app.on_message(cmd("filters","filterlist"))
async def filters_list_handler(client, message):
    flt=get_filters(message.chat.id)
    if not flt: return await _bot_reply(message,"📌 Belum ada filter di grup ini.")
    lines=[f"• `{esc(k)}`" for k in sorted(flt.keys())]
    await _bot_reply(message,"📌 **Filters aktif:**\n"+"\n".join(lines))

@app.on_message(cmd("stop","delfilter","rmfilter"))
async def filter_del_handler(client, message):
    if not await check_perm(client,message): return
    kw=get_args(message).strip().lower()
    if not kw: return await _bot_reply(message,"Usage: `/stop <keyword>`")
    flt=get_filters(message.chat.id)
    if kw not in flt: return await _bot_reply(message,f"❌ Filter `{esc(kw)}` tidak ditemukan!")
    del_filter(message.chat.id,kw)
    await _bot_reply(message,f"✅ Filter **{esc(kw)}** dihapus!")

# Filter enforcement
@app.on_message(filters.group & filters.text, group=4)
async def filter_enforcer(client, message):
    if not message.text or not message.from_user: return
    txt=message.text.lower()
    flt=get_filters(message.chat.id)
    for kw,reply in flt.items():
        if kw in txt:
            await message.reply(reply)
            break

# Note trigger #name
@app.on_message(filters.group & filters.text & filters.regex(r'^#\w+'), group=5)
async def note_trigger(client, message):
    if not message.text: return
    name=message.text.strip().lstrip('#').lower().split()[0]
    notes=get_notes(message.chat.id)
    if name in notes:
        await message.reply(f"📝 **#{esc(name)}:**\n\n{esc(notes[name])}")

# ─── ANTIFLOOD ───────────────────────────────────────────────────────────────
FLOOD_FILE=BASE_DIR/"flood.json"
def load_flood_cfg(): return _load(FLOOD_FILE) or {}
def save_flood_cfg(d): FLOOD_FILE.write_text(json.dumps(d,indent=2))
def get_flood_limit(cid): return load_flood_cfg().get(str(cid),0)
def set_flood_limit(cid,n):
    d=load_flood_cfg(); d[str(cid)]=n; save_flood_cfg(d)

@app.on_message(cmd("setflood"))
async def setflood_handler(client, message):
    if not await check_perm(client,message): return
    args=get_args(message).strip()
    if not args or not args.isdigit():
        cur=get_flood_limit(message.chat.id)
        return await _bot_reply(message,f"Usage: `/setflood <n>` (0=off)\nSekarang: **{cur}**")
    n=int(args)
    set_flood_limit(message.chat.id,n)
    if n==0: await _bot_reply(message,"✅ Antiflood dimatikan!")
    else: await _bot_reply(message,f"✅ Antiflood diset: max **{n}** pesan/5 detik!")

@app.on_message(cmd("flood"))
async def flood_status_handler(client, message):
    n=get_flood_limit(message.chat.id)
    if n==0: await _bot_reply(message,"🌊 Antiflood: **OFF**")
    else: await _bot_reply(message,f"🌊 Antiflood: max **{n}** pesan/5 detik")

# Flood enforcement
@app.on_message(filters.group, group=-4)
async def flood_enforcer(client, message):
    if not message.from_user: return
    cid=message.chat.id; uid=message.from_user.id
    limit=get_flood_limit(cid)
    if limit==0: return
    if await is_chat_admin(client,cid,uid): return
    now=time.time()
    if cid not in flood_tracker: flood_tracker[cid]={}
    if uid not in flood_tracker[cid]: flood_tracker[cid][uid]=[]
    flood_tracker[cid][uid]=[t for t in flood_tracker[cid][uid] if now-t<5]
    flood_tracker[cid][uid].append(now)
    if len(flood_tracker[cid][uid])>limit:
        flood_tracker[cid][uid]=[]
        try:
            await client.ban_chat_member(cid,uid)
            await client.unban_chat_member(cid,uid)
            await message.reply(f"⚡ **{esc(message.from_user.first_name)}** di-kick karena flood!")
        except: pass

# ─── BLACKLIST ────────────────────────────────────────────────────────────────
BL_FILE=BASE_DIR/"blacklist.json"
def load_bl(): return _load(BL_FILE) or {}
def save_bl(d): BL_FILE.write_text(json.dumps(d,indent=2))
def get_bl(cid): return load_bl().get(str(cid),{})
def add_bl(cid,word):
    d=load_bl(); c=str(cid)
    if c not in d: d[c]={}
    d[c][word.lower()]=True; save_bl(d)
def del_bl(cid,word):
    d=load_bl(); c=str(cid)
    if c in d: d[c].pop(word.lower(),None); save_bl(d)
def get_blmode(cid):
    return load_bl().get(str(cid),{}).get("__mode__","warn")
def set_blmode(cid,mode):
    d=load_bl(); c=str(cid)
    if c not in d: d[c]={}
    d[c]["__mode__"]=mode; save_bl(d)

@app.on_message(cmd("addblacklist","blaclist","bl"))
async def addbl_handler(client, message):
    if not await check_perm(client,message): return
    word=get_args(message).strip().lower()
    if not word: return await _bot_reply(message,"Usage: `/addblacklist <kata>`")
    add_bl(message.chat.id,word)
    await _bot_reply(message,f"✅ `{esc(word)}` ditambahkan ke blacklist!")

@app.on_message(cmd("blacklist","blacklists"))
async def bl_list_handler(client, message):
    bl=get_bl(message.chat.id)
    words=[k for k in bl if k!="__mode__"]
    if not words: return await _bot_reply(message,"🚫 Blacklist kosong.")
    mode=get_blmode(message.chat.id)
    lines=[f"• `{esc(w)}`" for w in sorted(words)]
    await _bot_reply(message,f"🚫 **Blacklist** (mode: {mode}):\n"+"\n".join(lines))

@app.on_message(cmd("unblacklist","rmbl","rbl"))
async def rmbl_handler(client, message):
    if not await check_perm(client,message): return
    word=get_args(message).strip().lower()
    if not word: return await _bot_reply(message,"Usage: `/unblacklist <kata>`")
    del_bl(message.chat.id,word)
    await _bot_reply(message,f"✅ `{esc(word)}` dihapus dari blacklist!")

@app.on_message(cmd("blacklistmode","blmode"))
async def blmode_handler(client, message):
    if not await check_perm(client,message): return
    mode=get_args(message).strip().lower()
    if mode not in ("warn","kick","ban","mute"):
        return await _bot_reply(message,f"Usage: `/blacklistmode <warn|kick|ban|mute>`\nSekarang: **{get_blmode(message.chat.id)}**")
    set_blmode(message.chat.id,mode)
    await _bot_reply(message,f"✅ Blacklist mode: **{mode}**")

# Blacklist enforcement
@app.on_message(filters.group & filters.text, group=-5)
async def bl_enforcer(client, message):
    if not message.from_user or not message.text: return
    cid=message.chat.id; uid=message.from_user.id
    if await is_chat_admin(client,cid,uid): return
    txt=message.text.lower()
    bl=get_bl(cid)
    words=[k for k in bl if k!="__mode__"]
    hit=next((w for w in words if w in txt),None)
    if not hit: return
    mode=get_blmode(cid)
    try:
        await message.delete()
        name=esc(message.from_user.first_name)
        if mode=="ban":
            await client.ban_chat_member(cid,uid)
            await message.reply(f"🚫 **{name}** di-ban karena blacklist: `{esc(hit)}`")
        elif mode=="kick":
            await client.ban_chat_member(cid,uid)
            await client.unban_chat_member(cid,uid)
            await message.reply(f"🚫 **{name}** di-kick karena blacklist: `{esc(hit)}`")
        elif mode=="mute":
            await client.restrict_chat_member(cid,uid,ChatPermissions(can_send_messages=False))
            await message.reply(f"🚫 **{name}** di-mute karena blacklist: `{esc(hit)}`")
        else:  # warn
            warns=add_warn(cid,uid)
            limit=get_warnlimit(cid)
            await message.reply(f"⚠️ **{name}** diwarn karena blacklist: `{esc(hit)}` ({warns}/{limit})")
    except: pass

@app.on_message(cmd("welcome"))
async def welcome_handler(client, message):
    if not await check_perm(client,message): return
    cid=str(message.chat.id)
    text=get_args(message)
    if not text:
        d=load_welcome(); cur=d.get(cid,{}).get("welcome","Belum diset")
        return await _bot_reply(message, f"**📢 Welcome**\n\nSekarang:\n{esc(cur)}\n\nUsage: `/welcome <pesan>`\nVar: `{{name}}` `{{id}}` `{{group}}`")
    d=load_welcome()
    if cid not in d: d[cid]={}
    d[cid]["welcome"]=text; save_welcome(d)
    await _bot_reply(message, f"✅ Welcome message diset!")

@app.on_message(cmd("goodbye"))
async def goodbye_handler(client, message):
    if not await check_perm(client,message): return
    cid=str(message.chat.id)
    text=get_args(message)
    if not text:
        d=load_welcome(); cur=d.get(cid,{}).get("goodbye","Belum diset")
        return await _bot_reply(message, f"**📢 Goodbye**\n\nSekarang:\n{esc(cur)}\n\nUsage: `/goodbye <pesan>`")
    d=load_welcome()
    if cid not in d: d[cid]={}
    d[cid]["goodbye"]=text; save_welcome(d)
    await _bot_reply(message, f"✅ Goodbye message diset!")

# ─── LOCK / UNLOCK / LOCKS ───────────────────────────────────────────────────
LOCK_TYPES={"text","media","sticker","gif","link","forward","game","inline","photo","video","audio","voice","document","all"}

@app.on_message(cmd("lock"))
async def lock_handler(client, message):
    if not await check_perm(client,message): return
    ltype=get_args(message).strip().lower()
    if ltype not in LOCK_TYPES:
        return await _bot_reply(message,f"Tipe lock: `{'` `'.join(sorted(LOCK_TYPES))}`")
    cid=message.chat.id
    if ltype=="all":
        for lt in LOCK_TYPES-{"all"}: set_lock(cid,lt,True)
    else: set_lock(cid,ltype,True)
    await _bot_reply(message,f"🔒 Lock **{ltype}** aktif!")

@app.on_message(cmd("unlock"))
async def unlock_handler(client, message):
    if not await check_perm(client,message): return
    ltype=get_args(message).strip().lower()
    if ltype not in LOCK_TYPES:
        return await _bot_reply(message,f"Tipe lock: `{'` `'.join(sorted(LOCK_TYPES))}`")
    cid=message.chat.id
    if ltype=="all":
        for lt in LOCK_TYPES-{"all"}: set_lock(cid,lt,False)
    else: set_lock(cid,ltype,False)
    await _bot_reply(message,f"🔓 Lock **{ltype}** dimatikan!")

@app.on_message(cmd("locks"))
async def locks_handler(client, message):
    cid=message.chat.id
    lks=get_all_locks(cid)
    lines=[]
    for lt in sorted(LOCK_TYPES-{"all"}):
        status="🔒" if lks.get(lt,False) else "🔓"
        lines.append(f"{status} `{lt}`")
    await _bot_reply(message,"**🔒 Status Lock:**\n"+"\n".join(lines))

# Enforcement lock
@app.on_message(filters.group, group=-3)
async def lock_enforcer(client, message):
    if not message.from_user: return
    cid=message.chat.id
    uid=message.from_user.id
    if await is_chat_admin(client,cid,uid): return
    lks=get_all_locks(cid)
    should_del=False
    if lks.get("text") and message.text and not message.text.startswith("/"): should_del=True
    if lks.get("media") and (message.photo or message.video or message.audio or message.voice or message.document): should_del=True
    if lks.get("photo") and message.photo: should_del=True
    if lks.get("video") and message.video: should_del=True
    if lks.get("audio") and message.audio: should_del=True
    if lks.get("voice") and message.voice: should_del=True
    if lks.get("document") and message.document: should_del=True
    if lks.get("sticker") and message.sticker: should_del=True
    if lks.get("gif") and message.animation: should_del=True
    if lks.get("game") and message.game: should_del=True
    if lks.get("inline") and message.via_bot: should_del=True
    if lks.get("forward") and message.forward_date: should_del=True
    if lks.get("link") and message.text:
        if re.search(r'https?://|t\.me/|@\w+',message.text): should_del=True
    if should_del:
        try: await message.delete()
        except: pass

@app.on_message(cmd("antilink"))
async def antilink_handler(client, message):
    if not await check_perm(client,message): return
    cid=message.chat.id
    if cid in antilink_groups: antilink_groups.discard(cid); await _bot_reply(message, f"✅ Anti-link **dinonaktifkan**!")
    else: antilink_groups.add(cid); await _bot_reply(message, f"✅ Anti-link **diaktifkan**!")

@app.on_message(filters.group & ~filters.bot, group=1)
async def group_events(client, message):
    # Anti-link check
    if message.chat.id in antilink_groups and message.from_user:
        uid=message.from_user.id
        if not is_owner(uid) and uid not in load_sudo() and not await is_chat_admin(client,message.chat.id,uid):
            text=message.text or message.caption or ""
            if re.search(r'(https?://|t\.me/|telegram\.me/)',text,re.IGNORECASE):
                try:
                    pass  # bot cannot delete user messages
                    notif=await message.reply("🚫 Link tidak diizinkan!")
                    await asyncio.sleep(5); await notif.delete()
                except: pass

# ─── AFK SYSTEM ────────────────────────────────────────────────────────────
# Auto OFF: kalau kita sendiri kirim pesan di mana saja
# group=1 supaya tidak bentrok dengan command handlers (group=0)
@app.on_message(filters.text & filters.user(list(OWNER_IDS)) & ~filters.regex(r"^/afk"), group=1)
async def afk_auto_off(client, message):
    me = await client.get_me()
    if me.id not in afk_users: return
    afk = afk_users.pop(me.id)
    elapsed = int(time.time() - afk["time"])
    h,r = divmod(elapsed,3600); mv,s = divmod(r,60)
    dur = (f"{h}j " if h else "") + f"{mv}m {s}d"
    try:
        notif = await message.reply(
            f"✅ **AFK Mode OFF**\n\n"
            f"⏱ Durasi AFK : `{dur}`\n"
            f"📝 Alasan     : _{esc(afk.get('reason','AFK'))}_"
        )
        await asyncio.sleep(5); await notif.delete()
    except: pass

async def send_afk_notify(message, afk, me):
    """Helper: kirim notif AFK + media sticker/foto, auto hapus"""
    elapsed = int(time.time() - afk["time"])
    h,r = divmod(elapsed,3600); mv,s = divmod(r,60)
    dur = (f"{h}j " if h else "") + f"{mv}m {s}d"
    text = (
        f"💤 **{esc(me.first_name)}** lagi AFK!\n"
        f"📝 Alasan : _{esc(afk.get('reason','AFK'))}_\n"
        f"⏱ Sudah  : `{dur}`"
    )
    media_file_id = afk.get("media_file_id")
    media_type = afk.get("media_type")
    sent = []
    try:
        if media_file_id and media_type == "sticker":
            sent.append(await message.reply_sticker(media_file_id))
            sent.append(await message.reply(text))
        elif media_file_id and media_type == "photo":
            sent.append(await message.reply_photo(media_file_id, caption=text))
        elif media_file_id and media_type == "animation":
            sent.append(await message.reply_animation(media_file_id, caption=text))
        else:
            sent.append(await message.reply(text))
        await asyncio.sleep(10)
        for s in sent:
            try: await s.delete()
            except: pass
    except: pass

# AFK notify — semua chat (private + group), group=1 supaya tidak bentrok
@app.on_message(filters.incoming & ~filters.bot, group=1)
async def afk_notify(client, message):
    me = await client.get_me()
    if me.id not in afk_users: return

    is_private = message.chat.type.value == "private"
    is_reply_to_me = (
        message.reply_to_message and
        message.reply_to_message.from_user and
        message.reply_to_message.from_user.id == me.id
    )
    is_mention = message.mentioned

    # Private: semua pesan masuk
    # Group: hanya kalau reply ke kita atau mention kita
    if not is_private and not is_reply_to_me and not is_mention: return

    await send_afk_notify(message, afk_users[me.id], me)



@app.on_message(filters.new_chat_members)
async def welcome_event(client, message):
    cid=str(message.chat.id); d=load_welcome(); tmpl=d.get(cid,{}).get("welcome")
    if not tmpl: return
    for user in message.new_chat_members:
        text=tmpl.replace("{name}",user.first_name or "").replace("{id}",str(user.id)).replace("{group}",message.chat.title or "")
        try: await message.reply(text)
        except: pass

@app.on_message(filters.left_chat_member)
async def goodbye_event(client, message):
    cid=str(message.chat.id); d=load_welcome(); tmpl=d.get(cid,{}).get("goodbye")
    if not tmpl: return
    user=message.left_chat_member
    text=tmpl.replace("{name}",user.first_name or "").replace("{id}",str(user.id)).replace("{group}",message.chat.title or "")
    try: await message.reply(text)
    except: pass


# ─── GBAN ────────────────────────────────────────────────────────────────────
@app.on_message(cmd("gban"))
async def gban_handler(client, message):
    if not is_owner_or_sudo(message.from_user.id): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message,"Reply ke user atau sebut username/id!")
    args=get_args(message).split()
    reason=" ".join(args[1:]) if len(args)>1 else "No reason"
    if is_owner(t.id): return await _bot_reply(message,"❌ Tidak bisa gban owner!")
    add_gban(t.id,reason)
    await _bot_reply(message,f"🔨 **{esc(t.first_name)}** (`{t.id}`) di-gban!\n📝 Alasan: {esc(reason)}")
    # ban dari semua grup yang bisa
    async for dialog in client.get_dialogs():
        if dialog.chat.type.name in ("GROUP","SUPERGROUP"):
            try: await client.ban_chat_member(dialog.chat.id,t.id)
            except: pass

@app.on_message(cmd("ungban"))
async def ungban_handler(client, message):
    if not is_owner_or_sudo(message.from_user.id): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message,"Reply ke user atau sebut username/id!")
    if not is_gbanned(t.id): return await _bot_reply(message,f"**{esc(t.first_name)}** tidak di-gban!")
    del_gban(t.id)
    await _bot_reply(message,f"✅ **{esc(t.first_name)}** di-ungban!")

@app.on_message(cmd("gbans","gbanlist"))
async def gbans_handler(client, message):
    if not is_owner_or_sudo(message.from_user.id): return
    d=load_gban()
    if not d: return await _bot_reply(message,"🔨 Gban list kosong.")
    lines=[f"• `{uid}` — {esc(info.get('reason','?'))}" for uid,info in list(d.items())[:30]]
    await _bot_reply(message,f"🔨 **Gban List** ({len(d)} user):\n"+"\n".join(lines))

# Auto-enforce gban saat user join
@app.on_message(filters.new_chat_members, group=-6)
async def gban_join_enforcer(client, message):
    for member in message.new_chat_members:
        if is_gbanned(member.id):
            try: await client.ban_chat_member(message.chat.id,member.id)
            except: pass

# ─── REPORT / @ADMINS ────────────────────────────────────────────────────────
REPORT_FILE=BASE_DIR/"report_cfg.json"
def load_report_cfg(): return _load(REPORT_FILE) or {}
def save_report_cfg(d): REPORT_FILE.write_text(json.dumps(d,indent=2))
def get_report_enabled(cid): return load_report_cfg().get(str(cid),True)
def set_report_enabled(cid,val):
    d=load_report_cfg(); d[str(cid)]=val; save_report_cfg(d)

@app.on_message(cmd("report"))
async def report_handler(client, message):
    if message.chat.type.name not in ("GROUP","SUPERGROUP"): return
    if not get_report_enabled(message.chat.id): return
    reason=get_args(message) or (message.reply_to_message.text[:100] if message.reply_to_message else "")
    admins=[]
    async for m in client.get_chat_members(message.chat.id,filter="administrators"):
        if not m.user.is_bot: admins.append(m.user.mention)
    reporter=message.from_user.mention if message.from_user else "Someone"
    txt=f"🚨 **Report dari {reporter}**\n"
    if reason: txt+=f"📝 {esc(reason)}\n"
    txt+="\n👮 Admin: "+" ".join(admins[:10])
    await message.reply(txt)

@app.on_message(cmd("reports"))
async def reports_toggle_handler(client, message):
    if not await check_perm(client,message): return
    arg=get_args(message).strip().lower()
    if arg=="on": set_report_enabled(message.chat.id,True); await _bot_reply(message,"✅ Report diaktifkan!")
    elif arg=="off": set_report_enabled(message.chat.id,False); await _bot_reply(message,"✅ Report dimatikan!")
    else:
        cur=get_report_enabled(message.chat.id)
        await _bot_reply(message,f"🚨 Report: **{'ON' if cur else 'OFF'}**\nUsage: `/reports on|off`")

# ─── CHATINFO ────────────────────────────────────────────────────────────────
@app.on_message(cmd("chatinfo","groupinfo"))
async def chatinfo_handler(client, message):
    chat=message.chat
    try: full=await client.get_chat(chat.id)
    except: full=chat
    lines=[
        f"**📊 Info Grup**",
        f"🏷 Nama: **{esc(full.title)}**",
        f"🆔 ID: `{full.id}`",
        f"👥 Member: **{getattr(full,'members_count','-')}**",
        f"📝 Type: `{full.type.name}`",
    ]
    if getattr(full,'username',None): lines.append(f"🔗 Username: @{full.username}")
    if getattr(full,'description',None): lines.append(f"📄 Deskripsi: {esc(full.description[:200])}")
    if getattr(full,'invite_link',None): lines.append(f"🔗 Invite: {full.invite_link}")
    await _bot_reply(message,"\n".join(lines))

# ─── ADMINS LIST ─────────────────────────────────────────────────────────────
@app.on_message(cmd("admins","adminlist"))
async def admins_list_handler(client, message):
    if message.chat.type.name not in ("GROUP","SUPERGROUP"):
        return await _bot_reply(message,"❌ Hanya untuk grup!")
    lines=["👮 **Admin Grup:**\n"]
    async for m in client.get_chat_members(message.chat.id,filter="administrators"):
        u=m.user
        name=esc(u.first_name)
        title=f" — `{esc(m.custom_title)}`" if m.custom_title else ""
        bot_tag=" 🤖" if u.is_bot else ""
        lines.append(f"• {name}{bot_tag}{title}")
    await _bot_reply(message,"\n".join(lines))

# ─── TOPACTIVE ───────────────────────────────────────────────────────────────
@app.on_message(cmd("topactive","top","leaderboard"))
async def topactive_handler(client, message):
    if message.chat.type.name not in ("GROUP","SUPERGROUP"):
        return await _bot_reply(message,"❌ Hanya untuk grup!")
    counts=get_msgcount(message.chat.id)
    if not counts: return await _bot_reply(message,"📊 Belum ada data aktivitas.")
    sorted_users=sorted(counts.items(),key=lambda x:int(x[1]),reverse=True)[:10]
    lines=["📊 **Top Active Members:**\n"]
    medals=["🥇","🥈","🥉"]+["🏅"]*7
    for i,(uid,cnt) in enumerate(sorted_users):
        try:
            u=await client.get_users(int(uid))
            name=esc(u.first_name)
        except: name=f"User {uid}"
        lines.append(f"{medals[i]} {name} — **{cnt}** pesan")
    await _bot_reply(message,"\n".join(lines))

@app.on_message(cmd("resetcount","resetactive"))
async def resetcount_handler(client, message):
    if not await check_perm(client,message): return
    reset_msgcount(message.chat.id)
    await _bot_reply(message,"✅ Counter aktivitas direset!")

# ─── LOG CHANNEL ─────────────────────────────────────────────────────────────
def get_logchan(cid): return load_logchan().get(str(cid))
def set_logchan(cid,chan_id):
    d=load_logchan(); d[str(cid)]=chan_id; save_logchan(d)
def del_logchan(cid):
    d=load_logchan(); d.pop(str(cid),None); save_logchan(d)



@app.on_message(cmd("setlog"))
async def setlog_handler(client, message):
    if not is_owner_or_sudo(message.from_user.id): return
    args=get_args(message).strip()
    if args:
        try: chan_id=int(args)
        except: return await _bot_reply(message,"Usage: `/setlog <channel_id>` atau forward dari channel")
    elif message.forward_from_chat:
        chan_id=message.forward_from_chat.id
    else:
        return await _bot_reply(message,"Usage: `/setlog <channel_id>` atau forward pesan dari channel log")
    set_logchan(message.chat.id,chan_id)
    await _bot_reply(message,f"✅ Log channel diset ke `{chan_id}`!")

@app.on_message(cmd("unsetlog","dellog"))
async def unsetlog_handler(client, message):
    if not is_owner_or_sudo(message.from_user.id): return
    del_logchan(message.chat.id)
    await _bot_reply(message,"✅ Log channel dihapus!")

@app.on_message(cmd("logchan"))
async def logchan_status_handler(client, message):
    if not is_owner_or_sudo(message.from_user.id): return
    chan=get_logchan(message.chat.id)
    if chan: await _bot_reply(message,f"📋 Log channel: `{chan}`")
    else: await _bot_reply(message,"📋 Log channel belum diset.")

# ─── BIN LOOKUP ──────────────────────────────────────────────────────────────
@app.on_message(cmd("bin"))
async def bin_handler(client, message):
    b=get_args(message).strip().replace(" ","").replace("-","")[:8]
    if not b or not b.isdigit() or len(b)<6:
        return await _bot_reply(message,"Usage: `/bin <6-8 digit BIN>`")
    m=await message.reply("🔍 Looking up BIN...")
    try:
        import urllib.request as ur, json as js
        req=ur.Request(f"https://lookup.binlist.net/{b}",headers={"Accept-Version":"3","User-Agent":"Mozilla/5.0"})
        with ur.urlopen(req,timeout=10) as r: d=js.loads(r.read())
        scheme=d.get("scheme","?").upper()
        typ=d.get("type","?").upper()
        brand=d.get("brand","?")
        bank=d.get("bank",{}).get("name","?")
        country=d.get("country",{}).get("name","?")
        flag=d.get("country",{}).get("emoji","")
        currency=d.get("country",{}).get("currency","?")
        prepaid="Yes" if d.get("prepaid") else "No"
        txt=(f"💳 **BIN Lookup: `{b}`**\n\n"
             f"🏦 Bank     : `{bank}`\n"
             f"🌐 Country  : `{country}` {flag}\n"
             f"💰 Currency : `{currency}`\n"
             f"🎴 Scheme   : `{scheme}`\n"
             f"📋 Type     : `{typ}`\n"
             f"🏷 Brand    : `{brand}`\n"
             f"💵 Prepaid  : `{prepaid}`")
        await m.edit(txt)
    except Exception as e:
        await m.edit(f"❌ BIN tidak ditemukan atau error: `{e}`")

# ─── CC GEN ──────────────────────────────────────────────────────────────────
def luhn_complete(number):
    digits=[int(d) for d in str(number)]
    odd_digits=digits[-1::-2]; even_digits=digits[-2::-2]
    total=sum(odd_digits)+sum(sum(divmod(d*2,10)) for d in even_digits)
    check=(10-total%10)%10
    return str(number)+str(check)

def luhn_valid(number):
    digits=[int(d) for d in str(number)]
    odd_digits=digits[-1::-2]; even_digits=digits[-2::-2]
    total=sum(odd_digits)+sum(sum(divmod(d*2,10)) for d in even_digits)
    return total%10==0

def _ccgen_one(raw_bin, raw_mm, raw_yy, raw_cvv):
    """Generate satu CC valid (Luhn) dari BIN + params."""
    import random as rnd
    # fill BIN wildcards
    b="".join(str(rnd.randint(0,9)) if c.lower()=="x" else c for c in raw_bin)
    # pad to 15 digits then complete
    pad_len=15-len(b)
    if pad_len<0: pad_len=0
    b+=("".join(str(rnd.randint(0,9)) for _ in range(pad_len)))
    cc=luhn_complete(b)
    # MM
    if raw_mm.lower()=="rnd": mm=str(rnd.randint(1,12)).zfill(2)
    else: mm=raw_mm.zfill(2)
    # YY
    if raw_yy.lower()=="rnd": yy=str(rnd.randint(26,30))
    else: yy=raw_yy
    # CVV
    if raw_cvv.lower()=="rnd": cvv=str(rnd.randint(100,999))
    else: cvv=raw_cvv
    return f"{cc}|{mm}|{yy}|{cvv}"

@app.on_message(cmd("cc_gen","ccgen","gen"))
async def ccgen_handler(client, message):
    import random as rnd
    import tempfile
    args_raw=get_args(message).strip()
    # Parse alternative format: /ccgen <BIN> <count>
    args_split=args_raw.split()
    if len(args_split)==2 and args_split[1].isdigit() and "|" not in args_raw:
        # Format: /ccgen 453201 500
        raw_bin=args_split[0].replace(" ","").replace("-","")
        raw_mm="rnd"; raw_yy="rnd"; raw_cvv="rnd"
        count=int(args_split[1])
    else:
        # Format: /ccgen BIN|MM|YY|CVV|COUNT
        args_clean=args_raw.replace(" ","").replace("-","")
        parts=args_clean.split("|") if "|" in args_clean else [args_clean]
        raw_bin=parts[0] if parts else ""
        raw_mm=parts[1] if len(parts)>1 else "rnd"
        raw_yy=parts[2] if len(parts)>2 else "rnd"
        raw_cvv=parts[3] if len(parts)>3 else "rnd"
        # count bisa di posisi 4 (via pipe) atau 5
        if len(parts)>4 and parts[4].isdigit():
            count=int(parts[4])
        else:
            count=10

    if not raw_bin or not raw_bin.replace("x","").replace("X","").isdigit():
        return await _bot_reply(message,
            "💳 **CC Generator (Bulk)**\n\n"
            "Format:\n"
            "`/ccgen <BIN>` — 10 cards inline\n"
            "`/ccgen <BIN> <count>` — bulk N cards\n"
            "`/ccgen BIN|MM|YY|CVV` — custom params\n"
            "`/ccgen BIN|MM|YY|CVV|count` — bulk + custom\n\n"
            "Contoh:\n"
            "`/ccgen 453201`\n"
            "`/ccgen 453201 500`\n"
            "`/ccgen 453201|06|28|rnd|100`")

    # Limit sanity
    if count>50000:
        count=50000
    if count<1:
        count=1

    status_msg=await message.reply(f"⏳ Generating {count} cards...")

    if count<=20:
        # Inline display
        results=[_ccgen_one(raw_bin, raw_mm, raw_yy, raw_cvv) for _ in range(count)]
        await status_msg.delete()
        await _bot_reply(message,f"💳 **CC Gen** — BIN: `{raw_bin}` ({count} cards)\n\n"+"\n".join(f"`{r}`" for r in results))
    else:
        # Bulk — write file + send document
        try:
            fname=f"ccgen_{raw_bin}_{count}.txt"
            fp=BASE_DIR/fname
            with open(fp,"w") as f:
                for i in range(count):
                    if i%1000==0 and i>0:
                        # progress update setiap 1000
                        pass
                    f.write(_ccgen_one(raw_bin, raw_mm, raw_yy, raw_cvv)+"\n")
            await status_msg.delete()
            await message.reply_document(
                str(fp),
                caption=f"💳 **CC Gen Bulk**\n\nBIN: `{raw_bin}`\nCount: `{count}`\nFormat: `CC|MM|YY|CVV`"
            )
            fp.unlink()  # cleanup
        except Exception as e:
            await status_msg.edit(f"❌ Error: `{e}`")

# ── Stripe Key Storage (unified: pk_ & sk_) ──────────────────────────────
STRIPE_KEYS_FILE = BASE_DIR/"stripe_keys.json"
STRIPE_DEFAULT_SK = os.environ.get("STRIPE_SK","")  # default global

def _load_stripe_keys():
    try: return json.load(open(STRIPE_KEYS_FILE))
    except: return {"_global_": STRIPE_DEFAULT_SK}

def _save_stripe_keys(d):
    json.dump(d, open(STRIPE_KEYS_FILE,"w"))

def _get_stripe_key(uid):
    d = _load_stripe_keys()
    return d.get(str(uid)) or d.get("_global_","")

def _stripe_check(number, exp_month, exp_year, cvv, key):
    """Auto-detect key type & check via best endpoint.
    sk_* → PaymentMethod API (deep: brand, country, funding, cvc_check, 3DS, fingerprint)
    pk_* → Token API (basic: brand, country, funding)
    Return: (status, detail_text)
    """
    import urllib.request as ur, urllib.parse as up, json as js

    data = up.urlencode({
        "card[number]": number,
        "card[exp_month]": exp_month,
        "card[exp_year]": exp_year,
        "card[cvc]": cvv,
    }).encode()

    is_sk = key.startswith("sk_")
    url = "https://api.stripe.com/v1/payment_methods" if is_sk else "https://api.stripe.com/v1/tokens"
    if is_sk:
        data = up.urlencode({
            "type": "card",
            "card[number]": number,
            "card[exp_month]": exp_month,
            "card[exp_year]": exp_year,
            "card[cvc]": cvv,
        }).encode()

    try:
        req = ur.Request(url, data=data, headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "Mozilla/5.0",
        })
        with ur.urlopen(req, timeout=15) as r:
            resp = js.loads(r.read())

        if resp.get("id"):
            if is_sk:
                card = resp.get("card",{})
                c = card.get("checks",{})
                return "live", (
                    f"🏦 Brand   : `{card.get('brand','?')}`\n"
                    f"🌐 Country : `{card.get('country','?')}`\n"
                    f"💵 Funding : `{card.get('funding','?')}`\n"
                    f"🔐 CVC     : `{c.get('cvc_check','?')}`\n"
                    f"🏠 Address : `{c.get('address_line1_check','?')}`\n"
                    f"📮 Zip     : `{c.get('address_postal_code_check','?')}`\n"
                    f"🛡 3DS     : `{'Yes' if card.get('three_d_secure_usage',{}).get('supported') else 'No'}`\n"
                    f"🔏 Finger  : `{card.get('fingerprint','?')[:16]}`\n"
                    f"🆔 PM ID   : `{resp['id'][:24]}...`"
                )
            else:
                card = resp.get("card",{})
                return "live", (
                    f"🏦 Brand   : `{card.get('brand','?')}`\n"
                    f"🌐 Country : `{card.get('country','?')}`\n"
                    f"💵 Funding : `{card.get('funding','?')}`"
                )
        elif resp.get("error"):
            err = resp["error"]
            code = err.get("code","?")
            msg = err.get("message","?")
            decline = err.get("decline_code","")
            if code in ("card_declined","incorrect_cvc","incorrect_number",
                       "invalid_expiry_month","invalid_expiry_year","expired_card",
                       "processing_error"):
                detail = f"`{decline or code}` — {msg}"
                return "declined", detail
            elif code == "invalid_api_key":
                return "error", "Invalid/expired API key"
            else:
                return "invalid", f"`{code}` — {msg}"
    except ur.HTTPError as e:
        return "error", f"HTTP {e.code}"
    except Exception as e:
        return "error", str(e)[:80]

# ── /setpk <key> — Simpan Stripe key (pk_ atau sk_) ──────────────────────
@app.on_message(cmd("setpk"))
async def setpk_handler(client, message):
    if not is_owner_or_sudo(uid_from_msg(message)):
        return await _bot_reply(message,"⛔ Owner/Sudo only")
    key = get_args(message).strip()
    if not key or not key.startswith(("pk_","sk_")):
        return await _bot_reply(message,"Usage: `/setpk <pk_... atau sk_...>`")
    d = _load_stripe_keys()
    d[str(uid_from_msg(message))] = key
    if not d.get("_global_"): d["_global_"] = key
    _save_stripe_keys(d)
    ktype = "🔵 Secret" if key.startswith("sk_") else "🟡 Public"
    await _bot_reply(message,f"✅ {ktype} key saved!\n`{key[:24]}...{key[-8:]}`")

# ── /scrapepk <url> — Scrape Stripe public key dari website ──────────────
@app.on_message(cmd("scrapepk","scpk"))
async def scrapepk_handler(client, message):
    import urllib.request as ur, re, ssl
    url = get_args(message).strip()
    if not url:
        return await _bot_reply(message,"Usage: `/scrapepk <url>`\nContoh: `/scrapepk https://tokopedia.com`")
    if not url.startswith("http"): url = "https://"+url
    m = await message.reply(f"🔍 Scraping `{url[:40]}...`")
    found = []
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
        req = ur.Request(url, headers={"User-Agent": random.choice(USER_AGENTS)})
        with ur.urlopen(req, timeout=15, context=ctx) as r:
            html = r.read().decode("utf-8",errors="ignore")
        found = list(set(re.findall(r'pk_(?:live|test)_[a-zA-Z0-9]{20,}', html)))
        for js_url in re.findall(r'src="(https?://[^"]+\.js)"', html)[:5]:
            try:
                r2 = ur.Request(js_url, headers={"User-Agent": random.choice(USER_AGENTS)})
                with ur.urlopen(r2, timeout=10, context=ctx) as rr:
                    found += re.findall(r'pk_(?:live|test)_[a-zA-Z0-9]{20,}', rr.read().decode("utf-8",errors="ignore"))
            except: pass
        found = list(set(found))
    except Exception as e:
        return await m.edit(f"❌ Gagal scrape: `{e}`")
    if not found:
        return await m.edit(f"❌ Tidak ditemukan Stripe key di `{url}`")
    d = _load_stripe_keys()
    uid = str(uid_from_msg(message))
    d[uid] = found[-1]
    _save_stripe_keys(d)
    txt = f"🔑 **{len(found)} Stripe key(s) found:**\n\n"
    for i,pk in enumerate(found,1):
        t = "🔵 LIVE" if "live" in pk else "🟡 TEST"
        txt += f"{i}. `{pk[:30]}...{pk[-8:]}` — {t}\n"
    txt += "\n✅ _Key terakhir auto-saved_"
    await m.edit(txt)

# ── /chk — CC Check + Stripe Auth (auto pk_ / sk_) ───────────────────────
@app.on_message(cmd("chk","ccheck","cc"))
async def chk_handler(client, message):
    args = get_args(message).strip()
    uid = str(uid_from_msg(message))

    # /chk set <key> — shortcut
    if args.lower().startswith("set "):
        key = args[4:].strip()
        if not key.startswith(("pk_","sk_")):
            return await _bot_reply(message,"❌ Key must start with `pk_` or `sk_`")
        d = _load_stripe_keys()
        d[uid] = key
        if not d.get("_global_"): d["_global_"] = key
        _save_stripe_keys(d)
        kt = "Secret" if key.startswith("sk_") else "Public"
        return await _bot_reply(message,f"✅ {kt} key saved!\n`{key[:24]}...{key[-8:]}`")

    # /chk key — show current
    if args.lower() == "key":
        k = _get_stripe_key(uid)
        if k: return await _bot_reply(message,f"🔑 Key: `{k[:24]}...{k[-8:]}` ({'sk' if k.startswith('sk_') else 'pk'})")
        return await _bot_reply(message,"⚠️ No key. `/chk set sk_...`")

    # /chk test [key] — test key validity
    if args.lower() == "test" or args.lower().startswith("test "):
        test_key = args[5:].strip() if args.lower().startswith("test ") else ""
        if test_key and not test_key.startswith(("pk_","sk_")):
            return await _bot_reply(message,"❌ Key must start with `pk_` or `sk_`")
        key = test_key or _get_stripe_key(uid)
        if not key:
            return await _bot_reply(message,"⚠️ No key. `/chk test sk_test_...`")

        import urllib.request as ur, json as js, ssl as _ssl
        m = await message.reply("🔍 Testing key...")
        ctx = _ssl.create_default_context()
        ctx.check_hostname = False; ctx.verify_mode = _ssl.CERT_NONE
        hdr = {"Authorization": f"Bearer {key}", "User-Agent": "Mozilla/5.0"}

        try:
            # Account
            req = ur.Request("https://api.stripe.com/v1/account", headers=hdr)
            with ur.urlopen(req, timeout=15, context=ctx) as r:
                acct = js.loads(r.read())

            # Balance
            balance_txt = ""
            if key.startswith("sk_"):
                try:
                    req2 = ur.Request("https://api.stripe.com/v1/balance", headers=hdr)
                    with ur.urlopen(req2, timeout=10, context=ctx) as r2:
                        bal = js.loads(r2.read())
                    avail = bal.get("available",[])
                    pend = bal.get("pending",[])
                    line = lambda a: f"{float(a['amount'])/100:.2f} {a['currency'].upper()}"
                    avail_txt = ", ".join([line(a) for a in avail]) or "0.00"
                    pend_txt = ", ".join([line(p) for p in pend]) or "0.00"
                    balance_txt = (f"\n💵 Available: **{avail_txt}**\n"
                                   f"⏳ Pending : **{pend_txt}**\n")
                except: balance_txt = "\n💵 Balance: _gagal fetch_\n"

            kt = "🔵 Secret Key" if key.startswith("sk_") else "🟡 Public Key"
            kt2 = "LIVE" if key.startswith(("sk_live_","pk_live_")) else "TEST"
            await m.edit(
                f"🔑 **Key Test Result**\n\n"
                f"Type   : {kt}\n"
                f"Mode   : **{kt2}**\n"
                f"Auth   : ✅ **VALID**\n"
                f"ID     : `{acct.get('id','?')}`\n"
                f"Email  : `{acct.get('email','?')}`\n"
                f"Country: `{acct.get('country','?')}`\n"
                f"Payouts: `{acct.get('payouts_enabled','?')}`\n"
                f"Charges: `{acct.get('charges_enabled','?')}`\n"
                f"Display: `{acct.get('settings',{}).get('dashboard',{}).get('display_name','?')}`"
                f"{balance_txt}\n"
                f"Full   : `{key}`"
            )
        except ur.HTTPError as e:
            body = e.read().decode(errors="ignore")
            try:
                err = json.loads(body)
                msg = err.get("error",{}).get("message", body[:100])
            except:
                msg = body[:100]
            await m.edit(f"🔑 Key: `{key[:24]}...`\n\n❌ **INVALID** — HTTP {e.code}\n`{msg}`")
        except Exception as e:
            await m.edit(f"❌ Error: `{str(e)[:80]}`")
        return

    # /chk <number>|<MM>|<YY>|<CVV>
    raw = args.replace(" ","").replace("-","")
    parts = raw.split("|")
    number = parts[0] if parts else ""
    mm = parts[1] if len(parts)>1 else "12"
    yy = parts[2] if len(parts)>2 else "28"
    cvv = parts[3] if len(parts)>3 else "123"

    if not number or not number.isdigit() or len(number)<12:
        return await _bot_reply(message,
            "💳 **/chk — CC Check + Stripe**\n\n"
            "`/chk 4532011234567890|12|28|123`\n"
            "`/chk set sk_...` — simpan key\n"
            "`/chk key` — lihat key\n"
            "`/scrapepk <url>` — scrape pk")

    key = _get_stripe_key(uid)
    if not key:
        return await _bot_reply(message,"⚠️ Set key dulu: `/chk set sk_test_YOUR_STRIPE_KEY`")

    valid = luhn_valid(number)
    bin6 = number[:6]
    luhn_status = "✅ VALID" if valid else "❌ INVALID"

    if not valid:
        return await _bot_reply(message,
            f"💳 **CC Check**\n\nNomor: `{number}`\nBIN: `{bin6}`\nLuhn: **{luhn_status}**\n\n⛔ Skip Stripe — Luhn invalid")

    m = await message.reply("🔍 Checking via Stripe...")

    yy_full = yy if len(yy)==4 else f"20{yy}"
    status, detail = _stripe_check(number, mm, yy_full, cvv, key)

    icons = {"live":"🟢","declined":"🔴","invalid":"⚫","error":"⚪"}
    labels = {"live":"LIVE","declined":"DECLINED","invalid":"INVALID","error":"ERROR"}
    kt = "sk" if key.startswith("sk_") else "pk"

    await m.edit(
        f"💳 **CC Check**\n\n"
        f"Nomor : `{number}`\n"
        f"BIN   : `{bin6}`\n"
        f"Luhn  : **{luhn_status}**\n"
        f"Stripe: {icons.get(status,'⚪')} **{labels.get(status,'?')}**\n\n"
        f"{detail}\n\n"
        f"🔑 `{kt}`: `{key[:16]}...`"
    )

# ─── PHONE LOOKUP ─────────────────────────────────────────────────────────────
@app.on_message(cmd("phone","hp","nohp"))
async def phone_handler(client, message):
    num=get_args(message).strip().replace(" ","").replace("-","").replace("+","")
    if not num or not num.isdigit():
        return await _bot_reply(message,"Usage: `/phone <nomor>` (tanpa +)")
    m=await message.reply("🔍 Looking up...")
    try:
        import urllib.request as ur, json as js
        with ur.urlopen(f"https://api.country.is/{num[:3]}",timeout=8) as r: pass
    except: pass
    try:
        with ur.urlopen(f"https://phonevalidation.abstractapi.com/v1/?api_key=free&phone={num}",timeout=8) as r:
            d=js.loads(r.read())
    except: d={}
    # fallback: parse manual dari prefix
    prefixes={
        "62":"Indonesia 🇮🇩","1":"USA/Canada 🇺🇸","44":"UK 🇬🇧","61":"Australia 🇦🇺",
        "65":"Singapore 🇸🇬","60":"Malaysia 🇲🇾","63":"Philippines 🇵🇭","66":"Thailand 🇹🇭",
        "84":"Vietnam 🇻🇳","81":"Japan 🇯🇵","82":"South Korea 🇰🇷","86":"China 🇨🇳",
        "91":"India 🇮🇳","7":"Russia 🇷🇺","49":"Germany 🇩🇪","33":"France 🇫🇷",
        "39":"Italy 🇮🇹","34":"Spain 🇪🇸","55":"Brazil 🇧🇷","52":"Mexico 🇲🇽",
    }
    country="?"
    for prefix in sorted(prefixes.keys(),key=len,reverse=True):
        if num.startswith(prefix): country=prefixes[prefix]; break
    txt=(f"📱 **Phone Lookup**\n\n"
         f"Nomor   : `+{num}`\n"
         f"Negara  : `{country}`\n"
         f"Format  : `+{num[:2]} {num[2:5]} {num[5:9]} {num[9:]}`")
    await m.edit(txt)

# ─── BASE64 ───────────────────────────────────────────────────────────────────
@app.on_message(cmd("base64","b64"))
async def base64_handler(client, message):
    import base64 as b64
    args=get_args(message).strip()
    if not args:
        return await _bot_reply(message,"Usage: `/b64 encode <text>` atau `/b64 decode <text>`")
    parts=args.split(None,1)
    mode=parts[0].lower(); text=parts[1] if len(parts)>1 else ""
    if mode=="encode" and text:
        result=b64.b64encode(text.encode()).decode()
        await _bot_reply(message,f"🔐 **Base64 Encode:**\n`{result}`")
    elif mode=="decode" and text:
        try:
            result=b64.b64decode(text.encode()).decode(errors="replace")
            await _bot_reply(message,f"🔓 **Base64 Decode:**\n`{result}`")
        except: await _bot_reply(message,"❌ Invalid base64!")
    else:
        # default: encode
        result=b64.b64encode(args.encode()).decode()
        await _bot_reply(message,f"🔐 **Base64 Encode:**\n`{result}`")

# ─── HASH ─────────────────────────────────────────────────────────────────────
@app.on_message(cmd("hash"))
async def hash_handler(client, message):
    import hashlib
    text=get_args(message).strip()
    if not text: return await _bot_reply(message,"Usage: `/hash <text>`")
    md5=hashlib.md5(text.encode()).hexdigest()
    sha1=hashlib.sha1(text.encode()).hexdigest()
    sha256=hashlib.sha256(text.encode()).hexdigest()
    sha512=hashlib.sha512(text.encode()).hexdigest()
    await _bot_reply(message,
        f"#️⃣ **Hash Generator**\n\n"
        f"Input  : `{esc(text[:50])}`\n\n"
        f"MD5    : `{md5}`\n"
        f"SHA1   : `{sha1}`\n"
        f"SHA256 : `{sha256}`\n"
        f"SHA512 : `{sha512[:64]}...`")

# ─── UUID ─────────────────────────────────────────────────────────────────────
@app.on_message(cmd("uuid"))
async def uuid_handler(client, message):
    import uuid
    args=get_args(message).strip()
    n=min(int(args),10) if args.isdigit() else 1
    uuids=[f"`{uuid.uuid4()}`" for _ in range(n)]
    await _bot_reply(message,f"🔑 **UUID v4:**\n\n"+"\n".join(uuids))

# ─── FAKER / FAKE IDENTITY ────────────────────────────────────────────────────
import random as _rnd, string as _str

_FAKER_DATA = {
    "id": {
        "flag":"🇮🇩","label":"Indonesia",
        "male":["Andi","Budi","Dani","Eko","Fajar","Gilang","Hendra","Ivan","Joko","Kevin","Luki","Mario","Nanda","Oscar","Reza","Tono","Umar","Wahyu","Yudi","Zaki"],
        "female":["Ayu","Citra","Dewi","Fitri","Gita","Hana","Indah","Kiki","Lina","Maya","Nisa","Putri","Rina","Sari","Tari","Ulfa","Vina","Wulan","Yuni","Zahra"],
        "last":["Santoso","Wijaya","Kusuma","Pratama","Rahayu","Wibowo","Hidayat","Nugroho","Saputra","Setiawan","Hartono","Gunawan","Susanto","Purnama","Adiputra"],
        "cities":["Jakarta","Surabaya","Bandung","Medan","Semarang","Makassar","Palembang","Tangerang","Depok","Bekasi","Yogyakarta","Solo","Malang","Denpasar"],
        "streets":["Jl. Merdeka","Jl. Sudirman","Jl. Gatot Subroto","Jl. Diponegoro","Jl. Ahmad Yani","Jl. Pemuda","Jl. Veteran","Jl. Pahlawan","Jl. Imam Bonjol"],
        "addr": lambda r,city: f"{r.choice(['Jl. Merdeka','Jl. Sudirman','Jl. Gatot Subroto','Jl. Diponegoro','Jl. Ahmad Yani','Jl. Pemuda','Jl. Veteran'])} No.{r.randint(1,200)}, {city}",
        "phone": lambda r: f"+62 8{r.randint(1,9)}{r.randint(1000,9999)}-{r.randint(1000,9999)}-{r.randint(100,999)}",
        "domains":["gmail.com","yahoo.com","outlook.com"],
    },
    "en": {
        "flag":"🇺🇸","label":"United States",
        "male":["James","John","Robert","Michael","William","David","Richard","Joseph","Thomas","Charles","Christopher","Daniel","Matthew","Anthony","Mark","Donald","Steven","Paul","Andrew","Joshua"],
        "female":["Mary","Patricia","Jennifer","Linda","Barbara","Elizabeth","Susan","Jessica","Sarah","Karen","Lisa","Nancy","Betty","Margaret","Sandra","Ashley","Dorothy","Kimberly","Emily","Donna"],
        "last":["Smith","Johnson","Williams","Brown","Jones","Garcia","Miller","Davis","Wilson","Martinez","Anderson","Taylor","Thomas","Moore","Jackson","White","Harris","Martin","Thompson","Lee"],
        "cities":["New York","Los Angeles","Chicago","Houston","Phoenix","Philadelphia","San Antonio","San Diego","Dallas","San Jose","Austin","Jacksonville","Fort Worth","Columbus","Charlotte"],
        "addr": lambda r,city: f"{r.randint(1,9999)} {r.choice(['Oak','Maple','Cedar','Pine','Elm','Washington','Lincoln','Park','Lake','Hill'])} {r.choice(['St','Ave','Blvd','Dr','Ln','Rd'])}, {city}",
        "phone": lambda r: f"+1 ({r.randint(200,999)}) {r.randint(200,999)}-{r.randint(1000,9999)}",
        "domains":["gmail.com","yahoo.com","outlook.com","hotmail.com","icloud.com"],
    },
    "uk": {
        "flag":"🇬🇧","label":"United Kingdom",
        "male":["Oliver","Jack","Harry","George","Noah","Charlie","Jacob","Alfie","Freddie","Oscar","James","William","Henry","Ethan","Lucas","Mason","Logan","Liam","Archie","Leo"],
        "female":["Olivia","Amelia","Isla","Ava","Emily","Sophia","Grace","Lily","Freya","Mia","Poppy","Isabella","Sophie","Evie","Rosie","Ruby","Ella","Scarlett","Layla","Charlotte"],
        "last":["Smith","Jones","Williams","Taylor","Brown","Davies","Evans","Wilson","Thomas","Roberts","Johnson","Lewis","Walker","Robinson","Wood","Thompson","White","Watson","Jackson","Harris"],
        "cities":["London","Manchester","Birmingham","Leeds","Glasgow","Liverpool","Newcastle","Sheffield","Bristol","Edinburgh","Cardiff","Leicester","Coventry","Nottingham","Bradford"],
        "addr": lambda r,city: f"{r.randint(1,200)} {r.choice(['High','Church','Park','Victoria','King','Queen','Station','London','Mill','Green'])} {r.choice(['Street','Road','Avenue','Lane','Close','Way'])}, {city}",
        "phone": lambda r: f"+44 07{r.randint(100,999)} {r.randint(100,999)} {r.randint(1000,9999)}",
        "domains":["gmail.com","yahoo.co.uk","hotmail.co.uk","outlook.com"],
    },
    "jp": {
        "flag":"🇯🇵","label":"Japan",
        "male":["Hiroshi","Kenji","Takashi","Yuki","Satoshi","Daisuke","Kazuki","Ryota","Shota","Naoki","Haruto","Sota","Yuto","Hayate","Ren","Kaito","Sora","Riku","Yuma","Takumi"],
        "female":["Yuki","Sakura","Hana","Aoi","Yui","Miku","Rin","Akane","Nana","Miho","Haruka","Yuna","Saki","Aya","Nozomi","Kana","Misaki","Riko","Mei","Koharu"],
        "last":["Sato","Suzuki","Tanaka","Watanabe","Ito","Yamamoto","Nakamura","Kobayashi","Kato","Yoshida","Yamada","Sasaki","Yamaguchi","Matsumoto","Inoue","Kimura","Hayashi","Shimizu","Yamazaki","Mori"],
        "cities":["Tokyo","Osaka","Yokohama","Nagoya","Sapporo","Fukuoka","Kobe","Kyoto","Kawasaki","Saitama","Hiroshima","Sendai","Chiba","Kitakyushu","Sakai"],
        "addr": lambda r,city: f"{r.randint(1,9)}-{r.randint(1,20)}-{r.randint(1,50)} {r.choice(['Namba','Shinjuku','Shibuya','Ginza','Akihabara','Roppongi','Harajuku','Asakusa'])}, {city}",
        "phone": lambda r: f"+81 0{r.randint(70,90)}-{r.randint(1000,9999)}-{r.randint(1000,9999)}",
        "domains":["gmail.com","yahoo.co.jp","outlook.jp","docomo.ne.jp"],
    },
    "kr": {
        "flag":"🇰🇷","label":"Korea",
        "male":["Minjun","Seojun","Doojin","Jihoon","Jaemin","Hyunwoo","Sangwon","Taehyun","Youngho","Seungwoo","Junho","Donghyun","Jaehyun","Minseok","Woojin"],
        "female":["Jiyeon","Somin","Hyeri","Chaeyeon","Nayeon","Jisoo","Jennie","Irene","Wendy","Tzuyu","Mina","Dahyun","Chaeyoung","Sana","Momo"],
        "last":["Kim","Lee","Park","Choi","Jung","Kang","Cho","Yoon","Jang","Lim","Han","Oh","Seo","Shin","Kwon","Hwang","Ahn","Song","Hong","Yoo"],
        "cities":["Seoul","Busan","Incheon","Daegu","Daejeon","Gwangju","Suwon","Ulsan","Goyang","Seongnam","Bucheon","Cheongju","Jeonju","Ansan","Anyang"],
        "addr": lambda r,city: f"{city} {r.choice(['Gangnam','Mapo','Jongno','Seodaemun','Dongdaemun','Yongsan','Nowon','Dobong'])}-gu {r.randint(1,500)}-{r.randint(1,100)}",
        "phone": lambda r: f"+82 010-{r.randint(1000,9999)}-{r.randint(1000,9999)}",
        "domains":["gmail.com","naver.com","kakao.com","daum.net"],
    },
    "my": {
        "flag":"🇲🇾","label":"Malaysia",
        "male":["Ahmad","Muhammad","Aziz","Hafiz","Farid","Azlan","Razif","Syafiq","Haziq","Irfan","Amirul","Izzat","Zafran","Faris","Aqil"],
        "female":["Nurul","Siti","Nur","Aisyah","Farah","Nadia","Syafiqa","Zara","Amirah","Hanis","Dalila","Farhana","Qistina","Nadhira","Izzati"],
        "last":["Abdullah","Rahman","Ibrahim","Hassan","Ali","Osman","Ismail","Yusof","Hamid","Bakar","Razak","Karim","Aziz","Mansor","Kassim"],
        "cities":["Kuala Lumpur","Petaling Jaya","Shah Alam","Johor Bahru","Penang","Ipoh","Subang Jaya","Klang","Ampang","Cheras","Seremban","Kota Kinabalu","Kuching","Melaka"],
        "addr": lambda r,city: f"No.{r.randint(1,200)}, Jalan {r.choice(['Ampang','Bukit Bintang','Chow Kit','Damansara','Duta','Gombak','Imbi','Jelatek','Kinabalu'])}, {city}",
        "phone": lambda r: f"+60 0{r.randint(10,19)}-{r.randint(100,999)} {r.randint(1000,9999)}",
        "domains":["gmail.com","yahoo.com","hotmail.com","outlook.com"],
    },
    "sg": {
        "flag":"🇸🇬","label":"Singapore",
        "male":["Wei Ming","Jun Jie","Kai Xiang","Zhi Wei","Yong Xiang","Bing Hao","Jun Wei","Kai Xin","Yi Hao","Zhen Hao","Arjun","Rajan","Kumar","Raj","Pradeep"],
        "female":["Xiu Ying","Mei Ling","Hui Ling","Jia Hui","Xin Yi","Li Ting","Shu Hui","Ying Ying","Jia Ying","Xin Hui","Priya","Divya","Deepa","Nisha","Anitha"],
        "last":["Tan","Lim","Lee","Ng","Wong","Chan","Goh","Chua","Ong","Koh","Teo","Sim","Low","Chew","Yeo"],
        "cities":["Singapore"],
        "addr": lambda r,city: f"Blk {r.randint(1,999)}, {r.choice(['Ang Mo Kio','Bedok','Bishan','Bukit Merah','Clementi','Geylang','Jurong','Kallang','Tampines','Woodlands','Yishun','Serangoon'])} Ave {r.randint(1,12)}, #{r.randint(1,25):02d}-{r.randint(1,300):03d}",
        "phone": lambda r: f"+65 {r.randint(6,9)}{r.randint(1000000,9999999)}",
        "domains":["gmail.com","yahoo.com.sg","hotmail.com","outlook.sg"],
    },
    "de": {
        "flag":"🇩🇪","label":"Germany",
        "male":["Lukas","Felix","Jonas","Leon","Maximilian","Paul","Tim","Jan","Niklas","Florian","Tobias","Simon","Philipp","Alexander","Sebastian","Christian","Andreas","Daniel","Stefan","Michael"],
        "female":["Emma","Mia","Hannah","Lea","Lena","Anna","Leonie","Laura","Sara","Lara","Julia","Katharina","Marie","Sophie","Lisa","Maria","Karin","Sabine","Andrea","Claudia"],
        "last":["Müller","Schmidt","Schneider","Fischer","Weber","Meyer","Wagner","Becker","Schulz","Hoffmann","Schäfer","Koch","Bauer","Richter","Klein","Wolf","Schröder","Neumann","Schwarz","Zimmermann"],
        "cities":["Berlin","Hamburg","München","Köln","Frankfurt","Stuttgart","Düsseldorf","Leipzig","Dortmund","Essen","Bremen","Dresden","Hannover","Nürnberg","Duisburg"],
        "addr": lambda r,city: f"{r.choice(['Hauptstraße','Bahnhofstraße','Schulstraße','Gartenstraße','Dorfstraße','Bergstraße','Kirchstraße','Waldstraße','Ringstraße','Lindenstraße'])} {r.randint(1,200)}, {r.randint(10000,99999)} {city}",
        "phone": lambda r: f"+49 0{r.randint(30,999)} {r.randint(100,9999)} {r.randint(1000,9999)}",
        "domains":["gmail.com","gmx.de","web.de","t-online.de","outlook.de"],
    },
    "fr": {
        "flag":"🇫🇷","label":"France",
        "male":["Lucas","Nathan","Tom","Hugo","Théo","Mathis","Maxime","Antoine","Baptiste","Alexis","Pierre","Thomas","Nicolas","Julien","Guillaume","Romain","Xavier","Clément","Alexandre","Vincent"],
        "female":["Emma","Léa","Manon","Camille","Chloé","Inès","Jade","Lucie","Clara","Anaïs","Juliette","Mathilde","Océane","Pauline","Julie","Marine","Alice","Sarah","Laura","Charlotte"],
        "last":["Martin","Bernard","Dubois","Thomas","Robert","Richard","Petit","Durand","Leroy","Moreau","Simon","Laurent","Lefebvre","Michel","Garcia","David","Bertrand","Roux","Vincent","Fournier"],
        "cities":["Paris","Marseille","Lyon","Toulouse","Nice","Nantes","Strasbourg","Montpellier","Bordeaux","Lille","Rennes","Reims","Le Havre","Saint-Étienne","Toulon"],
        "addr": lambda r,city: f"{r.randint(1,200)} {r.choice(['Rue de la Paix','Avenue Victor Hugo','Boulevard Haussmann','Rue du Faubourg','Avenue de la République','Rue Saint-Honoré','Boulevard Voltaire','Rue de Rivoli'])}, {city}",
        "phone": lambda r: f"+33 0{r.randint(1,9)} {r.randint(10,99)} {r.randint(10,99)} {r.randint(10,99)} {r.randint(10,99)}",
        "domains":["gmail.com","orange.fr","free.fr","laposte.net","outlook.fr"],
    },
    "ru": {
        "flag":"🇷🇺","label":"Russia",
        "male":["Aleksandr","Dmitry","Maxim","Sergey","Andrey","Alexey","Ivan","Mikhail","Nikita","Pavel","Roman","Artem","Kirill","Vladislav","Denis","Evgeny","Anton","Ilya","Oleg","Vitaly"],
        "female":["Anastasia","Maria","Anna","Olga","Elena","Natalia","Ekaterina","Tatiana","Irina","Oksana","Yulia","Viktoria","Daria","Polina","Alina","Ksenia","Svetlana","Vera","Ludmila","Galina"],
        "last":["Ivanov","Petrov","Sidorov","Smirnov","Kuznetsov","Popov","Sokolov","Lebedev","Kozlov","Novikov","Morozov","Volkov","Alekseev","Fedorov","Orlov","Makarov","Nikitin","Zaitsev","Pavlov","Gusev"],
        "cities":["Moscow","Saint Petersburg","Novosibirsk","Yekaterinburg","Kazan","Nizhny Novgorod","Chelyabinsk","Samara","Omsk","Rostov-on-Don","Ufa","Krasnoyarsk","Voronezh","Perm","Volgograd"],
        "addr": lambda r,city: f"{city}, ул. {r.choice(['Ленина','Советская','Мира','Центральная','Школьная','Садовая','Лесная','Набережная','Молодёжная','Парковая'])}, д.{r.randint(1,200)}, кв.{r.randint(1,100)}",
        "phone": lambda r: f"+7 ({r.randint(900,999)}) {r.randint(100,999)}-{r.randint(10,99)}-{r.randint(10,99)}",
        "domains":["gmail.com","mail.ru","yandex.ru","rambler.ru","outlook.com"],
    },
    "br": {
        "flag":"🇧🇷","label":"Brazil",
        "male":["Gabriel","Lucas","Mateus","Pedro","Rafael","Guilherme","João","Felipe","Bruno","Gustavo","Eduardo","Diego","Rodrigo","Thiago","Leandro","Marcelo","Fábio","Renato","Caio","Vinicius"],
        "female":["Ana","Maria","Juliana","Amanda","Fernanda","Camila","Leticia","Mariana","Beatriz","Rafaela","Gabriela","Larissa","Natalia","Priscila","Vanessa","Isabela","Carolina","Aline","Luciana","Patricia"],
        "last":["Silva","Santos","Oliveira","Souza","Rodrigues","Ferreira","Alves","Pereira","Lima","Gomes","Costa","Ribeiro","Martins","Carvalho","Almeida","Lopes","Sousa","Fernandes","Vieira","Barbosa"],
        "cities":["São Paulo","Rio de Janeiro","Brasília","Salvador","Fortaleza","Belo Horizonte","Manaus","Curitiba","Recife","Porto Alegre","Belém","Goiânia","Guarulhos","Campinas","São Luís"],
        "addr": lambda r,city: f"Rua {r.choice(['das Flores','do Comercio','da Liberdade','Presidente Vargas','Tiradentes','Sete de Setembro','Independência','Santos Dumont','Getúlio Vargas','Dom Pedro'])} {r.randint(1,2000)}, {city}",
        "phone": lambda r: f"+55 ({r.randint(11,99)}) 9{r.randint(1000,9999)}-{r.randint(1000,9999)}",
        "domains":["gmail.com","hotmail.com","outlook.com","yahoo.com.br","uol.com.br"],
    },
    "ph": {
        "flag":"🇵🇭","label":"Philippines",
        "male":["Juan","Jose","Miguel","Angelo","Christian","Mark","John","Patrick","Carlo","Rafael","Andrei","Paulo","Francis","Jerome","Anton","Victor","Gabriel","Daniel","Matthew","Ryan"],
        "female":["Maria","Ana","Rosa","Luz","Angela","Christine","Patricia","Michelle","Stephanie","Jennifer","Karen","Kristine","Maricel","Rosario","Lorna","Maribel","Rowena","Melanie","Josephine","Cristina"],
        "last":["Santos","Reyes","Cruz","Bautista","Ocampo","Garcia","Mendoza","Torres","Tan","Dela Cruz","Ramos","Aquino","Villanueva","Gonzales","Castro","Flores","Morales","Hernandez","Pascual","Gutierrez"],
        "cities":["Manila","Quezon City","Davao","Cebu","Zamboanga","Antipolo","Pasig","Taguig","Valenzuela","Cagayan de Oro","Parañaque","Las Piñas","Makati","Pasay","Caloocan"],
        "addr": lambda r,city: f"{r.randint(1,999)} {r.choice(['Rizal','Mabini','Bonifacio','Quezon','Marcos Highway','Commonwealth','EDSA','Shaw Blvd','Aurora Blvd','Ortigas'])} St, {city}",
        "phone": lambda r: f"+63 09{r.randint(10,99)} {r.randint(100,999)} {r.randint(1000,9999)}",
        "domains":["gmail.com","yahoo.com","outlook.com","hotmail.com"],
    },
}

_FAKER_REGIONS = list(_FAKER_DATA.keys())

def _gen_fake(region):
    import random as r, string as s
    d = _FAKER_DATA.get(region)
    if not d: return None
    gender = r.choice(["Male","Female"])
    first = r.choice(d["male"] if gender=="Male" else d["female"])
    last = r.choice(d["last"])
    name = f"{first} {last}" if region not in ("jp","kr") else f"{last} {first}"
    day = r.randint(1,28); month = r.randint(1,12); year = r.randint(1980,2002)
    dob = f"{day:02d}/{month:02d}/{year}"
    city = r.choice(d["cities"])
    addr = d["addr"](r, city)
    phone = d["phone"](r)
    fn_slug = first.lower().replace(" ","").replace("-","")
    ln_slug = last.lower().replace(" ","").replace("-","")
    email = f"{fn_slug}.{ln_slug}{year%100}@{r.choice(d['domains'])}"
    uname = f"{fn_slug}_{ln_slug}{r.randint(10,99)}"
    pwd = "".join(r.choices(s.ascii_letters+s.digits+"!@#$%", k=10))
    return {"flag":d["flag"],"label":d["label"],"name":name,"gender":gender,
            "dob":dob,"city":city,"addr":addr,"phone":phone,"email":email,
            "username":uname,"password":pwd}

def _fmt_fake(data):
    return (
        f"**👤 Fake Identity — {data['flag']} {data['label']}**\n\n"
        f"Name     : `{data['name']}`\n"
        f"Gender   : `{data['gender']}`\n"
        f"DOB      : `{data['dob']}`\n"
        f"City     : `{data['city']}`\n"
        f"Address  : `{data['addr']}`\n"
        f"Phone    : `{data['phone']}`\n"
        f"Email    : `{data['email']}`\n"
        f"Username : `{data['username']}`\n"
        f"Password : `{data['password']}`"
    )

@app.on_message(cmd("faker","fakeid","identity"))
async def faker_handler(client, message):
    arg = get_args(message).strip().lower()

    if arg == "list":
        lines = "\n".join(f"`/faker {k}` — {v['flag']} {v['label']}" for k,v in _FAKER_DATA.items())
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"{v['flag']} {v['label']}", callback_data=f"faker_{k}")]
            for k,v in _FAKER_DATA.items()
        ])
        return await message.reply(f"🌍 **Faker — Region List**\n\n{lines}", reply_markup=kb)

    if arg and arg in _FAKER_DATA:
        data = _gen_fake(arg)
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔄 Generate Ulang", callback_data=f"faker_{arg}"),
            InlineKeyboardButton("🌍 Region Lain", callback_data="faker_list"),
        ]])
        return await message.reply(_fmt_fake(data), reply_markup=kb)

    if arg and arg not in _FAKER_DATA:
        return await message.reply(f"❌ Region `{arg}` tidak ditemukan.\nKetik `/faker list` untuk lihat semua.")

    # Default: generate ID + EN
    id_data = _gen_fake("id")
    en_data = _gen_fake("en")
    text = _fmt_fake(id_data) + "\n\n" + _fmt_fake(en_data)
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("🔄 Generate Ulang", callback_data="faker_default"),
        InlineKeyboardButton("🌍 Region Lain", callback_data="faker_list"),
    ]])
    await message.reply(text, reply_markup=kb)

# ─── EXIF ─────────────────────────────────────────────────────────────────────
@app.on_message(cmd("exif"))
async def exif_handler(client, message):
    photo=message.reply_to_message.photo if message.reply_to_message else message.photo
    if not photo: return await _bot_reply(message,"Reply ke foto untuk extract EXIF!")
    m=await message.reply("🔍 Extracting EXIF...")
    try:
        import struct
        path=await client.download_media(message.reply_to_message or message,in_memory=False)
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS
            img=Image.open(path)
            exif_data=img._getexif()
            if not exif_data:
                await m.edit("📷 Tidak ada data EXIF di foto ini.")
            else:
                lines=[]
                for tag_id,val in exif_data.items():
                    tag=TAGS.get(tag_id,tag_id)
                    if isinstance(val,bytes): continue
                    lines.append(f"`{tag}`: {str(val)[:80]}")
                await m.edit("📷 **EXIF Data:**\n\n"+"\n".join(lines[:20]))
        except ImportError:
            await m.edit("❌ PIL tidak terinstall. Install: `pip install Pillow`")
        import os; os.remove(path)
    except Exception as e:
        await m.edit(f"❌ Error: `{e}`")

# ─── URL INFO ─────────────────────────────────────────────────────────────────
@app.on_message(cmd("urlinfo","urlcheck","checkurl"))
async def urlinfo_handler(client, message):
    url=get_args(message).strip()
    if not url: return await _bot_reply(message,"Usage: `/urlinfo <url>`")
    if not url.startswith("http"): url="https://"+url
    m=await message.reply("🔍 Checking URL...")
    try:
        import urllib.request as ur, urllib.error
        req=ur.Request(url,headers={"User-Agent":"Mozilla/5.0"},method="HEAD")
        try:
            with ur.urlopen(req,timeout=10) as r:
                status=r.status; final=r.url
                server=r.headers.get("Server","?")
                ct=r.headers.get("Content-Type","?")
                powered=r.headers.get("X-Powered-By","?")
        except urllib.error.HTTPError as e:
            status=e.code; final=url; server="?"; ct="?"; powered="?"
        safe="✅ OK" if status<400 else "⚠️ Error"
        redirect="✅ Ya" if final!=url else "❌ Tidak"
        await m.edit(
            f"🌐 **URL Info**\n\n"
            f"URL     : `{url[:60]}`\n"
            f"Final   : `{final[:60]}`\n"
            f"Status  : `{status}` {safe}\n"
            f"Redirect: {redirect}\n"
            f"Server  : `{server}`\n"
            f"Type    : `{ct[:40]}`\n"
            f"Powered : `{powered}`")
    except Exception as e:
        await m.edit(f"❌ Error: `{e}`")

# ─── PORT CHECK ───────────────────────────────────────────────────────────────
@app.on_message(cmd("port","portcheck"))
async def port_handler(client, message):
    import socket
    args=get_args(message).strip().split()
    if len(args)<2: return await _bot_reply(message,"Usage: `/port <host> <port>`")
    host=args[0]; port_str=args[1]
    if not port_str.isdigit(): return await _bot_reply(message,"Port harus angka!")
    port=int(port_str)
    m=await message.reply(f"🔍 Checking `{host}:{port}`...")
    try:
        sock=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
        sock.settimeout(5)
        result=sock.connect_ex((host,port))
        sock.close()
        if result==0: await m.edit(f"✅ `{host}:{port}` — **OPEN**")
        else: await m.edit(f"❌ `{host}:{port}` — **CLOSED/FILTERED**")
    except Exception as e:
        await m.edit(f"❌ Error: `{e}`")

# ─── SUBNET CALC ──────────────────────────────────────────────────────────────
@app.on_message(cmd("subnet","cidr"))
async def subnet_handler(client, message):
    import ipaddress
    arg=get_args(message).strip()
    if not arg: return await _bot_reply(message,"Usage: `/subnet <IP/CIDR>`\nContoh: `/subnet 192.168.1.0/24`")
    try:
        net=ipaddress.ip_network(arg,strict=False)
        hosts=list(net.hosts())
        first=str(hosts[0]) if hosts else str(net.network_address)
        last=str(hosts[-1]) if hosts else str(net.broadcast_address)
        await _bot_reply(message,
            f"🌐 **Subnet Calculator**\n\n"
            f"Network   : `{net.network_address}`\n"
            f"Broadcast : `{net.broadcast_address}`\n"
            f"Netmask   : `{net.netmask}`\n"
            f"Wildcard  : `{net.hostmask}`\n"
            f"First IP  : `{first}`\n"
            f"Last IP   : `{last}`\n"
            f"Hosts     : `{net.num_addresses-2:,}`\n"
            f"CIDR      : `/{net.prefixlen}`\n"
            f"Version   : `IPv{net.version}`")
    except Exception as e:
        await _bot_reply(message,f"❌ Error: `{e}`")

# ─── ASN LOOKUP ───────────────────────────────────────────────────────────────
@app.on_message(cmd("asn"))
async def asn_handler(client, message):
    import urllib.request as ur, json as js
    arg=get_args(message).strip()
    if not arg: return await _bot_reply(message,"Usage: `/asn <IP atau ASN>`\nContoh: `/asn 8.8.8.8` atau `/asn AS15169`")
    m=await message.reply("🔍 Looking up ASN...")
    try:
        target=arg.upper().replace("AS","") if arg.upper().startswith("AS") else arg
        with ur.urlopen(f"https://ipinfo.io/{target}/json",timeout=10) as r:
            d=js.loads(r.read())
        lines=[f"🌐 **ASN / IP Info**\n"]
        for k,v in d.items():
            if k in ("readme","loc"): continue
            lines.append(f"`{k}`: `{str(v)[:80]}`")
        await m.edit("\n".join(lines))
    except Exception as e:
        await m.edit(f"❌ Error: `{e}`")

# ─── TEMPMAIL ─────────────────────────────────────────────────────────────────
@app.on_message(cmd("tempmail","tmpmail"))
async def tempmail_handler(client, message):
    import urllib.request as ur, json as js, random as rnd, string
    m=await message.reply("📧 Generating temp email...")
    try:
        # get domains
        with ur.urlopen("https://api.mail.tm/domains?page=1",timeout=10) as r:
            d=js.loads(r.read())
        domain=d["hydra:member"][0]["domain"]
        user="".join(rnd.choices(string.ascii_lowercase+string.digits,k=10))
        pwd="".join(rnd.choices(string.ascii_letters+string.digits,k=12))
        email=f"{user}@{domain}"
        # create account
        payload=js.dumps({"address":email,"password":pwd}).encode()
        req=ur.Request("https://api.mail.tm/accounts",data=payload,
                       headers={"Content-Type":"application/json"})
        with ur.urlopen(req,timeout=10) as r: acc=js.loads(r.read())
        await m.edit(
            f"📧 **Temp Email**\n\n"
            f"Email    : `{email}`\n"
            f"Password : `{pwd}`\n\n"
            f"Cek inbox: https://mail.tm\n"
            f"⚠️ _Simpan password untuk login!_")
    except Exception as e:
        await m.edit(f"❌ Error: `{e}`")

# ─── FUN ───────────────────────────────────────────────────────────────────
@app.on_message(cmd("hack"))
async def hack_handler(client, message):
    target=get_args(message)
    if not target and message.reply_to_message and message.reply_to_message.from_user:
        target=message.reply_to_message.from_user.first_name
    target=target or "target"
    frames=[
        f"```\n🖥️ ERLANDI HACKING SYSTEM v4.2\n{'━'*30}\nTarget   : {target}\nStatus   : Initializing...\nProgress : [░░░░░░░░░░] 0%\n```",
        f"```\n🖥️ ERLANDI HACKING SYSTEM v4.2\n{'━'*30}\nTarget   : {target}\nStatus   : Scanning ports...\nPort 22  : OPEN ✓\nPort 80  : OPEN ✓\nPort 443 : OPEN ✓\nProgress : [██░░░░░░░░] 15%\n```",
        f"```\n🖥️ ERLANDI HACKING SYSTEM v4.2\n{'━'*30}\nTarget   : {target}\nStatus   : Bypassing firewall...\nLayer 1  : BYPASSED ✓\nLayer 2  : BYPASSED ✓\nLayer 3  : BYPASSING...\nProgress : [███░░░░░░░] 30%\n```",
        f"```\n🖥️ ERLANDI HACKING SYSTEM v4.2\n{'━'*30}\nTarget   : {target}\nStatus   : Injecting payload...\nFirewall : BYPASSED ✓\nPayload  : INJECTING...\n> exec shellcode_x64.bin\n> root access pending...\nProgress : [████░░░░░░] 45%\n```",
        f"```\n🖥️ ERLANDI HACKING SYSTEM v4.2\n{'━'*30}\nTarget   : {target}\nStatus   : Escalating privileges...\nFirewall : BYPASSED ✓\nPayload  : INJECTED ✓\nPrivilege: ESCALATING...\n> sudo su -\n> access granted!\nProgress : [██████░░░░] 60%\n```",
        f"```\n🖥️ ERLANDI HACKING SYSTEM v4.2\n{'━'*30}\nTarget   : {target}\nStatus   : Cracking encryption...\nFirewall : BYPASSED ✓\nPayload  : INJECTED ✓\nPrivilege: ROOT ✓\nEncrypt  : CRACKING [AES-256]...\nProgress : [███████░░░] 75%\n```",
        f"```\n🖥️ ERLANDI HACKING SYSTEM v4.2\n{'━'*30}\nTarget   : {target}\nStatus   : Extracting data...\nFirewall : BYPASSED ✓\nPayload  : INJECTED ✓\nPrivilege: ROOT ✓\nEncrypt  : CRACKED ✓\nData     : EXTRACTING...\n> /etc/passwd ... COPIED\n> /home/data  ... COPIED\nProgress : [█████████░] 90%\n```",
        f"```\n✅ HACK COMPLETE!\n{'━'*30}\nTarget   : {target}\nFirewall : BYPASSED ✓\nPayload  : INJECTED ✓\nPrivilege: ROOT ✓\nEncrypt  : CRACKED ✓\nData     : EXTRACTED ✓\nCovering : TRACKS CLEARED ✓\n{'━'*30}\nStatus   : SUCCESS [100%]\n```",
    ]
    msg=await _bot_reply(message, frames[0])
    for frame in frames[1:]:
        await asyncio.sleep(2)
        try: await msg.edit_text(frame)
        except: pass

@app.on_message(cmd("slap"))
async def slap_handler(client, message):
    if not message.reply_to_message: return await _bot_reply(message, f"Reply ke user yang mau di-slap bro!")
    import random
    slapper=message.from_user.first_name; slapped=message.reply_to_message.from_user.first_name
    actions=[
        f"👋 **{esc(slapper)}** menampar **{esc(slapped)}** pake sandal jepit!",
        f"🐟 **{esc(slapper)}** memukul **{esc(slapped)}** pake ikan asin!",
        f"💥 **{esc(slapper)}** menghantam **{esc(slapped)}** pake bantal!",
        f"🍳 **{esc(slapper)}** menghajar **{esc(slapped)}** pake wajan!",
        f"📚 **{esc(slapper)}** memukul **{esc(slapped)}** pake buku tebal!",
    ]
    await _bot_reply(message, random.choice(actions))

@app.on_message(cmd("ship"))
async def ship_handler(client, message):
    import random
    user1=message.from_user.first_name
    user2=message.reply_to_message.from_user.first_name if message.reply_to_message else "Random User"
    persen=random.randint(0,100); bar="❤️"*(persen//10)+"🖤"*(10-persen//10)
    emoji="💑 Jodoh banget!" if persen>=80 else "😍 Lumayan cocok!" if persen>=60 else "😊 Ada harapan!" if persen>=40 else "😅 Kurang cocok" if persen>=20 else "💔 Jauh banget"
    await _bot_reply(message, f"💕 **Ship Meter**\n\n**{esc(user1)}** + **{esc(user2)}**\n\n{bar}\n\n**{persen}%** — {emoji}")

@app.on_message(cmd("rate"))
async def rate_handler(client, message):
    import random
    name=(message.reply_to_message.from_user.first_name if message.reply_to_message else message.from_user.first_name)
    rate=random.randint(0,100)
    emoji="🌟 Sempurna!" if rate>=90 else "😎 Keren!" if rate>=70 else "👍 Lumayan" if rate>=50 else "😐 Biasa aja" if rate>=30 else "💀 Wkwk kasian"
    await _bot_reply(message, f"⭐ **Rating {esc(name)}**: **{rate}/100** — {emoji}")

@app.on_message(cmd("iq"))
async def iq_handler(client, message):
    import random
    name=(message.reply_to_message.from_user.first_name if message.reply_to_message else message.from_user.first_name)
    iq=random.randint(1,200)
    emoji="🧠 Jenius! Einstein mah lewat" if iq>=160 else "😎 Di atas rata-rata" if iq>=130 else "👍 Normal aja" if iq>=100 else "😅 Hmm..." if iq>=70 else "💀 Wkwkwk maaf ya"
    await _bot_reply(message, f"🧠 **IQ {esc(name)}**: **{iq}** — {emoji}")


@app.on_message(cmd("truth"))
async def truth_handler(client, message):
    import random
    truths=["Siapa orang yang paling kamu suka di grup ini? 👀","Pernah bohong ke orang tua? Tentang apa?","Apa hal paling memalukan yang pernah kamu lakukan?","Kalau bisa jadi orang lain 1 hari, mau jadi siapa?","Pernah stalking mantan? Kapan terakhir?","Apa kebiasaan buruk yang belum banyak orang tahu?","Siapa yang pernah kamu ghosting? Kenapa?","Apa hal yang paling kamu sesali dalam hidup?"]
    await _bot_reply(message, f"🎯 **Truth:**\n\n_{random.choice(truths)}_")

@app.on_message(cmd("dare"))
async def dare_handler(client, message):
    import random
    dares=["Kirim foto selfie sekarang juga! 📸","Ketik 'Aku minta maaf' ke kontak pertama di HP kamu!","Ganti nama jadi 'Maling Sendal' selama 1 jam!","Kirim voice note nyanyi lagu yang lagi ngetren!","Screenshot recent apps kamu dan kirim di sini!","Tulis status WA yang memalukan selama 10 menit!","Kirim pesan 'I Love You' ke orang terakhir yang chat kamu!","Lakukan push-up 10x dan rekam videonya!"]
    await _bot_reply(message, f"🎲 **Dare:**\n\n_{random.choice(dares)}_")

# ─── DADU / DICE ROLL ─────────────────────────────────────────────────────────
DICE_EMOJI = {1:"⚀",2:"⚁",3:"⚂",4:"⚃",5:"⚄",6:"⚅"}

@app.on_message(cmd("dadu","dice","roll","lempar"))
async def dadu_handler(client, message):
    import random
    args = get_args(message).strip()

    # default: 1d6
    count, sides, modifier = 1, 6, 0

    if not args:
        # Tanpa argumen → animated dice bawaan Telegram
        return await client.send_dice(message.chat.id, emoji="🎲",
            reply_to_message_id=message.id)

    # Parse format: NdM+X, dM+X, N M, atau angka polos
    m = re.match(r'^(\d*)[dD](\d+)([+-]\d+)?$', args)
    if m:
        count = int(m.group(1)) if m.group(1) else 1
        sides = int(m.group(2))
        if m.group(3): modifier = int(m.group(3))
    elif re.match(r'^\d+\s+\d+$', args):
        parts = args.split()
        count = int(parts[0])
        sides = int(parts[1])
    elif args.isdigit():
        count = 1
        sides = int(args)
    else:
        return await _bot_reply(message, "🎲 **Dadu Roll**\n\n"
            "`/dadu` — Animasi dadu 6-sisi (bawaan Telegram)\n"
            "`/dadu <N>` — 1dN (misal `/dadu 20`)\n"
            "`/dadu XdY` — X dadu sisi Y (`/dadu 2d6`)\n"
            "`/dadu XdY+Z` — Plus modifier (`/dadu 2d6+3`)\n"
            "`/dadu X Y` — Spasi juga bisa (`/dadu 3 8`)\n\n"
            "🎯 Bisa buat D&D, RPG, atau random aja!")

    # kalo cuma 1d6 tanpa modifier → animated dice juga
    if count == 1 and sides == 6 and modifier == 0:
        return await client.send_dice(message.chat.id, emoji="🎲",
            reply_to_message_id=message.id)

    uid = message.from_user.id if message.from_user else 0
    uname = message.from_user.first_name if message.from_user else "User"

    # batasi biar ga spam 999d999
    if count > 100: count = 100
    if sides > 10000: sides = 10000
    if sides < 2: sides = 2
    if count < 1: count = 1

    # roll manual
    rolls = [random.randint(1, sides) for _ in range(count)]
    total = sum(rolls) + modifier

    if modifier != 0:
        mod_str = f" + {modifier}" if modifier > 0 else f" - {abs(modifier)}"
        total_str = f"\n∑ Total : **{total}**"
    else:
        mod_str = ""
        total_str = f"\n∑ Total : **{total}**"

    roll_list = ", ".join(str(r) for r in rolls)

    text = (
        f"🎲 **{esc(uname)}** melempar {count}d{sides}{mod_str}!\n"
        f"🎯 Gulir : {roll_list}"
        f"{total_str}"
    )

    await _bot_reply(message, text)

@app.on_message(cmd("sticker","stik","s"))
async def sticker_menu_handler(client, message):
    args = get_args(message).strip().lower()
    reply = message.reply_to_message

    # /sticker — tampilkan menu
    if not args and not reply:
        rows = [
            [btn("😂 Lucu", callback="stk_lucu", style="success"),
             btn("🔥 Keren", callback="stk_keren", style="primary")],
            [btn("😭 Sedih", callback="stk_sedih", style="danger"),
             btn("💀 Dark", callback="stk_dark", style="danger")],
            [btn("❤️ Love", callback="stk_love", style="success"),
             btn("😤 Marah", callback="stk_marah", style="danger")],
            [btn("🎉 Hype", callback="stk_hype", style="success"),
             btn("🤔 Mikir", callback="stk_mikir", style="primary")],
            [btn("🎲 Random", callback="stk_random", style="primary")],
        ]
        return await message.reply("🎭 **Pilih kategori sticker:**", reply_markup=ikb(rows))

    # /sticker getid — reply ke sticker untuk dapat file_id
    if args == "getid" or args == "id":
        if reply and reply.sticker:
            s = reply.sticker
            info = (f"📦 **Sticker Info**\n\n"
                    f"🆔 `{s.file_id}`\n"
                    f"📁 Set: `{s.set_name or 'N/A'}`\n"
                    f"✨ Animasi: `{'Ya' if s.is_animated else 'Tidak'}`\n"
                    f"📹 Video: `{'Ya' if s.is_video else 'Tidak'}`\n"
                    f"😊 Emoji: {s.emoji or 'N/A'}")
            return await message.reply(info)
        return await _bot_reply(message, "Reply ke sticker dulu!")

    # /sticker toimg — konvert sticker ke gambar
    if args in ("toimg","img","png"):
        if reply and reply.sticker:
            wait = await _send_loading(message, "🖼 _Konversi sticker..._")
            try:
                path = await app.download_media(reply.sticker)
                await wait.delete()
                await message.reply_document(path, caption="✅ Sticker → gambar")
                import os as _os; _os.remove(path)
            except Exception as e:
                await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")
        else:
            await _bot_reply(message, "Reply ke sticker dulu!")
        return

    await _bot_reply(message, "❓ Gunakan `/sticker` untuk menu atau `/sticker getid` reply ke sticker")

# Sticker packs per kategori (file_id TGS animated stickers)
STICKER_PACKS = {
    "lucu": [
        "CAACAgIAAxkBAAEBJx5k1KKKDf3uNjW4NVLbhLHQl2YAAQADWmQ2GQABYkBHRBl2YS4E",
        "CAACAgIAAxkBAAIBMWU3AAFfzxN7pHcVSfJEbDnGULd1AAL2DwACkV2oSofOriJLRtcGMAQ",
        "CAACAgIAAxkBAAIBMmU3AAFhpAABVzqBKxM2kSJE6JoZAALYEAACb1KhS3L6GnKMTkCqMAQ",
        "CAACAgIAAxkBAAIBM2U3AAFjuJHjf_v8WHKgAAAA8gADVQACqxUAAkFLqUuvYMoHYH9yOjAE",
        "CAACAgIAAxkBAAIBNGU3AAFlp_5VEzVBQOWr0wABk2AAAV8AApYZAAJfSKFLrWMTTKCKP2IwBA",
    ],
    "keren": [
        "CAACAgIAAxkBAAEKGh9lqK8AAU5VKiLa1sBxvtFwT6A0lAAC9g8AApFdqEqHzq4iS0bXBjAE",
        "CAACAgIAAxkBAAIBOGU3AAGCmwABVW2lmMrbjkEXYuPRAAIREAACb1KhS_rPH0GkFtInMAQ",
        "CAACAgIAAxkBAAIBOWU3AAGEaFRrdR0DPRnuQu4vAAFUAAITEAACb1KhS62mJFbJK3GGMAQ",
        "CAACAgIAAxkBAAIBOmU3AAGGBxEKP0w3b4WecEoOAAGYAAIVEAACb1KhSxYFPgHGZgKUMAQ",
        "CAACAgIAAxkBAAIBO2U3AAGIqt2lSVbUGmRHvV4YAAFJAAIWEA ACb1KhS9K0SBtWUKeeMAQ",
    ],
    "sedih": [
        "CAACAgIAAxkBAAIBPGU3AAGKgMgAAVQAAccTtNaLYaZbvwACGBAA Ab1KhS5vK0gMuIJTnMAQ",
        "CAACAgIAAxkBAAIBPWU3AAGMex4RqM5rjWFmBGoRAAFvAAIZEAACb1KhS7Kmy6hMOBg2MAQ",
        "CAACAgIAAxkBAAIBPmU3AAGOpTb2NvhopE0rjoMKAAFWAAIaEAACb1KhS3e2g6vHILmAMAQ",
    ],
    "dark": [
        "CAACAgIAAxkBAAIBP2U3AAGQmGKb5J7LvtCNjXXMAAEaAAIbEAACb1KhSxCqAAHiTiqHhzAE",
        "CAACAgIAAxkBAAIBQGU3AAGSrjHqAAFHY4ZPZoBH3wABmgACHBAA Ab1KhS5OlmAoEfS0SMAQ",
        "CAACAgIAAxkBAAIBQWU3AAGUHivYAAN3Pq1KAAFJAAIZEA ACb1KhSy0wq9m4bNGsMAQ",
    ],
    "love": [
        "CAACAgIAAxkBAAIBQmU3AAGWqvgIH4ZSFL5HFi_SAAFEAAI dEAACb1KhS0ZkL0kIjCeqMAQ",
        "CAACAgIAAxkBAAIBQ2U3AAGYm4kIJiYZElstK3YKAAFEAAI eEAACb1KhS3aHKa2h29Q4MAQ",
        "CAACAgIAAxkBAAIBRGU3AAGa6OGJAAFObsgVzWXHvwABQAAIfhAAC b1KhSynJjAAAATvJYMAQ",
    ],
    "marah": [
        "CAACAgIAAxkBAAIBRWU3AAGclMSMYhEcqEIkv6jIAAE0AAIgEAACb1KhS_SIVJXSxJ4OMAQ",
        "CAACAgIAAxkBAAIBRmU3AAGe9MHzPfm9cLPAAAABLgACIRAA Ab1KhS2JYsmPHlMpjMAQ",
        "CAACAgIAAxkBAAIBR2U3AAGgvFIqBBvNLhiLXxVBAAEuAAIiEA ACb1KhS4SFT0e7lF0OMAQ",
    ],
    "hype": [
        "CAACAgIAAxkBAAIBSGU3AAGi6W0G4IhQtCQi9M5TAAEUAAI jEAACb1KhS_RdyNasK2IkMAQ",
        "CAACAgIAAxkBAAIBSWU3AAGkrDuUmkJJI9mYKbMOAAEQAAIkEA ACb1KhS-WYa3-AEgxXMAQ",
        "CAACAgIAAxkBAAIBSmU3AAGmW5bT4GRNUP3JIkCdAAEOAAIlEA ACb1KhSzeVpWJnBEzAMAQ",
    ],
    "mikir": [
        "CAACAgIAAxkBAAIBS2U3AAGoYFrHp-XrWe4gHN3oAAEMAAImEA ACb1KhS2uqcJHuPnxIMAQ",
        "CAACAgIAAxkBAAIBTGU3AAGqLr7lW2FBNP7qbL-lAAEKAAInEA ACb1KhSw7rHwKhLEi4MAQ",
        "CAACAgIAAxkBAAIBTWU3AAGs2gHPJEeKo8_ZbJAAAAEIAAIoEA ACb1KhS5Qr2dN9b7sMMAQ",
    ],
}

@app.on_callback_query(filters.regex(r"^faker_"))
async def faker_cb(client, callback):
    data = callback.data
    if data == "faker_list":
        lines = "\n".join(f"`/faker {k}` — {v['flag']} {v['label']}" for k,v in _FAKER_DATA.items())
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"{v['flag']} {v['label']}", callback_data=f"faker_{k}")]
            for k,v in _FAKER_DATA.items()
        ])
        try: await callback.message.edit_text(f"🌍 **Faker — Region List**\n\n{lines}", reply_markup=kb)
        except: await callback.answer("Buka /faker list", show_alert=False)
        return
    if data == "faker_default":
        id_d = _gen_fake("id"); en_d = _gen_fake("en")
        text = _fmt_fake(id_d) + "\n\n" + _fmt_fake(en_d)
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔄 Generate Ulang", callback_data="faker_default"),
            InlineKeyboardButton("🌍 Region Lain", callback_data="faker_list"),
        ]])
        try: await callback.message.edit_text(text, reply_markup=kb)
        except: pass
        return
    region = data[6:]
    if region in _FAKER_DATA:
        d = _gen_fake(region)
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔄 Generate Ulang", callback_data=f"faker_{region}"),
            InlineKeyboardButton("🌍 Region Lain", callback_data="faker_list"),
        ]])
        try: await callback.message.edit_text(_fmt_fake(d), reply_markup=kb)
        except: pass
    await callback.answer()

@app.on_callback_query(filters.regex(r"^stk_"))
async def sticker_cb(client, callback):
    await callback.answer()
    cat = callback.data[4:]  # stk_lucu -> lucu
    import random
    if cat == "random":
        cat = random.choice(list(STICKER_PACKS.keys()))
    pack = STICKER_PACKS.get(cat, [])
    if not pack:
        return await callback.message.edit_text("❌ Sticker tidak tersedia")
    file_id = random.choice(pack)
    try:
        await callback.message.delete()
        await callback.message.chat.send_sticker(file_id)
    except Exception as e:
        await callback.message.edit_text(f"❌ Gagal kirim sticker: `{esc(str(e))}`")

@app.on_message(cmd("curry"))
async def curry_handler(client, message):
    try: await message.reply_sticker("CAACAgIAAxkBAAEKGh9lqK8AAU5VKiLa1sBxvtFwT6A0lAAC9g8AApFdqEqHzq4iS0bXBjAE")
    except: await _bot_reply(message, f"🔥🔥🔥 **CURRY!!!** 🔥🔥🔥")

@app.on_message(cmd("afk"))
async def afk_handler(client, message):
    me = await client.get_me()
    reason=get_args(message) or "AFK"
    # no usage needed — works without args

    # Simpan sticker/gambar jika reply ke media
    media_file_id = None
    media_type = None
    if message.reply_to_message:
        r = message.reply_to_message
        if r.sticker:
            media_file_id = r.sticker.file_id; media_type = "sticker"
        elif r.photo:
            media_file_id = r.photo.file_id; media_type = "photo"
        elif r.animation:
            media_file_id = r.animation.file_id; media_type = "animation"

    afk_users[me.id]={
        "reason": reason,
        "time": time.time(),
        "name": me.first_name,
        "media_file_id": media_file_id,
        "media_type": media_type,
    }
    media_info = f"\n🖼 Media reply : `{media_type}`" if media_type else ""
    await _bot_reply(message, 
        f"💤 **AFK Mode ON**\n\n"
        f"👤 **{esc(me.first_name)}** sekarang AFK\n"
        f"📝 Alasan : _{esc(reason)}_\n"
        f"🕐 Sejak  : `{datetime.now().strftime('%H:%M:%S')}`"
        f"{media_info}\n\n"
        f"_Kirim pesan apa saja untuk keluar dari AFK_"
    )

@app.on_message(cmd("afkoff"))
async def afkoff_handler(client, message):
    me = await client.get_me()
    if me.id not in afk_users:
        return await _bot_reply(message, f"⚡ Kamu tidak sedang AFK!")
    afk = afk_users.pop(me.id)
    elapsed = int(time.time() - afk["time"])
    h,r = divmod(elapsed,3600); m,s = divmod(r,60)
    dur = (f"{h}j " if h else "") + f"{m}m {s}d"
    await _bot_reply(message, 
        f"✅ **AFK Mode OFF**\n\n"
        f"👤 **{esc(me.first_name)}** sudah kembali\n"
        f"⏱ Durasi AFK : `{dur}`"
    )

@app.on_message(cmd("ss"))
async def ss_handler(client, message):
    if not get_args(message): return await _bot_reply(message, f"Usage: `/ss <url>`")
    url=get_args(message)
    if not url.startswith("http"): url="https://"+url
    await _bot_reply(message, f"📸 _Screenshot {esc(url)}..._")
    encoded=urllib.parse.quote(url,safe='')
    services=[f"https://api.microlink.io/?url={encoded}&screenshot=true&meta=false&embed=screenshot.url",f"https://image.thum.io/get/width/1280/crop/800/{url}",f"https://mini.s-shot.ru/1024x768/PNG/1024/Z100/?{url}"]
    img_bytes=None
    for ss_url in services:
        try:
            img_bytes=await asyncio.get_event_loop().run_in_executor(None,http_get,ss_url)
            if len(img_bytes)>5000 and img_bytes[:4] in (b'\x89PNG',b'\xff\xd8\xff',b'GIF8'): break
            img_bytes=None
        except: continue
    if img_bytes:
        import io; await message.reply_photo(io.BytesIO(img_bytes),caption=f"📸 `{esc(url)}`")
    else: await _bot_reply(message, f"❌ Gagal screenshot!")

@app.on_message(cmd("qr"))
async def qr_handler(client, message):
    if not get_args(message): return await _bot_reply(message, f"Usage: `/qr <teks>`")
    text=get_args(message); wait=await _send_loading(message, "⏳ _Generating QR..._")
    qr_url=f"https://api.qrserver.com/v1/create-qr-code/?size=512x512&data={urllib.parse.quote(text)}&format=png&margin=20"
    try:
        img=await asyncio.get_event_loop().run_in_executor(None,http_get,qr_url)
        import io; await message.reply_photo(io.BytesIO(img),caption=f"🔳 `{esc(text[:50])}`")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("paste"))
async def paste_handler(client, message):
    text=get_args(message)
    if not text and message.reply_to_message and message.reply_to_message.text: text=message.reply_to_message.text
    if not text: return await _bot_reply(message, f"Usage: `/paste <teks>` atau reply pesan")
    wait=await _send_loading(message, "⏳ _Upload ke Telegraph..._")
    try:
        title=text[:50].split('\n')[0] or "Untitled"
        nodes=[{"tag":"p","children":[line or " "]} for line in text.split('\n')]
        payload=json.dumps({"access_token":"b968da509bb76866c35425099bc0989a5ec3b32997d28ed6e45994bdf1e","title":title,"content":nodes,"author_name":"Erlandi Server"}).encode()
        result=json.loads(await asyncio.get_event_loop().run_in_executor(None,lambda:http_post("https://api.telegra.ph/createPage",payload)))
        if result.get("ok"):
            page_url=f"https://telegra.ph/{result['result']['path']}"
            await _edit_or_reply(wait, f"✅ **Upload berhasil!**\n\n🔗 `{page_url}`\n📝 {len(text)} karakter")
        else:
            await _edit_or_reply(wait, f"❌ Gagal: `{esc(str(result))}`")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("decode"))
async def decode_handler(client, message):
    if not text and message.reply_to_message: text=message.reply_to_message.text or ""
    if not text: return await _bot_reply(message, f"Usage: `/decode <teks>`")
    results=[]
    try:
        d=base64.b64decode(text.strip()+"==").decode("utf-8")
        if d and d.isprintable(): results.append(("Base64",d))
    except: pass
    try:
        c=text.strip().replace(" ","").replace("0x","").replace("\\x","")
        if re.match(r'^[0-9a-fA-F]+$',c) and len(c)%2==0:
            d=bytes.fromhex(c).decode("utf-8")
            results.append(("Hex",d))
    except: pass
    try:
        if "%"in text or "+"in text:
            d=urllib.parse.unquote_plus(text)
            if d!=text: results.append(("URL",d))
    except: pass
    try:
        c=text.strip().replace(" ","")
        if re.match(r'^[01]+$',c) and len(c)%8==0:
            d=''.join(chr(int(c[i:i+8],2)) for i in range(0,len(c),8))
            if d.isprintable(): results.append(("Binary",d))
    except: pass
    try:
        d=text.encode('ascii').decode('rot_13')
        if d!=text: results.append(("ROT13",d))
    except: pass
    if not results: return await _bot_reply(message, f"❌ Tidak bisa decode format ini!")
    lines=[f"✅ **{fmt}:**\n`{esc(dec[:400])}`" for fmt,dec in results]
    await _bot_reply(message, f"🔍 **Hasil Decode**\n\n"+"\n\n".join(lines))

@app.on_message(cmd("speedtest","speed"))
async def speedtest_handler(client, message):
    uid=message.from_user.id
    if not is_owner(uid):
        last=speedtest_cd.get(uid,0); remaining=60-(time.time()-last)
        if remaining>0: return await _bot_reply(message, f"⏰ Cooldown! Tunggu **{int(remaining)}** detik lagi.")
        speedtest_cd[uid]=time.time()

    wait=await _bot_reply(message,
        "🌐 **NETWORK SPEEDTEST**\n\n"
        "Status   : Initializing...\n"
        "Server   : Cloudflare\n"
        "Progress : `[░░░░░░░░░░░░░░░]` 0%"
    )
    try:
        def bar(spd, mx=100, width=15):
            f=min(int((spd/mx)*width), width)
            return "🟩"*f + "⬜"*(width-f)

        def rating(dl):
            if dl>=200: return "🚀 Ultra Kenceng!"
            if dl>=100: return "⚡ Kenceng Banget!"
            if dl>=50:  return "✅ Lumayan Kenceng"
            if dl>=20:  return "🟡 Cukup"
            if dl>=5:   return "🐌 Lambat"
            return "🐢 Lemot Banget!"

        # Step 1 — Connecting
        await asyncio.sleep(1)
        await wait.edit_text(
            "🌐 **NETWORK SPEEDTEST**\n\n"
            "Status   : Connecting...\n"
            "Server   : Cloudflare (1.1.1.1)\n"
            "Progress : `[██░░░░░░░░░░░░░]` 13%"
        )

        # Step 2 — Ping & Jitter
        await asyncio.sleep(1)
        await wait.edit_text(
            "```\n"
            "╔══════════════════════════╗\n"
            "║   🌐 NETWORK SPEEDTEST   ║\n"
            "╚══════════════════════════╝\n"
            "  Status  : Measuring ping...\n"
            "  Server  : Cloudflare (1.1.1.1)\n"
            "  Progress: [████░░░░░░░░░░░] 27%\n"
            "  📡 Ping  : Testing x5...\n"
            "```"
        )
        ping_out,_,_=run_cmd("for i in 1 2 3 4 5; do curl -o /dev/null -s -w '%{time_connect}\n' 'https://1.1.1.1'; done", timeout=15)
        pings=[float(x)*1000 for x in ping_out.strip().split() if x]
        ping_avg=sum(pings)/len(pings) if pings else 0
        jitter=max(pings)-min(pings) if len(pings)>1 else 0
        ping_q="🟢" if ping_avg<30 else "🟡" if ping_avg<80 else "🔴"
        jitter_q="🟢" if jitter<10 else "🟡" if jitter<30 else "🔴"

        # Step 3 — Download
        await wait.edit_text(
            f"🌐 **NETWORK SPEEDTEST**\n\n"
            f"Status   : Downloading 10MB...\n"
            f"Server   : Cloudflare (1.1.1.1)\n"
            f"Progress : `[███████░░░░░░░░]` 47%\n"
            f"📡 Ping   : {ping_avg:.1f} ms ✓\n"
            f"📶 Jitter : {jitter:.1f} ms ✓\n"
            f"📥 Down   : Testing..."
        )
        dl_out,_,_=run_cmd("curl -o /dev/null -s -w '%{size_download} %{time_total}' 'https://speed.cloudflare.com/__down?bytes=10000000'", timeout=30)
        try:
            p=dl_out.strip().split(); dl=(int(p[0])*8/float(p[1])/1_000_000) if len(p)>=2 and float(p[1])>0 else 0
        except: dl=0

        # Step 4 — Upload
        await wait.edit_text(
            f"🌐 **NETWORK SPEEDTEST**\n\n"
            f"Status   : Uploading 5MB...\n"
            f"Server   : Cloudflare (1.1.1.1)\n"
            f"Progress : `[██████████░░░░░]` 67%\n"
            f"📡 Ping   : {ping_avg:.1f} ms ✓\n"
            f"📶 Jitter : {jitter:.1f} ms ✓\n"
            f"📥 Down   : {dl:.2f} Mbps ✓\n"
            f"📤 Up     : Testing..."
        )
        ul_out,_,_=run_cmd("dd if=/dev/urandom bs=1M count=5 2>/dev/null | curl -o /dev/null -s -w '%{size_upload} %{time_total}' -X POST --data-binary @- 'https://speed.cloudflare.com/__up'", timeout=20)
        try:
            p=ul_out.strip().split(); ul=(int(p[0])*8/float(p[1])/1_000_000) if len(p)>=2 and float(p[1])>0 else 0
        except: ul=0

        # Step 5 — Calculating
        await wait.edit_text(
            f"🌐 **NETWORK SPEEDTEST**\n\n"
            f"Status   : Calculating results...\n"
            f"Progress : `[█████████████░░]` 87%"
        )
        await asyncio.sleep(1.5)

        # Final result
        await wait.edit_text(
            f"⚡ **Speedtest Selesai**\n\n"
            f"📥 **{dl:.1f} Mbps**\n"
            f"{bar(dl,200,20)}\n\n"
            f"📤 **{ul:.1f} Mbps**\n"
            f"{bar(ul,100,20)}\n\n"
            f"📡 **{ping_avg:.1f} ms** ping  •  📶 **{jitter:.1f} ms** jitter\n\n"
            f"{rating(dl)}"
        )
    except Exception as e:
        await wait.edit_text(f"❌ Speedtest gagal!\n`{esc(str(e))}`")

@app.on_message(cmd("translate","tr"))
async def translate_handler(client, message):
    args=get_args(message); text=""; lang="en"
    if not args:
        if message.reply_to_message: text=message.reply_to_message.text or ""; lang="en"
        else: return await _bot_reply(message,"🌐 **Translate**\n\n`/translate <lang> <teks>`\nAtau reply pesan → `/translate en`\n\nContoh:\n`/translate en Halo dunia`\n`/translate ja Selamat pagi`\n\nKode: `en` `id` `ja` `ko` `ar` `zh` `fr` `de` `ru")
    else:
        parts_t=args.split(None,1)
        if len(parts_t)==2: lang=parts_t[0]; text=parts_t[1]
        elif len(parts_t)==1:
            lang=parts_t[0]
            if message.reply_to_message: text=message.reply_to_message.text or ""
    if not text: return await _bot_reply(message,"💡 Tambahkan teks atau reply pesan!")
    wait=await _send_loading(message, "🌐 _Translating..._")
    try:
        url=f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl={lang}&dt=t&q={urllib.parse.quote(text)}"
        data=json.loads(await asyncio.get_event_loop().run_in_executor(None,http_get,url))
        result="".join(item[0] for item in data[0] if item[0])
        await _edit_or_reply(wait, f"🌐 **Terjemahan ({lang}):**\n\n{esc(result)}")
    except Exception as e: await _bot_reply(message, f"❌ Gagal: {esc(str(e))}`")

@app.on_message(cmd("weather"))
async def weather_handler(client, message):
    if not get_args(message): return await _bot_reply(message, f"Usage: `/weather <kota>`")
    wait=await _send_loading(message, "🌤 _Mengambil data cuaca..._")
    try:
        url=f"https://wttr.in/{urllib.parse.quote(get_args(message))}?format=j1"
        data=json.loads(await asyncio.get_event_loop().run_in_executor(None,http_get,url))
        cur=data["current_condition"][0]; area=data["nearest_area"][0]
        city=area["areaName"][0]["value"]; country=area["country"][0]["value"]
        await _edit_or_reply(wait, f"🌤 **Cuaca {esc(city)}, {esc(country)}**\n\n🌡 **Suhu** : `{cur['temp_C']}°C` (feels {cur['FeelsLikeC']}°C)\n💧 **Hum** : `{cur['humidity']}%`\n💨 **Angin**: `{cur['windspeedKmph']} km/h`\n☁️ **Kondisi**: `{esc(cur['weatherDesc'][0]['value'])}`")
    except Exception as e: await _bot_reply(message, f"❌ Gagal: `{esc(str(e))}`")

@app.on_message(cmd("calc"))
async def calc_handler(client, message):
    log(f"[CALC] triggered, args='{get_args(message)}' chat={message.chat.id}")
    if not get_args(message): return await _bot_reply(message, "Kalkulator\n\nUsage: /calc <ekspresi>\nContoh: /calc 2+2 atau /calc 10*5")
    expr=get_args(message)
    try:
        if not all(c in "0123456789+-*/().,% " for c in expr): return await _bot_reply(message, f"❌ Karakter tidak valid!")
        result=eval(expr,{"__builtins__":{}})
        await _bot_reply(message, f"🧮 `{esc(expr)}` = **{result}**")
    except Exception as e: await _bot_reply(message, f"❌ Error: `{esc(str(e))}`")

@app.on_message(cmd("short"))
async def short_handler(client, message):
    if not get_args(message): return await _bot_reply(message, f"Usage: `/short <url>`")
    wait=await _send_loading(message, "⏳ _Shortening..._")
    try:
        result=(await asyncio.get_event_loop().run_in_executor(None,http_get,f"https://tinyurl.com/api-create.php?url={urllib.parse.quote(get_args(message))}")).decode()
        await _edit_or_reply(wait, f"🔗 **Short URL:**\n`{result}`")
    except Exception as e: await _bot_reply(message, f"❌ `{esc(str(e))}`")

# ─── BYPASS URL SHORTENER ──────────────────────────────────────────────────────
@app.on_message(cmd("bypass","unshort","buka"))
async def bypass_handler(client, message):
    url = get_args(message).strip()
    if not url: return await _bot_reply(message, "🔓 **URL Bypass**\n\nUsage: `/bypass <url>`\n\nSupport: ouo.io, adf.ly, linkvertise, shorte.st, shink.me, dll")
    if not url.startswith("http"): url = "https://" + url
    wait = await _send_loading(message, "🔓 _Membuka link..._")

    try:
        # gunakan cloudscraper untuk bypass Cloudflare/JS challenge
        import cloudscraper
        scraper = cloudscraper.create_scraper(
            browser={'custom': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0'}
        )
        resp = await asyncio.get_event_loop().run_in_executor(
            None, lambda: scraper.get(url, timeout=20, allow_redirects=True)
        )
        final_url = resp.url
        html = resp.text

        # Bypass patterns — cari URL asli di JS / HTML
        patterns = [
            r'var\s+dest_url\s*=\s*["\']([^"\']+)["\']',   # ouo.io
            r'window\.location(?:\.href)?\s*=\s*["\']([^"\']+)["\']',
            r'data-url\s*=\s*["\']([^"\']+)["\']',
            r'redirect_url\s*[=:]\s*["\']([^"\']+)["\']',
            r'<meta\s+http-equiv\s*=\s*["\']refresh["\']\s+content\s*=\s*["\']\d*\s*;\s*url\s*=\s*([^"\']+)["\']',
            r'link\s*=\s*["\']([^"\']+)["\'].*redirect',
            r'["\']redirect["\']\s*:\s*["\']([^"\']+)["\']',
        ]

        extracted = None
        for pat in patterns:
            m = re.search(pat, html, re.IGNORECASE)
            if m:
                extracted = m.group(1)
                if not extracted.startswith("http"):
                    # relative URL — gabung dengan domain
                    from urllib.parse import urljoin
                    extracted = urljoin(final_url, extracted)
                break

        result_url = extracted or final_url

        # bedakan: apakah berhasil extract atau cuma follow redirect
        if extracted:
            text = (
                f"🔓 **URL Bypassed!**\n\n"
                f"🔗 Short : `{url[:60]}`\n"
                f"➡️ Real  : `{result_url}`"
            )
        elif final_url != url:
            text = (
                f"🔀 **Redirect Terdeteksi**\n\n"
                f"🔗 Short : `{url[:60]}`\n"
                f"➡️ Final : `{result_url[:100]}`"
            )
        else:
            text = (
                f"⚠️ **Tidak ada redirect terdeteksi**\n\n"
                f"🔗 URL   : `{url[:80]}`\n\n"
                f"_URL mungkin sudah final, atau halaman butuh interaksi manual._"
            )

        await _edit_or_reply(wait, text)

    except Exception as e:
        await _edit_or_reply(wait, f"❌ **Gagal bypass:**\n`{esc(str(e)[:200])}`\n\nCoba lagi atau cek apakah URL valid.")

@app.on_message(cmd("carbon"))
async def carbon_handler(client, message):
    prompt=get_args(message)
    if not prompt and not (message.reply_to_message and (message.reply_to_message.text or message.reply_to_message.document)):
        return await _bot_reply(message,"🎨 **Carbon Code**\n\n`/carbon <kode>` — Kode jadi gambar\nAtau reply file/teks kode\n\nOpsi tema:\n`/carbon theme=monokai <kode>`\n`/carbon theme=dracula <kode>`\n`/carbon theme=one-dark <kode>")

    # Parse tema: .carbon theme=monokai size=20 <code>
    theme_name="dracula"
    font_size=18
    if prompt.lower().startswith("theme="):
        sp=prompt.split(None,1)
        theme_name=sp[0].split("=",1)[1].lower()
        prompt=sp[1].strip() if len(sp)>1 else ""
    if prompt.lower().startswith("size="):
        sp=prompt.split(None,1)
        try: font_size=max(12,min(28,int(sp[0].split("=",1)[1])))
        except: pass
        prompt=sp[1].strip() if len(sp)>1 else ""

    code=""
    r=message.reply_to_message
    if r and r.document:
        TEXT_EXT=(".py",".js",".ts",".html",".css",".json",".txt",".md",
                  ".xml",".yaml",".yml",".sh",".c",".cpp",".java",".go",
                  ".rs",".php",".rb",".swift",".kt",".sql",".toml",".ini")
        fname=r.document.file_name or ""
        ext=("." + fname.rsplit(".",1)[-1].lower()) if "." in fname else ""
        if ext in TEXT_EXT or not ext:
            wait=await _send_loading(message, "⏳ _Baca file..._")
            try:
                buf=await client.download_media(r.document,in_memory=True)
                code=buf.getvalue().decode("utf-8",errors="replace")[:3000]
            except Exception as e:

                return await _bot_reply(message, f"❌ Gagal baca file: {esc(str(e))}`")
        else:
            return await _bot_reply(message, f"❌ Format file tidak support!")
    elif r and (r.text or r.caption):
        code=r.text or r.caption or ""
    elif prompt:
        code=prompt

    if not code:
        return await _bot_reply(message, 
            "**🎨 Carbon Code**\n\n"
            "Cara pakai:\n"
            "`.carbon <code>` — langsung\n"
            "reply teks/file → `/carbon` — dari reply\n"
            "`.carbon theme=monokai <code>` — pilih tema\n"
            "`.carbon size=22 <code>` — ubah ukuran font\n\n"
            "Tema: `dracula` `monokai` `nord` `one-dark`\n"
            "Size: `12`–`28` (default `18`)"
        )

    await _bot_reply(message, f"⏳ _Rendering carbon ({theme_name} size={font_size})..._")

    def _render(code, theme_name, font_size=18):
        from PIL import Image, ImageDraw, ImageFont
        import io as _io

        FONT_PATH="/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
        FONT_BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
        THEMES={
            "dracula":  {"bg":(40,42,54),"header":(30,31,41),"fg":(248,248,242),"kw":(189,147,249),"str":(241,250,140),"num":(255,184,108),"cmt":(98,114,164),"func":(80,250,123),"dot_r":(255,85,85),"dot_y":(255,184,108),"dot_g":(80,250,123)},
            "monokai":  {"bg":(39,40,34),"header":(29,30,24),"fg":(248,248,242),"kw":(249,38,114),"str":(230,219,116),"num":(174,129,255),"cmt":(117,113,94),"func":(166,226,46),"dot_r":(255,85,85),"dot_y":(230,219,116),"dot_g":(166,226,46)},
            "nord":     {"bg":(46,52,64),"header":(36,42,54),"fg":(216,222,233),"kw":(129,161,193),"str":(163,190,140),"num":(208,135,112),"cmt":(76,86,106),"func":(136,192,208),"dot_r":(191,97,106),"dot_y":(235,203,139),"dot_g":(163,190,140)},
            "one-dark": {"bg":(40,44,52),"header":(33,37,43),"fg":(171,178,191),"kw":(198,120,221),"str":(152,195,121),"num":(209,154,102),"cmt":(92,99,112),"func":(97,175,239),"dot_r":(224,108,117),"dot_y":(229,192,123),"dot_g":(152,195,121)},
        }
        theme=THEMES.get(theme_name,THEMES["dracula"])
        KEYWORDS={"def","class","return","import","from","if","else","elif","for","while",
                   "try","except","with","as","in","not","and","or","True","False","None",
                   "async","await","lambda","pass","raise","yield","global","nonlocal",
                   "del","break","continue","finally","is","function","const","let","var",
                   "new","this","null","undefined","true","false","typeof"}
        try:
            font=ImageFont.truetype(FONT_PATH,15)
            font_b=ImageFont.truetype(FONT_BOLD,15)
        except:
            font=font_b=ImageFont.load_default()

        lines=code.split("\n")
        while lines and not lines[-1].strip(): lines.pop()

        char_h=font_size+8
        dummy=Image.new("RGB",(1,1)); dd=ImageDraw.Draw(dummy)
        char_w=int(font.getlength("M"))
        ln_digits=len(str(len(lines)))
        ln_w=int(font.getlength("0"*ln_digits))+28
        pad_x=56; pad_y=48; hdr=60
        max_len=max((len(l) for l in lines),default=20)
        W=max(char_w*max_len+pad_x*2+ln_w+30,600)
        H=char_h*len(lines)+pad_y*2+hdr+30

        img=Image.new("RGB",(W,H),theme["bg"])
        draw=ImageDraw.Draw(img)
        draw.rectangle([0,0,W,hdr],fill=theme["header"])
        dot_r=10
        for i,c in enumerate([theme["dot_r"],theme["dot_y"],theme["dot_g"]]):
            cx=pad_x+i*26; cy=hdr//2
            draw.ellipse([cx-dot_r,cy-dot_r,cx+dot_r,cy+dot_r],fill=c)
        lnbg=tuple(max(0,c-12) for c in theme["bg"])
        draw.rectangle([pad_x,hdr,pad_x+ln_w,H],fill=lnbg)

        def tokenize(line):
            toks=[]; i=0; fg=theme["fg"]; kw=theme["kw"]; st=theme["str"]
            nm=theme["num"]; cm=theme["cmt"]; fn=theme["func"]
            stripped=line.lstrip()
            if stripped.startswith("#") or stripped.startswith("//"):
                return [(line,cm)]
            while i<len(line):
                if line[i] in ('"',"'"):
                    q=line[i:i+3] if line[i:i+3] in ('"""',"'''") else line[i]
                    j=i+len(q)
                    end=line.find(q,j); end=(end+len(q)) if end!=-1 else len(line)
                    toks.append((line[i:end],st)); i=end
                elif line[i].isdigit():
                    j=i
                    while j<len(line) and (line[j].isdigit() or line[j] in '.xXbB'): j+=1
                    toks.append((line[i:j],nm)); i=j
                elif line[i].isalpha() or line[i]=="_":
                    j=i
                    while j<len(line) and (line[j].isalnum() or line[j]=="_"): j+=1
                    word=line[i:j]
                    col=kw if word in KEYWORDS else (fn if j<len(line) and line[j]=="(" else fg)
                    toks.append((word,col)); i=j
                else:
                    toks.append((line[i],fg)); i+=1
            return toks

        for i,line in enumerate(lines):
            y=hdr+pad_y+i*char_h
            draw.text((pad_x+8,y),str(i+1).rjust(ln_digits),fill=theme["cmt"],font=font)
            x=pad_x+ln_w+16
            for tok,color in tokenize(line):
                draw.text((x,y),tok,fill=color,font=font)
                x+=font.getlength(tok)

        out=_io.BytesIO(); img.save(out,"PNG",quality=95); out.seek(0)
        return out.getvalue()

    try:
        import io
        loop=asyncio.get_event_loop()
        img_data=await loop.run_in_executor(None,_render,code,theme_name,font_size)
        await message.reply_photo(io.BytesIO(img_data),caption=f"🎨 **Carbon** | `{theme_name}` size=`{font_size}`")
        await _bot_reply(message, f"✅ Done! tema: `{theme_name}` | size: `{font_size}`")
    except Exception as e:
        await _bot_reply(message, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("sticker"))
async def sticker_handler(client, message):
    t=message.reply_to_message
    if not t or not t.photo: return await _bot_reply(message, f"Reply ke foto bro!")
    wait=await _send_loading(message, "⏳ _Converting..._")
    try:
        from PIL import Image; import io
        file=await client.download_media(t.photo,in_memory=True); img=Image.open(file)
        if img.size[0]>512 or img.size[1]>512: img.thumbnail((512,512))
        out=io.BytesIO(); img.save(out,format="WEBP"); out.seek(0); out.name="sticker.webp"
        # wait cleared; await message.reply_sticker(out)
    except ImportError:
        await _edit_or_reply(wait, f"❌ PIL tidak terinstall!\n`pip install Pillow`")
    except Exception as e: await _bot_reply(message, f"❌ `{esc(str(e))}`")

# ─── IMAGE GENERATION (gpt-image-2) ──────────────────────────────────────────
_VALID_SIZES = {"256x256", "512x512", "1024x1024", "1792x1024", "1024x1792"}

@app.on_message(cmd("imagine", "img", "imgen"))
async def imagine_handler(client, message):
    import io as _io
    args = get_args(message).strip()
    if not args:
        return await _bot_reply(message,
            "🎨 **Image Generator**\n\n"
            "Usage: `/imagine <prompt>`\n"
            "Size:  `/imagine 512x512 <prompt>`\n\n"
            "Contoh:\n"
            "`/imagine sunset over tokyo neon lights`\n"
            "`/imagine 1792x1024 futuristic city aerial view`"
        )
    # parse optional size prefix
    cfg = load_imagegen_config()
    size = cfg.get("size", "1024x1024")
    parts = args.split(None, 1)
    if parts[0] in _VALID_SIZES:
        size = parts[0]
        prompt = parts[1] if len(parts) > 1 else ""
    else:
        prompt = args
    if not prompt:
        return await _bot_reply(message, "❌ Prompt kosong!")

    wait = await _send_loading(message, f"🎨 _Generating..._\n`{prompt[:80]}`")
    try:
        model = cfg.get("model", "gpt-image-2")
        api_key = cfg["api_key"]
        base_url = cfg["base_url"].rstrip("/")
        loop = asyncio.get_event_loop()
        prompt = await loop.run_in_executor(None, lambda: _enhance_prompt(prompt))

        def _do_request():
            # Coba /images/generations dulu
            try:
                payload = json.dumps({
                    "model": model,
                    "prompt": prompt,
                    "n": 1,
                    "size": size,
                    "response_format": "b64_json"
                }).encode()
                req = urllib.request.Request(
                    base_url + "/images/generations",
                    data=payload,
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
                )
                with urllib.request.urlopen(req, timeout=90) as r:
                    data = json.loads(r.read())
                b64 = data["data"][0]["b64_json"]
                return base64.b64decode(b64)
            except Exception:
                pass
            # Fallback: chat completions (extract image dari response)
            payload = json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": f"Generate an image: {prompt}"}],
                "max_tokens": 4096
            }).encode()
            req = urllib.request.Request(
                base_url + "/chat/completions",
                data=payload,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=90) as r:
                data = json.loads(r.read())
            content = data["choices"][0]["message"]["content"]
            # extract base64 dari markdown image
            import re as _re
            m = _re.search(r"data:image/[^;]+;base64,([A-Za-z0-9+/=]+)", content)
            if m:
                return base64.b64decode(m.group(1))
            raise ValueError("Tidak ada image di response")

        loop = asyncio.get_event_loop()
        img_bytes = await asyncio.wait_for(
            loop.run_in_executor(None, _do_request),
            timeout=120
        )
        await wait.delete()
        await message.reply_photo(
            _io.BytesIO(img_bytes),
            caption=f"🎨 **{prompt[:200]}**\n`{size}` · `{model}`"
        )
    except asyncio.TimeoutError:
        await _edit_or_reply(wait, "⏱️ Timeout — API terlalu lama respond. Coba lagi.")
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try: msg = json.loads(body).get("error", {}).get("message", str(e))
        except: msg = str(e)
        await _edit_or_reply(wait, f"❌ API Error: `{esc(msg)}`")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("imgset"))
async def imgset_handler(client, message):
    if not is_owner(message.from_user.id): return
    args = get_args(message).strip().split(None, 1)
    if len(args) < 2:
        return await _bot_reply(message,
            "⚙️ **ImageGen Config**\n\n"
            "Usage:\n"
            "`/imgset key <api_key>`\n"
            "`/imgset url <base_url>`\n"
            "`/imgset model <model_id>`\n"
            "`/imgset size <256x256|512x512|1024x1024|1792x1024|1024x1792>`"
        )
    field, value = args[0].lower(), args[1].strip()
    cfg = load_imagegen_config()
    field_map = {"key": "api_key", "url": "base_url", "model": "model", "size": "size"}
    if field not in field_map:
        return await _bot_reply(message, f"❌ Field tidak valid! Pilih: `key`, `url`, `model`, `size`")
    if field == "size" and value not in _VALID_SIZES:
        return await _bot_reply(message, f"❌ Size tidak valid!\nPilihan: `{'`, `'.join(_VALID_SIZES)}`")
    cfg[field_map[field]] = value
    save_imagegen_config(cfg)
    await _bot_reply(message, f"✅ `{field}` diupdate!")

@app.on_message(cmd("imginfo"))
async def imginfo_handler(client, message):
    if not is_owner(message.from_user.id): return
    cfg = load_imagegen_config()
    key = cfg.get("api_key", "-")
    masked = key[:10] + "..." + key[-4:] if len(key) > 14 else key
    await _bot_reply(message,
        f"🎨 **ImageGen Config**\n\n"
        f"🔑 Key   : `{masked}`\n"
        f"🌐 URL   : `{cfg.get('base_url','-')}`\n"
        f"🤖 Model : `{cfg.get('model','-')}`\n"
        f"📐 Size  : `{cfg.get('size','-')}`\n\n"
        f"_Edit: `/imgset key|url|model|size <value>`_"
    )

# ─── BANANA (Imagen 4.0 via Gemini API) ────────────────────────────────────────

@app.on_message(cmd("banana"))
async def banana_handler(client, message):
    args = get_args(message).strip()
    cfg = load_banana_config()
    keys = cfg.get("api_keys", _BANANA_DEFAULT_KEYS)
    model = cfg["model"]

    if not args:
        klist = "\n".join(f"  `{k[:12]}...{k[-8:]}`" for k in keys)
        return await _bot_reply(message,
            f"🍌 **Banana — Imagen 4.0**\n\n"
            f"Usage: `/banana <prompt>`\n"
            f"Model: `/banana fast|standard|ultra <prompt>`\n\n"
            f"Contoh:\n"
            f"`/banana a cute orange cat cartoon`\n"
            f"`/banana ultra realistic dragon in cyberpunk city`\n\n"
            f"🔑 Keys  : {len(keys)} (auto-rotate)\n"
            f"🤖 Model : `{model}`\n\n"
            f"_Config: `/bananaset addkey|delkey|model <value>`_"
        )

    # parse optional model prefix
    parts = args.split(None, 1)
    if parts[0].lower() in _BANANA_MODEL_MAP:
        model = _BANANA_MODEL_MAP[parts[0].lower()]
        prompt = parts[1] if len(parts) > 1 else ""
    else:
        prompt = args

    if not prompt:
        return await _bot_reply(message, "❌ Prompt kosong!")

    wait = await _send_loading(message, f"🍌 _Generating..._\n`{prompt[:80]}`")
    try:
        loop = asyncio.get_event_loop()
        enhanced = await loop.run_in_executor(None, lambda: _enhance_prompt(prompt))

        def _do_banana_with_retry():
            tried = []
            all_keys = load_banana_config().get("api_keys", _BANANA_DEFAULT_KEYS)
            if not all_keys:
                all_keys = _BANANA_DEFAULT_KEYS
            # start from current round-robin index
            global _banana_key_idx
            start = _banana_key_idx
            for offset in range(len(all_keys)):
                key = all_keys[(start + offset) % len(all_keys)]
                tried.append(key[:12] + "...")
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:predict?key={key}"
                payload = json.dumps({
                    "instances": [{"prompt": enhanced}],
                    "parameters": {"sampleCount": 1}
                }).encode()
                req = urllib.request.Request(
                    url, data=payload,
                    headers={"Content-Type": "application/json"}
                )
                try:
                    with urllib.request.urlopen(req, timeout=90) as r:
                        data = json.loads(r.read())
                    b64 = data["predictions"][0]["bytesBase64Encoded"]
                    # update round-robin index to next key
                    with _banana_key_lock:
                        _banana_key_idx = (start + offset + 1) % len(all_keys)
                    return base64.b64decode(b64), key[:12] + "..."
                except urllib.error.HTTPError as e:
                    code = e.code
                    if code in (400, 403, 429):
                        continue  # try next key
                    raise  # re-raise for other errors
            raise Exception(f"Semua key gagal ({len(all_keys)} key dicoba): {', '.join(tried)}")

        img_bytes, used_key = await asyncio.wait_for(
            loop.run_in_executor(None, _do_banana_with_retry),
            timeout=200
        )
        await wait.delete()
        await message.reply_photo(
            __import__('io').BytesIO(img_bytes),
            caption=f"🍌 **{prompt[:200]}**\n`{model}` · `{used_key}`"
        )
    except asyncio.TimeoutError:
        await _edit_or_reply(wait, "⏱️ Timeout — API terlalu lama respond. Coba lagi.")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("bananaset"))
async def bananaset_handler(client, message):
    if not is_owner(message.from_user.id): return
    args = get_args(message).strip().split(None, 2)
    if len(args) < 2:
        return await _bot_reply(message,
            "⚙️ **Banana Config**\n\n"
            "`/bananaset addkey <api_key>` — Tambah key\n"
            "`/bananaset delkey <index>` — Hapus key (1-based)\n"
            "`/bananaset model <fast|standard|ultra>` — Default model\n"
            "`/bananaset test` — Test semua key"
        )
    action, value = args[0].lower(), args[1].strip()
    cfg = load_banana_config()
    keys = cfg.get("api_keys", _BANANA_DEFAULT_KEYS)

    if action == "addkey":
        if value in keys:
            return await _bot_reply(message, f"❌ Key sudah ada!")
        keys.append(value)
        cfg["api_keys"] = keys
        save_banana_config(cfg)
        await _bot_reply(message, f"✅ Key ditambah!\nSekarang: {len(keys)} key(s)")
    elif action == "delkey":
        try:
            idx = int(value) - 1
            removed = keys.pop(idx)
            cfg["api_keys"] = keys
            save_banana_config(cfg)
            await _bot_reply(message, f"✅ Key dihapus: `{removed[:12]}...`\nSekarang: {len(keys)} key(s)")
        except (IndexError, ValueError):
            await _bot_reply(message, f"❌ Index tidak valid! (1-{len(keys)})")
    elif action == "model":
        if value.lower() not in _BANANA_MODEL_MAP:
            return await _bot_reply(message, f"❌ Model tidak valid! Pilih: `{'`, `'.join(_BANANA_MODEL_MAP)}`")
        cfg["model"] = _BANANA_MODEL_MAP[value.lower()]
        save_banana_config(cfg)
        await _bot_reply(message, f"✅ Default model: `{cfg['model']}`")
    elif action == "test":
        loop = asyncio.get_event_loop()
        def _test_all():
            results = []
            for i, key in enumerate(keys):
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={key}"
                    req = urllib.request.Request(url)
                    with urllib.request.urlopen(req, timeout=10) as r:
                        data = json.loads(r.read())
                    models = [m["name"].split("/")[-1] for m in data.get("models", [])]
                    has_img = any("imagen" in m for m in models)
                    results.append(f"[{i+1}] ✅ `{key[:10]}...` | {len(models)} models | imagen={has_img}")
                except urllib.error.HTTPError as e:
                    body = e.read().decode(errors="replace")[:120]
                    results.append(f"[{i+1}] ❌ {e.code} `{key[:10]}...`")
                except Exception as e:
                    results.append(f"[{i+1}] ⛔ `{key[:10]}...` · {e}")
            return "\n".join(results)
        result = await loop.run_in_executor(None, _test_all)
        await _bot_reply(message, f"🧪 **Test {len(keys)} Key(s)**\n\n{result}")
    else:
        await _bot_reply(message, f"❌ Action tidak valid! Pilih: `addkey`, `delkey`, `model`, `test`")

_BANANA_EDIT_MODEL = "gemini-3.1-flash-image"

@app.on_message(cmd("bananainfo"))
async def bananainfo_handler(client, message):
    if not is_owner(message.from_user.id): return
    cfg = load_banana_config()
    keys = cfg.get("api_keys", _BANANA_DEFAULT_KEYS)
    klist = "\n".join(f"  `{k[:10]}...{k[-6:]}`" for k in keys)
    await _bot_reply(message,
        f"🍌 **Banana Config — Imagen 4.0**\n\n"
        f"🔑 Keys  : {len(keys)} (auto-rotate)\n{klist}\n\n"
        f"🤖 Model : `{cfg.get('model','-')}`\n\n"
        f"_Edit: `/bananaset addkey|delkey|model <value>`_"
    )

# ─── BANANA EDIT (Image-to-Image via Gemini Flash Image) ───────────────────────

@app.on_message(cmd("banana_edit", "bananaedit", "bananai2i"))
async def banana_edit_handler(client, message):
    import io as _io
    prompt = get_args(message).strip()
    # Harus reply ke foto
    replied = message.reply_to_message
    if not replied or not replied.photo:
        return await _bot_reply(message,
            "🍌 **Banana Edit — Image-to-Image**\n\n"
            "Reply ke foto lalu ketik:\n"
            "`/banana_edit <prompt>`\n\n"
            "Contoh:\n"
            "`/banana_edit make it anime style`\n"
            "`/banana_edit turn into pixel art`\n\n"
            f"🤖 Model: `{_BANANA_EDIT_MODEL}` · auto-rotate keys"
        )
    if not prompt:
        return await _bot_reply(message, "❌ Prompt kosong!")

    wait = await _send_loading(message, f"🍌 _Editing..._\n`{prompt[:80]}`")
    try:
        # Download foto
        photo_file = await replied.download(in_memory=True)
        img_bytes = bytes(photo_file.getbuffer())
        # Detect mime type
        mime = "image/jpeg"
        if img_bytes[:4] == b"\x89PNG":
            mime = "image/png"
        elif img_bytes[:4] == b"RIFF":
            mime = "image/webp"
        img_b64 = base64.b64encode(img_bytes).decode()

        loop = asyncio.get_event_loop()

        def _do_banana_edit_with_retry():
            tried = []
            all_keys = load_banana_config().get("api_keys", _BANANA_DEFAULT_KEYS)
            if not all_keys:
                all_keys = _BANANA_DEFAULT_KEYS
            global _banana_key_idx
            start = _banana_key_idx
            for offset in range(len(all_keys)):
                key = all_keys[(start + offset) % len(all_keys)]
                short = key[:12] + "..."
                tried.append(short)
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{_BANANA_EDIT_MODEL}:generateContent?key={key}"
                payload = json.dumps({
                    "contents": [{
                        "parts": [
                            {"inline_data": {"mime_type": mime, "data": img_b64}},
                            {"text": prompt}
                        ]
                    }],
                    "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}
                }).encode()
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(req, timeout=120) as r:
                        data = json.loads(r.read())
                    for cand in data.get("candidates", []):
                        for part in cand.get("content", {}).get("parts", []):
                            if "inlineData" in part:
                                with _banana_key_lock:
                                    _banana_key_idx = (start + offset + 1) % len(all_keys)
                                return base64.b64decode(part["inlineData"]["data"]), short
                    raise Exception("No image in response")
                except urllib.error.HTTPError as e:
                    if e.code in (400, 403, 429):
                        continue
                    raise
            raise Exception(f"Semua key gagal ({len(all_keys)} dicoba): {', '.join(tried)}")

        out_bytes, used_key = await asyncio.wait_for(
            loop.run_in_executor(None, _do_banana_edit_with_retry),
            timeout=200
        )
        await wait.delete()
        await message.reply_photo(
            _io.BytesIO(out_bytes),
            caption=f"🍌 **{prompt[:200]}**\n`{_BANANA_EDIT_MODEL}` · `{used_key}`"
        )
    except asyncio.TimeoutError:
        await _edit_or_reply(wait, "⏱️ Timeout — coba lagi.")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── STABILITY AI ─────────────────────────────────────────────────────────────
_SDXL_ENGINE   = "stable-diffusion-xl-1024-v1-0"
_SDXL_BASE     = "https://api.stability.ai/v1"
_SDXL_KEYS = [
    "sk-6ZRsuOCsA7cz05eKtFn34pCfbY9s3njn5LnttTr8vINcWDXw",   # 21.8
    "sk-ann9St5HKuRpsMW5lFBNXr7BEMiGghqdgKzdFIKRpOMdmHF0",   # 23.2
    "sk-nKoQVkvdM7w1cYfiTp1wSxGowNG3F9wkj7RxygTgn7peao98",   # 594.9
    "sk-TIMRKlFafzEJGCro7de6QVt27PB1ufe8m2w6B1JwpLMUJxO5",   # 52.4
    "sk-nBtYGbuaBVPBOuwrMoflXG9GdV4nDBJ7VuY4R6QjzM5XaPPz",   # 177.7
    "sk-q6XFnQyEAb2CKb32m30US7MvdtygmdRgVOIX0jRpFjYYL32d",   # 25.0
    "sk-V8F2GnlrDpuC2tIGCb3Xwg32wfecWznXtMDLzKSWcMEvW20D",   # 8.9
    "sk-eRXrcdISZXopTsLL3ZXxQ7PCBshEPyC4qCNnBqnBCp9cEqpj",   # 6.2
    "sk-vj2sfaW6sIJVYlu5W69dPU8l5atz02qLzl3g9YrKvZSwHzL9",   # 5.587
    "sk-pdzAfTpJIelm8JQPtlKzvhCiRIcltdV790q6rzIWY6Ki151S",   # 4.0
    "sk-roPHU9xmr3Vtid5tuydFg7fBdeS14KbaQOC1VtRWp6yTxO1S",   # 3.6
    "sk-yeCWQamWQ3iNgdVzIciE9AlgwsXDDx4aA1aDsquQ5nF892SL",   # 2.8
    "sk-ZRWClnQEedHKVvW0JyqbgH7UQ2mKWLvnkukOZiFMCmrTDHpZ",   # 2.5
    "sk-iGB7ztDZjhJWS0cFJD4yCJSSHvzMarOkTpWF7XlSgoEcCgu1",   # 2.0
    "sk-pSvMzQf7pSyupM4H8cUQ6TUmmalBPxUCvfyuO1sTjyvp9ESB",   # 1.7
    "sk-PHKETwba1WqOf7CPhgPT0Gza6ePylGO3AQHrzq5u55NDrg2J",   # 1.2
]
_sdxl_key_idx  = 0
_sdxl_key_lock = threading.Lock()

def _get_sdxl_key():
    global _sdxl_key_idx
    with _sdxl_key_lock:
        key = _SDXL_KEYS[_sdxl_key_idx % len(_SDXL_KEYS)]
        _sdxl_key_idx += 1
        return key

# ── Prompt Enhancer — inject ke semua image generator ─────────────────────────
_IMG_ENHANCE_SYSTEM = (
    "You are an expert AI image prompt engineer. "
    "Your job is to rewrite the user's image prompt into a highly detailed, "
    "professional-grade prompt optimized for AI image generation. "
    "Rules:\n"
    "- Expand vague descriptions into rich visual detail (lighting, style, mood, camera angle, color palette, texture)\n"
    "- Add cinematic/photographic quality keywords when appropriate\n"
    "- Keep the original intent and subject — do NOT change what the user wants\n"
    "- Output ONLY the enhanced prompt, no explanation, no prefix, no quotes\n"
    "- Max 300 words\n"
    "- If the input is already detailed, refine and polish it"
)

def _enhance_prompt(raw_prompt: str) -> str:
    """Enhance prompt via LLM sebelum dikirim ke image API."""
    try:
        import urllib.request as _ur, json as _json
        # Pakai GPTX endpoint (sudah ada di bot)
        key = _get_agnes_key()
        payload = _json.dumps({
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": _IMG_ENHANCE_SYSTEM},
                {"role": "user", "content": raw_prompt}
            ],
            "max_tokens": 400,
            "temperature": 0.7
        }).encode()
        req = _ur.Request(
            _AGNES_BASE + "/chat/completions",
            data=payload,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        )
        with _ur.urlopen(req, timeout=20) as r:
            d = _json.loads(r.read())
        enhanced = d["choices"][0]["message"]["content"].strip()
        return enhanced if enhanced else raw_prompt
    except Exception:
        return raw_prompt  # fallback ke prompt asli kalau gagal

def _sdxl_txt2img_sync(prompt, negative="", width=1024, height=1024, steps=30, cfg=7):
    import base64 as _b64
    import requests as _req
    headers_base = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 (compatible; StabilityBot/1.0)"
    }
    payload = {
        "text_prompts": [
            {"text": prompt, "weight": 1},
            {"text": negative or "blurry, bad quality, watermark", "weight": -1}
        ],
        "cfg_scale": cfg, "width": width, "height": height,
        "samples": 1, "steps": steps
    }
    last_err = None
    for _ in range(len(_SDXL_KEYS)):
        key = _get_sdxl_key()
        try:
            r = _req.post(
                f"{_SDXL_BASE}/generation/{_SDXL_ENGINE}/text-to-image",
                headers={**headers_base, "Authorization": f"Bearer {key}"},
                json=payload, timeout=90
            )
            if r.status_code in (401, 403):
                last_err = f"HTTP {r.status_code} key={key[:16]}..."
                continue
            r.raise_for_status()
            d = r.json()
            return _b64.b64decode(d["artifacts"][0]["base64"])
        except _req.exceptions.HTTPError as e:
            last_err = str(e)
            continue
    raise Exception(f"Semua key gagal: {last_err}")

def _sdxl_img2img_sync(img_bytes, prompt, negative="", strength=0.35, steps=30, cfg=7):
    import base64 as _b64
    import requests as _req
    data = {
        "init_image_mode": "IMAGE_STRENGTH",
        "image_strength": str(strength),
        "text_prompts[0][text]": prompt,
        "text_prompts[0][weight]": "1",
        "text_prompts[1][text]": negative or "blurry, bad quality, watermark",
        "text_prompts[1][weight]": "-1",
        "cfg_scale": str(cfg),
        "samples": "1",
        "steps": str(steps),
    }
    last_err = None
    for _ in range(len(_SDXL_KEYS)):
        key = _get_sdxl_key()
        try:
            resp = _req.post(
                f"{_SDXL_BASE}/generation/{_SDXL_ENGINE}/image-to-image",
                headers={"Authorization": f"Bearer {key}", "Accept": "application/json",
                         "User-Agent": "Mozilla/5.0 (compatible; StabilityBot/1.0)"},
                files={"init_image": ("image.png", img_bytes, "image/png")},
                data=data, timeout=90
            )
            if resp.status_code in (401, 403):
                last_err = f"HTTP {resp.status_code}"
                continue
            resp.raise_for_status()
            return _b64.b64decode(resp.json()["artifacts"][0]["base64"])
        except _req.exceptions.HTTPError as e:
            last_err = str(e)
            continue
    raise Exception(f"Semua key gagal: {last_err}")

def _sdxl_inpaint_sync(img_bytes, mask_bytes, prompt, negative="", steps=30, cfg=7):
    import base64 as _b64
    import requests as _req
    data = {
        "mask_source": "MASK_IMAGE_WHITE",
        "text_prompts[0][text]": prompt,
        "text_prompts[0][weight]": "1",
        "text_prompts[1][text]": negative or "blurry, bad quality",
        "text_prompts[1][weight]": "-1",
        "cfg_scale": str(cfg),
        "samples": "1",
        "steps": str(steps),
    }
    last_err = None
    for _ in range(len(_SDXL_KEYS)):
        key = _get_sdxl_key()
        try:
            resp = _req.post(
                f"{_SDXL_BASE}/generation/{_SDXL_ENGINE}/image-to-image/masking",
                headers={"Authorization": f"Bearer {key}", "Accept": "application/json",
                         "User-Agent": "Mozilla/5.0 (compatible; StabilityBot/1.0)"},
                files={
                    "init_image": ("image.png", img_bytes, "image/png"),
                    "mask_image":  ("mask.png",  mask_bytes, "image/png"),
                },
                data=data, timeout=90
            )
            if resp.status_code in (401, 403):
                last_err = f"HTTP {resp.status_code}"
                continue
            resp.raise_for_status()
            return _b64.b64decode(resp.json()["artifacts"][0]["base64"])
        except _req.exceptions.HTTPError as e:
            last_err = str(e)
            continue
    raise Exception(f"Semua key gagal: {last_err}")

# ── /sdxl — Text to Image SDXL ───────────────────────────────────────────────
@app.on_message(cmd("stability"))
async def sdxl_handler(client, message):
    import io as _io
    args = get_args(message).strip()
    if not args:
        return await _bot_reply(message,
            "🎨 **Stability AI**\n\n"
            "Usage: `/stability <prompt>`\n"
            "Negative: `/stability <prompt> | <negative>`\n"
            "Size: `/stability 1792x1024 <prompt>`\n\n"
            "Ukuran valid:\n"
            "`1024x1024` `1152x896` `896x1152`\n"
            "`1216x832` `832x1216` `1344x768`\n"
            "`768x1344` `1536x640` `640x1536`\n"
            "`1792x1024` `1024x1792`\n\n"
            "Contoh:\n"
            "`/stability sunset pantai bali aesthetic`\n"
            "`/stability 1792x1024 futuristic city | cartoon, blurry`"
        )
    valid_sizes = {
        "1024x1024","1152x896","896x1152","1216x832","832x1216",
        "1344x768","768x1344","1536x640","640x1536","1792x1024","1024x1792"
    }
    width, height = 1024, 1024
    parts = args.split(None, 1)
    if parts[0] in valid_sizes:
        w, h = parts[0].split("x")
        width, height = int(w), int(h)
        args = parts[1] if len(parts) > 1 else ""
    if not args:
        return await _bot_reply(message, "❌ Prompt kosong!")
    # split negative
    prompt, negative = (args.split("|", 1) + [""])[:2]
    prompt, negative = prompt.strip(), negative.strip()
    wait = await _send_loading(message, f"🎨 _Generating..._\n`{prompt[:80]}`")
    try:
        loop = asyncio.get_event_loop()
        img_bytes = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: _sdxl_txt2img_sync(prompt, negative, width, height)),
            timeout=120
        )
        await wait.delete()
        cap = f"🎨 `{prompt[:200]}`"
        if negative:
            cap += f"\n➖ `{negative[:100]}`"
        cap += f"\n`{width}x{height}`"
        await message.reply_photo(_io.BytesIO(img_bytes), caption=cap)
    except asyncio.TimeoutError:
        await _edit_or_reply(wait, "⏱️ Timeout, coba lagi.")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ── /sdxli2i — Image to Image SDXL ───────────────────────────────────────────
@app.on_message(cmd("stability2img", "stabilityi2i"))
async def sdxl_i2i_handler(client, message):
    import io as _io
    prompt = get_args(message).strip()
    # Harus reply ke foto
    replied = message.reply_to_message
    if not replied or not replied.photo:
        return await _bot_reply(message,
            "🖼️ **Stability Image-to-Image**\n\n"
            "Reply ke foto lalu ketik:\n"
            "`/stability2img <prompt>`\n"
            "Dengan negative: `/sdxli2i <prompt> | <negative>`\n\n"
            "Contoh: `/stability2img make it anime style | realistic`"
        )
    if not prompt:
        return await _bot_reply(message, "❌ Prompt kosong!")
    prompt, negative = (prompt.split("|", 1) + [""])[:2]
    prompt, negative = prompt.strip(), negative.strip()
    wait = await _send_loading(message, f"🖼️ _Processing..._\n`{prompt[:80]}`")
    try:
        # Download foto
        photo_file = await replied.download(in_memory=True)
        img_bytes = bytes(photo_file.getbuffer())
        loop = asyncio.get_event_loop()
        out_bytes = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: _sdxl_img2img_sync(img_bytes, prompt, negative)),
            timeout=120
        )
        await wait.delete()
        cap = f"🖼️ `{prompt[:200]}`"
        if negative:
            cap += f"\n➖ `{negative[:100]}`"
        await message.reply_photo(_io.BytesIO(out_bytes), caption=cap)
    except asyncio.TimeoutError:
        await _edit_or_reply(wait, "⏱️ Timeout, coba lagi.")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ── /sdxlinpaint — Inpainting SDXL ───────────────────────────────────────────
@app.on_message(cmd("stabilityinpaint"))
async def sdxl_inpaint_handler(client, message):
    import io as _io
    args = get_args(message).strip()
    if not args:
        return await _bot_reply(message,
            "🎭 **Stability Inpainting**\n\n"
            "Cara pakai:\n"
            "1. Kirim 2 foto: gambar asli + mask (putih = area yang diedit)\n"
            "2. Reply ke gambar asli, forward mask sebagai caption\n\n"
            "Format: `/stabilityinpaint <prompt> | mask_url=<url_mask>`\n\n"
            "Atau reply foto + ketik:\n"
            "`/stabilityinpaint <prompt>`\n"
            "_(mask otomatis dibuat dari area terang)_"
        )
    replied = message.reply_to_message
    if not replied or not replied.photo:
        return await _bot_reply(message, "❌ Reply ke foto dulu!")
    prompt, negative = (args.split("|", 1) + [""])[:2]
    prompt, negative = prompt.strip(), negative.strip()
    wait = await _send_loading(message, f"🎭 _Inpainting..._\n`{prompt[:80]}`")
    try:
        from PIL import Image as _PIL
        photo_file = await replied.download(in_memory=True)
        img_bytes = bytes(photo_file.getbuffer())
        # Auto-generate mask: area terang jadi putih
        img = _PIL.open(_io.BytesIO(img_bytes)).convert("L")
        mask = img.point(lambda p: 255 if p > 200 else 0)
        mask_buf = _io.BytesIO()
        mask.save(mask_buf, "PNG")
        mask_bytes = mask_buf.getvalue()
        loop = asyncio.get_event_loop()
        out_bytes = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: _sdxl_inpaint_sync(img_bytes, mask_bytes, prompt, negative)),
            timeout=120
        )
        await wait.delete()
        cap = f"🎭 `{prompt[:200]}`"
        if negative:
            cap += f"\n➖ `{negative[:100]}`"
        await message.reply_photo(_io.BytesIO(out_bytes), caption=cap)
    except asyncio.TimeoutError:
        await _edit_or_reply(wait, "⏱️ Timeout, coba lagi.")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── AGNES AI ─────────────────────────────────────────────────────────────────
# Model mapping (disembunyikan dari user — tampil sebagai nama internal)
_AGNES_CHAT_MODELS = {
    "flash":  "agnes-2.0-flash",
    "lite":   "agnes-1.5-flash",
}
_AGNES_IMG_MODELS = {
    "v1":  "agnes-image-2.0-flash",
    "v2":  "agnes-image-2.1-flash",
}
_AGNES_KEYS = [
    "sk-ISDXI9HeceeYsutEuyl0i7y2733MUd79D4uAQheX536yfHcN",
    "sk-Anqisg4cH3gJwF8x7RA7EiPlQlBXQdJBA01y01EBtzjYRRd6",
    "sk-LcP2PXgPk3b5EPTIcpFiAfPuc4cLzI6KmkoE4xdcF1A8iCFL",
    "sk-VjoxiMmpwdRJ9IUELuObXUaHbqJPVD9Bc0Hsvvq114H875ja",
    "sk-DaOHxqedGTivtb5ORW54HMU5oz14iO078yYhl6ege5T4n9rD",
    "sk-ksLzPKH2TOuvppAmLSqEfrA9XnyqdgQ2biqKkQPOVnh2wNAq",
    "sk-2OZmF782RVaLQ1ryRdq7nqqUrvDObiASFm0HdQcnZkrioXc8",
    "sk-jjQkHaIF2HCnWjNZVKMsdDARGOyHcuGGpQPrQrAXwm2oGGIv",
    "sk-ZZ8r75GTGgro7VHbYRVYnzh34dTotBMAQAEWOvJXC6uzHnA1",
]
_AGNES_BASE = "https://apihub.agnes-ai.com/v1"
_agnes_key_idx = 0
_agnes_key_lock = threading.Lock()

def _get_agnes_key():
    global _agnes_key_idx
    with _agnes_key_lock:
        key = _AGNES_KEYS[_agnes_key_idx % len(_AGNES_KEYS)]
        _agnes_key_idx += 1
        return key

_agnes_sessions = {}  # uid -> list of {role, content}

def _agnes_chat_sync(model, messages):
    key = _get_agnes_key()
    payload = json.dumps({"model": model, "messages": messages, "max_tokens": 2048}).encode()
    req = urllib.request.Request(
        _AGNES_BASE + "/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read())
    return data["choices"][0]["message"]["content"]

def _agnes_img_sync(model, prompt, size="1024x1024"):
    key = _get_agnes_key()
    payload = json.dumps({"model": model, "prompt": prompt, "n": 1, "size": size}).encode()
    req = urllib.request.Request(
        _AGNES_BASE + "/images/generations",
        data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=90) as r:
        data = json.loads(r.read())
    url = data["data"][0]["url"]
    # download image bytes
    img_req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(img_req, timeout=30) as r:
        return r.read(), url

def _agnes_video_create_sync(prompt, size="480p"):
    """Submit video generation task, return task_id."""
    key = _get_agnes_key()
    payload = json.dumps({"model": "agnes-video-v2.0", "prompt": prompt, "size": size}).encode()
    req = urllib.request.Request(
        _AGNES_BASE + "/video/generations",
        data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read())
    return data.get("task_id") or data.get("id"), key

def _agnes_video_poll_sync(task_id, key, max_wait=300, interval=8):
    """Poll until SUCCESS or FAILED. Returns (video_url, status)."""
    import time as _time
    elapsed = 0
    while elapsed < max_wait:
        _time.sleep(interval)
        elapsed += interval
        req = urllib.request.Request(
            f"{_AGNES_BASE}/video/generations/{task_id}",
            headers={"Authorization": f"Bearer {key}"}
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
        data = d.get("data", d)
        status = data.get("status", "").upper()
        if status == "SUCCESS":
            # URL ada di data.data.remixed_from_video_id
            inner = data.get("data", {})
            url = inner.get("remixed_from_video_id") or data.get("result_url", "")
            return url, "SUCCESS"
        if status in ("FAILED", "ERROR"):
            return None, status
    return None, "TIMEOUT"

def _agnes_video_download_sync(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

# ── /ai2 — Chat agnes-2.0-flash (alias: /flash) ──────────────────────────────
@app.on_message(cmd("ai2", "flash"))
async def agnes_flash_handler(client, message):
    uid = message.from_user.id
    text = get_args(message).strip()
    if not text:
        return await _bot_reply(message,
            "💬 **AI Chat** — Fast & Smart\n\n"
            "Usage: `/ai2 <pesan>`\n"
            "Clear: `/ai2clr`\n"
            "Lite:  `/ai2lite <pesan>`"
        )
    _agnes_sessions.setdefault(uid, [])
    _agnes_sessions[uid].append({"role": "user", "content": text})
    wait = await _send_loading(message, "💬 _Thinking..._")
    try:
        loop = asyncio.get_event_loop()
        reply = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: _agnes_chat_sync(_AGNES_CHAT_MODELS["flash"], _agnes_sessions[uid])),
            timeout=60
        )
        _agnes_sessions[uid].append({"role": "assistant", "content": reply})
        await wait.delete()
        await _bot_reply(message, reply)
    except asyncio.TimeoutError:
        await _edit_or_reply(wait, "⏱️ Timeout, coba lagi.")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ── /ai2lite — Chat agnes-1.5-flash ──────────────────────────────────────────
@app.on_message(cmd("ai2lite", "flashlite"))
async def agnes_lite_handler(client, message):
    uid = message.from_user.id
    text = get_args(message).strip()
    if not text:
        return await _bot_reply(message, "Usage: `/ai2lite <pesan>`")
    _agnes_sessions.setdefault(uid, [])
    _agnes_sessions[uid].append({"role": "user", "content": text})
    wait = await _send_loading(message, "💬 _Thinking..._")
    try:
        loop = asyncio.get_event_loop()
        reply = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: _agnes_chat_sync(_AGNES_CHAT_MODELS["lite"], _agnes_sessions[uid])),
            timeout=60
        )
        _agnes_sessions[uid].append({"role": "assistant", "content": reply})
        await wait.delete()
        await _bot_reply(message, reply)
    except asyncio.TimeoutError:
        await _edit_or_reply(wait, "⏱️ Timeout, coba lagi.")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ── /ai2clr — Clear session ───────────────────────────────────────────────────
@app.on_message(cmd("ai2clr", "flashclr"))
async def agnes_clr_handler(client, message):
    uid = message.from_user.id
    _agnes_sessions.pop(uid, None)
    await _bot_reply(message, "🗑️ Chat history cleared!")

# ── /gen — Image gen v1 (agnes-image-2.0-flash) ───────────────────────────────
@app.on_message(cmd("ai2img", "ai2imagine"))
async def agnes_gen_handler(client, message):
    import io as _io
    args = get_args(message).strip()
    if not args:
        return await _bot_reply(message,
            "🖼️ **Image Generator**\n\n"
            "Usage: `/ai2img <prompt>`\n"
            "Size:  `/ai2img 512x512 <prompt>`\n"
            "HD:    `/ai2imghd <prompt>`\n\n"
            "Contoh: `/ai2img sunset pantai bali`"
        )
    valid_sizes = {"256x256","512x512","1024x1024","1792x1024","1024x1792"}
    size = "1024x1024"
    parts = args.split(None, 1)
    if parts[0] in valid_sizes:
        size, args = parts[0], (parts[1] if len(parts)>1 else "")
    if not args:
        return await _bot_reply(message, "❌ Prompt kosong!")
    wait = await _send_loading(message, f"🖼️ _Generating..._\n`{args[:80]}`")
    try:
        loop = asyncio.get_event_loop()
        enhanced = await loop.run_in_executor(None, lambda: _enhance_prompt(args))
        img_bytes, _ = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: _agnes_img_sync(_AGNES_IMG_MODELS["v1"], enhanced, size)),
            timeout=120
        )
        await wait.delete()
        await message.reply_photo(_io.BytesIO(img_bytes), caption=f"🖼️ `{args[:200]}`\n`{size}`")
    except asyncio.TimeoutError:
        await _edit_or_reply(wait, "⏱️ Timeout — server sibuk, coba lagi.")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ── /genhd — Image gen v2 (agnes-image-2.1-flash) ────────────────────────────
@app.on_message(cmd("genhd", "ai2imghd"))
async def agnes_genhd_handler(client, message):
    import io as _io
    args = get_args(message).strip()
    if not args:
        return await _bot_reply(message,
            "🖼️ **Image Generator HD**\n\n"
            "Usage: `/genhd <prompt>`\n"
            "Size:  `/genhd 1792x1024 <prompt>`\n\n"
            "Contoh: `/genhd futuristic tokyo city aerial view`"
        )
    valid_sizes = {"256x256","512x512","1024x1024","1792x1024","1024x1792"}
    size = "1024x1024"
    parts = args.split(None, 1)
    if parts[0] in valid_sizes:
        size, args = parts[0], (parts[1] if len(parts)>1 else "")
    if not args:
        return await _bot_reply(message, "❌ Prompt kosong!")
    wait = await _send_loading(message, f"✨ _Generating HD..._\n`{args[:80]}`")
    try:
        loop = asyncio.get_event_loop()
        enhanced = await loop.run_in_executor(None, lambda: _enhance_prompt(args))
        img_bytes, _ = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: _agnes_img_sync(_AGNES_IMG_MODELS["v2"], enhanced, size)),
            timeout=120
        )
        await wait.delete()
        await message.reply_photo(_io.BytesIO(img_bytes), caption=f"✨ `{args[:200]}`\n`{size}` · HD")
    except asyncio.TimeoutError:
        await _edit_or_reply(wait, "⏱️ Timeout — server sibuk, coba lagi.")
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ── /genvid — Video generation (agnes-video-v2.0) ────────────────────────────
@app.on_message(cmd("genvid", "vid", "video"))
async def agnes_video_handler(client, message):
    import io as _io
    args = get_args(message).strip()
    if not args:
        return await _bot_reply(message,
            "🎬 **Video Generator**\n\n"
            "Usage: `/genvid <prompt>`\n\n"
            "Contoh:\n"
            "`/genvid a cat running on beach at sunset`\n"
            "`/genvid futuristic city timelapse`\n\n"
            "⏳ _Proses ~2-5 menit, bot akan kirim hasilnya otomatis._"
        )
    wait = await _send_loading(message, f"🎬 _Submitting video task..._\n`{args[:80]}`")
    try:
        loop = asyncio.get_event_loop()
        # Submit task
        task_id, key = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: _agnes_video_create_sync(args)),
            timeout=350
        )
        await _edit_or_reply(wait, f"🎬 _Video sedang dirender..._\n`{args[:80]}`\n\n⏳ Task: `{task_id[:20]}...`\n_Estimasi 2-5 menit_")
        # Poll
        video_url, status = await loop.run_in_executor(
            None, lambda: _agnes_video_poll_sync(task_id, key, max_wait=900, interval=10)
        )
        if status != "SUCCESS" or not video_url:
            return await _edit_or_reply(wait, f"❌ Video gagal: `{status}`")
        # Download
        await _edit_or_reply(wait, "📥 _Downloading video..._")
        vid_bytes = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: _agnes_video_download_sync(video_url)),
            timeout=90
        )
        import tempfile, os as _os
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
            tf.write(vid_bytes)
            tmp_path = tf.name
        try:
            await wait.delete()
            await message.reply_video(
                tmp_path,
                caption=f"🎬 `{args[:200]}`",
            )
        finally:
            _os.unlink(tmp_path)
    except asyncio.TimeoutError:
        import traceback as _tb
        await _edit_or_reply(wait, f"⏱️ Timeout di: `{_tb.format_exc()[-300:]}`")
    except Exception as e:
        import traceback as _tb
        await _edit_or_reply(wait, f"❌ `{_tb.format_exc()[-400:]}`")

@app.on_message(cmd("tts"))
async def tts_handler(client, message):
    text=""
    if not get_args(message): text=get_args(message)
    elif message.reply_to_message and (message.reply_to_message.text or message.reply_to_message.caption):
        text=(message.reply_to_message.text or message.reply_to_message.caption).strip()
    if not text: return await _bot_reply(message, f"Usage: `/tts <teks>` atau reply ke teks")
    text=clean_ai_text(text)
    await _bot_reply(message, f"🔊")
    try:
        audio=await tts_generate(text)
        import io; af=io.BytesIO(audio); af.name="tts.mp3"
        await message.reply_voice(af)
        pass  # bot cannot delete user messages
    except Exception as e:
        await _bot_reply(message, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("addsudo"))
async def addsudo_handler(client, message):
    if not is_owner(message.from_user.id): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user atau `.addsudo <id>`")
    if is_owner(t.id): return await _bot_reply(message, f"Dia udah owner bro!")
    add_sudo(t.id); await _bot_reply(message, f"✅ **{esc(t.first_name)}** ditambahkan sebagai sudo!")

@app.on_message(cmd("delsudo"))
async def delsudo_handler(client, message):
    if not is_owner(message.from_user.id): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user atau `.delsudo <id>`")
    del_sudo(t.id); await _bot_reply(message, f"✅ **{esc(t.first_name)}** dihapus dari sudo!")

@app.on_message(cmd("sudolist"))
async def sudolist_handler(client, message):
    if not is_owner(message.from_user.id): return
    sudos=load_sudo()
    if not sudos: return await _bot_reply(message, f"Belum ada sudo user!")
    lines=[]
    for uid in sudos:
        try: u=await client.get_users(uid); lines.append(f"• **{esc(u.first_name)}** (`{uid}`)")
        except: lines.append(f"• `{uid}`")
    await _bot_reply(message, f"🔰 **Sudo Users:**\n\n"+"\n".join(lines))

# ─── BROADCAST ─────────────────────────────────────────────────────────────
@app.on_message(cmd("broadcast"))
async def broadcast_handler(client, message):
    if not is_owner(message.from_user.id): return
    if not message.reply_to_message: return await _bot_reply(message, f"Reply ke pesan yang mau di-broadcast!")
    sudos=load_sudo()
    if not sudos: return await _bot_reply(message, f"Tidak ada sudo user!")
    await _bot_reply(message, f"📢 _Broadcasting ke {len(sudos)} user..._"); ok=0; fail=0
    for uid in sudos:
        try: await message.reply_to_message.forward(uid); ok+=1
        except: fail+=1
        await asyncio.sleep(0.5)
    await _bot_reply(message, f"📢 **Broadcast selesai!**\n\n✅ Berhasil: {ok}\n❌ Gagal: {fail}")

# ─── SHELL COMMANDS ────────────────────────────────────────────────────────
@app.on_message(cmd("r","run","exec","sh","bash"))
async def run_handler(client, message):
    if not is_owner(message.from_user.id): return
    global cwd
    cmd_str=get_args(message)
    if not cmd_str: return await _bot_reply(message, f"Usage: `/run <command>`")
    wait=await _bot_reply(message, f"⏳ `{esc(cmd_str)}`")
    stdout,stderr,code=await asyncio.get_event_loop().run_in_executor(None,run_cmd,cmd_str,cwd)
    out=stdout+("\nSTDERR:\n"+stderr if stderr else "")
    if not out.strip(): out="(no output)"
    try: await wait.edit_text(f"{'✅' if code==0 else '⚠️'} **Exit: {code}**\n\n```\n{esc(out[:3500])}\n```")
    except: await _bot_reply(message, f"{'✅' if code==0 else '⚠️'} **Exit: {code}**\n\n```\n{esc(out[:3500])}\n```")

@app.on_message(cmd("cd"))
async def cd_handler(client, message):
    if not is_owner(message.from_user.id): return
    global cwd
    target=Path(get_args(message)) if get_args(message) else Path.home()
    if not target.is_absolute(): target=cwd/target
    target=target.resolve()
    if target.is_dir(): cwd=target; await _bot_reply(message, f"📂 `{esc(cwd)}`")
    else: await _bot_reply(message, f"❌ Bukan direktori: `{esc(target)}`")

@app.on_message(cmd("ls"))
async def ls_handler(client, message):
    if not is_owner(message.from_user.id): return
    target=((cwd/get_args(message)) if not get_args(message) else cwd).resolve()
    try:
        items=sorted(target.iterdir(),key=lambda p:(p.is_file(),p.name))
        lines=["📁 "+i.name+"/" if i.is_dir() else "🔗 "+i.name if i.is_symlink() else f"📄 {i.name} ({human(i.stat().st_size)})" for i in items]
        await _bot_reply(message, f"**📂 {esc(target)}**\n\n```\n{chr(10).join(lines) or '(empty)'}\n```")
    except Exception as e: await _bot_reply(message, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("cat"))
async def cat_handler(client, message):
    if not is_owner(message.from_user.id): return
    if not get_args(message): return await _bot_reply(message, f"Usage: `/cat <file>`")
    fp=(cwd/get_args(message)).resolve()
    try: await _bot_reply(message, f"**📄 {esc(fp)}**\n\n```\n{esc(fp.read_text(errors='replace')[:3500])}\n```")
    except Exception as e: await _bot_reply(message, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("dl","download"))
async def dl_handler(client, message):
    if not is_owner(message.from_user.id): return
    if not get_args(message): return await _bot_reply(message, f"Usage: `/dl <file>`")
    fp=(cwd/get_args(message)).resolve()
    if not fp.exists(): return await _bot_reply(message, f"❌ File tidak ditemukan!")
    if fp.stat().st_size>50*1024*1024: return await _bot_reply(message, f"❌ File terlalu besar (max 50MB)")
    await message.reply_document(str(fp),caption=f"📥 `{fp.name}`")

@app.on_message(cmd("upload"))
async def upload_handler(client, message):
    if not is_owner(message.from_user.id): return
    t=message.reply_to_message
    if not t: return await _bot_reply(message, f"Reply ke file bro!")
    media=t.document or t.video or t.audio or t.photo
    if not media: return await _bot_reply(message, f"Reply ke file yang valid!")
    wait=await _send_loading(message, "⏳ _Downloading..._")
    try:
        path=await client.download_media(media,file_name=str(cwd)+"/")
        await _edit_or_reply(wait, f"✅ Disimpan:\n`{esc(path)}`")
    except Exception as e: await _bot_reply(message, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("ps"))
async def ps_handler(client, message):
    if not is_owner(message.from_user.id): return
    stdout,_,_=run_cmd("ps aux --no-headers 2>/dev/null | head -20")
    await _bot_reply(message, f"```\n{esc(stdout)}\n```")

@app.on_message(cmd("kill"))
async def kill_handler(client, message):
    if not is_owner(message.from_user.id): return
    if not get_args(message): return await _bot_reply(message, "Usage: `/kill <pid>` atau `/kill <pid> <signal>`")
    kill_parts=get_args(message).split(); pid=kill_parts[0]; sig=kill_parts[1] if len(kill_parts)>1 else "15"
    _,stderr,code=run_cmd(f"kill -{sig} {pid}")
    await _bot_reply(message, f"✅ Killed {pid}" if code==0 else f"❌ `{esc(stderr)}`")

@app.on_message(cmd("env"))
async def env_handler(client, message):
    if not is_owner(message.from_user.id): return
    if not get_args(message): await _bot_reply(message, f"`{esc(parts[1])}` = `{esc(os.environ.get(get_args(message),'(not set)'))}`")
    else:
        env_str="\n".join(f"{k}={v}" for k,v in os.environ.items())[:3000]
        await _bot_reply(message, f"```\n{esc(env_str)}\n```")

@app.on_message(cmd("cron"))
async def cron_handler(client, message):
    if not is_owner(message.from_user.id): return
    stdout,_,_=run_cmd("crontab -l 2>/dev/null || echo '(no crontab)'")
    await _bot_reply(message, f"**📅 Crontab:**\n```\n{esc(stdout)}\n```")

# ─── RESTART & UPDATE ──────────────────────────────────────────────────────
@app.on_message(cmd("cancel"))
async def cancel_handler(client, message):
    uid=message.from_user.id
    if uid in pending_actions:
        del pending_actions[uid]
        await _bot_reply(message, "❌ Dibatalkan.")
    else:
        await _bot_reply(message, "Tidak ada aksi yang perlu dibatalkan.")

@app.on_message(cmd("restart"))
async def restart_handler(client, message):
    if not is_owner(message.from_user.id): return
    await _bot_reply(message, f"🔄 **Restarting...**"); await asyncio.sleep(1)
    os.execv(sys.executable,[sys.executable]+sys.argv)

@app.on_message(cmd("update"))
async def update_handler(client, message):
    if not is_owner(message.from_user.id): return
    t=message.reply_to_message
    if not t: return await _bot_reply(message, f"📥 **Update Bot**\n\n1. Kirim file `bot.py` baru\n2. Reply file → ketik `/update`")
    doc=t.document
    if not doc or not doc.file_name.endswith(".py"): return await _bot_reply(message, f"❌ Reply ke file `/py` bro!")
    wait=await _send_loading(message, "⏳ _Download & validasi..._")
    try:
        path=await client.download_media(doc,in_memory=True)
        new_code=path.getvalue().decode("utf-8")
        import ast as _ast; _ast.parse(new_code)
        bot_file=Path(__file__)
        (bot_file.parent/"bot.py.bak").write_text(bot_file.read_text())
        bot_file.write_text(new_code)
        await _edit_or_reply(wait, f"✅ **Update berhasil! Restarting...**")
        await asyncio.sleep(2); os.execv(sys.executable,[sys.executable]+sys.argv)
    except SyntaxError as e: await _bot_reply(message, f"❌ **Syntax error!**\n`{esc(str(e))}`")
    except Exception as e: await _bot_reply(message, f"❌ Gagal: `{esc(str(e))}`")

@app.on_message(cmd("addtoken"))
async def addtoken_handler(client, message):
    if not is_owner(message.from_user.id): return
    if not get_args(message): return await _bot_reply(message, f"🔑 **Ganti Token**\n\nUsage: `/addtoken <token_baru>`")
    new_token=get_args(message); wait=await _send_loading(message, "🔍 _Validasi token..._")
    try:
        url=f"https://api.telegram.org/bot{new_token}/getMe"
        data=json.loads(await asyncio.get_event_loop().run_in_executor(None,http_get,url))
        return await _edit_or_reply(wait, f"❌ Token tidak valid!")
        bot_info=data["result"]
        env_file=BASE_DIR/".env"
        if env_file.exists():
            content=env_file.read_text()
            content=re.sub(r'^BOT_TOKEN=.*$',f'BOT_TOKEN={new_token}',content,flags=re.MULTILINE)
            env_file.write_text(content)
        await _bot_reply(message, 
            f"✅ **Token valid!**\n\nBot: **{esc(bot_info.get('first_name','?'))}** (@{bot_info.get('username','?')})\n\n_Restart bot untuk apply._",
            reply_markup=ikb([[btn("🔄 Restart","adm_restart",style="danger")]])
        )
    except Exception as e: await _bot_reply(message, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("setsave"))
async def setsave_handler(client, message):
    if not is_owner(message.from_user.id): return
    if not get_args(message): return await _bot_reply(message, f"📢 Log Channel: `{get_config('save_log_chat') or 'Belum diset'}`\nUsage: `/setsave @username`")
    target=get_args(message)
    if target.lower()=="off": set_config("save_log_chat",None); return await _bot_reply(message, f"✅ Log channel dinonaktifkan.")
    set_config("save_log_chat",target); await _bot_reply(message, f"✅ Log channel: `{esc(target)}`")

# ─── ADMIN PANEL (text only — bot tidak support callback query) ─────────
@app.on_message(cmd("admin"))
async def admin_handler(client, message):
    if not is_owner(message.from_user.id): return
    apis=load_apis(); cf_apis=load_cf_apis()
    aktif_g=sum(1 for a in apis if a.get("status")=="valid")
    aktif_c=sum(1 for a in cf_apis if a.get("status")=="valid")
    import platform
    mem,_,_=run_cmd("free -m 2>/dev/null | grep Mem | awk '{print $3\"/\"$2\" MB\"}' || echo '?'")
    disk,_,_=run_cmd("df -h / 2>/dev/null | tail -1 | awk '{print $3\"/\"$2}'")
    await _bot_reply(message, 
        f"🛠 **Admin Panel — {BOT_NAME}**\n\n"
        f"⏱ Uptime : `{uptime_str()}`\n"
        f"🖥 Host   : `{get_host()}`\n"
        f"🐍 Python : `{sys.version.split()[0]}`\n"
        f"💾 Disk   : `{disk.strip()}`\n"
        f"🧠 Mem    : `{mem.strip()}`\n\n"
        f"🔑 Gemini : `{aktif_g}/{len(apis)} aktif`\n"
        f"☁️ CF     : `{aktif_c}/{len(cf_apis)} aktif`\n"
        f"🔰 Sudo   : `{len(load_sudo())} user`\n\n"
        f"**Commands:**\n"
        f"`.apiplus <key>` — tambah Gemini key\n"
        f"`.cfapiplus <id>+<token>` — tambah CF\n"
        f"`.addsudo <id>` — tambah sudo\n"
        f"`/restart` — restart bot\n"
        f"`/update` — update bot.py"
    )



# ═══════════════════════════════════════════════════════════════════════════
# ─── PUBLIC TOOLS ──────────────────────────────────────────────────────────
# ═══════════════════════════════════════════════════════════════════════════

# ─── ANIME ─────────────────────────────────────────────────────────────────
@app.on_message(cmd("anime"))
async def anime_handler(client, message):
    query=get_args(message)
    if not query: return await _bot_reply(message,"Usage: /anime <judul>")
    wait=await _send_loading(message,"🎌 _Nyari anime..._")
    try:
        url=f"https://api.jikan.moe/v4/anime?q={urllib.parse.quote(query)}&limit=5&sfw=true"
        data=json.loads(http_get(url))
        results=data.get("data",[])
        if not results: return await _edit_or_reply(wait,"❌ Anime tidak ditemukan!")
        a=results[0]
        title=a.get("title","?"); title_en=a.get("title_english") or ""
        score=a.get("score","?"); eps=a.get("episodes","?")
        status=a.get("status","?"); aired=a.get("aired",{}).get("string","?")
        synopsis=(a.get("synopsis") or "")[:300]
        genres=", ".join(g["name"] for g in a.get("genres",[])[:4])
        mal_url=a.get("url","")
        text=(
            f"🎌 **{esc(title)}**"
            + (f" | _{esc(title_en)}_" if title_en and title_en!=title else "") + "\n\n"
            f"⭐ Score   : `{score}`\n"
            f"📺 Episode : `{eps}`\n"
            f"📌 Status  : `{status}`\n"
            f"📅 Tayang  : `{aired}`\n"
            f"🏷 Genre   : {esc(genres)}\n\n"
            f"📝 _{esc(synopsis)}..._\n\n"
            f"🔗 [MyAnimeList]({mal_url})"
        )
        img=a.get("images",{}).get("jpg",{}).get("large_image_url","")
        if img:
            import io as _io
            try:
                img_data=http_get(img)
                await wait.delete()
                await message.reply_photo(_io.BytesIO(img_data),caption=text)
                return
            except: pass
        await _edit_or_reply(wait,text)
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

@app.on_message(cmd("manga"))
async def manga_handler(client, message):
    query=get_args(message)
    if not query: return await _bot_reply(message,"Usage: /manga <judul>")
    wait=await _send_loading(message,"📚 _Nyari manga..._")
    try:
        url=f"https://api.jikan.moe/v4/manga?q={urllib.parse.quote(query)}&limit=1"
        data=json.loads(http_get(url))
        results=data.get("data",[])
        if not results: return await _edit_or_reply(wait,"❌ Manga tidak ditemukan!")
        m=results[0]
        title=m.get("title","?"); score=m.get("score","?")
        status=m.get("status","?"); vols=m.get("volumes","?"); chaps=m.get("chapters","?")
        synopsis=(m.get("synopsis") or "")[:300]
        genres=", ".join(g["name"] for g in m.get("genres",[])[:4])
        text=(
            f"📚 **{esc(title)}**\n\n"
            f"⭐ Score   : `{score}`\n"
            f"📖 Chapter : `{chaps}` | Vol: `{vols}`\n"
            f"📌 Status  : `{status}`\n"
            f"🏷 Genre   : {esc(genres)}\n\n"
            f"📝 _{esc(synopsis)}..._"
        )
        await _edit_or_reply(wait,text)
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

# ─── ANIME CHARACTER ──────────────────────────────────────────────────────────
@app.on_message(cmd("char","chara","karakter"))
async def char_handler(client, message):
    import io as _io
    query = get_args(message)
    if not query: return await _bot_reply(message, "Usage: `/char <nama>`\nContoh: `/char Lelouch`")
    wait = await _send_loading(message, "🔍 _Nyari karakter..._")
    try:
        # Step 1: Search + get ID
        url = f"https://api.jikan.moe/v4/characters?q={urllib.parse.quote(query)}&order_by=favorites&sort=desc&limit=1"
        data = json.loads(http_get(url))
        results = data.get("data", [])
        if not results: return await _edit_or_reply(wait, "❌ Karakter tidak ditemukan!")

        mal_id = results[0]["mal_id"]

        # Step 2: Full data
        full_url = f"https://api.jikan.moe/v4/characters/{mal_id}/full"
        full_data = json.loads(http_get(full_url))
        c = full_data.get("data", results[0])

        name = c.get("name", "?")
        fav = c.get("favorites", 0)
        about = (c.get("about") or "").strip()
        if len(about) > 350:
            about = about[:350].rsplit(".", 1)[0] + "."

        # Anime
        anime_lines = []
        for role in c.get("anime", [])[:5]:
            r = role.get("role", "")
            anime_lines.append(f"  • {esc(role['anime']['title'])} _({r})_")

        # VA
        va_lines = []
        for v in c.get("voices", [])[:4]:
            va_lines.append(f"{esc(v['person']['name'])} ({esc(v.get('language','?'))})")

        # Build caption
        parts = [f"**{esc(name)}**", f"⭐ `{fav:,}` favorites"]
        if anime_lines:
            parts.append("\n📺 **Anime:**\n" + "\n".join(anime_lines))
        if va_lines:
            parts.append(f"\n🎙 **VA:** {', '.join(va_lines)}")
        if about:
            parts.append(f"\n📝 {esc(about)}")
        caption = "\n".join(parts)

        # Send with photo
        img_url = c.get("images", {}).get("jpg", {}).get("image_url", "")
        if img_url:
            try:
                img_data = http_get(img_url)
                await wait.delete()
                await message.reply_photo(_io.BytesIO(img_data), caption=caption)
                return
            except: pass

        await _edit_or_reply(wait, caption)
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── ANIME SCHEDULE ───────────────────────────────────────────────────────────
@app.on_message(cmd("jadwal","schedule","airing"))
async def jadwal_handler(client, message):
    args = get_args(message).strip().lower()
    DAYS_EN = {"senin":"monday","selasa":"tuesday","rabu":"wednesday","kamis":"thursday",
               "jumat":"friday","sabtu":"saturday","minggu":"sunday"}
    DAYS_ID = {"monday":"Senin","tuesday":"Selasa","wednesday":"Rabu","thursday":"Kamis",
               "friday":"Jumat","saturday":"Sabtu","sunday":"Minggu"}

    from datetime import datetime as _dt
    if args and args in DAYS_EN:
        day_en = DAYS_EN[args]
        day_id = DAYS_ID[day_en]
    else:
        day_en = _dt.utcnow().strftime("%A").lower()
        day_id = "Hari Ini"

    wait = await _send_loading(message, f"📺 _Ngambil jadwal {day_id}..._")
    try:
        url = f"https://api.jikan.moe/v4/schedules?filter={day_en}&kids=false&limit=15"
        data = json.loads(http_get(url))
        results = data.get("data", [])

        if not results:
            return await _edit_or_reply(wait, f"📺 Tidak ada anime terjadwal untuk **{day_id}**.")

        # Sort by broadcast time
        def _broadcast_sort(a):
            t = a.get("broadcast",{}).get("time","") or ""
            try:
                h,m = map(int, t.split(":"))
                return h*60 + m
            except: return 9999
        results.sort(key=_broadcast_sort)

        header = f"📺 **Jadwal Tayang Anime — {day_id}**\n_🗓 {_dt.utcnow().strftime('%d %B %Y')}_\n"
        lines = []

        for i, a in enumerate(results[:12], 1):
            title = a.get("title", "?")
            typ = a.get("type", "?"); ep = a.get("episodes") or "?"
            score = a.get("score") or "?"
            genres = ", ".join(g["name"] for g in a.get("genres", [])[:3])
            studios = ", ".join(s["name"] for s in a.get("studios", [])[:2])
            b = a.get("broadcast", {}) or {}
            b_str = b.get("string", "") or f"{b.get('time','??:??')} ({b.get('timezone','JST')})"

            line = (
                f"**`{i:2}` {esc(title)}**\n"
                f"    📡 `{esc(b_str)}` | 🎞 `{typ}` | EP:`{ep}` | ⭐`{score}`"
            )
            if genres: line += f"\n    🏷 {esc(genres)}"
            if studios: line += f" • 🏢 {esc(studios)}"
            lines.append(line)

        if lines:
            lines.append("")
            lines.append("🔍 `/jadwal senin` • `/jadwal minggu` • dll")
        await _edit_or_reply(wait, header + "\n".join(lines))
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── SEASONAL ANIME ───────────────────────────────────────────────────────────
@app.on_message(cmd("season","musim","ongoing"))
async def season_handler(client, message):
    wait = await _send_loading(message, "🌸 _Ngambil anime musim ini..._")
    try:
        url = "https://api.jikan.moe/v4/seasons/now?limit=12"
        data = json.loads(http_get(url))
        results = data.get("data", [])
        if not results: return await _edit_or_reply(wait, "🌸 Data tidak tersedia.")

        # Ambil season info
        season_name = data.get("season_name", "").title()
        season_year = data.get("season_year", "")
        lines = [f"🌸 **Anime {season_name} {season_year}**\n"]

        for i, a in enumerate(results, 1):
            title = a.get("title", "?")
            typ = a.get("type", "?"); score = a.get("score") or "?"
            ep = a.get("episodes") or "?"; status = a.get("status", "?")
            genres = ", ".join(g["name"] for g in a.get("genres", [])[:3])
            studios = ", ".join(s["name"] for s in a.get("studios", [])[:2])
            dur = a.get("duration", "?"); members = a.get("members", 0)
            rating = a.get("rating", "")

            lines.append(
                f"**`{i:2}` {esc(title)}**\n"
                f"    🎞 `{typ}` | 📊 `{status}` | ⏱ `{dur}` | EP:`{ep}` | ⭐`{score}`\n"
                f"    🏷 {esc(genres) or '?'}"
            )
            if studios: lines.append(f" | 🏢 {esc(studios)}")
            if rating: lines.append(f" | 🔞 {esc(rating)}")
            lines.append(f"\n    👥 `{members//1000:,}k` members")
            lines.append("")

        await _edit_or_reply(wait, "\n".join(lines))
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── TOP ANIME ────────────────────────────────────────────────────────────────
@app.on_message(cmd("topanime","top"))
async def topanime_handler(client, message):
    args = get_args(message).strip().lower()
    if args not in ("manga", "novel"):
        args = "anime"
    wait = await _send_loading(message, f"🏆 _Ngambil top {args}..._")
    try:
        url = f"https://api.jikan.moe/v4/top/{args}?limit=10"
        data = json.loads(http_get(url))
        results = data.get("data", [])
        if not results: return await _edit_or_reply(wait, "🏆 Data tidak tersedia.")

        emoji = "🎬" if args == "anime" else "📚" if args == "manga" else "📖"
        lines = [f"{emoji} **Top 10 {args.title()}**\n"]

        for a in results:
            rank = a.get("rank", "?")
            title = a.get("title", "?")
            score = a.get("score") or "?"
            typ = a.get("type", "?")
            ep = a.get("episodes") or a.get("chapters") or "?"
            members = a.get("members", 0)
            genres = ", ".join(g["name"] for g in a.get("genres", [])[:2])

            lines.append(
                f"**`{rank:>3}` {esc(title)}**\n"
                f"    ⭐`{score}` | 🎞 `{typ}` | EP:`{ep}` | 👥 `{members//1000:,}k` | {esc(genres)}"
            )
            lines.append("")

        lines.append(f"_🔍 `/top manga` • `/top novel`_")
        await _edit_or_reply(wait, "\n".join(lines))
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── ANIME QUOTE ──────────────────────────────────────────────────────────────
@app.on_message(cmd("aniquote","animequote"))
async def aniquote_handler(client, message):
    wait = await _send_loading(message, "💬 _Ngambil quote..._")
    try:
        url = "https://katanime.vercel.app/api/getrandom"
        data = json.loads(http_get(url))
        if not data.get("sukses") or not data.get("result"):
            return await _edit_or_reply(wait, "❌ Gagal ambil quote.")
        q = data["result"][0]
        quote_en = q.get("english", "")
        quote_id = q.get("indonesian", "")
        char = q.get("character", "Unknown")
        anime = q.get("anime", "Unknown")
        text = (
            f"💬 **{esc(char)}** — _{{esc(anime)}}_\n\n"
            f"🇬🇧 {esc(quote_en)}\n"
            f"🇮🇩 _{esc(quote_id)}_"
        )
        await _edit_or_reply(wait, text)
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── BOORU HELPER ─────────────────────────────────────────────────────────────
from collections import deque as _deque
_BOORU_SEEN: dict = {}  # {seen_key: deque of post IDs}

def _booru_fetch(domain, tags, seen_key=None, limit=50):
    """Ambil random post (dedup per seen_key). Return (img_url, score, tags_str, full_tags) atau raise."""
    def _query(p):
        url = (f"https://{domain}/index.php?page=dapi&s=post&q=index"
               f"&json=1&limit={limit}&pid={p}&tags={urllib.parse.quote(tags)}")
        raw = http_get(url)
        if not raw:
            return []
        try:
            result = json.loads(raw)
            return result if isinstance(result, list) else []
        except:
            return []
    seen = _BOORU_SEEN.get(seen_key, set()) if seen_key else set()
    # coba beberapa page sampai ada yang unseen
    pids = list(range(10))
    random.shuffle(pids)
    unseen = []
    for pid in pids:
        batch = _query(pid)
        if batch:
            candidates = [p for p in batch if str(p.get("id","")) not in seen]
            if candidates:
                unseen = candidates
                break
    if not unseen:
        raise ValueError("Semua gambar sudah pernah ditampilkan. Coba lagi nanti.")
    post = random.choice(unseen)
    if seen_key:
        if seen_key not in _BOORU_SEEN:
            _BOORU_SEEN[seen_key] = set()
        _BOORU_SEEN[seen_key].add(str(post.get("id","")))
    # build image URL
    file_url = post.get("file_url","")
    if file_url:
        if file_url.startswith("//"):
            file_url = "https:" + file_url
        elif file_url.startswith("/"):
            file_url = f"https://{domain}" + file_url
    else:
        d = post.get("directory",""); img = post.get("image","")
        if d and img:
            file_url = f"https://img.{domain}/images/{d}/{img}"
    if not file_url:
        raise ValueError("Gagal ambil URL gambar")
    score = post.get("score", 0)
    full_tags = str(post.get("tags",""))
    tags_str = " ".join(full_tags.split()[:8])
    return file_url, score, tags_str, full_tags

def _booru_char(full_tags):
    """Ekstrak nama karakter dari booru tags. Return string atau None."""
    for t in full_tags.split():
        if "_(" in t and t.endswith(")"):
            name_part, series_part = t.split("_(", 1)
            name = name_part.replace("_"," ").title()
            series = series_part[:-1].replace("_"," ").replace(":"," ").title()
            return f"{name} ({series})"
    return None

# ─── WAIFU (SFW) ──────────────────────────────────────────────────────────────
@app.on_message(cmd("waifu"))
async def waifu_handler(client, message):
    import io as _io
    cat = get_args(message).strip().lower() or "waifu"
    _SFW_TAGS = {
        "waifu":"1girl solo rating:safe","neko":"cat_ears 1girl rating:safe",
        "cuddle":"hug 2girls rating:safe","kiss":"kiss rating:safe",
        "pat":"headpat rating:safe","blush":"blush 1girl rating:safe",
        "smile":"smile 1girl rating:safe","dance":"dancing 1girl rating:safe",
        "wave":"waving 1girl rating:safe","hug":"hug rating:safe",
    }
    tag = _SFW_TAGS.get(cat, f"{cat} rating:safe")
    wait = await _send_loading(message, f"🎲 _Ambil {cat}..._")
    try:
        file_url, score, _, _ = _booru_fetch("safebooru.org", tag, seen_key=f"waifu_{cat}")
        img_data = http_get(file_url)
        await wait.delete()
        await message.reply_photo(_io.BytesIO(img_data), caption=f"🎲 **{cat.title()}**")
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── NEKO ─────────────────────────────────────────────────────────────────────
@app.on_message(cmd("neko"))
async def neko_handler(client, message):
    import io as _io
    wait = await _send_loading(message, "🐱 _Ambil neko..._")
    try:
        file_url, _, _, _ = _booru_fetch("safebooru.org", "cat_ears 1girl rating:safe", seen_key="neko")
        img_data = http_get(file_url)
        await wait.delete()
        await message.reply_photo(_io.BytesIO(img_data), caption="🐱 **Neko**")
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── KITSUNE ──────────────────────────────────────────────────────────────────
@app.on_message(cmd("kitsune"))
async def kitsune_handler(client, message):
    import io as _io
    wait = await _send_loading(message, "🦊 _Ambil kitsune..._")
    try:
        file_url, _, _, _ = _booru_fetch("safebooru.org", "fox_ears 1girl rating:safe", seen_key="kitsune")
        img_data = http_get(file_url)
        await wait.delete()
        await message.reply_photo(_io.BytesIO(img_data), caption="🦊 **Kitsune**")
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── LEWD WAIFU ───────────────────────────────────────────────────────────────
@app.on_message(cmd("lewd"))
async def lewdwaifu_handler(client, message):
    import io as _io
    wait = await _send_loading(message, "😳 _Ambil..._")
    try:
        file_url, score, _, ftags = _booru_fetch("xbooru.com", "uncensored 1girl nude -censored -1boy -male -yaoi -bara -anthro -furry -animated -gif -3d -futa", seen_key="lewd")
        char = _booru_char(ftags) or "Lewd Waifu"
        img_data = http_get(file_url)
        await wait.delete()
        await message.reply_photo(_io.BytesIO(img_data), caption=f"😳 **{char}**\n⭐ Score: `{score}`")
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── HENTAI ───────────────────────────────────────────────────────────────────
_HENTAI_CATS = [
    "anal","ass","bdsm","blowjob","bondage","breasts","creampie","cum",
    "feet","fingering","handjob","hentai","masturbation","oral","pussy",
    "squirt","thighs","uniform","ahegao","ecchi","neko","oppai","paizuri","yuri"
]

@app.on_message(cmd("hentai"))
async def hentai_handler(client, message):
    import io as _io
    cat = get_args(message).strip().lower()
    if not cat or cat not in _HENTAI_CATS: cat = "hentai"
    wait = await _send_loading(message, f"🔞 _Ambil {cat}..._")
    try:
        file_url, score, tags_s, _ = _booru_fetch("xbooru.com", cat, seen_key=f"hentai_{cat}")
        img_data = http_get(file_url)
        await wait.delete()
        cap = f"🔞 **{cat.title()}**\n⭐ `{score}`"
        if file_url.endswith(".gif"):
            await message.reply_animation(_io.BytesIO(img_data), caption=cap)
        else:
            await message.reply_photo(_io.BytesIO(img_data), caption=cap)
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("hentailist","hlist"))
async def hentailist_handler(client, message):
    cats = " | ".join(f"`{c}`" for c in _HENTAI_CATS)
    await _bot_reply(message, f"🔞 **Kategori Hentai:**\n\n{cats}\n\nUsage: `/hentai <kategori>`")

# ─── GIF HENTAI ───────────────────────────────────────────────────────────────
@app.on_message(cmd("gifhentai","hgif"))
async def gifhentai_handler(client, message):
    import io as _io
    wait = await _send_loading(message, "🎞 _Ambil gif..._")
    try:
        file_url, _, _, _ = _booru_fetch("xbooru.com", "animated hentai", seen_key="gifhentai")
        img_data = http_get(file_url)
        await wait.delete()
        await message.reply_animation(_io.BytesIO(img_data), caption="🎞 **Hentai GIF**")
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── RULE34 ───────────────────────────────────────────────────────────────────
@app.on_message(cmd("r34","rule34"))
async def r34_handler(client, message):
    import io as _io
    tag = get_args(message).strip().replace(" ","_")
    if not tag: return await _bot_reply(message, "Usage: `/r34 <tag>`\nContoh: `/r34 naruto`")
    wait = await _send_loading(message, f"🔍 _Cari r34: {tag}..._")
    try:
        file_url, score, tags_short, _ = _booru_fetch("xbooru.com", tag, seen_key=f"r34_{tag}")
        img_data = http_get(file_url)
        await wait.delete()
        cap = f"🔞 **R34** — `{tag}`\n⭐ Score: `{score}`\n🏷 `{tags_short}`"
        if file_url.endswith(".gif") or file_url.endswith(".mp4"):
            await message.reply_animation(_io.BytesIO(img_data), caption=cap)
        else:
            await message.reply_photo(_io.BytesIO(img_data), caption=cap)
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── DOUJIN (xbooru search) ───────────────────────────────────────────────────
@app.on_message(cmd("doujin","nhentai"))
async def doujin_handler(client, message):
    import io as _io
    query = get_args(message).strip().replace(" ","_")
    if not query: return await _bot_reply(message, "Usage: `/doujin <tag/karakter>`\nContoh: `/doujin naruto`")
    wait = await _send_loading(message, f"📖 _Cari: {query}..._")
    try:
        file_url, score, tags_s, _ = _booru_fetch("xbooru.com", query, seen_key=f"doujin_{query}")
        img_data = http_get(file_url)
        await wait.delete()
        cap = f"📖 **Doujin** — `{query}`\n⭐ Score: `{score}`\n🏷 `{tags_s}`"
        if file_url.endswith(".gif"):
            await message.reply_animation(_io.BytesIO(img_data), caption=cap)
        else:
            await message.reply_photo(_io.BytesIO(img_data), caption=cap)
    except Exception as e: await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

# ─── GITHUB ────────────────────────────────────────────────────────────────
@app.on_message(cmd("github","gh"))
async def github_handler(client, message):
    query=get_args(message)
    if not query: return await _bot_reply(message,"Usage:\n`/github <username>` — info user\n/github <user/repo> — info repo")
    wait=await _send_loading(message,"💻 _Cek GitHub..._")
    try:
        if "/" in query:
            # Repo
            data=json.loads(http_get(f"https://api.github.com/repos/{query}"))
            if data.get("message")=="Not Found": return await _edit_or_reply(wait,"❌ Repo tidak ditemukan!")
            name=data.get("full_name","?"); desc=data.get("description") or "-"
            stars=data.get("stargazers_count",0); forks=data.get("forks_count",0)
            issues=data.get("open_issues_count",0); lang=data.get("language") or "-"
            topics=", ".join(data.get("topics",[])[:5]) or "-"
            updated=data.get("updated_at","")[:10]
            url=data.get("html_url","")
            text=(
                f"💻 **{esc(name)}**\n\n"
                f"📝 {esc(desc)}\n\n"
                f"⭐ Stars  : `{stars:,}`\n"
                f"🍴 Forks  : `{forks:,}`\n"
                f"🐛 Issues : `{issues:,}`\n"
                f"💬 Lang   : `{lang}`\n"
                f"🏷 Topics : {esc(topics)}\n"
                f"📅 Update : `{updated}`\n\n"
                f"🔗 {url}"
            )
        else:
            # User
            data=json.loads(http_get(f"https://api.github.com/users/{query}"))
            if data.get("message")=="Not Found": return await _edit_or_reply(wait,"❌ User tidak ditemukan!")
            name=data.get("name") or data.get("login","?")
            bio=data.get("bio") or "-"; company=data.get("company") or "-"
            repos=data.get("public_repos",0); followers=data.get("followers",0)
            following=data.get("following",0); location=data.get("location") or "-"
            url=data.get("html_url",""); avatar=data.get("avatar_url","")
            text=(
                f"👤 **{esc(name)}** (`{query}`)\n\n"
                f"📝 {esc(bio)}\n\n"
                f"📦 Repos     : `{repos}`\n"
                f"👥 Followers : `{followers:,}`\n"
                f"➡️ Following : `{following:,}`\n"
                f"🏢 Company   : {esc(company)}\n"
                f"📍 Location  : {esc(location)}\n\n"
                f"🔗 {url}"
            )
            if avatar:
                import io as _io
                try:
                    img_data=http_get(avatar)
                    await wait.delete()
                    await message.reply_photo(_io.BytesIO(img_data),caption=text)
                    return
                except: pass
        await _edit_or_reply(wait,text)
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

@app.on_message(cmd("ghrepo","grepo"))
async def ghrepo_handler(client, message):
    query=get_args(message)
    if not query: return await _bot_reply(message,"Usage: /ghrepo <keyword>")
    wait=await _send_loading(message,"🔍 _Cari repo..._")
    try:
        data=json.loads(http_get(f"https://api.github.com/search/repositories?q={urllib.parse.quote(query)}&sort=stars&per_page=5"))
        items=data.get("items",[])
        if not items: return await _edit_or_reply(wait,"❌ Repo tidak ditemukan!")
        lines=[f"🔍 **Hasil pencarian:** `{esc(query)}`\n"]
        for r in items:
            lines.append(f"• [{esc(r['full_name'])}]({r['html_url']}) ⭐{r['stargazers_count']:,} `{r.get('language') or '-'}`")
        await _edit_or_reply(wait,"\n".join(lines))
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

# ─── INTERNET TOOLS ────────────────────────────────────────────────────────
@app.on_message(cmd("ip","ipinfo"))
async def ip_handler(client, message):
    target=get_args(message)
    if not target: return await _bot_reply(message,"Usage: /ip <IP atau domain>")
    wait=await _send_loading(message,"🌐 _Cek IP..._")
    try:
        data=json.loads(http_get(f"https://ipapi.co/{urllib.parse.quote(target)}/json/"))
        if data.get("error"): return await _edit_or_reply(wait,f"❌ {data.get('reason','IP tidak valid')}")
        text=(
            f"🌐 **IP Info: `{data.get('ip','?')}`**\n\n"
            f"🏳 Negara  : {data.get('country_name','?')} {data.get('country_code','')}\n"
            f"🏙 Kota    : {data.get('city','?')}\n"
            f"📍 Region  : {data.get('region','?')}\n"
            f"🏢 ISP     : {esc(data.get('org','?'))}\n"
            f"🔢 ASN     : {data.get('asn','?')}\n"
            f"🌍 Timezone: {data.get('timezone','?')}\n"
            f"📮 Postal  : {data.get('postal','?')}\n"
            f"🗺 Coords  : `{data.get('latitude','?')}, {data.get('longitude','?')}`"
        )
        await _edit_or_reply(wait,text)
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

@app.on_message(cmd("whois"))
async def whois_handler(client, message):
    domain=get_args(message)
    if not domain: return await _bot_reply(message,"Usage: /whois <domain>")
    wait=await _send_loading(message,"🔍 _WHOIS lookup..._")
    try:
        data=json.loads(http_get(f"https://api.whoisfreaks.com/v1.0/whois?whois=live&domainName={urllib.parse.quote(domain)}&apiKey=free"))
        # Fallback ke rdap jika whoisfreaks tidak ada
        raise Exception("use_rdap")
    except:
        try:
            tld=domain.rsplit(".",1)[-1]
            data=json.loads(http_get(f"https://rdap.org/domain/{urllib.parse.quote(domain)}"))
            events={e["eventAction"]:e["eventDate"][:10] for e in data.get("events",[])}
            nameservers=[n.get("ldhName","") for n in data.get("nameservers",[])][:3]
            status=[s.replace("https://icann.org/epp#","") for s in data.get("status",[])][:3]
            text=(
                f"🔍 **WHOIS: `{esc(domain)}`**\n\n"
                f"📅 Registered : `{events.get('registration','?')}`\n"
                f"🔄 Updated    : `{events.get('last changed','?')}`\n"
                f"⏰ Expires    : `{events.get('expiration','?')}`\n"
                f"🖥 Nameserver : `{'`, `'.join(nameservers) or '?'}`\n"
                f"📌 Status     : `{'`, `'.join(status) or '?'}`"
            )
            await _edit_or_reply(wait,text)
        except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

@app.on_message(cmd("dns"))
async def dns_handler(client, message):
    domain=get_args(message)
    if not domain: return await _bot_reply(message,"Usage: /dns <domain>")
    wait=await _send_loading(message,"🌐 _DNS lookup..._")
    try:
        types=["A","AAAA","MX","NS","TXT"]
        lines=[f"🌐 **DNS: `{esc(domain)}`**\n"]
        for t in types:
            try:
                data=json.loads(http_get(f"https://dns.google/resolve?name={urllib.parse.quote(domain)}&type={t}"))
                answers=data.get("Answer",[])
                if answers:
                    vals=", ".join(a.get("data","") for a in answers[:3])
                    lines.append(f"**{t}** → `{esc(vals)}`")
            except: pass
        await _edit_or_reply(wait,"\n".join(lines) if len(lines)>1 else f"❌ Tidak ada DNS record untuk `{domain}`")
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

@app.on_message(cmd("ping2","netping"))
async def netping_handler(client, message):
    host=get_args(message)
    if not host: return await _bot_reply(message,"Usage: `/ping2 <host/IP>")
    wait=await _send_loading(message,f"📡 _Ping {esc(host)}`..._")
    try:
        out,_,_=run_cmd(f"ping -c 4 -W 3 {host} 2>&1")
        await _edit_or_reply(wait,f"📡 **Ping `{esc(host)}`**\n\n```\n{out[:800]}\n```")
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

# ─── DOWNLOAD MEDIA ────────────────────────────────────────────────────────
@app.on_message(cmd("ytdl","yt"))
async def ytdl_handler(client, message):
    url=get_args(message)
    if not url: return await _bot_reply(message,"💡 **YouTube Downloader**\n\n`/yt <url>` — Download dari YouTube\n\nContoh:\n`/yt https://youtu.be/xxxxx`\n`/yt https://youtube.com/watch?v=xxxxx\n\nFormat: 🎵 MP3 | 🎬 360p | 📺 720p | 🖥 1080p")
    wait=await _send_loading(message,"📥 _Ambil info video..._")
    try:
        import tempfile,os,json as _json
        out,_,rc=run_cmd("which yt-dlp 2>/dev/null")
        ytdlp_bin=out.strip() if rc==0 and out.strip() else os.path.expanduser("~/.local/bin/yt-dlp")
        if not os.path.exists(ytdlp_bin):
            return await _edit_or_reply(wait,"❌ yt-dlp tidak terinstall!\nJalankan: /run pip install yt-dlp --break-system-packages`")

        # Ambil info video
        info_out,_,rc=run_cmd(f'{ytdlp_bin} --dump-json --no-playlist "{url}" 2>/dev/null')
        if rc!=0 or not info_out.strip():
            return await _edit_or_reply(wait,"❌ Gagal ambil info video. Cek URL-nya!")

        info=_json.loads(info_out.strip().split('\n')[0])
        title=info.get("title","?")[:60]
        duration=info.get("duration",0) or 0
        uploader=info.get("uploader","?")
        mins,secs=divmod(int(duration),60)
        dur_str=f"{mins}:{secs:02d}"

        # Estimasi ukuran per format dari formats list
        formats=info.get("formats",[])
        def est_size(height=None, audio_only=False):
            """Estimasi ukuran file dalam bytes"""
            if audio_only:
                # audio ~128kbps
                return int(duration * 128 * 1024 / 8) if duration else 0
            # video bitrate estimasi berdasarkan resolusi
            bitrates={360:500,720:1500,1080:3000}  # kbps
            br=bitrates.get(height,1000)
            audio_br=128
            return int(duration * (br+audio_br) * 1024 / 8) if duration else 0

        def size_label(b):
            if b==0: return "~?MB"
            mb=b/1024/1024
            ok="✅" if mb<=50 else "⚠️"
            return f"~{mb:.0f}MB {ok}"

        sz_mp3  = est_size(audio_only=True)
        sz_360  = est_size(360)
        sz_720  = est_size(720)
        sz_1080 = est_size(1080)

        def too_big(b): return b>0 and b>50*1024*1024

        # Simpan URL + size info ke config
        yt_key=f"yt_{message.from_user.id}"
        set_config(yt_key, url)
        # Simpan size estimasi
        set_config(f"yt_sz_{message.from_user.id}", _json.dumps({
            "mp3":sz_mp3,"360":sz_360,"720":sz_720,"1080":sz_1080
        }))

        text=(
            f"🎬 **{esc(title)}**\n"
            f"👤 {esc(uploader)} | ⏱ {dur_str}\n\n"
            f"🎵 Audio MP3   {size_label(sz_mp3)}\n"
            f"🎬 Video 360p  {size_label(sz_360)}\n"
            f"📺 Video 720p  {size_label(sz_720)}\n"
            f"🖥 Video 1080p {size_label(sz_1080)}\n\n"
            f"✅ Bisa didownload  ⚠️ Mungkin terlalu besar"
        )
        uid=message.from_user.id
        kb=ikb([
            [btn(f"🎵 MP3 {size_label(sz_mp3)}",  callback=f"yt_mp3_{uid}",style="success"),
             btn(f"🎬 360p {size_label(sz_360)}", callback=f"yt_360_{uid}",style="primary")],
            [btn(f"📺 720p {size_label(sz_720)}", callback=f"yt_720_{uid}",style="primary"),
             btn(f"🖥 1080p {size_label(sz_1080)}",callback=f"yt_1080_{uid}",style="primary")],
            [btn("❌ Batal", callback=f"yt_cancel_{uid}",style="danger")],
        ])
        await _edit_or_reply(wait, text, markup=kb)
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")


@app.on_message(cmd("igdl","ig"))
async def igdl_handler(client, message):
    url=get_args(message)
    if not url or "instagram.com" not in url:
        return await _bot_reply(message,"📸 **Instagram Downloader**\n\n`/ig <url>` — Download foto/video\n\nContoh:\n`/ig https://instagram.com/p/xxxxx`\n`/ig https://instagram.com/reel/xxxxx")
    wait=await _send_loading(message,"📥 _Proses Instagram..._")
    try:
        import tempfile, os as _os
        out,_,rc=run_cmd("which yt-dlp 2>/dev/null")
        ytdlp_bin=out.strip() if rc==0 and out.strip() else _os.path.expanduser("~/.local/bin/yt-dlp")
        with tempfile.TemporaryDirectory() as tmp:
            await wait.edit_text("📥 _Download Instagram..._")
            cmd_dl=f'{ytdlp_bin} --max-filesize 45m -o "{tmp}/%(title).60s.%(ext)s" "{url}" 2>&1'
            dl_out,_,rc=run_cmd(cmd_dl, timeout=120)
            if rc!=0: return await _edit_or_reply(wait,f"❌ Gagal:\n{dl_out[-200:]}`")
            files=[f for f in _os.listdir(tmp)]
            if not files: return await _edit_or_reply(wait,"❌ Tidak ada file terdownload")
            fpath=_os.path.join(tmp,files[0])
            fsize=_os.path.getsize(fpath)
            await wait.edit_text(f"📤 _Upload ({fsize/1024/1024:.1f}MB)..._")
            ext=files[0].rsplit(".",1)[-1].lower() if "." in files[0] else ""
            await wait.delete()
            if ext in ("mp4","webm","mkv","mov"):
                await message.reply_video(fpath)
            else:
                await message.reply_photo(fpath)
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

@app.on_message(cmd("ttdl","tiktok","tt"))
async def ttdl_handler(client, message):
    url=get_args(message)
    if not url: return await _bot_reply(message,"🎵 **TikTok Downloader**\n\n`/tt <url>` — Download tanpa watermark\n\nContoh:\n`/tt https://vt.tiktok.com/xxxxx`\n`/tt https://www.tiktok.com/@user/video/xxx")
    wait=await _send_loading(message,"📥 _Proses TikTok..._")
    try:
        import tempfile, os as _os
        out,_,rc=run_cmd("which yt-dlp 2>/dev/null")
        ytdlp_bin=out.strip() if rc==0 and out.strip() else _os.path.expanduser("~/.local/bin/yt-dlp")
        with tempfile.TemporaryDirectory() as tmp:
            await wait.edit_text("📥 _Download TikTok (no watermark)..._")
            # yt-dlp support tiktok tanpa watermark
            cmd_dl=f'{ytdlp_bin} --max-filesize 45m -o "{tmp}/%(title).60s.%(ext)s" "{url}" 2>&1'
            dl_out,_,rc=run_cmd(cmd_dl, timeout=120)
            if rc!=0:
                # Fallback ke tikwm API
                try:
                    req=urllib.request.Request(f"https://tikwm.com/api/?url={urllib.parse.quote(url)}",headers={"User-Agent":"Mozilla/5.0"})
                    with urllib.request.urlopen(req,timeout=30) as r: data=json.loads(r.read())
                    if data.get("code")==0:
                        vdata=data.get("data",{}); play_url=vdata.get("play","") or vdata.get("wmplay","")
                        title=vdata.get("title","TikTok")[:50]
                        if play_url:
                            import io as _io
                            vid=http_get(play_url)
                            await wait.delete()
                            await message.reply_video(_io.BytesIO(vid),caption=f"🎵 {esc(title)}")
                            return
                except: pass
                return await _edit_or_reply(wait,f"❌ Gagal:\n{dl_out[-200:]}`")
            files=[f for f in _os.listdir(tmp)]
            if not files: return await _edit_or_reply(wait,"❌ Tidak ada file terdownload")
            fpath=_os.path.join(tmp,files[0])
            fsize=_os.path.getsize(fpath)
            title=files[0].rsplit(".",1)[0]
            await wait.edit_text(f"📤 _Upload ({fsize/1024/1024:.1f}MB)..._")
            await wait.delete()
            await message.reply_video(fpath,caption=f"🎵 {esc(title)}")
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

# ─── OSINT ─────────────────────────────────────────────────────────────────
@app.on_message(cmd("username","uname"))
async def username_handler(client, message):
    uname=get_args(message)
    if not uname: return await _bot_reply(message,"Usage: `/username <username>")
    wait=await _send_loading(message,f"🔍 _Cek username {esc(uname)}`..._")
    try:
        SITES=[
            ("GitHub","https://github.com/{}"),
            ("Twitter/X","https://x.com/{}"),
            ("Instagram","https://instagram.com/{}"),
            ("TikTok","https://tiktok.com/@{}"),
            ("Reddit","https://reddit.com/u/{}"),
            ("YouTube","https://youtube.com/@{}"),
            ("Twitch","https://twitch.tv/{}"),
            ("Pinterest","https://pinterest.com/{}"),
            ("Telegram","https://t.me/{}"),
            ("Steam","https://steamcommunity.com/id/{}"),
        ]
        lines=[f"🔍 **Username: `{esc(uname)}`**\n"]
        for name,url_tmpl in SITES:
            url=url_tmpl.format(uname)
            try:
                req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
                with urllib.request.urlopen(req,timeout=5) as r:
                    code=r.getcode()
                lines.append(f"✅ **{name}** — {url}")
            except urllib.error.HTTPError as e:
                if e.code==404: lines.append(f"❌ {name}")
                else: lines.append(f"⚠️ {name} (HTTP {e.code})")
            except: lines.append(f"⚠️ {name} (timeout)")
        await _edit_or_reply(wait,"\n".join(lines))
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

@app.on_message(cmd("emailcheck","email"))
async def email_handler(client, message):
    email=get_args(message)
    if not email or "@" not in email: return await _bot_reply(message,"Usage: /email <email@domain.com>")
    wait=await _send_loading(message,"📧 _Cek email..._")
    try:
        domain=email.split("@")[-1]
        # Cek MX record domain
        mx_data=json.loads(http_get(f"https://dns.google/resolve?name={urllib.parse.quote(domain)}&type=MX"))
        has_mx=bool(mx_data.get("Answer"))
        # Cek disposable
        try:
            disp_data=json.loads(http_get(f"https://open.kickbox.com/v1/disposable/{urllib.parse.quote(domain)}"))
            disposable=disp_data.get("disposable",False)
        except: disposable="?"
        text=(
            f"📧 **Email Check: `{esc(email)}`**\n\n"
            f"🌐 Domain   : `{domain}`\n"
            f"📬 MX Valid : {'✅ Ya' if has_mx else '❌ Tidak'}\n"
            f"🗑 Disposable: {'⚠️ Ya (temp mail)' if disposable==True else ('✅ Tidak' if disposable==False else '❓ Unknown')}"
        )
        await _edit_or_reply(wait,text)
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

# ─── CRYPTO / KURS ─────────────────────────────────────────────────────────
@app.on_message(cmd("crypto","coin"))
async def crypto_handler(client, message):
    query = get_args(message).strip()
    if not query:
        return await _bot_reply(message, "💡 `/crypto <nama/simbol>`\nContoh: `/crypto btc` `/crypto ethereum` `/crypto sol`")
    wait = await _send_loading(message, f"🔍 _Cek {query.upper()}..._")
    try:
        # Search coin dulu
        sdata = json.loads(http_get(f"https://api.coingecko.com/api/v3/search?query={urllib.parse.quote(query)}"))
        coins = sdata.get("coins", [])
        if not coins:
            return await _edit_or_reply(wait, f"❌ Coin `{query}` tidak ditemukan!")
        coin_id  = coins[0]["id"]
        coin_sym = coins[0]["symbol"].upper()
        coin_name = coins[0]["name"]

        # Ambil data lengkap
        d = json.loads(http_get(
            f"https://api.coingecko.com/api/v3/coins/{coin_id}"
            f"?localization=false&tickers=false&community_data=false&developer_data=false"
        ))
        md = d.get("market_data", {})

        usd      = md.get("current_price",{}).get("usd", 0)
        idr      = md.get("current_price",{}).get("idr", 0)
        chg_1h   = md.get("price_change_percentage_1h_in_currency",{}).get("usd", 0) or 0
        chg_24h  = md.get("price_change_percentage_24h", 0) or 0
        chg_7d   = md.get("price_change_percentage_7d", 0) or 0
        mcap     = md.get("market_cap",{}).get("usd", 0)
        vol      = md.get("total_volume",{}).get("usd", 0)
        supply   = md.get("circulating_supply", 0)
        ath      = md.get("ath",{}).get("usd", 0)
        atl      = md.get("atl",{}).get("usd", 0)
        rank     = d.get("market_cap_rank", "?")

        def arrow(v): return "📈" if v >= 0 else "📉"
        def fmt_usd(v):
            if v >= 1: return f"${v:,.4f}"
            elif v >= 0.0001: return f"${v:.6f}"
            else: return f"${v:.10f}"

        text = (
            f"🪙 **{coin_name} ({coin_sym})**\n"
            f"📊 Rank #{rank}\n\n"
            f"💵 **Harga**\n"
            f"  USD : `{fmt_usd(usd)}`\n"
            f"  IDR : `Rp {idr:,.0f}`\n\n"
            f"📉📈 **Perubahan**\n"
            f"  1h  : `{arrow(chg_1h)} {chg_1h:+.2f}%`\n"
            f"  24h : `{arrow(chg_24h)} {chg_24h:+.2f}%`\n"
            f"  7d  : `{arrow(chg_7d)} {chg_7d:+.2f}%`\n\n"
            f"📦 **Market**\n"
            f"  Cap    : `${mcap:,.0f}`\n"
            f"  Volume : `${vol:,.0f}`\n"
            f"  Supply : `{supply:,.0f} {coin_sym}`\n\n"
            f"🏆 ATH : `{fmt_usd(ath)}`\n"
            f"📉 ATL : `{fmt_usd(atl)}`"
        )
        await _edit_or_reply(wait, text, markup=ikb([
            [btn(f"🔄 Convert {coin_sym}", callback=f"crypto_conv_{coin_sym}", style="primary"),
             btn("📊 CoinGecko", url=f"https://www.coingecko.com/en/coins/{coin_id}")]
        ]))
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

@app.on_message(cmd("kurs","rate"))
async def kurs_handler(client, message):
    pair=(get_args(message).upper() if not get_args(message) else "USD IDR")
    wait=await _send_loading(message,"💱 _Cek kurs..._")
    try:
        tokens=pair.split(); base=tokens[0] if tokens else "USD"; target=tokens[1] if len(tokens)>1 else "IDR"
        data=json.loads(http_get(f"https://api.exchangerate-api.com/v4/latest/{base}"))
        rates=data.get("rates",{})
        if target not in rates: return await _edit_or_reply(wait,f"❌ Mata uang `{target}` tidak ditemukan!")
        rate=rates[target]
        text=(
            f"💱 **Kurs {base} → {target}**\n\n"
            f"1 {base} = **{rate:,.4f} {target}**\n\n"
            f"_Data dari ExchangeRate-API_"
        )
        await _edit_or_reply(wait,text)
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")


@app.on_message(cmd("convert","conv","c"))
async def convert_handler(client, message):
    args = get_args(message).strip().upper().split()
    # Parse format fleksibel:
    # "usd idr" / "1 usd idr" / "usd idr 1" / "100 idr usd"
    amount = 1.0
    from_cur = None
    to_cur = None

    tokens = []
    for a in args:
        try:
            amount = float(a.replace(",","."))
        except:
            tokens.append(a)

    if len(tokens) >= 2:
        from_cur, to_cur = tokens[0], tokens[1]
    elif len(tokens) == 1:
        return await _bot_reply(message,
            "💡 Format: `/convert <from> <to>` atau `/convert <jumlah> <from> <to>`\n\n"
            "Contoh:\n"
            "`/convert usd idr`\n"
            "`/convert 1 btc idr`\n"
            "`/convert 50000 idr usd`\n"
            "`/convert eth usdt`")
    else:
        return await _bot_reply(message,
            "💡 Format: `/convert <from> <to>` atau `/convert <jumlah> <from> <to>`\n\n"
            "Contoh:\n"
            "`/convert usd idr`\n"
            "`/convert 1 btc idr`\n"
            "`/convert 50000 idr usd`\n"
            "`/convert eth usdt`")

    wait = await _send_loading(message, f"💱 _Convert {amount:g} {from_cur} → {to_cur}..._")
    try:
        result = None
        method = ""

        # Daftar fiat currencies
        FIAT = {"USD","IDR","EUR","GBP","JPY","SGD","MYR","AUD","CAD","CHF","CNY","HKD","KRW","THB","PHP","VND","INR","SAR","AED","BRL","MXN","TRY","RUB","ZAR","NOK","SEK","DKK","NZD","PKR"}

        from_is_fiat = from_cur in FIAT
        to_is_fiat   = to_cur   in FIAT

        # ── Metode 1: Keduanya fiat → ExchangeRate API ──
        if from_is_fiat and to_is_fiat:
            data = json.loads(http_get(f"https://api.exchangerate-api.com/v4/latest/{from_cur}"))
            rates = data.get("rates", {})
            if to_cur not in rates:
                return await _edit_or_reply(wait, f"❌ Mata uang `{to_cur}` tidak dikenali!")
            rate = rates[to_cur]
            result = amount * rate
            method = "ExchangeRate-API"

        # ── Metode 2: Crypto involved → CoinGecko ──
        else:
            # Normalize crypto symbol ke CoinGecko id
            CRYPTO_MAP = {
                "BTC":"bitcoin","ETH":"ethereum","BNB":"binancecoin","USDT":"tether",
                "SOL":"solana","XRP":"ripple","DOGE":"dogecoin","ADA":"cardano",
                "MATIC":"matic-network","DOT":"polkadot","LINK":"chainlink",
                "LTC":"litecoin","BCH":"bitcoin-cash","AVAX":"avalanche-2",
                "UNI":"uniswap","ATOM":"cosmos","TRX":"tron","NEAR":"near",
                "FTM":"fantom","OP":"optimism","ARB":"arbitrum","TON":"the-open-network",
                "SHIB":"shiba-inu","PEPE":"pepe","NOT":"notcoin",
            }

            from_id = CRYPTO_MAP.get(from_cur, from_cur.lower())
            to_id   = CRYPTO_MAP.get(to_cur,   to_cur.lower())

            if not from_is_fiat and to_is_fiat:
                # Crypto → Fiat: selalu search dulu biar dapat id yang benar
                sdata = json.loads(http_get(f"https://api.coingecko.com/api/v3/search?query={from_cur}"))
                coins = sdata.get("coins", [])
                if not coins:
                    return await _edit_or_reply(wait, f"❌ Coin `{from_cur}` tidak ditemukan di CoinGecko!")
                from_id = coins[0]["id"]
                from_cur = coins[0]["symbol"].upper()
                data = json.loads(http_get(
                    f"https://api.coingecko.com/api/v3/simple/price?ids={from_id}&vs_currencies={to_cur.lower()}"
                ))
                if not data or from_id not in data:
                    return await _edit_or_reply(wait, f"❌ Tidak bisa fetch harga `{from_cur}`!")
                rate = data[from_id][to_cur.lower()]
                result = amount * rate
                method = "CoinGecko"

            elif from_is_fiat and not to_is_fiat:
                # Fiat → Crypto: selalu search dulu
                sdata = json.loads(http_get(f"https://api.coingecko.com/api/v3/search?query={to_cur}"))
                coins = sdata.get("coins", [])
                if not coins:
                    return await _edit_or_reply(wait, f"❌ Coin `{to_cur}` tidak ditemukan di CoinGecko!")
                to_id = coins[0]["id"]
                to_cur = coins[0]["symbol"].upper()
                data = json.loads(http_get(
                    f"https://api.coingecko.com/api/v3/simple/price?ids={to_id}&vs_currencies={from_cur.lower()}"
                ))
                if not data or to_id not in data:
                    return await _edit_or_reply(wait, f"❌ Tidak bisa fetch harga `{to_cur}`!")
                rate_per_fiat = data[to_id][from_cur.lower()]
                result = amount / rate_per_fiat
                method = "CoinGecko"

            else:
                # Crypto → Crypto: via USD
                data = json.loads(http_get(
                    f"https://api.coingecko.com/api/v3/simple/price?ids={from_id},{to_id}&vs_currencies=usd"
                ))
                from_usd = data.get(from_id, {}).get("usd", 0)
                to_usd   = data.get(to_id,   {}).get("usd", 0)
                if not from_usd or not to_usd:
                    return await _edit_or_reply(wait, f"❌ Tidak bisa fetch harga `{from_cur}` atau `{to_cur}`")
                result = amount * from_usd / to_usd
                method = "CoinGecko"

        # Format result
        if result >= 1000000:
            res_str = f"{result:,.2f}"
        elif result >= 1:
            res_str = f"{result:,.4f}"
        elif result >= 0.0001:
            res_str = f"{result:.6f}"
        else:
            res_str = f"{result:.10f}"

        amt_str = f"{amount:g}"

        swap_cb = f"conv_swap_{amount}|{from_cur}|{to_cur}"
        text = (
            f"🐸 **Konversi**\n\n"
            f"`{amt_str} {from_cur}` = **`{res_str} {to_cur}`**\n\n"
            f"_via {method}_"
        )
        await _edit_or_reply(wait, text, markup=ikb([
            [btn(f"🔄 {to_cur} → {from_cur}", callback=swap_cb, style="success"),
             btn("🐸 CoinGecko", url=f"https://www.coingecko.com/en/coins/search?query={from_cur}")]
        ]))

    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

@app.on_callback_query(filters.regex(r"^conv_swap_"))
async def conv_swap_cb(client, callback):
    await callback.answer()
    try:
        # format: conv_swap_<amount>|<from>|<to>
        data = callback.data[10:]  # hapus "conv_swap_"
        parts = data.split("|")
        amount = float(parts[0])
        from_cur = parts[1]
        to_cur   = parts[2]

        class FakeMsg:
            chat = callback.message.chat
            from_user = callback.from_user
            reply_to_message = None
            command = ["convert", str(amount), to_cur, from_cur]
            text = f"/convert {amount} {to_cur} {from_cur}"
            caption = None

        await convert_handler(client, FakeMsg())
        try: await callback.message.delete()
        except: pass
    except Exception as e:
        await callback.message.edit_text(f"❌ `{esc(str(e))}`")

# ─── NEWS ──────────────────────────────────────────────────────────────────
@app.on_message(cmd("news","berita"))
async def news_handler(client, message):
    query=get_args(message)
    wait=await _send_loading(message,"📰 _Ambil berita..._")
    try:
        if query:
            url=f"https://gnews.io/api/v4/search?q={urllib.parse.quote(query)}&lang=id&max=5&apikey=free"
        else:
            url="https://gnews.io/api/v4/top-headlines?lang=id&max=5&apikey=free"
        # Fallback pakai RSS NewsData
        rss=http_get(f"https://newsdata.io/api/1/news?language=id&q={urllib.parse.quote(query) if query else 'indonesia'}&apikey=pub_free").decode(errors="replace")
        data=json.loads(rss)
        articles=data.get("results",[])
        if not articles: raise Exception("no_results")
        lines=[f"📰 **{'Berita: '+esc(query) if query else 'Berita Terkini'}**\n"]
        for a in articles[:5]:
            title=a.get("title","?")[:80]; link=a.get("link","") or a.get("url","")
            source=a.get("source_id","") or a.get("source",{}).get("name","")
            lines.append(f"• [{esc(title)}]({link})\n  _{esc(source)}_")
        await _edit_or_reply(wait,"\n\n".join(lines))
    except:
        try:
            # Fallback: RSS BBC Indonesia
            rss_url="https://feeds.bbci.co.uk/indonesia/rss.xml"
            rss=http_get(rss_url).decode(errors="replace")
            import re as _re
            titles=_re.findall(r'<title><!\[CDATA\[(.*?)\]\]></title>',rss)[1:6]
            links=_re.findall(r'<link>(https?://[^<]+)</link>',rss)[1:6]
            lines=["📰 **Berita Terkini (BBC Indonesia)**\n"]
            for t,l in zip(titles,links):
                lines.append(f"• [{esc(t)}]({l})")
            await _edit_or_reply(wait,"\n\n".join(lines))
        except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

# ─── GAME STATS ────────────────────────────────────────────────────────────
@app.on_message(cmd("music","lagu","song"))
async def music_handler(client, message):
    query = get_args(message)
    if not query:
        return await _bot_reply(message,
            "🎵 **Music Downloader**\n\n"
            "Cara pakai: `/music <judul lagu>`\n"
            "Contoh: `/music Idol YOASOBI`"
        )
    uid = message.from_user.id if message.from_user else 0
    wait = await _bot_reply(message, f"🔍 _Mencari '**{esc(query)}**'..._")
    try:
        out, _, rc = run_cmd(
            f'yt-dlp "ytsearch5:{query}" --print "%(title)s|||%(webpage_url)s|||%(duration_string)s|||%(uploader)s" --no-playlist --quiet',
            timeout=20
        )
        if rc != 0 or not out.strip():
            return await wait.edit_text("❌ Tidak ada hasil ditemukan!")

        results = []
        for line in out.strip().splitlines():
            parts = line.split("|||")
            if len(parts) >= 3:
                results.append({
                    "title": parts[0][:50],
                    "url": parts[1],
                    "duration": parts[2],
                    "uploader": parts[3] if len(parts) > 3 else "?"
                })

        if not results:
            return await wait.edit_text("❌ Tidak ada hasil ditemukan!")

        music_results[uid] = results

        text = f"🎵 **Hasil pencarian:** `{esc(query)}`\n\n"
        for i, r in enumerate(results):
            text += f"`{i+1}.` **{esc(r['title'])}**\n"
            text += f"    👤 {esc(r['uploader'])} • ⏱ {r['duration']}\n\n"

        rows = []
        for i, r in enumerate(results):
            rows.append([
                btn(f"🎵 {i+1}. MP3", callback=f"music_dl_mp3_{uid}_{i}",style="success"),
                btn(f"🎬 MP4", callback=f"music_dl_mp4_{uid}_{i}",style="primary"),
            ])
        rows.append([btn("❌ Batal", callback=f"music_cancel_{uid}",style="danger")])

        await wait.edit_text(text, reply_markup=ikb(rows))
    except Exception as e:
        await wait.edit_text(f"❌ Error: `{esc(str(e))}`")

@app.on_message(cmd("quote"))
async def quote_handler(client, message):
    try:
        data=json.loads(http_get("https://api.quotable.io/random"))
        q=data.get("content","?"); author=data.get("author","?")
        await _bot_reply(message,f"💬 _{esc(q)}_\n\n— **{esc(author)}**")
    except:
        try:
            data=json.loads(http_get("https://zenquotes.io/api/random"))
            q=data[0].get("q","?"); author=data[0].get("a","?")
            await _bot_reply(message,f"💬 _{esc(q)}_\n\n— **{esc(author)}**")
        except Exception as e: await _bot_reply(message,f"❌ `{esc(str(e))}`")

@app.on_message(cmd("joke"))
async def joke_handler(client, message):
    try:
        data=json.loads(http_get("https://v2.jokeapi.dev/joke/Any?safe-mode&lang=en"))
        if data.get("type")=="single":
            await _bot_reply(message,f"😂 {esc(data.get('joke','?'))}")
        else:
            await _bot_reply(message,f"😂 {esc(data.get('setup','?'))}\n\n||{esc(data.get('delivery','?'))}||")
    except Exception as e: await _bot_reply(message,f"❌ `{esc(str(e))}`")

@app.on_message(cmd("meme"))
async def meme_handler(client, message):
    import io as _io
    wait=await _send_loading(message,"😂 _Ambil meme..._")
    try:
        data=json.loads(http_get("https://meme-api.com/gimme"))
        url=data.get("url",""); title=data.get("title","")[:80]
        if not url: return await _edit_or_reply(wait,"❌ Gagal ambil meme!")
        img=http_get(url)
        await wait.delete()
        await message.reply_photo(_io.BytesIO(img),caption=f"😂 {esc(title)}")
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

@app.on_message(cmd("map","maps"))
async def maps_handler(client, message):
    query=get_args(message)
    if not query: return await _bot_reply(message,"💡 `/map <lokasi>`\nContoh: `/map Jakarta` `/map Menara Eiffel")
    wait=await _send_loading(message,"🗺 _Cari lokasi..._")
    try:
        data=json.loads(http_get(f"https://nominatim.openstreetmap.org/search?q={urllib.parse.quote(query)}&format=json&limit=1",headers={"User-Agent":"ErlandiBot/1.0"}))
        if not data: return await _edit_or_reply(wait,f"❌ Lokasi {esc(query)}` tidak ditemukan!")
        loc=data[0]; lat=float(loc["lat"]); lon=float(loc["lon"]); name=loc.get("display_name","?")
        await wait.delete()
        await message.reply_location(lat,lon)
        await message.reply(f"📍 **{esc(name[:100])}**\n🗺 `{lat}, {lon}`\n[Buka di Maps](https://maps.google.com/?q={lat},{lon})")
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")



# ═══════════════════════════════════
# GOOGLE SEARCH
# WIKIPEDIA
# ═══════════════════════════════════
@app.on_message(cmd("wiki","wikipedia","wp"))
async def wiki_handler(client, message):
    query = get_args(message)
    if not query:
        return await _bot_reply(message, "💡 `/wiki <topik>`\nContoh: `/wiki Soekarno` `/wiki Python programming`")
    wait = await _send_loading(message, "📖 _Mencari di Wikipedia..._")
    try:
        # auto detect bahasa — coba ID dulu, fallback EN
        def fetch_wiki(lang):
            url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(query.replace(' ','_'))}"
            return json.loads(http_get(url))
        try:
            data = fetch_wiki("id")
            if data.get("type") == "disambiguation" or not data.get("extract"):
                raise Exception("coba EN")
        except:
            data = fetch_wiki("en")
        title   = data.get("title","?")
        extract = data.get("extract","Tidak ada ringkasan.")
        url     = data.get("content_urls",{}).get("desktop",{}).get("page","")
        img     = data.get("thumbnail",{}).get("source","")
        # Potong jika terlalu panjang
        if len(extract) > 800:
            extract = extract[:800].rsplit(".",1)[0] + "."
        txt = f"📖 **{esc(title)}**\n{esc(extract)}"

        if url:
            txt += f"\n[📎 Baca selengkapnya]({url})"

        await wait.delete()
        if img:
            try:
                await message.reply_photo(img, caption=txt)
                return
            except: pass
        await message.reply(txt, disable_web_page_preview=True)
    except Exception as e:
        await _edit_or_reply(wait, f"❌ Artikel `{esc(query)}` tidak ditemukan!\nCoba kata kunci yang lebih spesifik.")



# ═══════════════════════════════════

# ═══════════════════════════════════
# ═══════════════════════════════════
# REMOVE BACKGROUND
# ═══════════════════════════════════
# SAMBUNG KATA (Word Chain Game)
# ═══════════════════════════════════
sambung_kata_data = {}  # {chat_id: {"active":bool, "last_word":"...", "last_user":uid, "used":set()}}

@app.on_message(cmd("sambungkata","sk","wordchain"))
async def sambungkata_cmd(client, message):
    chat_id = message.chat.id
    args = get_args(message).strip().lower()
    
    if args in ("stop","berhenti","end"):
        if chat_id in sambung_kata_data and sambung_kata_data[chat_id]["active"]:
            del sambung_kata_data[chat_id]
            return await message.reply("🛑 **Sambung Kata dihentikan!**")
        return await message.reply("❌ Tidak ada game yang berjalan.")
    
    if chat_id in sambung_kata_data and sambung_kata_data[chat_id]["active"]:
        return await message.reply(
            f"⚠️ Game sudah berjalan!\n"

            f"Kata terakhir: **{sambung_kata_data[chat_id]['last_word'].upper()}**\n"

            f"Balas dengan kata yang diawali huruf **{sambung_kata_data[chat_id]['last_word'][-1].upper()}**\n"

            f"Kirim `/sk stop` untuk berhenti."
        )
    
    # Mulai game baru
    if args:
        start_word = args
    else:
        import random
        starters = ["makan","buku","api","ikan","nasi","ulat","tangan","naga","air","rumah","hutan","nila","ayam","mobil","langit","tidur","rantai","ingat","tahun","naik","kucing","gajah","harimau","udang","guru","ujian","nanas","semut","tikus","kursi"]
        start_word = random.choice(starters)
    
    sambung_kata_data[chat_id] = {
        "active": True,
        "last_word": start_word,
        "last_user": 0,
        "used": {start_word},
        "score": {}
    }
    await message.reply(
        f"🎮 **SAMBUNG KATA DIMULAI!**\n"

        f"Kata pertama: **{start_word.upper()}**\n"

        f"➡️ Balas pesan ini dengan kata yang diawali huruf **{start_word[-1].upper()}**\n"

        f"❌ Tidak boleh mengulang kata yang sudah dipakai\n"

        f"❌ Satu orang tidak boleh jawab 2x berturut-turut\n"

        f"_Kirim `/sk stop` untuk berhenti_",
        reply_markup=ikb([[btn("🛑 Stop Game", callback=f"sk_stop_{chat_id}", style="danger")]])
    )

@app.on_message(filters.reply & filters.text & ~filters.command([]))
async def sambungkata_reply(client, message):
    chat_id = message.chat.id
    if chat_id not in sambung_kata_data or not sambung_kata_data[chat_id]["active"]:
        return
    # Harus reply ke pesan bot
    reply = message.reply_to_message
    if not reply or reply.from_user.id != app.me.id:
        return
    
    uid = message.from_user.id if message.from_user else 0
    uname = message.from_user.first_name if message.from_user else "User"
    data = sambung_kata_data[chat_id]
    word = message.text.strip().lower().split()[0]  # ambil kata pertama saja
    
    # Filter hanya huruf
    import re as _re
    if not _re.match(r"^[a-zA-Z]+$", word):
        return
    
    last_word = data["last_word"]
    last_char = last_word[-1].upper()
    
    # Cek giliran
    if data["last_user"] == uid:
        return await message.reply(f"⚠️ **{esc(uname)}**, tunggu orang lain dulu!", reply_to_message_id=message.id)
    
    # Cek huruf awal
    if word[0].upper() != last_char:
        return await message.reply(
            f"❌ **{esc(uname)}** salah!\n"

            f"Kata harus diawali huruf **{last_char}**\n"

            f"Kata kamu: `{word.upper()}`",
            reply_to_message_id=message.id
        )
    
    # Cek kata sudah dipakai
    if word in data["used"]:
        return await message.reply(
            f"❌ Kata **{word.upper()}** sudah pernah dipakai!\n"

            f"Coba kata lain yang diawali **{last_char}**",
            reply_to_message_id=message.id
        )
    
    # Valid!
    data["last_word"] = word
    data["last_user"] = uid
    data["used"].add(word)
    data["score"][uid] = data["score"].get(uid, 0) + 1
    
    score = data["score"][uid]
    total = len(data["used"]) - 1
    
    next_char = word[-1].upper()
    resp = await message.reply(
        f"✅ **{esc(uname)}** — `{word.upper()}` (+1 poin, total: {score})\n"

        f"Kata ke-**{total}** | Lanjutkan dengan huruf **{next_char}**",
        reply_to_message_id=message.id
    )

# ─────────────────────────────────────────────────────────────────────────────


if __name__=="__main__":
    import logging
    logging.getLogger("pyrogram").setLevel(logging.ERROR)
    if not BOT_TOKEN:
        log("❌ BOT_TOKEN tidak ada! Set di .env")
        sys.exit(1)
    log(f"🚀 {BOT_NAME} starting...")
    log(f"👑 Owners : {sorted(OWNER_IDS)}")
    log(f"🔑 Gemini : {len(load_apis())} keys")
    log(f"✨ GPT    : {len(load_gpt_apis())} keys")
    log(f"🔮 Claude : {len(load_claude_apis())} keys")
    log(f"☁️  CF     : {len(load_cf_apis())} accounts")
    gptx_c=load_gptx_config()
    log(f"⚡ GPTX   : {gptx_c.get('base_url','?')} ({gptx_c.get('status','?')})")
    claudex_c=load_claudex_config()
    log(f"🧠 ClaudeX: {claudex_c.get('base_url','?')} ({claudex_c.get('status','?')})")
    log(f"🔰 Sudo   : {len(load_sudo())} users")
    log(f"🤖 Mode   : Bot Token (prefix: /)")
    try:
        app.run()
    except (KeyboardInterrupt, SystemExit):
        pass
