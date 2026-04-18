import requests
import uuid
import time
from .logger import log_error, log_activity

class AuthService:
    def __init__(self, config):
        self.config = config
        self.session = requests.Session()
        self.access_token = None
        self.refresh_token = None
        self.expires_at = 0
        self.headers = {
            "User-Agent": "Crunchyroll/3.46.2 (bundle_id:com.crunchyroll.crunchyroll; build_number:2424564.331575822) Android/13",
            "Authorization": "Basic b2VkYXJteGZtY2pmanpsd2M3Z3E6WjVvS3Y0S09vS29vS29vS29vS29vS29vS29vS29vS29vS29vS29vS29vS29v"
        }

    def login(self):
        if self.config.get("etp_rt"):
            log_activity("Using etp_rt cookie for authentication.")
            return self.get_token_from_cookie(self.config["etp_rt"])
        else:
            log_activity("Using email/password for authentication.")
            return self.get_token_from_credentials()

    def get_token_from_cookie(self, etp_rt):
        url = "https://www.crunchyroll.com/auth/v1/token"
        data = {
            "grant_type": "etp_rt_cookie",
            "etp_rt": etp_rt,
            "device_id": str(uuid.uuid4()),
            "device_name": "Android",
            "scope": "offline_access"
        }
        return self._fetch_token(url, data)

    def get_token_from_credentials(self):
        url = "https://www.crunchyroll.com/auth/v1/token"
        data = {
            "grant_type": "password",
            "username": self.config["email"],
            "password": self.config["password"],
            "device_id": str(uuid.uuid4()),
            "device_name": "Android",
            "scope": "offline_access"
        }
        return self._fetch_token(url, data)

    def refresh_access_token(self):
        url = "https://www.crunchyroll.com/auth/v1/token"
        data = {
            "grant_type": "refresh_token",
            "refresh_token": self.refresh_token,
            "scope": "offline_access"
        }
        return self._fetch_token(url, data)

    def _fetch_token(self, url, data):
        try:
            response = self.session.post(url, data=data, headers=self.headers)
            response.raise_for_status()
            token_data = response.json()
            self.access_token = token_data["access_token"]
            self.refresh_token = token_data.get("refresh_token")
            self.expires_at = time.time() + token_data["expires_in"] - 60 # 1 minute buffer
            self.session.headers.update({"Authorization": f"Bearer {self.access_token}"})
            return True
        except Exception as e:
            log_error(f"Authentication failed: {e}")
            return False

    def get_session(self):
        if time.time() >= self.expires_at:
            if self.refresh_token:
                self.refresh_access_token()
            else:
                self.login()
        return self.session
