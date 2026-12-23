
import os
import sys
import json
import shutil
import subprocess
from pathlib import Path
from getpass import getpass

APP_NAME = "Vibe Router"
DEFAULT_ROUTER = "https://100milionseek.top/v1"

APP_DIR = Path.home() / ".vibe-router"
SETTINGS_FILE = APP_DIR / "settings.json"

AGY_CONFIG = Path.home() / ".gemini" / "config" / "config.json"
OPENCODE_CONFIG = Path.home() / ".config" / "opencode" / "opencode.json"

OPENCODE_PROVIDER_ID = "vibe-router"
OPENCODE_MODEL_KEY = "custom-model"
OPENCODE_API_KEY_ENV = "VIBE_ROUTER_API_KEY"


def clear():
    os.system("cls" if os.name == "nt" else "clear")


def pause():
    input("\nPress ENTER to continue...")


def banner():
    print(r"""
 __      ___ _            ____             _
 \ \    / (_) |__   ___  |  _ \ ___  _   _| |_ ___ _ __
  \ \/\/ /| | '_ \ / _ \ | |_) / _ \| | | | __/ _ \ '__|
   \_/\_/ | | |_) |  __/ |  _ < (_) | |_| | ||  __/ |
          |_|_.__/ \___| |_| \_\___/ \__,_|\__\___|_|

              CUSTOM MODEL ROUTER
          ANTIGRAVITY + OPENCODE CLI
    """)


def load_settings():
    APP_DIR.mkdir(parents=True, exist_ok=True)

    defaults = {
        "router": DEFAULT_ROUTER,
        "model": "your-model-id",
        "api_key": ""
    }

    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)

            if isinstance(saved, dict):
                defaults.update(saved)

        except (json.JSONDecodeError, OSError):
            print("[!] Settings file invalid. Using defaults.")

    return defaults


def save_settings(settings):
    APP_DIR.mkdir(parents=True, exist_ok=True)

    temporary = SETTINGS_FILE.with_suffix(".tmp")

    with open(temporary, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=4)

    temporary.replace(SETTINGS_FILE)


def settings_menu():
    while True:
        clear()
        banner()

        settings = load_settings()

        print("========== SETTINGS ==========\n")
        print(f"[1] Custom Model : {settings['model']}")
        print(f"[2] Router URL   : {settings['router']}")
        print(
            f"[3] API Key      : "
            f"{'Configured' if settings['api_key'] else 'Not configured'}"
        )
        print("\n[4] Back")

        choice = input("\nVibe Router > ").strip()

        if choice == "1":
            value = input("\nEnter Model ID: ").strip()

            if value:
                settings["model"] = value
                save_settings(settings)
                print("[+] Model updated.")

            pause()

        elif choice == "2":
            value = input("\nEnter Router URL: ").strip()

            if value.startswith("https://") or value.startswith("http://localhost"):
                settings["router"] = value.rstrip("/")
                save_settings(settings)
                print("[+] Router updated.")
            else:
                print("[!] Invalid URL. Use HTTPS or localhost.")

            pause()

        elif choice == "3":
            print("\nAPI keys are hidden while typing.")
            value = getpass("Enter API Key: ")

            if value:
                settings["api_key"] = value
                save_settings(settings)
                print("[+] API Key updated.")

            pause()

        elif choice == "4":
            break


# ==========================================
# ANTIGRAVITY CONFIGURATION
# ==========================================

def configure_agy(settings):
    AGY_CONFIG.parent.mkdir(parents=True, exist_ok=True)

    config = {}

    if AGY_CONFIG.exists():
        try:
            with open(AGY_CONFIG, "r", encoding="utf-8") as f:
                config = json.load(f)

        except (json.JSONDecodeError, OSError):
            print("[!] Existing Antigravity config could not be read.")
            return False

    if not isinstance(config, dict):
        print("[!] Invalid Antigravity config structure.")
        return False

    gateway = config.get("gateway", {})
    models = config.get("models", {})

    if not isinstance(gateway, dict):
        gateway = {}

    if not isinstance(models, dict):
        models = {}

    config["gateway"] = {
        **gateway,
        "enabled": True,
        "url": settings["router"],
        "wireProtocol": "openai"
    }

    config["models"] = {
        **models,
        "defaultModelId": settings["model"],
        "list": [
            {
                "modelId": settings["model"],
                "displayName": settings["model"],
                "provider": "openai",
                "maxTokens": 128000,
                "maxOutputTokens": 8192,
                "supportsThinking": False
            }
        ]
    }

    temporary = AGY_CONFIG.with_suffix(".tmp")

    with open(temporary, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)

    temporary.replace(AGY_CONFIG)

    return True


# ==========================================
# OPENCODE CONFIGURATION
# ==========================================

