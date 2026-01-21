# Vivu Chat Bot - Deployment Guide

## 🚀 Overview
Vivu Chat Bot is a feature-rich Telegram bot combining RPG, Economy, and AI Chat. Optimized for **Replit** and **Ubuntu VPS**.

---

## 🛠️ Deployment on Replit
1. **Secrets:** Add `BOT_TOKEN`, `MONGO_URI`, and `OWNER_ID` in the Secrets tab.
2. **Run:** Click the "Run" button. The bot uses the "Vivu Bot" workflow automatically.
3. **AI:** Uses Replit's native OpenRouter integration (No API key needed).

---

## 🐧 Deployment on Ubuntu VPS
1. **Install Dependencies:**
   ```bash
   sudo apt update && sudo apt install python3 python3-pip git -y
   ```
2. **Clone Repo:**
   ```bash
   git clone <your-repo-url> && cd vivu
   ```
3. **Environment Variables:**
   Create a `.env` file:
   ```env
   BOT_TOKEN=your_bot_token
   MONGO_URI=your_mongodb_uri
   OWNER_ID=your_id
   LOGGER_ID=-100...
   # Optional:
   GROQ_API_KEY=...
   MISTRAL_API_KEY=...
   ```
4. **Install Python Packages:**
   ```bash
   pip3 install -r requirements.txt
   ```
5. **Run with Systemd (Recommended):**
   Create `/etc/systemd/system/vivu.service`:
   ```ini
   [Unit]
   Description=Vivu Chat Bot
   After=network.target

   [Service]
   User=root
   WorkingDirectory=/root/vivu
   ExecStart=/usr/bin/python3 Vivu.py
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```
   ```bash
   sudo systemctl enable vivu && sudo systemctl start vivu
   ```

---

## 💎 Recent Updates & Optimization
- **AI 3-Tier Fallback:** OpenRouter -> Pollinations -> Direct Prompt.
- **Sticker System:** Fixed `StickerSet` initialization using raw API calls for 100% stability.
- **Economy & RPG:** Balanced shop prices and rewards.
- **VPS Ready:** Added `.env` support and high-timeout network configuration.
- **Memory Optimized:** Lightweight MongoDB interactions and Flask health checks.

---
*Developed with ❤️ by @EliteSid*
