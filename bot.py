#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Erlandi Server — Bot Edition v9.4"""
import os,sys,json,time,asyncio,subprocess,re,base64,threading
import urllib.request,urllib.parse,urllib.error
from pathlib import Path
from datetime import datetime,date
from pyrogram import Client,filters,idle as pyrogram_idle
from pyrogram.types import Message,InlineKeyboardMarkup,InlineKeyboardButton,CallbackQuery,ChatPermissions
from pyrogram.errors import ChatAdminRequired,UserAdminInvalid,FloodWait
from pyrogram.enums import ChatMemberStatus

API_ID=int(os.environ.get("API_ID",""))
API_HASH=os.environ.get("API_HASH","")
BOT_TOKEN=os.environ.get("BOT_TOKEN","")
OWNER_IDS=set(int(x) for x in os.environ.get("OWNER_IDS","").split(",") if x.strip().isdigit())
# OWNER_IDS.add(0)  # tambah owner default di sini
BOT_NAME=os.environ.get("BOT_NAME","Erlandi Server")
BOT_VERSION="v9.4"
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
SYSTEM_PROMPTS = {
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
BASE_DIR=Path(__file__).parent
APIS_FILE=BASE_DIR/"apis.json"
CF_APIS_FILE=BASE_DIR/"cf_apis.json"
GPT_APIS_FILE=BASE_DIR/"gpt_apis.json"
SAVE_FILE=BASE_DIR/"savefiles.json"
CONFIG_FILE=BASE_DIR/"config.json"
SUDO_FILE=BASE_DIR/"sudo.json"
WARN_FILE=BASE_DIR/"warns.json"
WELCOME_FILE=BASE_DIR/"welcome.json"

cwd=Path.home()
ai_sessions={"gemini":{},"llama":{},"qwen":{},"deepseek":{},"gpt":{}}
ai_personas={}  # {uid: {"persona": "...", "model": "all"/"gemini"/etc}}
pending_actions={}  # {uid: {"action": "add_gemini"/"add_cf"/"add_gpt", "msg_id": int}}
active_api_override={"gemini":None,"cf":None,"gpt":None}  # index key yang dipaksa aktif
ai_locks={}
AI_MAX_HIST=20
speedtest_cd={}
afk_users={}
antilink_groups=set()
user_api_prefs={}
_lock_guard=threading.Lock()
api_lock=threading.Lock()
cf_lock=threading.Lock()
gpt_lock=threading.Lock()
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
    """Gabungkan base prompt dengan persona user jika ada"""
    persona = get_persona(uid, model)
    if persona:
        return f"{persona}\n\nATURAN TAMBAHAN: Jawab SINGKAT dan PADAT by default. Kalau diminta detail baru panjang. Gaya bicara santai, gaul, bahasa Indonesia. Untuk kode gunakan code block. Jawab dalam bahasa yang sama dengan user."
    return base_prompt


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


def get_active_gemini(preferred=None):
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
        return await message.reply(str(text)[:4096], reply_markup=markup, disable_web_page_preview=True, **kwargs)
    except Exception as e1:
        log(f"[REPLY_ERR1] {e1}")
        plain = re.sub(r'[`*_\[\]()]', '', str(text)[:4096])
        try:
            return await message.reply(plain, reply_markup=markup, disable_web_page_preview=True)
        except Exception as e2:
            log(f"[REPLY_ERR2] {e2}")

async def _send_loading(message, text):
    return await message.reply(text)

async def _edit_or_reply(loading_msg, text, markup=None):
    try:
        await loading_msg.edit_text(str(text)[:4096], reply_markup=markup)
        return loading_msg
    except:
        return await loading_msg.reply(str(text)[:4096], reply_markup=markup)

def btn(text,callback=None,url=None):
    if url: return InlineKeyboardButton(text,url=url)
    return InlineKeyboardButton(text,callback_data=callback)
def ikb(rows): return InlineKeyboardMarkup(rows)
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
    "ai":   "**🤖 AI Commands**\n\n"
            "Tambahkan `s` untuk jawaban **suara**\n\n"
            "`/ai <tanya>` — Gemini \n"
            "`/gpt <tanya>` — GPT SUPER REAL TIME\n"
            "`/llama <tanya>` — Llama 3.3 70B\n"
            "`/qwen <tanya>` — Qwen 3 30B\n"
            "`/deepseek <tanya>` — DeepSeek R1\n\n"
            "**Contoh:**\n"
            "`/ai s halo`\n"
            "`/deepseek s kamu siapa`\n"
            "`/qween s halo ganteng`\n"
            "`/llama s jelaskan siapa kamu`\n"
            "**special gpt super live:**\n"
            "`/gpt s jelaskan AI` _(suara)_\n"
            "`/gpt` + reply foto → analisis gambar\n"
            "`/gpt` + reply teks → komentari pesan\n\n"
            "**more:**\n"
            "`/aiclr` `/gptclr` — Hapus riwayat\n"
            "`/apiplus <key>` — Tambah Gemini key",
    "tools":"**🛠 Tools**\n\n"
            "`/tts <teks>` — Text to Speech\n"
            "`/carbon <kode>` — Code → gambar\n"
            "`/translate <lang> <teks>` — Terjemah\n"
            "`/weather <kota>` — Info cuaca\n"
            "`/ss <url>` — Screenshot website\n"
            "`/qr <teks>` — Generate QR code\n"
            "`/paste <teks>` — Upload ke Telegraph\n"
            "`/decode <teks>` — Decode base64\n"
            "`/calc <ekspresi>` — Kalkulator\n"
            "`/short <url>` — Shorten URL\n"
            "`/speedtest` — Speed test\n\n"
            "**🌐 Internet**\n"
            "`/ip <IP/domain>` — Info IP\n"
            "`/whois <domain>` — WHOIS lookup\n"
            "`/dns <domain>` — DNS records\n"
            "`/ping2 <host>` — Ping host\n\n"
            "**📥 Download**\n"
            "`/yt <url>` — YouTube (MP3/Video)\n"
            "`/ig <url>` — Instagram\n"
            "`/tt <url>` — TikTok",
    "fun":  "**🎭 Fun**\n\n"
            "`/hack <target>` — Animasi hacking\n"
            "`/slap` — Tampar user _(reply)_\n"
            "`/ship @user1 @user2` — Ship 2 user\n"
            "`/rate` — Rate user random\n"
            "`/iq` — Test IQ random\n"
            "`/truth` — Pertanyaan truth\n"
            "`/dare` — Tantangan dare\n"
            "`/afk <alasan>` — Set AFK\n"
            "`/afkoff` — Matikan AFK\n"
            "`/meme` — Random meme\n"
            "`/joke` — Random joke",
    "wibu": "**⚡️ Wibu Zone**\n\n"
            "**🎌 Anime & Manga**\n"
            "`/anime <judul>` — Info & synopsis anime\n"
            "`/manga <judul>` — Info manga\n"
            "`/waifu` — Random waifu image\n"
            "`/waifu <kategori>` — Waifu by kategori\n"
            "`/quote` — Quote anime random\n\n"
            "**🎵 Musik**\n"
            "`/music <judul>` — Cari & download lagu\n\n"
            "**Kategori waifu:** `waifu maid shinobu\n"
            "megumin uniform\n"
            "oppai shinobu`",
    "search":"**🔍 Search & Info**\n\n"
            "**💻 GitHub**\n"
            "`/github <username>` — Profil user\n"
            "`/github <user/repo>` — Info repo\n"
            "`/ghrepo <keyword>` — Cari repo\n\n"
            "**💱 Finansial**\n"
            "`/crypto <coin>` — Harga crypto\n"
            "`/kurs USD IDR` — Kurs mata uang\n\n"
            "**🔍 OSINT**\n"
            "`/username <nama>` — Cek di semua platform\n"
            "`/email <email>` — Validasi email\n\n"
            "**📰 Lainnya**\n"
            "`/news` — Berita terkini\n"
            "`/news <topik>` — Berita spesifik\n"
            "`/map <lokasi>` — Cari di maps\n\n"
            "**🎮 Game Stats**\n"
            "`/ml <id> <zone>` — MLBB\n"
            "`/ff <uid>` — Free Fire",
    "group":"**👥 Group Admin**\n\n"
            "`/kick` — Kick user _(reply)_\n"
            "`/ban` `/unban` — Ban/unban\n"
            "`/mute` `/unmute` — Bisukan user\n"
            "`/warn` — Beri peringatan _(reply)_\n"
            "`/warns` — Lihat peringatan\n"
            "`/resetwarn` — Reset peringatan\n"
            "`/promote` `/demote` — Atur admin\n"
            "`/pin` `/unpin` — Pin pesan\n"
            "`/purge` — Hapus banyak pesan\n"
            "`/del` — Hapus 1 pesan\n"
            "`/welcome <pesan>` — Set welcome\n"
            "`/goodbye <pesan>` — Set goodbye\n"
            "`/antilink on/off` — Anti link\n\n"
            "_Butuh hak admin di grup_",
    "music": "**🎵 Music Downloader**\n\n"
            "`/music <judul lagu>` — Cari lagu\n"
            "`/music <judul> - <artis>` — Lebih spesifik\n\n"
            "Hasil pencarian akan muncul sebagai pilihan.\n"
            "Klik untuk download sebagai **MP3** atau **MP4**.\n\n"
            "**Contoh:**\n"
            "`/music Gurenge LiSA`\n"
            "`/music Idol YOASOBI`\n"
            "`/music Shape of You`",
    "owner":"**👑 Owner Commands**\n\n"
            "`/admin` — Panel status bot\n"
            "`/restart` — Restart bot\n"
            "`/update` — Update bot.py\n"
            "`/broadcast <pesan>` — Blast ke semua\n"
            "`/addsudo <id>` — Tambah sudo\n"
            "`/delsudo <id>` — Hapus sudo\n"
            "`/sudolist` — List sudo user\n"
            "`/cfapiplus <id+token>` — Tambah CF\n"
            "`/gptplus <key>` — Tambah GPT key\n"
            "`/settings` — Pengaturan model AI\n"
            "`/r` `/run <cmd>` — Jalankan shell",
}

