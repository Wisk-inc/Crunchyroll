import sys
import os
from modules.setup_wizard import load_config, run_wizard, reset_config
from modules.auth import AuthService
from modules.api import CrunchyrollAPI
from modules.downloader import Downloader
from modules.merger import Merger
from modules.drm import WidevineDecryptor
from modules.queue import DownloadQueue
from modules.logger import log_error, log_activity
from rich.console import Console

console = Console()

def main():
    config = load_config()

    if config:
        console.print("─────────────────────────────────────────", style="cyan")
        console.print("  🍥 CRUNCHYROLL DOWNLOADER", style="bold yellow")
        console.print(f"  Logged in as: {config['email']}", style="bold yellow")
        console.print("─────────────────────────────────────────", style="cyan")
        console.print("\n[R] Re-run setup / change settings")
        console.print("[Q] Quit")
        console.print("Or press Enter to continue to download")

        choice = input("> ").lower()
        if choice == 'r':
            config = reset_config()
        elif choice == 'q':
            sys.exit(0)
    else:
        config = run_wizard()

    auth = AuthService(config)
    if not auth.login():
        console.print("❌ Login failed! Please check your credentials or etp_rt cookie.", style="bold red")
        sys.exit(1)

    api = CrunchyrollAPI(auth)
    downloader = Downloader(config)
    merger = Merger()

    # Initialize DRM if CDM files exist
    drm = None
    if os.path.exists(config['client_id_path']) and os.path.exists(config['private_key_path']):
        drm = WidevineDecryptor(auth, config['client_id_path'], config['private_key_path'])
    else:
        console.print("\n⚠️  Widevine CDM files not found in the configured path.")
        console.print("   Decryption will be skipped. Output files may be unplayable.", style="yellow")

    while True:
        console.print("\n─────────────────────────────────────────", style="cyan")
        console.print("  PASTE YOUR LINK", style="bold yellow")
        console.print("─────────────────────────────────────────", style="cyan")
        console.print("\nWhat do you want to download?")
        console.print("Paste a Crunchyroll link below.")
        console.print("\nSupported formats:")
        console.print("• Series:  crunchyroll.com/series/XXXXX/name")
        console.print("• Episode: crunchyroll.com/watch/XXXXX/name")
        console.print("• Season:  crunchyroll.com/series/XXXXX?season=2")

        url = input("\n> ").strip()
        if not url:
            continue

        info = api.parse_id(url)
        if not info:
            console.print("❌ Invalid URL format!", style="bold red")
            continue

        queue_manager = DownloadQueue(api, downloader, merger, drm, config)
        series_title = ""
        season_title = ""

        try:
            if info['type'] == 'series':
                series = api.get_series(info['id'])
                if not series:
                    continue
                series_title = series['title']
                seasons = api.get_seasons(info['id'])
                for season in seasons:
                    episodes = api.get_episodes(season['id'])
                    queue_manager.add_episodes(episodes)
                season_title = f"{len(seasons)} Seasons"

            elif info['type'] == 'season':
                series = api.get_series(info['series_id'])
                series_title = series['title'] if series else "Unknown Series"
                episodes = api.get_episodes(info['id'])
                queue_manager.add_episodes(episodes)
                season_title = f"Season {episodes[0].get('season_number', '?')}" if episodes else "Selected Season"

            elif info['type'] == 'episode':
                episode = api.get_episode(info['id'])
                if not episode:
                    continue
                series_title = episode.get('series_title', 'Unknown Series')
                queue_manager.add_episodes([episode])
                season_title = f"Episode {episode.get('episode_number', '?')}"
        except Exception as e:
            log_error(f"Error fetching metadata: {e}")
            console.print(f"❌ Error fetching metadata: {e}", style="bold red")
            continue

        if not queue_manager.queue:
            console.print("❌ No episodes found!", style="bold red")
            continue

        queue_manager.display_queue(series_title, season_title)

        if info['type'] != 'episode':
            console.print(f"Download all {len(queue_manager.queue)} episodes? (Y/n): ", end="")
            choice = input().lower()
            if choice == 'n':
                console.print("Enter episode numbers to download (e.g. 1,2,5 or 1-6 or all):")
                selection = input("> ")
                episodes_to_download = queue_manager.filter_selection(selection)
            else:
                episodes_to_download = queue_manager.queue
        else:
            episodes_to_download = queue_manager.queue

        if not episodes_to_download:
            console.print("⚠️  No episodes selected for download.")
            continue

        console.print("\n─────────────────────────────────────────", style="cyan")
        console.print("  DOWNLOADING", style="bold yellow")
        console.print("─────────────────────────────────────────", style="cyan")

        stats = queue_manager.process(episodes_to_download)

        console.print("\n─────────────────────────────────────────", style="cyan")
        console.print("  DONE", style="bold yellow")
        console.print("─────────────────────────────────────────", style="cyan")
        console.print(f"\n✅ Downloaded: {stats['downloaded']}")
        console.print(f"⚠️  Skipped:    {stats['skipped']}")
        console.print(f"❌ Failed:     {stats['failed']}")

        console.print("\nDownload another? (Y/n): ", end="")
        if input().lower() == 'n':
            break

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n👋 Goodbye!")
        sys.exit(0)
    except Exception as e:
        log_error(f"Main loop crashed: {e}")
        console.print(f"\n❌ An unexpected error occurred: {e}", style="bold red")
        sys.exit(1)
