import re
from .logger import log_error

class CrunchyrollAPI:
    def __init__(self, auth_service):
        self.auth = auth_service
        self.base_url = "https://www.crunchyroll.com"
        self.cms_base = "https://www.crunchyroll.com/content/v2/cms"

    def get_session(self):
        return self.auth.get_session()

    def parse_id(self, url):
        # Match /series/XXXXX/ or /watch/XXXXX/ or /series/XXXXX?season=...
        series_match = re.search(r"series/([^/?#]+)", url)
        watch_match = re.search(r"watch/([^/?#]+)", url)

        if watch_match:
            return {"type": "episode", "id": watch_match.group(1)}
        if series_match:
            season_match = re.search(r"season=([^&#]+)", url)
            if season_match:
                return {"type": "season", "id": season_match.group(1), "series_id": series_match.group(1)}
            return {"type": "series", "id": series_match.group(1)}
        return None

    def get_series(self, series_id):
        session = self.get_session()
        try:
            resp = session.get(f"{self.cms_base}/series/{series_id}")
            resp.raise_for_status()
            return resp.json()["data"][0]
        except Exception as e:
            log_error(f"Failed to get series {series_id}: {e}")
            return None

    def get_seasons(self, series_id):
        session = self.get_session()
        try:
            resp = session.get(f"{self.cms_base}/series/{series_id}/seasons")
            resp.raise_for_status()
            return resp.json()["data"]
        except Exception as e:
            log_error(f"Failed to get seasons for series {series_id}: {e}")
            return []

    def get_episodes(self, season_id):
        session = self.get_session()
        try:
            resp = session.get(f"{self.cms_base}/seasons/{season_id}/episodes")
            resp.raise_for_status()
            return resp.json()["data"]
        except Exception as e:
            log_error(f"Failed to get episodes for season {season_id}: {e}")
            return []

    def get_episode(self, episode_id):
        session = self.get_session()
        try:
            resp = session.get(f"{self.cms_base}/episodes/{episode_id}")
            resp.raise_for_status()
            return resp.json()["data"][0]
        except Exception as e:
            log_error(f"Failed to get episode {episode_id}: {e}")
            return None

    def get_streams(self, episode_id):
        session = self.get_session()
        try:
            # Need to get the "bucket" first or use the v2/cms/episodes/{id}/stream
            # Actually, standard V2 stream endpoint often needs a different path
            # Let's try to get stream from the episode object's __links__ or direct v2
            resp = session.get(f"https://www.crunchyroll.com/cms/v2/US/M3/crunchyroll/videos/{episode_id}/streams")
            if resp.status_code != 200:
                # Fallback to content/v2
                # We need the account info for the bucket
                account_resp = session.get("https://www.crunchyroll.com/index/v2")
                account_resp.raise_for_status()
                cms_info = account_resp.json()["cms"]
                bucket = cms_info["bucket"]
                policy = cms_info["policy"]
                signature = cms_info["signature"]
                key_pair_id = cms_info["key_pair_id"]

                stream_url = f"https://www.crunchyroll.com/content/v2/{bucket}/videos/{episode_id}/streams?Policy={policy}&Signature={signature}&Key-Pair-Id={key_pair_id}"
                resp = session.get(stream_url)

            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            log_error(f"Failed to get streams for {episode_id}: {e}")
            return None
