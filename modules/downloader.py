import yt_dlp
import os
from .logger import log_error, log_activity

class Downloader:
    def __init__(self, config):
        self.config = config

    def download_episode(self, stream_url, output_path_tmpl, info):
        # We want to download video and audio separately for decryption
        common_opts = {
            'allow_unplayable_formats': True,
            'quiet': True,
            'no_warnings': True,
            'retries': 3,
        }

        # Handle audio language preference
        # Crunchyroll uses language codes like 'ja-JP', 'en-US'
        # In yt-dlp, we can filter audio by language if metadata is present
        audio_lang = self.config.get('audio_lang', 'ja-JP')

        try:
            # Download video
            v_opts = common_opts.copy()
            v_opts['format'] = f"bestvideo[height<={self.config['quality']}]"
            v_opts['outtmpl'] = output_path_tmpl.replace("%(ext)s", "v.mp4")
            with yt_dlp.YoutubeDL(v_opts) as ydl:
                ydl.download([stream_url])

            # Download audio with language preference
            a_opts = common_opts.copy()
            # Try to match audio language, fallback to best audio
            a_opts['format'] = f"bestaudio[language={audio_lang}]/bestaudio"
            a_opts['outtmpl'] = output_path_tmpl.replace("%(ext)s", "a.m4a")
            with yt_dlp.YoutubeDL(a_opts) as ydl:
                ydl.download([stream_url])

            # Download subtitles if requested
            if self.config.get('sub_lang'):
                s_opts = common_opts.copy()
                s_opts['skip_download'] = True
                s_opts['writesubtitles'] = True
                s_opts['subtitleslangs'] = [self.config['sub_lang']]
                s_opts['outtmpl'] = output_path_tmpl.replace("%(ext)s", "s")
                with yt_dlp.YoutubeDL(s_opts) as ydl:
                    ydl.download([stream_url])

            return True
        except Exception as e:
            log_error(f"Download failed for {info['title']}: {e}")
            return False

    def get_stream_info(self, stream_url):
        ydl_opts = {
            'allow_unplayable_formats': True,
            'quiet': True,
            'no_warnings': True,
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(stream_url, download=False)
                return info
        except Exception as e:
            log_error(f"Failed to extract info from {stream_url}: {e}")
            return None
