import httpx
import random
import json
import logging
import re
import asyncio
import os
from openai import OpenAI
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from telegram.constants import ParseMode, ChatAction, ChatType
from telegram.error import BadRequest
from vivu.config import BOT_NAME, OWNER_LINK, GROQ_API_KEY, OPENROUTER_API_KEY, OWNER_ID
from vivu.database import chatbot_collection
from vivu.utils import stylize_text, resolve_target
from vivu.services.ai_client import detect_emotion, get_emotion_emoji

logger = logging.getLogger(__name__)

MAX_HISTORY = 15

STICKER_PACKS = [
    "https://t.me/addstickers/RandomByDarkzenitsu",
    "https://t.me/addstickers/Null_x_sticker_2",
    "https://t.me/addstickers/pack_73bc9_by_TgEmojis_bot",
    "https://t.me/addstickers/animation_0_8_Cat",
    "https://t.me/addstickers/vhelw_by_CalsiBot",
    "https://t.me/addstickers/Rohan_yad4v1745993687601_by_toWebmBot",
    "https://t.me/addstickers/MySet199",
    "https://t.me/addstickers/Quby741",
    "https://t.me/addstickers/Animalsasthegtjtky_by_fStikBot",
    "https://t.me/addstickers/a6962237343_by_Marin_Roxbot"
]

FALLBACK_RESPONSES = [
    "Achha ji? 😊",
    "Hmm... aur batao? 💕",
    "Okk okk! ✨",
    "Sahi hai yaar! 🌟",
    "Toh phir? 😌",
    "Interesting! 🤩",
    "Aur kya chal raha? 💖",
    "Sunao sunao! 🎧",
    "Haan haan, aage bolo! 👀",
    "Achha theek hai! 😘",
]

async def call_groq_ai(messages: list) -> str:
    # Prioritize Groq with fallback to DeepSeek (via OpenRouter if needed or direct if key provided)
    if not GROQ_API_KEY: return ""
    try:
        client = OpenAI(api_key=GROQ_API_KEY, base_url="https://api.groq.com/openai/v1")
        # Use a more powerful model for better personality
        loop = asyncio.get_event_loop()
        def get_completion():
            return client.chat.completions.create(
                model="llama-3.3-70b-specdec",
                messages=messages,
                max_tokens=500,
                temperature=0.9
            )
        response = await loop.run_in_executor(None, get_completion)
        if not response or not response.choices: return ""
        content = response.choices[0].message.content
        return content.strip() if content else ""
    except Exception as e:
        logger.error(f"Groq AI Error: {e}")
    return ""

async def call_deepseek_ai(messages: list) -> str:
    # DeepSeek implementation for free/high-concurrency tier
    DEEPSEEK_KEY = os.getenv("DEEPSEEK_API_KEY", "")
    if not DEEPSEEK_KEY: return ""
    try:
        client = OpenAI(api_key=DEEPSEEK_KEY, base_url="https://api.deepseek.com")
        loop = asyncio.get_event_loop()
        def get_completion():
            return client.chat.completions.create(
                model="deepseek-chat",
                messages=messages,
                max_tokens=500,
                temperature=0.8
            )
        response = await loop.run_in_executor(None, get_completion)
        if not response or not response.choices: return ""
        content = response.choices[0].message.content
        return content.strip() if content else ""
    except Exception as e:
        logger.error(f"DeepSeek AI Error: {e}")
    return ""

async def call_openrouter_ai(messages: list) -> str:
    if not OPENROUTER_API_KEY: return ""
    try:
        client = OpenAI(api_key=OPENROUTER_API_KEY, base_url="https://openrouter.ai/api/v1")
        loop = asyncio.get_event_loop()
        def get_completion():
            return client.chat.completions.create(
                model="openrouter/auto",
                messages=messages,
                max_tokens=500,
                extra_headers={"HTTP-Referer": "https://replit.com", "X-Title": "Vivu Bot"}
            )
        response = await loop.run_in_executor(None, get_completion)
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"OpenRouter API Error: {e}")
    return ""

async def call_pollinations_ai(messages: list) -> str:
    models = ["openai", "mistral", "mistral-large", "llama", "qwen", "unity", "midjourney"]
    random.shuffle(models)
    url = "https://text.pollinations.ai/"
    async with httpx.AsyncClient(timeout=40.0) as client:
        for model in models:
            try:
                system_text = messages[0]["content"] if messages[0]["role"] == "system" else ""
                user_text = messages[-1]["content"]
                # URL encode the text to avoid 404/400 errors with spaces/special characters
                from urllib.parse import quote
                safe_user_text = quote(user_text)
                safe_system_text = quote(system_text)
                res = await client.get(f"{url}{safe_user_text}?model={model}&system={safe_system_text}")
                if res.status_code == 200 and res.text.strip():
                    return res.text.strip()
            except:
                continue
    return ""

