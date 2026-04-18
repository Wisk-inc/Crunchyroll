import json
import os
import getpass
from pathlib import Path
from rich.console import Console

console = Console()

CONFIG_PATH = Path.home() / "crunchyroll-dl" / "config.json"
DEFAULT_WIDEVINE_DIR = Path.home() / "crunchyroll-dl" / "widevine"

def run_wizard():
    console.print("─────────────────────────────────────────", style="cyan")
    console.print("  🍥 CRUNCHYROLL DOWNLOADER", style="bold yellow")
    console.print("  by crunchy-dl | Termux Edition", style="bold yellow")
    console.print("─────────────────────────────────────────", style="cyan")
    console.print("\nFirst time? Let's get you set up.")
    console.print("This will only ask once — saved for next time.\n")

    email = input("[1] Enter your Crunchyroll email:\n> ")
    while not email:
        email = input("Email cannot be empty. Please enter your Crunchyroll email:\n> ")

    password = getpass.getpass("[2] Enter your Crunchyroll password:\n> ")
    while not password:
        password = getpass.getpass("Password cannot be empty. Please enter your Crunchyroll password:\n> ")

    etp_rt = input("[3] Enter your etp_rt cookie value\n    (open crunchyroll.com → F12 → Application → Cookies → etp_rt)\n> ")

    client_id_path = input(f"[4] Enter path to your client_id.bin file\n    (or press Enter if already in {DEFAULT_WIDEVINE_DIR})\n> ")
    if not client_id_path:
        client_id_path = str(DEFAULT_WIDEVINE_DIR / "client_id.bin")

    private_key_path = input(f"[5] Enter path to your private_key.pem file\n    (or press Enter if already in {DEFAULT_WIDEVINE_DIR})\n> ")
    if not private_key_path:
        private_key_path = str(DEFAULT_WIDEVINE_DIR / "private_key.pem")

    console.print("\n[6] Choose audio language:")
    console.print("    1) Japanese (ja-JP)  ← default")
    console.print("    2) English  (en-US)")
    console.print("    3) Other (type manually)")
    audio_choice = input("> ")
    if audio_choice == "2":
        audio_lang = "en-US"
    elif audio_choice == "3":
        audio_lang = input("Enter audio language code (e.g., ja-JP): ")
    else:
        audio_lang = "ja-JP"

    console.print("\n[7] Choose subtitle language:")
    console.print("    1) English (en-US)  ← default")
    console.print("    2) Off")
    console.print("    3) Other (type manually)")
    sub_choice = input("> ")
    if sub_choice == "2":
        sub_lang = None
    elif sub_choice == "3":
        sub_lang = input("Enter subtitle language code (e.g., en-US): ")
    else:
        sub_lang = "en-US"

    console.print("\n[8] Choose video quality:")
    console.print("    1) 1080p  ← default")
    console.print("    2) 720p")
    console.print("    3) 480p")
    quality_choice = input("> ")
    if quality_choice == "2":
        quality = "720"
    elif quality_choice == "3":
        quality = "480"
    else:
        quality = "1080"

    config = {
        "email": email,
        "password": password,
        "etp_rt": etp_rt,
        "client_id_path": client_id_path,
        "private_key_path": private_key_path,
        "audio_lang": audio_lang,
        "sub_lang": sub_lang,
        "quality": quality,
        "download_path": "/sdcard/Download/Crunchyroll/"
    }

    os.makedirs(CONFIG_PATH.parent, exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=4)

    console.print("\n✅ Setup saved! You won't need to do this again.", style="bold green")
    return config

def load_config():
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)
    return None

def reset_config():
    if CONFIG_PATH.exists():
        os.remove(CONFIG_PATH)
    return run_wizard()
