#!/usr/bin/env python3
# ============================================================
#  ALOOZ HOSTING — Discord AI Chat Bot
#  Owner: SKPHDGAMER | Company: ALOOZ HOSTING
#  Works like ChatGPT / DeepSeek / Gemini / Copilot
#  Multi-language chat, problem solving, auto-delete messages
# ============================================================

import discord
from discord.ext import commands
import aiohttp
import json
import os
import asyncio
import urllib.parse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
LOG_FILE = os.path.join(BASE_DIR, "bot.log")

# ---------- helpers ----------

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

config = load_config()
TOKEN = config["token"]
OWNER_ID = int(config["owner_id"])
AI_CHANNEL_ID = config.get("ai_channel")
LOG_CHANNEL_ID = config.get("log_channel")

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# ---------- AI Logic (Auto Keyless & 4 Fallbacks) ----------

async def get_ai_response(prompt):
    
    # ---------------------------------------------------------
    # API 1: Google Gemini (Optional Key)
    # ---------------------------------------------------------
    # If you have a Gemini Key, put it below. If not, leave it as it is.
    GEMINI_KEY = "YOUR_GEMINI_API_KEY" 
    
    if GEMINI_KEY and GEMINI_KEY != "YOUR_GEMINI_API_KEY":
        try:
            url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
            headers = {"Content-Type": "application/json"}
            params = {"key": GEMINI_KEY} 
            data = {"contents": [{"parts": [{"text": prompt}]}]}
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, headers=headers, params=params, timeout=aiohttp.ClientTimeout(total=90)) as resp:
                    if resp.status == 200:
                        result = await resp.json()
                        text = result["candidates"][0]["content"]["parts"][0]["text"].strip()
                        if text: return text
        except Exception as e:
            log(f"API 1 (Gemini) failed: {e}")

    # ---------------------------------------------------------
    # API 2: Pollinations Auto (Auto Keyless)
    # ---------------------------------------------------------
    try:
        # Pollinations works without a key using GET request
        encoded_prompt = urllib.parse.quote(prompt)
        url = f"https://text.pollinations.ai/{encoded_prompt}"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=90)) as resp:
                if resp.status == 200:
                    text = (await resp.text()).strip()
                    if text: return text
    except Exception as e:
        log(f"API 2 (Pollinations Auto) failed: {e}")

    # ---------------------------------------------------------
    # API 3: Free Anthropic Keyless (Auto Keyless)
    # ---------------------------------------------------------
    try:
        url = "https://api.freekeyanthropicapi.com/v1/chat/completions"
        headers = {"Content-Type": "application/json"}
        data = {
            "model": "free-ai",
            "messages": [{"role": "user", "content": prompt}]
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data, headers=headers, timeout=aiohttp.ClientTimeout(total=90)) as resp:
                if resp.status == 200:
                    result = await resp.json()
                    text = result["choices"][0]["message"]["content"].strip()
                    if text: return text
    except Exception as e:
        log(f"API 3 (FreeAnthropic) failed: {e}")

    # ---------------------------------------------------------
    # API 4: UncloseAI Keyless (Auto Keyless)
    # ---------------------------------------------------------
    try:
        url = "https://uncloseai.com/v1/chat/completions" 
        headers = {"Content-Type": "application/json"}
        data = {
            "model": "Hermes-3-Llama-3.1-8B",
            "messages": [{"role": "user", "content": prompt}]
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data, headers=headers, timeout=aiohttp.ClientTimeout(total=90)) as resp:
                if resp.status == 200:
                    result = await resp.json()
                    text = result["choices"][0]["message"]["content"].strip()
                    if text: return text
    except Exception as e:
        log(f"API 4 (UncloseAI) failed: {e}")

    # If all APIs fail
    return "⛔ Sorry, all AI services are currently down. Please try again later."

# ---------- logging to log channel ----------

async def log_to_channel(text):
    if LOG_CHANNEL_ID:
        ch = bot.get_channel(int(LOG_CHANNEL_ID))
        if ch:
            try:
                await ch.send(text)
            except Exception:
                pass

# ---------- events ----------

@bot.event
async def on_ready():
    log("=" * 52)
    log("ALOOZ HOSTING — Discord AI Bot")
    log("Owner: SKPHDGAMER")
    log(f"Logged in as {bot.user} (ID: {bot.user.id})")
    log(f"AI Channel ID: {AI_CHANNEL_ID}")
    log(f"Log Channel ID: {LOG_CHANNEL_ID}")
    log("=" * 52)
    try:
        synced = await bot.tree.sync()
        log(f"Synced {len(synced)} slash command(s).")
    except Exception as e:
        log(f"Slash command sync error: {e}")

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if AI_CHANNEL_ID and message.channel.id == int(AI_CHANNEL_ID):
        await handle_ai_chat(message)
        return

    await bot.process_commands(message)