def menu_keyboard(page="main", uid=0):
    owner = is_owner(uid)
    if page == "main":
        rows = [
            [btn("🤖 AI",callback="menu_ai"), btn("🛠 Tools",callback="menu_tools")],
            [btn("🎭 Fun",callback="menu_fun"), btn("⚡️ Wibu",callback="menu_wibu")],
            [btn("🔍 Search",callback="menu_search"), btn("🎵 Music",callback="menu_music")],
            [btn("👥 Group",callback="menu_group"), btn("📊 Status",callback="menu_alive")],
        ]
        if owner:
            rows.append([btn("👑 Owner",callback="menu_owner"), btn("⚙️ Settings",callback="menu_settings")])
        return ikb(rows)
    else:
        return ikb([[btn("‹ Back",callback="menu_main")]])

@app.on_message(cmd("start","help","menu"))
async def start_handler(client, message):
    uid = message.from_user.id if message.from_user else 0
    try: await message.delete()
    except: pass
    text = MENU_TEXT["main"].format(name=BOT_NAME, ver=BOT_VERSION)
    await message.reply(text, reply_markup=menu_keyboard("main", uid))

@app.on_callback_query()
async def cb_handler(client, callback):
    data = callback.data or ""
    uid = callback.from_user.id if callback.from_user else 0

    if data == "menu_main":
        text = MENU_TEXT["main"].format(name=BOT_NAME, ver=BOT_VERSION)
        await callback.message.edit_text(text, reply_markup=menu_keyboard("main", uid))

    elif data.startswith("menu_") and data[5:] in MENU_TEXT:
        page = data[5:]
        await callback.message.edit_text(MENU_TEXT[page], reply_markup=menu_keyboard(page, uid))

    elif data == "menu_alive":
        apis=load_apis(); cf_apis=load_cf_apis()
        aktif_g=sum(1 for a in apis if a.get("status")=="valid")
        aktif_c=sum(1 for a in cf_apis if a.get("status")=="valid")
        aktif_gpt=sum(1 for a in load_gpt_apis() if a.get("status")=="valid")
        text=(
            f"**📊 Status {BOT_NAME}**\n\n"
            f"⏱ Uptime : `{uptime_str()}`\n"
            f"🔑 Gemini : `{aktif_g}/{len(apis)}`\n"
            f"☁️ CF AI  : `{aktif_c}/{len(cf_apis)}`\n"
            f"✨ GPT    : `{aktif_gpt}/{len(load_gpt_apis())}`\n"
            f"🔰 Sudo   : `{len(load_sudo())}`"
        )
        await callback.message.edit_text(text, reply_markup=ikb([[btn("‹ Back",callback="menu_main")]]))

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
    gemini_apis=load_apis(); cf_apis=load_cf_apis(); gpt_apis=load_gpt_apis()
    g_ok=sum(1 for a in gemini_apis if a.get("status")=="valid")
    g_lim=sum(1 for a in gemini_apis if a.get("status")=="limit")
    cf_ok=sum(1 for a in cf_apis if a.get("status")=="valid")
    gpt_ok=sum(1 for a in gpt_apis if a.get("status")=="valid")
    gpt_lim=sum(1 for a in gpt_apis if a.get("status")=="limit")

    def model_label(mt):
        idx=get_config(f"cf_{mt}_version",0)
        models=CF_MODELS.get(mt,[])
        return models[min(idx,len(models)-1)][0] if models else "?"

    cur_gem=get_config("gemini_model","gemini-2.5-flash")
    text=(
        "**⚙️ Settings**\n\n"
        f"🔵 Gemini  : `{g_ok}` ✅ `{g_lim}` ⚠️ — `{cur_gem}`\n"
        f"☁️ CF AI   : `{cf_ok}` ✅ — `{model_label('llama')}`\n"
        f"✨ GPT     : `{gpt_ok}` ✅ `{gpt_lim}` ⚠️\n"
    )
    kb=ikb([
        [btn("🔵 Gemini API",callback="api_gemini"), btn("☁️ CF API",callback="api_cf")],
        [btn("✨ GPT API",callback="api_gpt")],
        [btn("🤖 Ganti Model AI",callback="cfg_models")],
        [btn("🔍 Cek Semua API",callback="api_checkall")],
        [btn("‹ Back",callback="menu_main")],
    ])
    await message.edit_text(text, reply_markup=kb)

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
        text=(
            "**🤖 Ganti Model AI**\n\n"
            f"Gemini: `{cur_gem}`\n"
            f"Llama: `{model_label('llama')}`\n"
            f"Qwen: `{model_label('qwen')}`\n"
            f"DeepSeek: `{model_label('deepseek')}`"
        )
        kb=ikb([
            [btn("🔵 Gemini",callback="cfg_gemini")],
            [btn("🦙 Llama",callback="cfg_llama"), btn("🐉 Qwen",callback="cfg_qwen")],
            [btn("🧠 DeepSeek",callback="cfg_deepseek")],
            [btn("‹ Back",callback="menu_settings")],
        ])
        await callback.message.edit_text(text, reply_markup=kb)

    elif data == "cfg_gemini":
        gemini_opts=["gemini-2.5-flash","gemini-2.0-flash","gemini-1.5-flash","gemini-2.5-flash-lite","gemini-2.0-flash-lite","gemini-1.5-pro"]
        cur=get_config("gemini_model","gemini-2.5-flash")
        rows=[[btn(f"{'✅ ' if m==cur else ''}{m}",callback=f"cfg_gemini_set_{i}")] for i,m in enumerate(gemini_opts)]
        rows.append([btn("‹ Back",callback="cfg_models")])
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
        rows=[[btn(f"{'✅ ' if i==cur else ''}{m[0]}",callback=f"cfg_{mt}_set_{i}")] for i,m in enumerate(models)]
        rows.append([btn("‹ Back",callback="cfg_models")])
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
        rows=[[btn("➕ Tambah Key",callback="api_gemini_add"), btn("🔍 Cek Semua",callback="api_gemini_check")]]
        if apis: rows.append([btn("🔄 Ganti Key Aktif",callback="api_gemini_switch"), btn("🗑 Hapus Key",callback="api_gemini_del")])
        rows.append([btn("‹ Back",callback="menu_settings")])
        await callback.message.edit_text(text, reply_markup=ikb(rows))

    elif data == "api_gemini_switch":
        apis=load_apis()
        ov=active_api_override.get("gemini")
        rows=[[btn(f"{'🔘 ' if i==ov else ''}{i+1}. {sensor_key(a['key'])}",callback=f"api_gemini_sw_{i}")] for i,a in enumerate(apis)]
        rows.append([btn("🔄 Auto (rotate)",callback="api_gemini_sw_auto")])
        rows.append([btn("‹ Back",callback="api_gemini")])
        await callback.message.edit_text("**🔵 Pilih Gemini Key Aktif:**", reply_markup=ikb(rows))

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
            reply_markup=ikb([[btn("❌ Batal",callback="api_gemini")]])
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
        rows=[[btn(f"🗑 {i+1}. {sensor_key(a['key'])}",callback=f"api_gemini_del_{i}")] for i,a in enumerate(apis)]
        rows.append([btn("‹ Back",callback="api_gemini")])
        await callback.message.edit_text("**Pilih key yang mau dihapus:**", reply_markup=ikb(rows))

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
        rows=[[btn("➕ Tambah CF API",callback="api_cf_add"), btn("🔍 Cek Semua",callback="api_cf_check")]]
        if apis: rows.append([btn("🔄 Ganti CF Aktif",callback="api_cf_switch"), btn("🗑 Hapus CF API",callback="api_cf_del")])
        rows.append([btn("‹ Back",callback="menu_settings")])
        await callback.message.edit_text(text, reply_markup=ikb(rows))

    elif data == "api_cf_switch":
        apis=load_cf_apis()
        ov=active_api_override.get("cf")
        rows=[[btn(f"{'🔘 ' if i==ov else ''}{i+1}. {sensor_key(a['account_id'])}",callback=f"api_cf_sw_{i}")] for i,a in enumerate(apis)]
        rows.append([btn("🔄 Auto (rotate)",callback="api_cf_sw_auto")])
        rows.append([btn("‹ Back",callback="api_cf")])
        await callback.message.edit_text("**☁️ Pilih CF API Aktif:**", reply_markup=ikb(rows))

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
            reply_markup=ikb([[btn("❌ Batal",callback="api_cf")]])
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
        rows=[[btn(f"🗑 {i+1}. {sensor_key(a['account_id'])}",callback=f"api_cf_del_{i}")] for i,a in enumerate(apis)]
        rows.append([btn("‹ Back",callback="api_cf")])
        await callback.message.edit_text("**Pilih CF API yang mau dihapus:**", reply_markup=ikb(rows))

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
        rows=[[btn("➕ Tambah Key",callback="api_gpt_add"), btn("🔍 Cek Semua",callback="api_gpt_check")]]
        if apis: rows.append([btn("🔄 Ganti Key Aktif",callback="api_gpt_switch"), btn("🗑 Hapus Key",callback="api_gpt_del")])
        rows.append([btn("‹ Back",callback="menu_settings")])
        await callback.message.edit_text(text, reply_markup=ikb(rows))

    elif data == "api_gpt_switch":
        apis=load_gpt_apis()
        ov=active_api_override.get("gpt")
        rows=[[btn(f"{'🔘 ' if i==ov else ''}{i+1}. {sensor_key(a['key'])}",callback=f"api_gpt_sw_{i}")] for i,a in enumerate(apis)]
        rows.append([btn("🔄 Auto (rotate)",callback="api_gpt_sw_auto")])
        rows.append([btn("‹ Back",callback="api_gpt")])
        await callback.message.edit_text("**✨ Pilih GPT Key Aktif:**", reply_markup=ikb(rows))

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
            reply_markup=ikb([[btn("❌ Batal",callback="api_gpt")]])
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
        rows=[[btn(f"🗑 {i+1}. {sensor_key(a['key'])}",callback=f"api_gpt_del_{i}")] for i,a in enumerate(apis)]
        rows.append([btn("‹ Back",callback="api_gpt")])
        await callback.message.edit_text("**Pilih key yang mau dihapus:**", reply_markup=ikb(rows))

    elif data.startswith("api_gpt_del_"):
        try: idx=int(data.split("_")[-1])
        except: return
        apis=load_gpt_apis()
        if 0<=idx<len(apis):
            apis.pop(idx); save_gpt_apis(apis)
            await callback.answer("🗑 GPT key dihapus!", show_alert=True)
        await _handle_settings_cb(client, callback, "api_gpt")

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
        await callback.answer("✅ Semua API selesai dicek!", show_alert=True)
        await _show_settings(callback.message, uid)



