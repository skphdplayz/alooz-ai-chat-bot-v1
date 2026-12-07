#!/bin/bash
# ============================================================
#  ALOOZ HOSTING — Discord AI Chat Bot Installer & Manager
#  Owner: SKPHDGAMER | Company: ALOOZ HOSTING
#  Usage: bash install.sh
# ============================================================

# GitHub raw URL for bot.py (set this to your repo's raw link)
GITHUB_RAW_URL="https://raw.githubusercontent.com/skphdplayz/alooz-ai-chat-bot-v1/main/bot.py"

BOT_FILE="bot.py"
CONFIG_FILE="config.json"
PID_FILE="bot.pid"
OUT_FILE="bot.out"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
BLUE='\033[0;34m'; CYAN='\033[0;36m'; WHITE='\033[1;37m'; NC='\033[0m'

# Allow `read` even when piped (curl ... | bash)
if [ ! -t 0 ]; then
    exec < /dev/tty
fi

detect_pkg() {
    if command -v apt-get >/dev/null 2>&1; then echo "apt";
    elif command -v dnf >/dev/null 2>&1; then echo "dnf";
    elif command -v yum >/dev/null 2>&1; then echo "yum";
    elif command -v apk >/dev/null 2>&1; then echo "apk";
    else echo "unknown"; fi
}

banner() {
    clear
    echo -e "${CYAN}"
    echo "   █████╗ ██╗     ██████╗  ██████╗ ███████╗"
    echo "  ██╔══██╗██║     ██╔══██╗██╔═══██╗╚══███╔╝"
    echo "  ███████║██║     ██████╔╝██║   ██║  ███╔╝"
    echo "  ██╔══██║██║     ██╔══██╗██║   ██║ ███╔╝"
    echo "  ██║  ██║███████╗██║  ██║╚██████╔╝███████╗"
    echo "  ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝"
    echo -e "${NC}"
    echo -e "${WHITE}         H O S T I N G${NC}"
    echo ""
    echo -e "${GREEN}  Discord AI Chat Bot — Installer${NC}"
    echo -e "${BLUE}  Owner: SKPHDGAMER${NC}"
    echo ""
}

type_animation() {
    banner
    local msg="ALOOZ HOSTING"
    echo ""
    printf "${WHITE}  "
    local i
    for ((i=0; i<${#msg}; i++)); do
        printf "%s" "${msg:$i:1}"
        sleep 0.06
    done
    printf "${NC}\n"
    sleep 0.8
    clear
}

install_deps() {
    PKG=$(detect_pkg)
    echo -e "${YELLOW}[*] Detected package manager: ${WHITE}$PKG${NC}"
    case "$PKG" in
        apt)  apt-get update -y && apt-get install -y python3 python3-pip python3-venv curl ;;
        dnf)  dnf install -y python3 python3-pip curl ;;
        yum)  yum install -y python3 python3-pip curl ;;
        apk)  apk add --no-cache python3 py3-pip curl ;;
        *)    echo -e "${RED}[!] Unsupported package manager${NC}"; exit 1 ;;
    esac
    echo -e "${GREEN}[✓] Base dependencies installed${NC}"
}

setup_bot() {
    echo -e "${YELLOW}[*] Installing Python packages (discord.py, aiohttp)...${NC}"
    
    # Trying normal install first
    pip3 install --upgrade pip --quiet 2>/dev/null
    pip3 install discord.py aiohttp --quiet 2>/dev/null
    
    # If not installed (Ubuntu 24.04 external managed env error), force install
    if ! python3 -c "import discord" 2>/dev/null; then
        echo -e "${YELLOW}[!] Standard install failed or blocked. Using --break-system-packages...${NC}"
        pip3 install discord.py aiohttp --quiet --break-system-packages
    fi

    echo -e "${GREEN}[✓] Python packages installed successfully${NC}"
}

ensure_bot_file() {
    if [ ! -f "$BOT_FILE" ]; then
        echo -e "${YELLOW}[!] bot.py not found locally. Downloading from GitHub...${NC}"
        curl -sSL -o "$BOT_FILE" "$GITHUB_RAW_URL"
        if [ ! -s "$BOT_FILE" ]; then
            echo -e "${RED}[!] Download failed. Check GITHUB_RAW_URL in the script.${NC}"
            exit 1
        fi
        echo -e "${GREEN}[✓] bot.py downloaded${NC}"
    fi
}

start_bot() {
    if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
        echo -e "${YELLOW}[!] Bot already running (PID $(cat "$PID_FILE"))${NC}"
        return
    fi
    nohup python3 "$BOT_FILE" > "$OUT_FILE" 2>&1 &
    echo $! > "$PID_FILE"
    echo -e "${GREEN}[✓] Bot started (PID $(cat "$PID_FILE"))${NC}"
}

stop_bot() {
    if [ -f "$PID_FILE" ]; then
        kill "$(cat "$PID_FILE")" 2>/dev/null || true
        rm -f "$PID_FILE"
        echo -e "${GREEN}[✓] Bot stopped${NC}"
    else
        echo -e "${YELLOW}[!] Bot is not running${NC}"
    fi
}

restart_bot() {
    stop_bot
    sleep 1
    start_bot
}

reset_token() {
    echo ""
    echo -e "${YELLOW}--- Reset Bot Token & Owner ID ---${NC}"
    read -rp "New Discord Bot Token: " NEW_TOKEN
    read -rp "New Bot Owner Discord ID: " NEW_OWNER
    if [ -f "$CONFIG_FILE" ]; then
        python3 - "$NEW_TOKEN" "$NEW_OWNER" <<'PYEOF'
import json, sys
cfg = json.load(open("config.json"))
cfg["token"] = sys.argv[1]
cfg["owner_id"] = sys.argv[2]
json.dump(cfg, open("config.json", "w"), indent=4)
PYEOF
        echo -e "${GREEN}[✓] Token & Owner ID updated${NC}"
        restart_bot
    else
        echo -e "${RED}[!] config.json not found. Run install first.${NC}"
    fi
    read -rp "Press Enter to continue..."
}