async def handle_ai_chat(message):
    await log_to_channel(
        f"**[{now_str()}]** {message.author.mention} "
        f"(in <#{message.channel.id}>):\n> {message.content[:500]}"
    )

    try:
        await message.delete()
    except Exception:
        pass

    content = message.content.strip()
    has_image = bool(message.attachments)

    if not content and not has_image:
        return

    thinking = await message.channel.send("🤔 **Thinking...**")

    prompt = content
    if has_image:
        names = ", ".join(a.filename for a in message.attachments)
        prompt = (prompt + f"\n[User uploaded image(s): {names}. Please respond helpfully.]").strip()

    if not prompt:
        prompt = "The user uploaded an image but wrote no text. Ask them what they would like help with."

    full_prompt = (
        "You are ALOOZ AI, a helpful and friendly AI assistant created by ALOOZ HOSTING "
        "(owner: SKPHDGAMER). You can chat in ANY language (reply in the same language the "
        "user writes), answer questions, solve problems, explain things, and give accurate, "
        "clear and kind answers. Keep replies reasonably concise unless detail is needed.\n\n"
        f"User: {prompt}\nAssistant:"
    )

    answer = await get_ai_response(full_prompt)

    try:
        await thinking.delete()
    except Exception:
        pass

    for i in range(0, len(answer), 1900):
        await message.channel.send(answer[i:i + 1900])
        await asyncio.sleep(0.3)

    await log_to_channel(f"**ALOOZ AI replied:**\n> {answer[:500]}")

# ---------- slash commands ----------

def is_owner(interaction):
    return interaction.user.id == OWNER_ID

@bot.tree.command(name="set_ai_chat_channel", description="Set this channel as the AI chat channel.")
async def set_ai_chat_channel(interaction: discord.Interaction):
    global AI_CHANNEL_ID
    if not is_owner(interaction):
        await interaction.response.send_message("⛔ Only the bot owner can use this.", ephemeral=True)
        return
    AI_CHANNEL_ID = interaction.channel.id
    config["ai_channel"] = AI_CHANNEL_ID
    save_config(config)
    log(f"AI channel set to {AI_CHANNEL_ID} by {interaction.user}")
    await interaction.response.send_message(
        f"✅ AI chat channel set to {interaction.channel.mention}.\n"
        f"The bot will now reply **only** in this channel, and messages here will auto-delete."
    )

@bot.tree.command(name="remove_ai_chat_channel", description="Remove the AI chat channel setting.")
async def remove_ai_chat_channel(interaction: discord.Interaction):
    global AI_CHANNEL_ID
    if not is_owner(interaction):
        await interaction.response.send_message("⛔ Only the bot owner can use this.", ephemeral=True)
        return
    AI_CHANNEL_ID = None
    config["ai_channel"] = None
    save_config(config)
    log(f"AI channel removed by {interaction.user}")
    await interaction.response.send_message("✅ AI chat channel removed. The bot will no longer auto-reply anywhere.")

@bot.tree.command(name="bot_logs", description="[Admin only] Show recent bot logs.")
async def bot_logs(interaction: discord.Interaction):
    if not is_owner(interaction):
        await interaction.response.send_message("⛔ Admin only.", ephemeral=True)
        return
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()[-30:]
        content = "".join(lines) or "No logs yet."
        await interaction.response.send_message(f"```\n{content}\n```")
    else:
        await interaction.response.send_message("No log file found yet.")

@bot.tree.command(name="bot_status", description="Show bot status.")
async def bot_status(interaction: discord.Interaction):
    latency = round(bot.latency * 1000, 2)
    embed = discord.Embed(title="🤖 ALOOZ AI — Status", color=discord.Color.green())
    embed.add_field(name="Status", value="🟢 Online")
    embed.add_field(name="Ping", value=f"{latency} ms")
    embed.add_field(name="Servers", value=str(len(bot.guilds)))
    embed.add_field(name="AI Channel", value=f"<#{AI_CHANNEL_ID}>" if AI_CHANNEL_ID else "Not set")
    embed.add_field(name="Log Channel", value=f"<#{LOG_CHANNEL_ID}>" if LOG_CHANNEL_ID else "Not set")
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
        await interaction.response.send_message("⛔ Only the bot owner can use this.", ephemeral=True)
        return
    LOG_CHANNEL_ID = interaction.channel.id
    config["log_channel"] = LOG_CHANNEL_ID
    save_config(config)
    log(f"Log channel set to {LOG_CHANNEL_ID} by {interaction.user}")
    await interaction.response.send_message(
        f"✅ Log channel set to {interaction.channel.mention}.\n"
        f"All AI chats and bot logs will be sent here."
    )

# ---------- run bot ----------

if __name__ == "__main__":
    if not TOKEN:
        print("Error: Token is missing in config.json")
    else:
        bot.run(TOKEN)