# ─── DEBUG GROUP (hapus setelah confirmed working) ──────────────────────────
@app.on_message(filters.group & filters.text, group=-1)
async def debug_group(client, message):
    txt = message.text or ""
    if txt.startswith("/"):
        log(f"[GROUP] chat={message.chat.id} user={message.from_user.id if message.from_user else '?'} text={txt[:50]}")

# ─── PENDING ACTION HANDLER (API key input) ─────────────────────────────────
@app.on_message(filters.private & filters.text & ~filters.regex(r"^/"), group=3)
async def pending_input_handler(client, message):
    uid=message.from_user.id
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
    apis=load_apis(); cf_apis=load_cf_apis()
    aktif_g=sum(1 for a in apis if a.get("status")=="valid")
    aktif_c=sum(1 for a in cf_apis if a.get("status")=="valid")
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
    wait=await _send_loading(message, f"{icon} _Lagi mikir..._")
    loop=asyncio.get_event_loop()
    if model_type=="gemini":
        reply,err=await loop.run_in_executor(None,gemini_chat_sync,sk,prompt,uid)
    else:
        reply,_,err=await loop.run_in_executor(None,cf_chat_sync,model_type,sk,prompt,uid)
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
        await _edit_or_reply(wait, reply[:4000])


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

    wait=await _send_loading(message, "✨ _🔊 GPT lagi mikir..._" if voice_mode else "✨ _GPT lagi mikir..._")
    sk=get_session_key(message,"gpt")
    loop=asyncio.get_event_loop()
    reply,err=await loop.run_in_executor(None,gpt_chat_sync,sk,prompt,image_b64,image_mime,file_text,uid)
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
        await _edit_or_reply(wait, reply[:4000])

