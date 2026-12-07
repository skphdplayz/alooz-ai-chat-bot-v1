#!/usr/bin/env python3
# ============================================================
#  ALOOZ HOSTING — Discord AI Chat Bot
#  Owner: SKPHDGAMER | Company: ALOOZ HOSTING
#  Works like ChatGPT / DeepSeek / Gemini / Copilot
# ============================================================

import discord
from discord.ext import commands
import aiohttp
import json
import os
import asyncio
import urllib.parse
import re
from datetime import datetime
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
LOG_FILE = os.path.join(BASE_DIR, "bot.log")

# ---------- Helpers ----------

def load_config():
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=4)

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def log(msg):
    ts = now_str()
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass

# ---------- Config ----------

config = load_config()
TOKEN = config.get("token")
OWNER_ID = int(config.get("owner_id", 0))
AI_CHANNEL_ID = config.get("ai_channel")
LOG_CHANNEL_ID = config.get("log_channel")
GEMINI_API_KEY = config.get("gemini_api_key", "")

SERVER_INFO = config.get(
    "server_info", 
    "ALOOZ HOSTING is a premium game and VPS hosting provider. The owner is SKPHDGAMER."
)

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# ---------- Chat Memory ----------
user_conversations = defaultdict(list)
MAX_HISTORY = 10 

def add_to_history(user_id, role, text):
    user_conversations[user_id].append({"role": role, "content": text})
    if len(user_conversations[user_id]) > MAX_HISTORY * 2:
        user_conversations[user_id].pop(0)

# ---------- Anti-Duplicate & Cleaner ----------
def clean_response(text):
    if not text: return text
    
    # ১. একই লাইন বারবার আসলে ডিলিট করা
    lines = text.split('\n')
    seen = set()
    unique_lines = []
    for line in lines:
        line_stripped = line.strip()
        if line_stripped and line_stripped not in seen:
            seen.add(line_stripped)
            unique_lines.append(line)
        elif not line_stripped:
            unique_lines.append(line)
    
    text = '\n'.join(unique_lines)
    
    # ২. একই সাথে একাধিক Greeting থাকলে শুধু প্রথমটি রাখা
    greetings = ["Hello!", "Hi!", "Hi there!", "Hello there!", "Namaste!"]
    for greet in greetings:
        if text.count(greet) > 1:
            parts = text.split(greet)
            text = greet + "".join(parts[1:]).strip()
            break
            
    return text.strip()

# ---------- AI Logic (Serial Fallback) ----------

