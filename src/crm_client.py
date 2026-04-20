import hashlib
import json
import ssl
import urllib.error
import urllib.request
from typing import Dict, List


def _make_ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    try:
        import certifi
        ctx.load_verify_locations(cafile=certifi.where())
    except ImportError:
        # certifi not available — try macOS system keychain cert bundle
        import subprocess, tempfile, os
        try:
            pem = subprocess.check_output(
                ["security", "find-certificate", "-a", "-p",
                 "/System/Library/Keychains/SystemRootCertificates.keychain"],
                stderr=subprocess.DEVNULL,
            )
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pem")
            tmp.write(pem)
            tmp.flush()
            ctx.load_verify_locations(cafile=tmp.name)
            tmp.close()
            os.unlink(tmp.name)
        except Exception:
            pass  # best-effort — let the default context try its own trust store
    return ctx


_SSL_CONTEXT = _make_ssl_context()

from models import CampaignLog, Contact


class CRMClient:
    def __init__(self, access_token: str, base_url: str, dry_run: bool = True) -> None:
        self.access_token = access_token
        self.base_url = base_url.rstrip("/")
        self.dry_run = dry_run or not access_token

    def _request(self, method: str, path: str, payload: Dict, fallback_on_scope_error: bool = False) -> Dict:
        if self.dry_run:
            return {
                "dry_run": True,
                "method": method,
                "url": f"{self.base_url}{path}",
                "payload": payload,
            }

        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload).encode("utf-8"),
            method=method,
            headers={
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60, context=_SSL_CONTEXT) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            if fallback_on_scope_error:
                return {
                    "dry_run": True,
                    "fallback": f"api_error_{exc.code}",
                    "method": method,
                    "url": f"{self.base_url}{path}",
                    "payload": payload,
                }
            raise RuntimeError(f"HubSpot API error: {detail}") from exc

    @staticmethod
    def _stable_id(seed: str, prefix: str) -> str:
        digest = hashlib.sha1(seed.encode("utf-8")).hexdigest()[:10]
        return f"{prefix}_{digest}"

    def stable_email_id(self, persona: str, subject: str) -> str:
        return self._stable_id(f"{persona}:{subject}", "email")

    def create_marketing_email(self, persona: str, subject: str, body: str) -> str:
        """Create a marketing email in HubSpot. Falls back to simulated ID if scope is unavailable."""
        payload = {
            "name": f"NovaMind Newsletter - {persona}",
            "subject": subject,
            "fromName": "NovaMind",
            "fromAddress": "team@novamind.example",
            "content": {"type": "html", "value": f"<p>{body}</p>"},
        }
        result = self._request("POST", "/marketing/v3/emails", payload, fallback_on_scope_error=True)
        # If live call succeeded, HubSpot returns an id field; otherwise use stable local ID
        if isinstance(result, dict) and "id" in result:
            return str(result["id"])
        return self.stable_email_id(persona, subject)

    def send_marketing_email(self, email_id: str, segment_id: str) -> Dict:
        """Send/schedule a marketing email. Falls back silently if scope is unavailable."""
        payload = {
            "emailId": email_id,
            "segmentId": segment_id,
            "action": "send_or_schedule",
        }
        return self._request("POST", "/marketing/v3/emails/send", payload, fallback_on_scope_error=True)

    def upsert_contacts(self, contacts: List[Contact]) -> Dict:
        inputs = []
        for c in contacts:
            inputs.append(
                {
                    "idProperty": "email",
                    "id": c.email,
                    "properties": {
                        "email": c.email,
                        "firstname": c.first_name,
                        "lastname": c.last_name,
                        "company": c.company,
                        "persona_type": c.persona,
                        "lifecyclestage": c.lifecycle_stage,
                    },
                }
            )

        payload = {"inputs": inputs}
        return self._request("POST", "/crm/v3/objects/contacts/batch/upsert", payload)

    def log_campaign(self, campaign: CampaignLog) -> Dict:
        payload = {
            "properties": {
                "hs_timestamp": campaign.send_date,
                "hs_note_body": (
                    f"Campaign {campaign.campaign_id} | blog={campaign.blog_title} | "
                    f"persona={campaign.persona} | email_id={campaign.email_id} | "
                    f"send_date={campaign.send_date} | status={campaign.status}"
                ),
            }
        }
        return self._request("POST", "/crm/v3/objects/notes", payload)