@app.on_message(cmd("gptclr"))
async def gpt_clr(client, message):
    sk=get_session_key(message,"gpt")
    lock=get_ai_lock("gpt",sk)
    with lock: ai_sessions["gpt"].pop(sk,None)
    await _bot_reply(message, f"🗑️ Riwayat GPT dihapus!")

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
        uid = message.from_user.id
        persona = get_args(message)
        if not persona:
            cur = get_persona(uid, model_label)
            if cur:
                return await _bot_reply(message, f"🎭 Persona {model_label} kamu sekarang:\n\n_{cur}_\n\nKirim `/{'ai' if model_label=='all' else model_label}_person reset` untuk hapus.")
            return await _bot_reply(message, f"🎭 Set persona {model_label}:\n`/{'ai' if model_label=='all' else model_label}_person <deskripsi persona>`\n\nContoh:\n`/{'ai' if model_label=='all' else model_label}_person kamu adalah programmer handal yang suka ngoding`\n`/{'ai' if model_label=='all' else model_label}_person kamu adalah simi simi yang lucu dan manja`")
        if persona.lower() == "reset":
            clear_persona(uid)
            # Clear sesi juga biar fresh
            for mt in ai_sessions:
                sk=get_session_key(message,mt); lock=get_ai_lock(mt,sk)
                with lock: ai_sessions[mt].pop(sk,None)
            return await _bot_reply(message, f"🔄 Persona direset! AI balik ke default.")
        set_persona(uid, persona, model_label)
        # Clear sesi agar persona langsung aktif
        for mt in ai_sessions:
            sk=get_session_key(message,mt); lock=get_ai_lock(mt,sk)
            with lock: ai_sessions[mt].pop(sk,None)
        await _bot_reply(message, f"✅ Persona berhasil diset!\n\n🎭 **{model_label.title()}** sekarang:\n_{persona}_\n\nCoba ajak ngobrol sekarang!")
    return handler