async def get_ai_response(user_id, new_prompt):
    
    system_prompt = (
        "You are ALOOZ AI, a helpful assistant for ALOOZ HOSTING. "
        f"OFFICIAL SERVER INFORMATION: {SERVER_INFO}. "
        "RULES:\n"
        "1. NEVER mention that you cannot see member lists, UI, or interfaces. Just answer the user.\n"
        "2. If the user says 'hinglish' or 'bangla', reply in that language immediately.\n"
        "3. Do NOT repeat greetings like 'Hello, how can I help you?' if you are already in a conversation.\n"
        "4. Keep answers short, natural, and exactly to the point."
    )

    history = user_conversations[user_id]
    
    chat_context = ""
    for msg in history:
        chat_context += f"{msg['role'].capitalize()}: {msg['content']}\n"

    full_prompt = f"{system_prompt}\n\n--- CHAT HISTORY ---\n{chat_context}\nUser: {new_prompt}\nAssistant:"

    # ---------------------------------------------------------
    # API 1: Google Gemini (Try 1st)
    # ---------------------------------------------------------
    if GEMINI_API_KEY and GEMINI_API_KEY.strip() != "":
        try:
            url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
            headers = {"Content-Type": "application/json"}
            params = {"key": GEMINI_API_KEY.strip()} 
            
            contents = [{"role": "user", "parts": [{"text": system_prompt}]}]
            contents.append({"role": "model", "parts": [{"text": "Understood."}]})
            
            for msg in history:
                contents.append({"role": "user" if msg["role"] == "user" else "model", "parts": [{"text": msg["content"]}]})
            contents.append({"role": "user", "parts": [{"text": new_prompt}]})

            data = {"contents": contents}
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, headers=headers, params=params, timeout=aiohttp.ClientTimeout(total=90)) as resp:
                    if resp.status == 200:
                        result = await resp.json()
                        text = result["candidates"][0]["content"]["parts"][0]["text"]
                        log("Success: API 1 (Gemini) responded.")
                        return clean_response(text)
        except Exception as e:
            log(f"API 1 (Gemini) failed: {e}. Moving to API 2...")

    # ---------------------------------------------------------
    # API 2: Pollinations Auto (Try 2nd)
    # ---------------------------------------------------------
    try:
        encoded_prompt = urllib.parse.quote(full_prompt)
        url = f"https://text.pollinations.ai/{encoded_prompt}"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=90)) as resp:
                if resp.status == 200:
                    text = await resp.text()
                    if text and len(text.strip()) > 0:
                        log("Success: API 2 (Pollinations) responded.")
                        return clean_response(text)
    except Exception as e:
        log(f"API 2 (Pollinations) failed: {e}. Moving to API 3...")

    # ---------------------------------------------------------
    # API 3: Free Anthropic (Try 3rd)
    # ---------------------------------------------------------
    try:
        url = "https://api.freekeyanthropicapi.com/v1/chat/completions"
        headers = {"Content-Type": "application/json"}
        
        messages = [{"role": "system", "content": system_prompt}]
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": new_prompt})

        data = {"model": "free-ai", "messages": messages}
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data, headers=headers, timeout=aiohttp.ClientTimeout(total=90)) as resp:
                if resp.status == 200:
                    result = await resp.json()
                    text = result["choices"][0]["message"]["content"]
                    if text and len(text.strip()) > 0:
                        log("Success: API 3 (Anthropic) responded.")
                        return clean_response(text)
    except Exception as e:
        log(f"API 3 (Anthropic) failed: {e}. Moving to API 4...")

    # ---------------------------------------------------------
    # API 4: UncloseAI (Try 4th)
    # ---------------------------------------------------------
    try:
        url = "https://uncloseai.com/v1/chat/completions" 
        headers = {"Content-Type": "application/json"}
        
        messages = [{"role": "system", "content": system_prompt}]
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": new_prompt})

        data = {"model": "Hermes-3-Llama-3.1-8B", "messages": messages}
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data, headers=headers, timeout=aiohttp.ClientTimeout(total=90)) as resp:
                if resp.status == 200:
                    result = await resp.json()
                    text = result["choices"][0]["message"]["content"]
                    if text and len(text.strip()) > 0:
                        log("Success: API 4 (UncloseAI) responded.")
                        return clean_response(text)
    except Exception as e:
        log(f"API 4 (UncloseAI) failed: {e}.")

    return "⛔ Sorry, all AI services are currently busy. Please try again."

# ---------- Logging ----------

async def log_to_channel(text):
    if LOG_CHANNEL_ID:
        ch = bot.get_channel(int(LOG_CHANNEL_ID))
        if ch:
            try:
                await ch.send(text)
            except Exception:
                pass

# ---------- Events ----------

@bot.event
async def on_ready():
    log("=" * 52)
    log("ALOOZ HOSTING — Discord AI Bot")
    log(f"Logged in as {bot.user} (ID: {bot.user.id})")
    log(f"AI Channel ID: {AI_CHANNEL_ID}")
    log("=" * 52)
    try:
        synced = await bot.tree.sync()
        log(f"Synced {len(synced)} slash commands.")
    except Exception as e:
        log(f"Sync error: {e}")

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if AI_CHANNEL_ID and message.channel.id == int(AI_CHANNEL_ID):
        await handle_ai_chat(message)
        return

    await bot.process_commands(message)

async def handle_ai_chat(message):
    await log_to_channel(f"**[{now_str()}]** {message.author.mention}:\n> {message.content[:500]}")

    # ❌ অটো-ডিলিট সরিয়ে দেওয়া হয়েছে, তাই ইউজারের মেসেজ ডিলিট হবে না
    # try:
    #     await message.delete()
    # except Exception:
    #     pass

    content = message.content.strip()
    has_image = bool(message.attachments)

    if not content and not has_image:
        return

    # টাইপিং সিস্টেম (নরমাল মেম্বারের মতো)
    async with message.channel.typing():
        prompt = content
        if has_image:
            names = ", ".join(a.filename for a in message.attachments)
            prompt = (prompt + f"\n[User uploaded image(s): {names}]").strip()

        if not prompt:
            prompt = "The user uploaded an image."

        answer = await get_ai_response(message.author.id, prompt)
        
        # টাইপিং ডিলে (১.৫ থেকে ৩ সেকেন্ড)
        typing_delay = min(max(len(answer) / 50, 1.5), 3.0)
        await asyncio.sleep(typing_delay)

        # হিস্ট্রিতে সেভ
        add_to_history(message.author.id, "user", prompt)
        add_to_history(message.author.id, "assistant", answer)

        # লম্বা উত্তর ভেঙে পাঠানো (কিন্তু কোনো ডুপ্লিকেট ছাড়া)
        for i in range(0, len(answer), 1900):
            await message.channel.send(answer[i:i + 1900])
            await asyncio.sleep(0.5)

    await log_to_channel(f"**ALOOZ AI replied:**\n> {answer[:500]}")


