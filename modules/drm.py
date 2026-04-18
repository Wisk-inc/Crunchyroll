import base64
import requests
import re
import xml.etree.ElementTree as ET
from pywidevine.cdm import Cdm
from pywidevine.device import Device
from pywidevine.pssh import PSSH
from .logger import log_error, log_activity

class WidevineDecryptor:
    def __init__(self, auth_service, client_id_path, private_key_path):
        self.auth = auth_service
        try:
            self.device = Device.load(client_id_path, private_key_path)
            self.cdm = Cdm.from_device(self.device)
        except Exception as e:
            log_error(f"Failed to load CDM device: {e}")
            self.device = None
            self.cdm = None

    def get_keys(self, pssh_b64, license_url):
        if not self.cdm:
            log_error("CDM not initialized, cannot get keys.")
            return []
        try:
            pssh = PSSH(pssh_b64)
            session_id = self.cdm.open_session(pssh)
            challenge = self.cdm.get_license_challenge(session_id)

            session = self.auth.get_session()
            response = session.post(license_url, data=challenge)
            response.raise_for_status()

            self.cdm.parse_license(session_id, response.content)

            keys = []
            for key in self.cdm.get_keys(session_id):
                if key.type == 'CONTENT':
                    keys.append(f"{key.kid.hex()}:{key.key.hex()}")

            self.cdm.close_session(session_id)
            return keys
        except Exception as e:
            log_error(f"DRM key extraction failed: {e}")
            return []

    @staticmethod
    def extract_pssh_from_mpd(mpd_content):
        try:
            # Remove namespaces for easier parsing
            mpd_content = re.sub(r'xmlns="[^"]+"', '', mpd_content)
            root = ET.fromstring(mpd_content)
            # Find ContentProtection with Widevine UUID
            for cp in root.iter('ContentProtection'):
                if cp.attrib.get('schemeIdUri', '').lower() == 'urn:uuid:edef8ba9-79d6-4ace-a3c8-27dcd51d21ed':
                    pssh_elem = cp.find('pssh')
                    if pssh_elem is not None:
                        return pssh_elem.text
        except Exception as e:
            log_error(f"Failed to parse MPD for PSSH: {e}")

        # Fallback to regex
        pssh_match = re.search(r"<cenc:pssh>(.*?)</cenc:pssh>", mpd_content)
        if pssh_match:
            return pssh_match.group(1)
        return None