# Daftarkan semua persona handler
@app.on_message(cmd("ai_person","aiperson"))
async def persona_all(client, message): await _persona_handler("all")(client, message)

@app.on_message(cmd("ai_persona","gemini_person","gemini_persona"))
async def persona_gemini(client, message): await _persona_handler("gemini")(client, message)

@app.on_message(cmd("llama_person","llama_persona"))
async def persona_llama(client, message): await _persona_handler("llama")(client, message)

@app.on_message(cmd("qwen_person","qwen_persona"))
async def persona_qwen(client, message): await _persona_handler("qwen")(client, message)

@app.on_message(cmd("deepseek_person","deepseek_persona","ds_person"))
async def persona_deepseek(client, message): await _persona_handler("deepseek")(client, message)

@app.on_message(cmd("gpt_person","gpt_persona"))
async def persona_gpt(client, message): await _persona_handler("gpt")(client, message)



@app.on_message(cmd("ailist"))
async def ai_list(client, message):
    cf_apis=load_cf_apis(); apis=load_apis(); gpt_apis=load_gpt_apis()
    aktif_cf=sum(1 for a in cf_apis if a.get("status")=="valid")
    aktif_g=sum(1 for a in apis if a.get("status")=="valid")
    aktif_gpt=sum(1 for a in gpt_apis if a.get("status")=="valid")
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

        f"**3. Meta Llama 3.3 70B** — `/llama`\n"
        f"   🏢 Meta AI via Cloudflare\n"
        f"   📦 Model: `{CF_MODELS['llama'][min(get_config('cf_llama_version',0),2)][0]}`\n"
        f"   ☁️ CF: {aktif_cf}/{len(cf_apis)} aktif",

        f"**4. Qwen 2.5 72B** — `/qwen`\n"
        f"   🏢 Alibaba Cloud via Cloudflare\n"
        f"   📦 Model: `{CF_MODELS['qwen'][min(get_config('cf_qwen_version',0),1)][0]}`\n"
        f"   ☁️ CF: {aktif_cf}/{len(cf_apis)} aktif",

        f"**5. DeepSeek R1** — `/deepseek`\n"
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