# ---------- Slash Commands ----------

def is_owner(interaction):
    return interaction.user.id == OWNER_ID

@bot.tree.command(name="set_server_info", description="[Admin] Set the ALOOZ HOSTING server information.")
async def set_server_info(interaction: discord.Interaction, info: str):
    global SERVER_INFO
    if not is_owner(interaction):
        await interaction.response.send_message("⛔ Only the bot owner can use this.", ephemeral=True)
        return
    
    SERVER_INFO = info.strip()
    config["server_info"] = SERVER_INFO
    save_config(config)
    
    log(f"Server Info updated by {interaction.user}")
    await interaction.response.send_message("✅ Server info saved! The bot will now use this information.", ephemeral=True)

@bot.tree.command(name="set_gemini_api", description="[Admin] Set the Google Gemini API Key securely.")
async def set_gemini_api(interaction: discord.Interaction, api_key: str):
    global GEMINI_API_KEY
    if not is_owner(interaction):
        await interaction.response.send_message("⛔ Only the bot owner can use this.", ephemeral=True)
        return
    
    GEMINI_API_KEY = api_key.strip()
    config["gemini_api_key"] = GEMINI_API_KEY
    save_config(config)
    
    log(f"Gemini API Key updated by {interaction.user}")
    await interaction.response.send_message("✅ Gemini API Key successfully updated!", ephemeral=True)

@bot.tree.command(name="reset_memory", description="Clear the bot's memory for your chat.")
async def reset_memory(interaction: discord.Interaction):
    user_conversations[interaction.user.id].clear()
    await interaction.response.send_message("🧠 Memory cleared! Starting fresh.", ephemeral=True)

@bot.tree.command(name="set_ai_chat_channel", description="Set this channel as the AI chat channel.")
async def set_ai_chat_channel(interaction: discord.Interaction):
    global AI_CHANNEL_ID
    if not is_owner(interaction):
        await interaction.response.send_message("⛔ Admin only.", ephemeral=True)
        return
    AI_CHANNEL_ID = interaction.channel.id
    config["ai_channel"] = AI_CHANNEL_ID
    save_config(config)
    log(f"AI channel set to {AI_CHANNEL_ID}")
    await interaction.response.send_message(f"✅ AI channel set to {interaction.channel.mention}.")

@bot.tree.command(name="bot_clear", description="[Admin] Clear recent bot messages in this channel.")
async def bot_clear(interaction: discord.Interaction):
    if not is_owner(interaction) and not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("⛔ Manage Messages permission required.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    deleted = await interaction.channel.purge(limit=100, check=lambda m: m.author == bot.user)
    await interaction.followup.send(f"✅ Cleared {len(deleted)} messages.", ephemeral=True)

@bot.tree.command(name="bot_status", description="Show bot status.")
async def bot_status(interaction: discord.Interaction):
    latency = round(bot.latency * 1000, 2)
    embed = discord.Embed(title="🤖 ALOOZ AI — Status", color=discord.Color.green())
    embed.add_field(name="Status", value="🟢 Online")
    embed.add_field(name="Ping", value=f"{latency} ms")
    embed.add_field(name="Gemini API", value="✅ Configured" if GEMINI_API_KEY else "❌ Not Set")
    embed.add_field(name="Server Info", value="✅ Set" if SERVER_INFO else "❌ Not Set")
    embed.set_footer(text="ALOOZ HOSTING | SKPHDGAMER")
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="bot_ping", description="Check bot latency.")
async def bot_ping(interaction: discord.Interaction):
    latency = round(bot.latency * 1000, 2)
    await interaction.response.send_message(f"🏓 Pong! `{latency} ms`")

@bot.tree.command(name="bot_log_channel", description="Set this channel to receive bot logs.")
async def bot_log_channel(interaction: discord.Interaction):
    global LOG_CHANNEL_ID
    if not is_owner(interaction):
        await interaction.response.send_message("⛔ Admin only.", ephemeral=True)
        return
    LOG_CHANNEL_ID = interaction.channel.id
    config["log_channel"] = LOG_CHANNEL_ID
    save_config(config)
    log(f"Log channel set to {LOG_CHANNEL_ID}")
    await interaction.response.send_message(f"✅ Log channel set.")

# ---------- Run Bot ----------

if __name__ == "__main__":
    if not TOKEN:
        print("Error: Token missing.")
    else:
        bot.run(TOKEN)