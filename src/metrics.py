import hashlib
import random
from typing import Iterable, List

from models import CampaignLog, PerformanceRecord


def simulate_performance(campaigns: Iterable[CampaignLog]) -> List[PerformanceRecord]:
    records: List[PerformanceRecord] = []

    persona_bases = {
        "agency_owner": {"open": 0.43, "click": 0.091, "unsub": 0.012},
        "operations_manager": {"open": 0.39, "click": 0.074, "unsub": 0.010},
        "creative_lead": {"open": 0.46, "click": 0.103, "unsub": 0.015},
    }

    for campaign in campaigns:
        base = persona_bases.get(campaign.persona, {"open": 0.35, "click": 0.06, "unsub": 0.01})
        seed = int(hashlib.sha1(campaign.campaign_id.encode("utf-8")).hexdigest()[:8], 16)
        rng = random.Random(seed)

        open_rate = max(0.05, min(0.90, base["open"] + rng.uniform(-0.03, 0.03)))
        click_rate = max(0.01, min(0.30, base["click"] + rng.uniform(-0.02, 0.02)))
        unsub_rate = max(0.001, min(0.08, base["unsub"] + rng.uniform(-0.004, 0.004)))

        records.append(
            PerformanceRecord(
                campaign_id=campaign.campaign_id,
                persona=campaign.persona,
                open_rate=round(open_rate, 4),
                click_rate=round(click_rate, 4),
                unsubscribe_rate=round(unsub_rate, 4),
            )
        )

    return records