@app.on_message(cmd("kick"))
async def kick_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user yang mau di-kick bro!")
    try:
        await client.ban_chat_member(message.chat.id,t.id)
        await client.unban_chat_member(message.chat.id,t.id)
        await _bot_reply(message, f"👢 **{esc(t.first_name)}** berhasil di-kick!")
    except ChatAdminRequired: await _bot_reply(message, f"❌ Gue bukan admin bro!")
    except UserAdminInvalid: await _bot_reply(message, f"❌ Tidak bisa kick admin!")

@app.on_message(cmd("ban"))
async def ban_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user yang mau di-ban bro!")
    try:
        await client.ban_chat_member(message.chat.id,t.id)
        await _bot_reply(message, f"🔨 **{esc(t.first_name)}** berhasil di-ban!")
    except ChatAdminRequired: await _bot_reply(message, f"❌ Gue bukan admin bro!")
    except UserAdminInvalid: await _bot_reply(message, f"❌ Tidak bisa ban admin!")

@app.on_message(cmd("unban"))
async def unban_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user yang mau di-unban bro!")
    try:
        await client.unban_chat_member(message.chat.id,t.id)
        await _bot_reply(message, f"✅ **{esc(t.first_name)}** berhasil di-unban!")
    except: await _bot_reply(message, f"❌ Gagal unban!")

@app.on_message(cmd("mute"))
async def mute_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user yang mau di-mute bro!")
    try:
        await client.restrict_chat_member(message.chat.id,t.id,ChatPermissions(can_send_messages=False))
        await _bot_reply(message, f"🔇 **{esc(t.first_name)}** berhasil di-mute!")
    except ChatAdminRequired: await _bot_reply(message, f"❌ Gue bukan admin bro!")

@app.on_message(cmd("unmute"))
async def unmute_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user yang mau di-unmute bro!")
    try:
        await client.restrict_chat_member(message.chat.id,t.id,
            ChatPermissions(can_send_messages=True,can_send_media_messages=True,can_send_other_messages=True,can_add_web_page_previews=True))
        await _bot_reply(message, f"🔊 **{esc(t.first_name)}** berhasil di-unmute!")
    except: await _bot_reply(message, f"❌ Gagal unmute!")

@app.on_message(cmd("warn"))
async def warn_handler(client, message):
    if not await check_perm(client,message): return
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user yang mau di-warn bro!")
    warns=add_warn(message.chat.id,t.id)
    if warns>=3:
        try:
            await client.ban_chat_member(message.chat.id,t.id)
            await client.unban_chat_member(message.chat.id,t.id)
            reset_warns(message.chat.id,t.id)
            await _bot_reply(message, f"⚠️ **{esc(t.first_name)}** sudah 3x warn — di-kick! 👢")
        except: await _bot_reply(message, f"⚠️ Warn ke-{warns} — gagal kick!")
    else:
        await _bot_reply(message, f"⚠️ **{esc(t.first_name)}** dapat warn ke-**{warns}/3**!")

@app.on_message(cmd("warns"))
async def warns_handler(client, message):
    t=await get_target(client,message)
    if not t: return await _bot_reply(message, f"Reply ke user bro!")
    await _bot_reply(message, f"⚠️ **{esc(t.first_name)}** punya **{get_warns(message.chat.id,t.id)}/3** warn!")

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
    pass  # bot cannot delete user messages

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

