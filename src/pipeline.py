import re
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

from ai_client import AIClient
from crm_client import CRMClient
from metrics import simulate_performance
from models import CampaignLog, Contact
from storage import Storage


PERSONA_RULES = {
    "agency_owner": {"segment_id": "seg_agency_owner", "newsletter_key": "agency_owner"},
    "operations_manager": {
        "segment_id": "seg_operations_manager",
        "newsletter_key": "operations_manager",
    },
    "creative_lead": {"segment_id": "seg_creative_lead", "newsletter_key": "creative_lead"},
}


class CampaignPipeline:
    def __init__(
        self,
        project_root: Path,
        ai_client: AIClient,
        crm_client: CRMClient,
    ) -> None:
        self.project_root = project_root
        self.ai_client = ai_client
        self.crm_client = crm_client
        self.storage = Storage(project_root)

    def run(self, topic: str, contacts_path: Path) -> Dict:
        contacts = self._load_contacts(contacts_path)
        personas = list(PERSONA_RULES.keys())

        content = self.ai_client.generate_content(topic=topic, personas=personas)
        slug = self._slugify(topic)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        content_path = self.storage.content_dir / f"{timestamp}_{slug}.json"
        self.storage.write_json(content_path, asdict(content))

        crm_upsert_result = self.crm_client.upsert_contacts(contacts)

        campaigns: List[CampaignLog] = []
        for persona, rule in PERSONA_RULES.items():
            audience = [c for c in contacts if c.persona == persona]
            newsletter = content.newsletters[rule["newsletter_key"]]
            email_id = self.crm_client.create_marketing_email(
                persona=persona,
                subject=newsletter["subject"],
                body=newsletter["body"] + " CTA: " + newsletter["cta"],
            )
            self.crm_client.send_marketing_email(email_id, rule["segment_id"])

            campaign_id = f"cmp_{timestamp}_{persona}"
            campaign = CampaignLog(
                campaign_id=campaign_id,
                blog_title=content.blog_title,
                persona=persona,
                segment_id=rule["segment_id"],
                email_id=email_id,
                send_date=datetime.now(timezone.utc).isoformat(),
                audience_size=len(audience),
                status="sent_simulated" if self.crm_client.dry_run else "sent",
            )
            campaigns.append(campaign)
            self.storage.append_jsonl(self.storage.data_dir / "campaign_log.jsonl", asdict(campaign))
            self.crm_client.log_campaign(campaign)

        performance_records = simulate_performance(campaigns)
        for r in performance_records:
            self.storage.append_jsonl(self.storage.data_dir / "performance_history.jsonl", asdict(r))

        by_persona = {
            p.persona: {
                "open_rate": p.open_rate,
                "click_rate": p.click_rate,
                "unsubscribe_rate": p.unsubscribe_rate,
            }
            for p in performance_records
        }

        summary = self.ai_client.summarize_performance(
            {
                "topic": topic,
                "blog_title": content.blog_title,
                "by_persona": by_persona,
            }
        )

        report = {
            "topic": topic,
            "content_file": str(content_path.relative_to(self.project_root)),
            "crm_mode": "dry_run" if self.crm_client.dry_run else "live",
            "crm_upsert_result": crm_upsert_result,
            "campaigns": [asdict(c) for c in campaigns],
            "performance": [asdict(p) for p in performance_records],
            "ai_summary": summary,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

        self.storage.write_json(self.storage.reports_dir / "latest_report.json", report)
        return report

    @staticmethod
    def _load_contacts(path: Path) -> List[Contact]:
        import json

        raw = json.loads(path.read_text(encoding="utf-8"))
        return [Contact(**entry) for entry in raw]

    @staticmethod
    def _slugify(value: str) -> str:
        return re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
