import json
import re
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
            pass
    return ctx


_SSL_CONTEXT = _make_ssl_context()

from models import ContentAsset


class AIClient:
    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    def _chat(self, system_prompt: str, user_prompt: str) -> str:
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured")

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.6,
        }

        req = urllib.request.Request(
            url="https://api.openai.com/v1/chat/completions",
            method="POST",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )

        try:
            with urllib.request.urlopen(req, timeout=60, context=_SSL_CONTEXT) as response:
                body = json.loads(response.read().decode("utf-8"))
                return body["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"OpenAI API error: {detail}") from exc

    def generate_content(self, topic: str, personas: List[str]) -> ContentAsset:
        if self.api_key:
            try:
                return self._generate_via_api(topic, personas)
            except Exception:
                return self._generate_mock(topic, personas)
        return self._generate_mock(topic, personas)

    def summarize_performance(self, performance_payload: Dict) -> str:
        if not self.api_key:
            return self._mock_summary(performance_payload)

        system_prompt = "You are a marketing performance analyst. Keep output under 120 words."
        user_prompt = (
            "Summarize these campaign metrics and recommend one next experiment: "
            f"{json.dumps(performance_payload)}"
        )
        return self._chat(system_prompt, user_prompt)

    def _generate_via_api(self, topic: str, personas: List[str]) -> ContentAsset:
        system_prompt = (
            "You are an expert B2B content marketer. Return strict JSON with keys: "
            "blog_title, blog_outline(array), blog_body, newsletters(object). "
            "Each newsletter entry must include subject, body, cta."
        )
        user_prompt = (
            f"Topic: {topic}\n"
            "Create a 400-600 word blog draft and persona-specific newsletters for personas: "
            f"{', '.join(personas)}."
        )
        response = self._chat(system_prompt, user_prompt)
        parsed = self._parse_json_response(response)
        return ContentAsset(
            topic=topic,
            blog_title=parsed["blog_title"],
            blog_outline=parsed["blog_outline"],
            blog_body=parsed["blog_body"],
            newsletters=parsed["newsletters"],
            version=1,
        )

    @staticmethod
    def _parse_json_response(response: str) -> Dict:
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        fence_match = re.search(r"```json\s*(.*?)\s*```", response, flags=re.DOTALL | re.IGNORECASE)
        if fence_match:
            return json.loads(fence_match.group(1))

        first_brace = response.find("{")
        last_brace = response.rfind("}")
        if first_brace >= 0 and last_brace > first_brace:
            snippet = response[first_brace : last_brace + 1]
            return json.loads(snippet)

        raise ValueError("Unable to parse model response as JSON")

    def _generate_mock(self, topic: str, personas: List[str]) -> ContentAsset:
        blog_title = f"How {topic} Helps Small Creative Agencies Scale"
        blog_outline = [
            "Why agencies are adopting AI-assisted automation",
            "Workflow bottlenecks that waste creative hours",
            "A practical rollout plan for weekly operations",
            "How to measure ROI from automation initiatives",
        ]
        blog_body = (
            f"{topic} is quickly becoming a practical operating advantage for small creative agencies. "
            "Teams that combine human strategy with automation reduce repetitive coordination work and spend "
            "more time on creative delivery. In practice, most gains come from standardizing intake, automating "
            "handoffs, and improving visibility across projects.\n\n"
            "A common issue is fragmented tooling. Project briefs sit in one system, status updates live in chat, "
            "and client approvals arrive over email. This creates delays and context switching. AI-enhanced workflows "
            "can unify those steps by generating task summaries, suggesting priorities, and routing work automatically.\n\n"
            "Start small: pick one repeatable process like weekly campaign reporting. Define your baseline metrics, "
            "document owners, then automate only the repetitive sub-steps first. Keep human approvals in place at key "
            "quality checkpoints. As confidence grows, expand to additional workflows such as content planning and creative "
            "ops handoffs.\n\n"
            "The best results come from pairing automation with clear operational goals. Measure turnaround time, "
            "revision cycles, and campaign conversion impact. Teams that revisit these metrics weekly can tune the system "
            "without losing consistency. Over time, automation should make your operation more resilient, not more complex.\n\n"
            "For NovaMind-style teams, the opportunity is not replacing people, but amplifying them. When repetitive work "
            "is streamlined, strategists and creators get more room to focus on insight, experimentation, and client value."
        )

        persona_style = {
            "agency_owner": (
                "Scale delivery without increasing headcount",
                "Focus on margin, retention, and predictable throughput.",
                "Book a growth workflow assessment",
            ),
            "operations_manager": (
                "Fix handoffs and reduce operational drag",
                "Emphasize standardization, SLAs, and reporting consistency.",
                "Download the ops automation checklist",
            ),
            "creative_lead": (
                "Protect creative time by reducing admin load",
                "Highlight quality control and fewer status interruptions.",
                "See creative-safe automation patterns",
            ),
        }

        newsletters = {}
        for persona in personas:
            subject, angle, cta = persona_style.get(
                persona,
                (
                    f"Applying {topic} in your team",
                    "Use practical automation patterns that keep quality high.",
                    "Read the full playbook",
                ),
            )
            newsletters[persona] = {
                "subject": subject,
                "body": f"{angle} This week, we published a short guide on {topic.lower()} with concrete steps your team can run immediately.",
                "cta": cta,
            }

        return ContentAsset(
            topic=topic,
            blog_title=blog_title,
            blog_outline=blog_outline,
            blog_body=blog_body,
            newsletters=newsletters,
            version=1,
        )

    def _mock_summary(self, performance_payload: Dict) -> str:
        by_persona = performance_payload.get("by_persona", {})
        winner = max(by_persona.items(), key=lambda kv: kv[1]["click_rate"])
        loser = min(by_persona.items(), key=lambda kv: kv[1]["unsubscribe_rate"])
        return (
            f"Top click performance came from {winner[0]} at {winner[1]['click_rate']:.2%}. "
            f"Lowest unsubscribe rate was {loser[0]} at {loser[1]['unsubscribe_rate']:.2%}. "
            "Next experiment: keep the winning angle and test two subject-line variants with stronger specificity."
        )