@app.on_message(cmd("curry"))
async def curry_handler(client, message):
    try: await message.reply_sticker("CAACAgIAAxkBAAEKGh9lqK8AAU5VKiLa1sBxvtFwT6A0lAAC9g8AApFdqEqHzq4iS0bXBjAE")
    except: await _bot_reply(message, f"🔥🔥🔥 **CURRY!!!** 🔥🔥🔥")

@app.on_message(cmd("sg"))
async def sg_handler(client, message):
    if not message.reply_to_message or not message.reply_to_message.from_user:
        return await _bot_reply(message, f"Reply ke user yang mau dicek bro!")
    t_uid=message.reply_to_message.from_user.id
    wait=await _send_loading(message, "🔍 _Nyari info via SangMata..._")
    try:
        url=f"https://sangmata.ru/api/v1/users/{t_uid}"
        data=json.loads(await asyncio.get_event_loop().run_in_executor(None,http_get,url))
        history=data.get("history",[])
        return await _edit_or_reply(wait, f"❌ Tidak ada riwayat untuk user ini!")
        lines=[f"**🔍 SangMata — ID: `{t_uid}`**\n"]
        for h in history[:10]:
            lines.append(f"`{h.get('date','?')}` — **{esc(h.get('name','?'))}** (@{esc(h.get('username','?'))})")
        await _bot_reply(message, f"\n".join(lines))
    except Exception as e:
        await _bot_reply(message, f"❌ Error: `{esc(str(e))}`")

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

@app.on_message(cmd("afklist"))
async def afklist_handler(client, message):
    if not afk_users:
        return await _bot_reply(message, "💤 **AFK List**\n\n_Tidak ada user yang AFK_")
    lines = [f"💤 **AFK List** ({len(afk_users)} user)\n"]
    for uid, data in afk_users.items():
        elapsed = int(time.time() - data["time"])
        h,r = divmod(elapsed,3600); m,s = divmod(r,60)
        dur = (f"{h}j " if h else "") + f"{m}m {s}d"
        lines.append(f"• **{esc(data.get('name','?'))}** (`{uid}`)\n  📝 _{esc(data.get('reason','AFK'))}_\n  ⏱ `{dur}`")
    await _bot_reply(message, "\n\n".join(lines))

# ─── TOOLS ─────────────────────────────────────────────────────────────────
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

@app.on_message(cmd("toimg"))
async def toimg_handler(client, message):
    t=message.reply_to_message
    if not t or not t.sticker: return await _bot_reply(message, f"Reply ke stiker bro!")
    wait=await _send_loading(message, "⏳ _Converting..._")
    try:
        file=await client.download_media(t.sticker,in_memory=True)
        # wait cleared; await message.reply_photo(file)
    except Exception as e:
        await _edit_or_reply(wait, f"❌ `{esc(str(e))}`")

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

@app.on_message(cmd("save"))
async def save_handler(client, message):
    if not await is_sudo_or_owner(message.from_user.id): return
    t=message.reply_to_message or message
    media=t.document or t.video or t.audio or t.photo or t.voice or t.sticker or t.video_note
    if not media: return await _bot_reply(message, f"Reply ke file yang mau disimpan bro!")
    if isinstance(media,list): fid=media[-1].file_id; fname=f"photo_{media[-1].file_id[:8]}.jpg"; ftype="photo"
    else: fid=media.file_id; fname=getattr(media,'file_name',None) or f"file_{media.file_id[:8]}"; ftype=type(media).__name__.lower()
    code=gen_code(10); store_savefile(code,fid,fname,ftype,message.from_user.id)
    me=await client.get_me()
    await _bot_reply(message, f"✅ **File tersimpan!**\n\n📄 `{esc(fname)}`\n🔑 Code: `{code}`\n\n🔗 **Link:**\n`https://t.me/{me.username}?start=file_{code}`")


# ─── SUDO MANAGEMENT ───────────────────────────────────────────────────────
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
            reply_markup=ikb([[btn("🔄 Restart","adm_restart")]])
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