update_system() {
    echo -e "${YELLOW}[*] Updating full system...${NC}"
    case "$(detect_pkg)" in
        apt) apt-get update -y && apt-get upgrade -y ;;
        dnf) dnf update -y ;;
        yum) yum update -y ;;
        apk) apk update && apk upgrade ;;
    esac
    echo -e "${GREEN}[✓] System updated${NC}"
    read -rp "Press Enter to continue..."
}

show_resources() {
    echo -e "${CYAN}=== VPS Full Resources ===${NC}"
    echo -e "${BLUE}Uptime:${NC} $(uptime -p)"
    echo -e "${BLUE}Load average:${NC} $(uptime | awk -F'average:' '{print $2}')"
    echo ""
    echo -e "${BLUE}Memory:${NC}"
    free -h
    echo ""
    echo -e "${BLUE}Disk (root):${NC}"
    df -h /
    echo ""
    echo -e "${BLUE}CPU (top):${NC}"
    top -bn1 | head -5
    read -rp "Press Enter to continue..."
}

bot_status() {
    echo -e "${CYAN}=== Bot Status ===${NC}"
    if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
        local PID
        PID=$(cat "$PID_FILE")
        echo -e "${GREEN}[✓] Bot is RUNNING${NC}"
        echo -e "${BLUE}PID:${NC} $PID"
        echo -e "${BLUE}Running for:${NC} $(ps -o etime= -p "$PID" 2>/dev/null | tr -d ' ')"
    else
        echo -e "${RED}[✗] Bot is NOT running${NC}"
    fi
    if [ -f "$OUT_FILE" ]; then
        echo ""
        echo -e "${BLUE}Last output:${NC}"
        tail -5 "$OUT_FILE"
    fi
    read -rp "Press Enter to continue..."
}

reinstall() {
    echo -e "${YELLOW}[*] Reinstalling full system...${NC}"
    stop_bot
    install_deps
    setup_bot
    ensure_bot_file
    start_bot
    echo -e "${GREEN}[✓] Reinstall complete${NC}"
    read -rp "Press Enter to continue..."
}

uninstall() {
    echo -e "${YELLOW}[*] Uninstalling full system...${NC}"
    stop_bot
    rm -f "$BOT_FILE" "$CONFIG_FILE" "$PID_FILE" "$OUT_FILE"
    echo -e "${GREEN}[✓] Bot files removed${NC}"
    echo -e "${YELLOW}[!] Python packages left installed (safe to keep).${NC}"
    read -rp "Press Enter to continue..."
}

management_panel() {
    while true; do
        clear
        echo -e "${CYAN}============================================${NC}"
        echo -e "${GREEN}       ALOOZ HOSTING — Management Panel${NC}"
        echo -e "${CYAN}============================================${NC}"
        echo -e "${BLUE} 1)${NC} Reset Bot Token and Owner Id"
        echo -e "${BLUE} 2)${NC} Update Full System"
        echo -e "${BLUE} 3)${NC} Restart Bot"
        echo -e "${BLUE} 4)${NC} VPS Full Resource"
        echo -e "${BLUE} 5)${NC} Bot Status"
        echo -e "${BLUE} 6)${NC} Reinstall Full System"
        echo -e "${BLUE} 7)${NC} Uninstall Full System"
        echo -e "${BLUE} 8)${NC} Exit"
        echo -e "${CYAN}============================================${NC}"
        printf "Choose an option [1-8]: "
        read -r choice
        case "$choice" in
            1) reset_token ;;
            2) update_system ;;
            3) restart_bot; read -rp "Press Enter to continue..." ;;
            4) show_resources ;;
            5) bot_status ;;
            6) reinstall ;;
            7) uninstall ;;
            8) echo -e "${GREEN}Goodbye! 👋${NC}"; exit 0 ;;
            *) echo -e "${RED}Invalid option. Try again.${NC}"; sleep 1 ;;
        esac
    done
}

main() {
    if [ -f "$CONFIG_FILE" ] && [ -f "$BOT_FILE" ]; then
        echo -e "${GREEN}Bot already installed. Opening management panel...${NC}"
        sleep 1
        management_panel
        return
    fi

    type_animation

    echo -e "${GREEN}Welcome to ALOOZ HOSTING Discord AI Bot installer!${NC}"
    echo ""
    echo -e "${YELLOW}Before we begin you need:${NC}"
    echo -e "  1) A Discord Bot Token (from Discord Developer Portal)"
    echo -e "  2) Your Discord User ID (the owner)"
    echo ""
    read -rp "Have these ready? Press Enter to continue..."

    install_deps
    setup_bot
    ensure_bot_file

    echo ""
    read -rp "Enter Discord Bot Token: " BOT_TOKEN
    read -rp "Enter Bot Owner Discord ID: " OWNER_ID

    cat > "$CONFIG_FILE" <<EOF
{
  "token": "$BOT_TOKEN",
  "owner_id": "$OWNER_ID",
  "ai_channel": null,
  "log_channel": null
}
EOF
    echo -e "${GREEN}[✓] Configuration saved${NC}"

    start_bot
    echo -e "${GREEN}[✓] Bot is now ONLINE!${NC}"
    sleep 2
    management_panel
}

main