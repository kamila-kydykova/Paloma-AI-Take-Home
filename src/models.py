from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Contact:
    email: str
    first_name: str
    last_name: str
    company: str
    persona: str
    lifecycle_stage: str = "lead"


@dataclass
class ContentAsset:
    topic: str
    blog_title: str
    blog_outline: List[str]
    blog_body: str
    newsletters: Dict[str, Dict[str, str]]
    version: int = 1
    created_at: str = field(default_factory=utc_now_iso)


@dataclass
class CampaignLog:
    campaign_id: str
    blog_title: str
    persona: str
    segment_id: str
    email_id: str
    send_date: str
    audience_size: int
    status: str


@dataclass
class PerformanceRecord:
    campaign_id: str
    persona: str
    open_rate: float
    click_rate: float
    unsubscribe_rate: float
    recorded_at: str = field(default_factory=utc_now_iso)