def configure_opencode(settings):
    OPENCODE_CONFIG.parent.mkdir(parents=True, exist_ok=True)

    config = {}

    if OPENCODE_CONFIG.exists():
        try:
            with open(OPENCODE_CONFIG, "r", encoding="utf-8") as f:
                config = json.load(f)

        except (json.JSONDecodeError, OSError):
            print("[!] Existing OpenCode config could not be read.")
            return False

    if not isinstance(config, dict):
        print("[!] Invalid OpenCode config structure.")
        return False

    providers = config.get("providers", {})

    if not isinstance(providers, dict):
        providers = {}

    # Register Vibe Router as an OpenAI-compatible provider.
    providers[OPENCODE_PROVIDER_ID] = {
        "name": "Vibe Router",
        "env": [OPENCODE_API_KEY_ENV],
        "package": "@opencode/ai/providers/openai-compatible",
        "settings": {
            "baseURL": settings["router"]
        },
        "models": {
            OPENCODE_MODEL_KEY: {
                "name": settings["model"],
                "modelID": settings["model"],
                "limit": {
                    "context": 128000,
                    "output": 8192
                }
            }
        }
    }

    config["$schema"] = "https://opencode.ai/config.json"
    config["providers"] = providers

    # Set Vibe Router model as OpenCode default.
    config["model"] = (
        f"{OPENCODE_PROVIDER_ID}/{OPENCODE_MODEL_KEY}"
    )

    temporary = OPENCODE_CONFIG.with_suffix(".tmp")

    with open(temporary, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)

    temporary.replace(OPENCODE_CONFIG)

    return True


# ==========================================
# SHARED VALIDATION
# ==========================================

def validate_settings(settings, cli_name):
    if not settings["api_key"]:
        print("[!] API Key is missing.")
        return False

    if not settings["model"] or settings["model"] == "your-model-id":
        print("[!] Please configure your custom model ID first.")
        return False

    return True


# ==========================================
# ANTIGRAVITY LAUNCHER
# ==========================================

def start_antigravity():
    clear()
    banner()

    settings = load_settings()

    print("========== ANTIGRAVITY ==========\n")

    if not validate_settings(settings, "Antigravity"):
        pause()
        return

    if not shutil.which("agy"):
        print("[!] Antigravity CLI (agy) was not found.")
        print("[!] Make sure agy is installed and available in PATH.")
        pause()
        return

    print("[+] Router :", settings["router"])
    print("[+] Model  :", settings["model"])
    print("[+] Protocol: OpenAI")
    print("[+] Configuring Antigravity...")

    try:
        if not configure_agy(settings):
            pause()
            return

        env = os.environ.copy()
        env["AGY_LLM_GATEWAY_API_KEY"] = settings["api_key"]

        print("\n[+] Launching Antigravity CLI...\n")

        subprocess.run(
            ["agy", *sys.argv[1:]],
            env=env,
            check=False
        )

    except KeyboardInterrupt:
        print("\n[!] Session interrupted.")

    except Exception as error:
        print(f"\n[!] Error: {error}")

    print("\n[+] Antigravity session ended.")
    pause()


# ==========================================
# OPENCODE LAUNCHER
# ==========================================

def start_opencode():
    clear()
    banner()

    settings = load_settings()

    print("========== OPENCODE ==========\n")

    if not validate_settings(settings, "OpenCode"):
        pause()
        return

    if not shutil.which("opencode"):
        print("[!] OpenCode CLI was not found.")
        print("[!] Make sure opencode is installed and available in PATH.")
        pause()
        return

    print("[+] Router :", settings["router"])
    print("[+] Model  :", settings["model"])
    print("[+] Provider: Vibe Router")
    print("[+] Protocol: OpenAI Compatible")
    print("[+] Configuring OpenCode...")

    try:
        if not configure_opencode(settings):
            pause()
            return

        env = os.environ.copy()

        # API key is only passed to this process and its children.
        env[OPENCODE_API_KEY_ENV] = settings["api_key"]

        print("\n[+] Launching OpenCode...\n")

        subprocess.run(
            ["opencode", *sys.argv[1:]],
            env=env,
            check=False
        )

    except KeyboardInterrupt:
        print("\n[!] Session interrupted.")

    except Exception as error:
        print(f"\n[!] Error: {error}")

    print("\n[+] OpenCode session ended.")
    pause()


# ==========================================
# MAIN MENU
# ==========================================

def main():
    while True:
        clear()
        banner()

        settings = load_settings()

        print("===================================")
        print("             MAIN MENU")
        print("===================================\n")

        print("[1] Antigravity")
        print("[2] OpenCode")
        print("[3] Settings")
        print("[4] Exit")

        print("\n-----------------------------------")
        print(f"Model  : {settings['model']}")
        print(f"Router : {settings['router']}")
        print(
            f"API Key: "
            f"{'Configured' if settings['api_key'] else 'Not configured'}"
        )
        print("-----------------------------------")

        choice = input("\nVibe Router > ").strip()

        if choice == "1":
            start_antigravity()

        elif choice == "2":
            start_opencode()

        elif choice == "3":
            settings_menu()

        elif choice == "4":
            clear()
            print("Vibe Router closed.")
            break

        else:
            print("\n[!] Invalid selection.")
            pause()


if __name__ == "__main__":
    main()