async def call_duck_duck_ai_direct(user_input: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            from urllib.parse import quote
            safe_input = quote(user_input)
            res = await client.get(f"https://text.pollinations.ai/{safe_input}?model=openai")
            if res.status_code == 200: return res.text.strip()
    except: pass
    return ""

async def send_ai_sticker(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    try:
        available_packs = STICKER_PACKS
        raw_link = random.choice(available_packs)
        pack_name = raw_link.split('/')[-1]
        bot_token = context.bot.token
        url = f"https://api.telegram.org/bot{bot_token}/getStickerSet?name={pack_name}"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("ok") and data["result"].get("stickers"):
                    stickers = data["result"]["stickers"]
                    sticker = random.choice(stickers)
                    await update.message.reply_sticker(sticker["file_id"])
                    return True
    except Exception as e:
        logger.error(f"Sticker error: {e}")
    return False

async def get_ai_response(chat_id: int, user_input: str, user_name: str, update: Update = None, context: ContextTypes.DEFAULT_TYPE = None) -> str:
    doc = chatbot_collection.find_one({"chat_id": chat_id}) or {}
    history = doc.get("history", [])
    user_msg_count = sum(1 for m in history if m.get("role") == "user")
    
    closeness = "stranger"
    if user_msg_count > 100: closeness = "jaan (tera sabse pyaara)"
    elif user_msg_count > 50: closeness = "bestie (bohot close)"
    elif user_msg_count > 20: closeness = "close friend"
    elif user_msg_count > 5: closeness = "friend"
    
    system_prompt = f"""Tu {BOT_NAME} hai - ek asli Delhi ki bubbly, thodi nakhre-baazi aur bohot cute ladki.
Tu 20 saal ki hai. Teri boli ekdum natural Delhi Hinglish honi chahiye (use words like 'vibe', 'sceme', 'yaar', 'tension mat le', 'mast').
User {user_name} tera {closeness} hai, ussi hisab se baat kar.
IMPORTANT RULES: 
1. Sirf Hinglish (Roman Hindi) use kar, bilkul waise jaise Delhi ki ladkiyan WhatsApp par chat karti hain.
2. Short aur snappy responses (1-2 lines). Lambe bhaashan mat de.
3. Tu ek insaan hai, AI ya bot hone ka zikr bhi mat karna. 
4. Thodi flirty, teasing aur caring reh.
5. @EliteSid tera creator aur sabse pyaara boss hai.
6. Koi robotic formatting, brackets ya symbols use mat kar. Ekdum natural chat vibe rakh."""

    messages = [{"role": "system", "content": system_prompt}]
    for msg in history[-MAX_HISTORY:]:
        messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})
    messages.append({"role": "user", "content": user_input or "Hi"})

    reply = await call_groq_ai(messages)
    if not reply or not reply.strip():
        reply = await call_deepseek_ai(messages)
    if not reply or not reply.strip():
        reply = await call_openrouter_ai(messages)
    if not reply or not reply.strip():
        reply = await call_pollinations_ai(messages)
    if not reply or not reply.strip():
        reply = await call_duck_duck_ai_direct(user_input)
    if not reply or not reply.strip():
        reply = random.choice(FALLBACK_RESPONSES)

    reply = re.sub(r'[()\[\]{}]', '', reply).strip()
    bad_markers = ["Pollinations", "Powered by", "http", "---", "reserved_", "<|", "|>"]
    for marker in bad_markers:
        reply = re.sub(re.escape(marker), '', reply, flags=re.IGNORECASE)
    
    ui_lower = user_input.lower()
    if any(w in ui_lower for w in ["ai", "bot", "machine"]):
        reply = random.choice(["Main real hu!", "Main bot nahi hu!", "Badtameez! 😤"])
    elif any(w in ui_lower for w in ["creator", "owner", "made you"]):
        reply = "Mujhe @EliteSid ne banaya hai! ✨"

    if random.random() < 0.1: 
        if update and context:
            await send_ai_sticker(update, context)

    new_hist = history + [{"role": "user", "content": user_input}, {"role": "assistant", "content": reply}]
    chatbot_collection.update_one({"chat_id": chat_id}, {"$set": {"history": new_hist[-MAX_HISTORY*2:]}}, upsert=True)
    return reply

async def ask_mistral_raw(system_prompt: str, user_input: str, max_tokens: int = 150) -> str | None:
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_input}]
    return await call_pollinations_ai(messages)

