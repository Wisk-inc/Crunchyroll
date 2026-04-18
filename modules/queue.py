import os
import re
import requests
from rich.console import Console
from rich.table import Table
from .logger import log_error, log_activity

console = Console()

class DownloadQueue:
    def __init__(self, api, downloader, merger, drm, config):
        self.api = api
        self.downloader = downloader
        self.merger = merger
        self.drm = drm
        self.config = config
        self.queue = []

    def add_episodes(self, episodes):
        self.queue.extend(episodes)

    def filter_selection(self, selection_str):
        if selection_str.lower() == 'all':
            return self.queue

        selected = []
        parts = selection_str.split(',')
        for part in parts:
            if '-' in part:
                start, end = map(int, part.split('-'))
                selected.extend([ep for ep in self.queue if start <= float(ep.get('episode_number', 0)) <= end])
            else:
                num = float(part)
                selected.extend([ep for ep in self.queue if float(ep.get('episode_number', 0)) == num])

        seen = set()
        unique_selected = []
        for ep in selected:
            if ep['id'] not in seen:
                unique_selected.append(ep)
                seen.add(ep['id'])

        return unique_selected

    def display_queue(self, series_title, season_title):
        console.print(f"\n✅ Found: [bold cyan]{series_title}[/bold cyan]")
        console.print(f"   {season_title} — {len(self.queue)} Episodes\n")

    def sanitize_filename(self, filename):
        return re.sub(r'[\\/*?:"<>|]', "", str(filename)).strip()[:180]

    def process(self, episodes_to_download):
        stats = {"downloaded": 0, "skipped": 0, "failed": 0}

        for ep in episodes_to_download:
            title = ep.get('title', 'Unknown Title')
            num = ep.get('episode_number', '0')
            series_name = self.sanitize_filename(ep.get('series_title', 'Unknown Series'))
            season_num = ep.get('season_number', '1')

            output_dir = os.path.join(self.config['download_path'], series_name, f"Season {season_num}")
            os.makedirs(output_dir, exist_ok=True)

            final_filename = f"E{str(num).zfill(2)} - {self.sanitize_filename(title)}.mkv"
            final_path = os.path.join(output_dir, final_filename)

            if os.path.exists(final_path):
                console.print(f"⚠️  Skipping Episode {num}: {title} (Already exists)")
                stats["skipped"] += 1
                continue

            console.print(f"\n📥 Downloading Episode {num}: {title}")
            console.print(f"   Quality: {self.config['quality']}p | Audio: {self.config['audio_lang']} | Subs: {self.config['sub_lang'] or 'Off'}")

            streams = self.api.get_streams(ep['id'])
            if not streams:
                console.print(f"❌ Failed to get streams for Episode {num}")
                stats["failed"] += 1
                continue

            stream_url = None
            license_url = None
            if 'streams' in streams:
                dash_streams = [s for s in streams['streams'] if s.get('type') == 'dash' or 'mpd' in s.get('url', '')]
                for s in dash_streams:
                    if s.get('hardsub_locale') == self.config['sub_lang'] or (not s.get('hardsub_locale') and not self.config['sub_lang']):
                         stream_url = s['url']
                         break
                if not stream_url and dash_streams:
                    stream_url = dash_streams[0]['url']

                if not stream_url:
                    stream_url = streams['streams'][0]['url']

                license_url = streams.get('license_url')

            if not stream_url:
                console.print(f"❌ No suitable stream found for Episode {num}")
                stats["failed"] += 1
                continue

            keys = []
            if self.drm and license_url:
                console.print("🔓 Fetching Widevine keys...")
                session = self.api.get_session()
                mpd_resp = session.get(stream_url)
                if mpd_resp.status_code == 200:
                    pssh = self.drm.extract_pssh_from_mpd(mpd_resp.text)
                    if pssh:
                        keys = self.drm.get_keys(pssh, license_url)
                    else:
                        log_error(f"Could not find PSSH in MPD for Episode {num}")
                else:
                    log_error(f"Failed to fetch MPD for keys: {mpd_resp.status_code}")

            temp_base = os.path.join(output_dir, f"temp_E{num}_")
            success = self.downloader.download_episode(stream_url, f"{temp_base}%(ext)s", ep)

            if success:
                actual_video = f"{temp_base}v.mp4"
                actual_audio = f"{temp_base}a.m4a"
                # Subtitles might have varying extensions like .en-US.ass
                actual_sub = None
                for f in os.listdir(output_dir):
                    if f.startswith(f"temp_E{num}_s") and f.endswith(".ass"):
                        actual_sub = os.path.join(output_dir, f)
                        break

                merge_success = self.merger.decrypt_and_merge(actual_video, actual_audio, actual_sub, keys, final_path)
                if merge_success:
                    console.print(f"✅ Saved to: {final_path}")
                    stats["downloaded"] += 1
                else:
                    stats["failed"] += 1

                self.merger.cleanup([actual_video, actual_audio, actual_sub])
            else:
                stats["failed"] += 1

        return stats