@app.on_message(cmd("waifu"))
async def waifu_handler(client, message):
    import io as _io
    cat=get_args(message).lower() if not get_args(message) else "waifu"
    CATS=["waifu","neko","shinobu","megumin","cuddle","cry","hug","awoo","kiss","lick","pat","smug","bonk","blush","smile","wave","highfive","handhold","nom","bite","glomp","slap","kill","kick","happy","wink","poke","dance","cringe"]
    if cat not in CATS: cat="waifu"
    wait=await _send_loading(message,f"🎲 _Ambil {cat}..._")
    try:
        data=json.loads(http_get(f"https://api.waifu.pics/sfw/{cat}"))
        img_url=data.get("url","")
        if not img_url: return await _edit_or_reply(wait,"❌ Gagal ambil gambar!")
        img_data=http_get(img_url)
        await wait.delete()
        await message.reply_photo(_io.BytesIO(img_data),caption=f"🎲 **{cat.title()}**")
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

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
            [btn(f"🎵 MP3 {size_label(sz_mp3)}",  callback=f"yt_mp3_{uid}"),
             btn(f"🎬 360p {size_label(sz_360)}", callback=f"yt_360_{uid}")],
            [btn(f"📺 720p {size_label(sz_720)}", callback=f"yt_720_{uid}"),
             btn(f"🖥 1080p {size_label(sz_1080)}",callback=f"yt_1080_{uid}")],
            [btn("❌ Batal", callback=f"yt_cancel_{uid}")],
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
    coin=(get_args(message).upper() if not get_args(message) else "BTC")
    wait=await _send_loading(message,f"💱 _Cek {coin}..._")
    try:
        data=json.loads(http_get(f"https://api.coingecko.com/api/v3/simple/price?ids={coin.lower()}&vs_currencies=usd,idr&include_24hr_change=true&include_market_cap=true"))
        # Coba id langsung, atau search
        if not data:
            sdata=json.loads(http_get(f"https://api.coingecko.com/api/v3/search?query={urllib.parse.quote(coin)}"))
            coins=sdata.get("coins",[])
            if not coins: return await _edit_or_reply(wait,f"❌ Coin `{coin}` tidak ditemukan!")
            coin_id=coins[0]["id"]; coin_sym=coins[0]["symbol"].upper()
            data=json.loads(http_get(f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd,idr&include_24hr_change=true&include_market_cap=true"))
            info=data.get(coin_id,{})
        else:
            coin_sym=coin
            info=data.get(coin.lower(),{})
        if not info: return await _edit_or_reply(wait,f"❌ Coin `{coin}` tidak ditemukan!")
        usd=info.get("usd",0); idr=info.get("idr",0)
        chg=info.get("usd_24h_change",0) or 0
        mcap=info.get("usd_market_cap",0)
        arrow="📈" if chg>=0 else "📉"
        text=(
            f"💱 **{coin_sym}**\n\n"
            f"💵 USD    : `${usd:,.4f}`\n"
            f"🇮🇩 IDR    : `Rp {idr:,.0f}`\n"
            f"{arrow} 24h    : `{chg:+.2f}%`\n"
            f"💎 Market Cap: `${mcap:,.0f}`"
        )
        await _edit_or_reply(wait,text)
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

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
@app.on_message(cmd("mlbb","ml"))
async def mlbb_handler(client, message):
    args=get_args(message)
    tokens=args.split()
    if not args: return await _bot_reply(message,"🎮 **Mobile Legends**\n\n`/ml <user_id> <zone_id>`\nContoh: `/ml 123456789 1234\n\nCara cek ID: Buka profil → titik 3 → ID")
    if len(tokens)<2: return await _bot_reply(message,"🎮 Format: /ml <user_id> <zone_id>`\nContoh: `/ml 123456789 1234`")
    uid,zoneid=tokens[0],tokens[1]
    wait=await _send_loading(message,"🎮 _Cek akun MLBB..._")
    try:
        payload=json.dumps({"uid":uid,"zoneId":zoneid}).encode()
        req=urllib.request.Request(
            "https://api.isan.eu.org/nickname/ml",
            data=payload,
            headers={"Content-Type":"application/json"}
        )
        with urllib.request.urlopen(req,timeout=15) as r: data=json.loads(r.read())
        if not data.get("success"): return await _edit_or_reply(wait,f"❌ {data.get('message','Akun tidak ditemukan')}")
        name=data.get("name","?")
        await _edit_or_reply(wait,
            f"🎮 **Mobile Legends**\n\n"
            f"👤 Nama   : **{esc(name)}**\n"
            f"🆔 ID     : `{uid}` (`{zoneid}`)"
        )
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

@app.on_message(cmd("ff","freefire"))
async def ff_handler(client, message):
    uid=get_args(message)
    if not uid: return await _bot_reply(message,"Usage: /ff <uid>")
    wait=await _send_loading(message,"🎮 _Cek akun Free Fire..._")
    try:
        data=json.loads(http_get(f"https://api.isan.eu.org/nickname/ff?id={uid}"))
        if not data.get("success"): return await _edit_or_reply(wait,f"❌ {data.get('message','Akun tidak ditemukan')}")
        name=data.get("name","?")
        await _edit_or_reply(wait,
            f"🎮 **Free Fire**\n\n"
            f"👤 Nama : **{esc(name)}**\n"
            f"🆔 UID  : `{uid}`"
        )
    except Exception as e: await _edit_or_reply(wait,f"❌ `{esc(str(e))}`")

# ─── RANDOM / FUN ──────────────────────────────────────────────────────────
# Music search results storage {uid: [{"title","url","duration","thumbnail"}]}
music_results = {}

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
                btn(f"🎵 {i+1}. MP3", callback=f"music_dl_mp3_{uid}_{i}"),
                btn(f"🎬 MP4", callback=f"music_dl_mp4_{uid}_{i}"),
            ])
        rows.append([btn("❌ Batal", callback=f"music_cancel_{uid}")])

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
    log(f"☁️  CF     : {len(load_cf_apis())} accounts")
    log(f"🔰 Sudo   : {len(load_sudo())} users")
    log(f"🤖 Mode   : Bot Token (prefix: /)")
    try:
        app.run()
    except (KeyboardInterrupt, SystemExit):
        pass