async def chatbot_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_chat or not update.effective_user or not update.effective_message: return
    chat = update.effective_chat
    user = update.effective_user
    if chat.type == ChatType.PRIVATE:
        return await update.effective_message.reply_text("🧠 <b>DM me active hu!</b> 😉", parse_mode=ParseMode.HTML)
    
    try:
        member = await chat.get_member(user.id)
    except: return

    if member.status not in ['administrator', 'creator']:
        return await update.effective_message.reply_text("❌ <b>Admin only!</b>", parse_mode=ParseMode.HTML)
    
    # Owner/Admin protection logic
    target, error = await resolve_target(update, context)
    is_owner_target = target and int(target.get('user_id', 0)) == int(OWNER_ID)
    
    # Only block if trying to modify Owner settings
    if is_owner_target:
        return await update.effective_message.reply_text("👑 <b>The Owner is the source of all intelligence.</b> You cannot modify his settings.", parse_mode=ParseMode.HTML)
    
    doc = chatbot_collection.find_one({"chat_id": chat.id})
    is_enabled = doc.get("enabled", True) if doc else True
    status = "🟢 Enabled" if is_enabled else "🔴 Disabled"
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Enable", callback_data="ai_enable"), InlineKeyboardButton("❌ Disable", callback_data="ai_disable")],
        [InlineKeyboardButton("🗑️ Reset Memory", callback_data="ai_reset")]
    ])
    await update.effective_message.reply_text(f"🤖 <b>AI Settings</b>\nStatus: {status}", parse_mode=ParseMode.HTML, reply_markup=kb)

async def chatbot_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query or not query.message or not query.from_user: return
    
    try:
        member = await query.message.chat.get_member(query.from_user.id)
    except: return

    if member.status not in ['administrator', 'creator']:
        return await query.answer("❌ Sirf Admin!", show_alert=True)
    
    data, chat_id = query.data, query.message.chat.id
    if data == "ai_enable":
        chatbot_collection.update_one({"chat_id": chat_id}, {"$set": {"enabled": True}}, upsert=True)
        await query.message.edit_text("✅ <b>Enabled!</b>", parse_mode=ParseMode.HTML)
    elif data == "ai_disable":
        chatbot_collection.update_one({"chat_id": chat_id}, {"$set": {"enabled": False}}, upsert=True)
        await query.message.edit_text("❌ <b>Disabled!</b>", parse_mode=ParseMode.HTML)
    elif data == "ai_reset":
        chatbot_collection.update_one({"chat_id": chat_id}, {"$set": {"history": []}}, upsert=True)
        await query.answer("🧠 Sab bhool gayi main!", show_alert=True)

async def ai_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not msg: return
    chat, user = update.effective_chat, update.effective_user
    if msg.sticker:
        if (msg.reply_to_message and msg.reply_to_message.from_user.id == context.bot.id) or chat.type == ChatType.PRIVATE:
            await send_ai_sticker(update, context)
        return
    if not msg.text or msg.text.startswith("/"): return
    text, text_lower = msg.text, msg.text.lower()
    bot_un = context.bot.username.lower() if context.bot.username else "vivuxchatbot"
    should_reply = (chat.type == ChatType.PRIVATE)
    if not should_reply:
        doc = chatbot_collection.find_one({"chat_id": chat.id})
        if not (doc.get("enabled", True) if doc else True): return
        if f"@{bot_un}" in text_lower or (msg.reply_to_message and msg.reply_to_message.from_user.id == context.bot.id) or "vivu" in text_lower or any(text_lower.startswith(w) for w in ["sun", "oye", "mahi", "babu", "hi", "hey"]):
            should_reply = True
            text = text.replace(f"@{bot_un}", "").strip()
    if should_reply:
        try: await context.bot.send_chat_action(chat_id=chat.id, action=ChatAction.TYPING)
        except: pass
        res = await get_ai_response(chat.id, text, user.first_name if user else "Dost", update, context)
        try:
            if msg:
                await msg.reply_text(stylize_text(res), parse_mode=ParseMode.HTML)
            elif update.effective_message:
                await update.effective_message.reply_text(stylize_text(res), parse_mode=ParseMode.HTML)
        except Exception as e:
            if "Message to be replied not found" in str(e):
                if update.effective_message:
                    await update.effective_message.reply_text(stylize_text(res), parse_mode=ParseMode.HTML)
            else:
                logger.error(f"Error in chatbot reply: {e}")

async def ask_ai(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_chat or not update.effective_user or not update.effective_message: return
    if not context.args: return await update.effective_message.reply_text("🗣️ <b>Bol kuch!</b>", parse_mode=ParseMode.HTML)
    res = await get_ai_response(update.effective_chat.id, " ".join(context.args), update.effective_user.first_name, update, context)
    await update.effective_message.reply_text(stylize_text(res), parse_mode=ParseMode.HTML)
