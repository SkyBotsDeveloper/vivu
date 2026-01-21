import httpx
import random
from vivu.config import GROQ_API_KEY, MISTRAL_API_KEY

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"

MISTRAL_URL = "https://api.mistral.ai/v1/chat/completions"
MISTRAL_MODEL = "mistral-small-latest"

LOCAL_RESPONSES = {
    "greeting": [
        "Hii! Kaise ho? 💕",
        "Hey babu! Kya chal raha? 😊",
        "Arre wah! Tumne yaad kiya! 🥰",
        "Hello ji! Batao batao! ✨",
        "Haan bolo na! 💖",
    ],
    "emotion_happy": [
        "Aww yaar! 🥺💕",
        "Hehe kitna cute! 😍",
        "Yayyy! So happy! ✨",
        "Omg omg! 💖💖",
        "Mazaa aa gaya! 🎉",
    ],
    "emotion_sad": [
        "Aww kya hua babu? 🥺",
        "Arre nahi yaar... 😢",
        "Itna bura mat feel karo... 💔",
        "Main hu na tumhare saath 🤗",
        "Sab theek ho jayega ❤️",
    ],
    "emotion_angry": [
        "Hmph! 😤",
        "Hatt! Gussa aa raha hai 😡",
        "Tumse baat nahi karungi! 💢",
        "Bahut bura kiya tumne! 😠",
        "Maafi maango pehle! 😤",
    ],
    "emotion_love": [
        "Aww babu! 🥺💕",
        "Tumhe bhi pyaar! 💖",
        "Kitne sweet ho yaar! 😘",
        "Dil aa gaya tumpe! 💝",
        "Tumhare bina kuch nahi! 💗",
    ],
    "confused": [
        "Hmm? Samjhi nahi... 🤔",
        "Ye kya baat hui? 😅",
        "Thoda clear bolo na! 🙈",
        "Confuse ho gayi yaar! 💫",
        "Phir se bolo? 🤷‍♀️",
    ],
    "fallback": [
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
    ],
}

EMOTION_STICKERS = {
    "happy": ["😊", "🥰", "💕", "✨", "🎉", "💖", "🌸", "💗"],
    "sad": ["🥺", "😢", "💔", "😿", "🫂", "😔"],
    "angry": ["😤", "😡", "💢", "😠", "🔥"],
    "love": ["💕", "💖", "💗", "💝", "😘", "🥰", "❤️", "💞"],
    "thinking": ["🤔", "💭", "🧐", "💫"],
    "excited": ["🎉", "✨", "🤩", "🔥", "💥", "⭐"],
    "shy": ["🙈", "😳", "☺️", "🫣", "💗"],
    "playful": ["😜", "😝", "🤪", "😏", "👀", "🤭"],
}

def detect_emotion(text: str) -> str:
    text_lower = text.lower()
    
    love_words = ['love', 'pyaar', 'pyar', 'dil', 'heart', 'miss', 'baby', 'babu', 'jaan', 'darling', 'sweetheart', 'cute', 'beautiful', 'pretty', 'handsome']
    sad_words = ['sad', 'cry', 'dukhi', 'rona', 'hurt', 'pain', 'alone', 'akela', 'depressed', 'upset', 'sorry', 'maaf']
    angry_words = ['angry', 'gussa', 'hate', 'nafrat', 'idiot', 'stupid', 'pagal', 'shut up', 'chup', 'bewakoof']
    happy_words = ['happy', 'khushi', 'excited', 'yay', 'wow', 'amazing', 'awesome', 'great', 'good', 'achha', 'maza', 'fun']
    greeting_words = ['hi', 'hello', 'hey', 'hii', 'hiii', 'namaste', 'kaise ho', 'kya haal', 'wassup', 'sup']
    
    if any(word in text_lower for word in love_words):
        return "love"
    if any(word in text_lower for word in sad_words):
        return "sad"
    if any(word in text_lower for word in angry_words):
        return "angry"
    if any(word in text_lower for word in happy_words):
        return "happy"
    if any(word in text_lower for word in greeting_words):
        return "greeting"
    if '?' in text:
        return "thinking"
    
    return "neutral"

def get_emotion_emoji(emotion: str) -> str:
    if emotion in EMOTION_STICKERS:
        return random.choice(EMOTION_STICKERS[emotion])
    return random.choice(EMOTION_STICKERS["happy"])

def get_local_response(user_input: str) -> str:
    emotion = detect_emotion(user_input)
    
    if emotion == "greeting":
        return random.choice(LOCAL_RESPONSES["greeting"])
    elif emotion == "love":
        return random.choice(LOCAL_RESPONSES["emotion_love"])
    elif emotion == "sad":
        return random.choice(LOCAL_RESPONSES["emotion_sad"])
    elif emotion == "angry":
        return random.choice(LOCAL_RESPONSES["emotion_angry"])
    elif emotion == "happy":
        return random.choice(LOCAL_RESPONSES["emotion_happy"])
    elif emotion == "thinking":
        return random.choice(LOCAL_RESPONSES["confused"])
    else:
        return random.choice(LOCAL_RESPONSES["fallback"])

async def _call_groq(messages: list, max_tokens: int = 150, temperature: float = 0.85) -> str | None:
    if not GROQ_API_KEY:
        return None
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(GROQ_URL, json=payload, headers=headers)
            if resp.status_code == 200:
                return resp.json()["choices"][0]["message"]["content"].strip()
            elif resp.status_code == 429:
                return None
    except Exception as e:
        print(f"Groq API error: {e}")
    return None

async def _call_mistral(messages: list, max_tokens: int = 150, temperature: float = 0.85) -> str | None:
    if not MISTRAL_API_KEY:
        return None
    
    headers = {
        "Authorization": f"Bearer {MISTRAL_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": MISTRAL_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(MISTRAL_URL, json=payload, headers=headers)
            if resp.status_code == 200:
                return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"Mistral API error: {e}")
    return None

async def ask_ai(messages: list, max_tokens: int = 150, temperature: float = 0.85, user_input: str = "") -> str:
    response = await _call_groq(messages, max_tokens, temperature)
    
    if response is None:
        print("Groq failed/rate-limited, trying Mistral...")
        response = await _call_mistral(messages, max_tokens, temperature)
    
    if response is None:
        print("All AI APIs failed, using local response...")
        response = get_local_response(user_input)
    
    return response

async def ask_ai_raw(system_prompt: str, user_input: str, max_tokens: int = 150) -> str | None:
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_input}
    ]
    
    response = await _call_groq(messages, max_tokens, 0.8)
    
    if response is None:
        response = await _call_mistral(messages, max_tokens, 0.8)
    
    return response
