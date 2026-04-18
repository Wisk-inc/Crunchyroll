import subprocess
import os
from .logger import log_error, log_activity

class Merger:
    def __init__(self):
        pass

    def decrypt_and_merge(self, video_path, audio_path, subtitle_path, keys, output_path):
        if not video_path:
            log_error("No video file to merge.")
            return False

        dec_video = video_path + ".dec.mp4"
        dec_audio = audio_path + ".dec.m4a" if audio_path else None

        # Try to decrypt using mp4decrypt if keys are available
        # In Termux, the user might need to install Bento4 manually or we use ffmpeg if possible
        # However, ffmpeg doesn't natively decrypt Widevine with KID:KEY easily without extra tools.
        # We will assume mp4decrypt is available in PATH for this logic to be complete.

        current_video = video_path
        current_audio = audio_path

        if keys:
            log_activity(f"Decrypting with {len(keys)} keys...")
            # Video decryption
            v_cmd = ["mp4decrypt"]
            for key in keys:
                v_cmd.extend(["--key", key])
            v_cmd.extend([video_path, dec_video])

            try:
                v_res = subprocess.run(v_cmd, capture_output=True, text=True)
                if v_res.returncode == 0:
                    current_video = dec_video
                else:
                    log_error(f"Video decryption failed: {v_res.stderr}")
            except FileNotFoundError:
                log_error("mp4decrypt not found. Skipping decryption step. Output may be unplayable.")

            # Audio decryption
            if audio_path:
                a_cmd = ["mp4decrypt"]
                for key in keys:
                    a_cmd.extend(["--key", key])
                a_cmd.extend([audio_path, dec_audio])
                try:
                    a_res = subprocess.run(a_cmd, capture_output=True, text=True)
                    if a_res.returncode == 0:
                        current_audio = dec_audio
                    else:
                        log_error(f"Audio decryption failed: {a_res.stderr}")
                except FileNotFoundError:
                    pass

        try:
            cmd = ["ffmpeg", "-y"]
            if current_video: cmd.extend(["-i", current_video])
            if current_audio: cmd.extend(["-i", current_audio])
            if subtitle_path and os.path.exists(subtitle_path):
                cmd.extend(["-i", subtitle_path])

            cmd.extend([
                "-c", "copy",
                "-c:s", "mov_text",
                output_path
            ])

            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                # Cleanup decrypted temp files
                if current_video == dec_video: os.remove(dec_video)
                if current_audio == dec_audio: os.remove(dec_audio)
                return True
            else:
                log_error(f"FFmpeg merge failed: {result.stderr}")
                return False
        except Exception as e:
            log_error(f"Error during merge: {e}")
            return False

    def cleanup(self, files):
        for f in files:
            if f and os.path.exists(f):
                os.remove(f)
