# Architecture Overview

## System Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      NovaMind Marketing Content Pipeline                    │
└─────────────────────────────────────────────────────────────────────────────┘

USER INPUT
    │
    └─→ python src/main.py --topic "AI in creative automation"
            │
            ├─→ Parse CLI arguments (topic, --live-crm flag)
            ├─→ Load .env settings (API keys, CRM config)
            └─→ Initialize clients (AIClient, CRMClient)
                    │
                    └─→ CampaignPipeline.run()
                            │
                ┌───────────┴────────────────────────────────────────┐
                │                                                    │
         STAGE 1: CONTENT GENERATION                         STAGE 2: CRM SYNC
         ─────────────────────────────────────────────────────────────────────
         AIClient.generate_content(topic, personas)          Load mock_contacts.json
                │                                                    │
         ┌──────┴──────┐                                     CRMClient.upsert_contacts()
         │             │                                             │
    If Key Set   Fallback Mock                                   Log payload
    OpenAI API   Deterministic                                       │
         │             │                                     data/campaign_log.jsonl
         └──────┬──────┘                                           ↓
                │                                           ┌──────────────────┐
         ContentAsset:                                      │ Real HubSpot API │
         ├─ blog_title                                      │   OR Dry-Run     │
         ├─ blog_outline                                    └──────────────────┘
         ├─ blog_body (400-600 words)
         └─ newsletters (by persona)
                │
         Storage.write_json()
                │
         content/TIMESTAMP_SLUG.json
                │
                │
         ┌──────┴──────────────────────────────────────────┐
         │                                                  │
    STAGE 3: EMAIL DISTRIBUTION                   STAGE 4: METRICS & SUMMARY
    ────────────────────────────────────────────────────────────────────────
    FOR each persona in PERSONA_RULES:              simulate_performance()
         │                                                   │
    ├─→ create_marketing_email()                    Generate deterministic
    │    └─ HubSpot /marketing/v3/emails           metrics by persona
    │       (or dry-run simulate)                            │
    │                                                   PerformanceRecord:
    ├─→ send_marketing_email()                      ├─ open_rate
    │    └─ HubSpot /marketing/v3/emails/send       ├─ click_rate
    │       (or dry-run simulate)                    └─ unsubscribe_rate
    │                                                        │
    ├─→ Create CampaignLog record                   Storage.append_jsonl()
    │    └─ campaign_id, blog_title, persona              │
    │    └─ email_id, send_date, audience_size   data/performance_history.jsonl
    │    └─ status ("sent_simulated" or "sent")          │
    │                                                     ↓
    └─→ Storage.append_jsonl()                   AIClient.summarize_performance()
         │                                                │
    data/campaign_log.jsonl                       If Key Set: OpenAI API
         │                                        Fallback: Mock Summary
         └─────────────┬────────────────────────────────┘
                       │
              FINAL REPORT GENERATION
              ────────────────────────
              All data consolidated:
              ├─ topic
              ├─ content_file (path to artifact)
              ├─ crm_mode ("dry_run" or "live")
              ├─ crm_upsert_result (actual payload)
              ├─ campaigns (array of CampaignLog)
              ├─ performance (array of PerformanceRecord)
              ├─ ai_summary (LLM insight)
              └─ generated_at (timestamp)
                       │
              Storage.write_json()
                       │
              reports/latest_report.json
                       │
         Print to console + log
                       │
                       ↓
              EXIT (status 0)
```

---

## Component Diagram

```
┌──────────────────────────────────────────────────────────────────────┐
│                     ORCHESTRATION LAYER                              │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │ main.py                                                        │  │
│  │ ├─ Argument parsing (--topic, --live-crm)                     │  │
│  │ ├─ Settings loading from .env                                 │  │
│  │ ├─ Client initialization (AI, CRM)                            │  │
│  │ └─ Error handling & logging                                   │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                 │                                     │
│                    ┌────────────┴────────────┐                        │
│                    ↓                         ↓                        │
│  ┌──────────────────────────────┐  ┌─────────────────────────────┐  │
│  │ CampaignPipeline.run()       │  │ Settings / Config           │  │
│  │ ├─ Load contacts             │  │ ├─ OPENAI_API_KEY           │  │
│  │ ├─ Generate content          │  │ ├─ OPENAI_MODEL             │  │
│  │ ├─ Sync CRM                  │  │ ├─ HUBSPOT_ACCESS_TOKEN     │  │
│  │ ├─ Distribute emails         │  │ ├─ HUBSPOT_BASE_URL         │  │
│  │ ├─ Simulate metrics          │  │ └─ DEFAULT_DRY_RUN          │  │
│  │ ├─ Generate summary          │  │                             │  │
│  │ └─ Assemble report           │  │ Default values: uses        │  │
│  │                              │  │ .env or environment vars    │  │
│  └──────────────────────────────┘  └─────────────────────────────┘  │
│                    │
└────────────────────┼────────────────────────────────────────────────┘
                     │
         ┌───────────┼───────────┬──────────┬──────────┐
         ↓           ↓           ↓          ↓          ↓
     ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
     │ AI     │ │ CRM    │ │ Storage│ │Metrics │ │ Models │
     │ Client │ │ Client │ │        │ │        │ │        │
     └────────┘ └────────┘ └────────┘ └────────┘ └────────┘
         │           │          │         │         │
         │           │          │         │         │
    1. Content   1. Upsert  1. JSON   1. Sim    1. Data
       Gen       Contacts   Files      Metrics   Contracts
    2. Summary   2. Email   2. JSONL   2. Seed   2. Type
       Writing   Create     Append        Hash   Hints
    3. Mock      3. Send    3. Config        │
       Fallback  4. Log     Storage   │
               5. DryRun    │      │
                   Mode    │      │
                            │      │
         ┌──────────────────┼──────┴─────────────────┐
         ↓                  ↓                        ↓
    EXTERNAL APIs      FILE SYSTEM            DATA MODELS
    ─────────────────  ──────────────────    ─────────────────
    OpenAI API         content/              Contact
    (gpt-4o-mini)      data/                 ContentAsset
                       reports/              Campaign
    HubSpot API                              Performance
    /crm/v3/contacts                         Record
    /marketing/v3/
```

---

## Data Flow

### Input → Content Generation
```
User Topic Input
    ↓
AI Client receives (topic, personas)
    ├─ Sends to OpenAI /chat/completions endpoint
    │  Payload: {
    │    "model": "gpt-4o-mini",
    │    "messages": [
    │      {"role": "system", "content": "You are a B2B content marketer..."},
    │      {"role": "user", "content": "Create blog and newsletters for {personas}"}
    │    ],
    │    "temperature": 0.6
    │  }
    │
    │  OR (if no key or API fails)
    │
    └─ Uses deterministic mock generation
        → ContentAsset with blog + 3 persona newsletters
    ↓
Saved to: content/TIMESTAMP_SLUG.json
```

### Content Generation → CRM Distribution
```
ContentAsset from AI
    ├─ blog_title, blog_body, outline
    └─ newsletters {
        "agency_owner": {"subject": "...", "body": "...", "cta": "..."},
        "operations_manager": {...},
        "creative_lead": {...}
      }
    ↓
Load mock_contacts.json
    ├─ 6 contacts, each with persona field
    └─ Group by persona
    ↓
FOR each persona:
    ├─ Get newsletter variant from ContentAsset
    ├─ Get segment rule from PERSONA_RULES
    ├─ Create HubSpot email: /marketing/v3/emails
    ├─ Send to segment: /marketing/v3/emails/send
    └─ Log campaign record
    ↓
Output: data/campaign_log.jsonl (3 new lines, one per persona)
```

### CRM Distribution → Performance Metrics
```
Campaign records
    ↓
simulate_performance() called for each campaign
    ├─ Hash campaign_id to get deterministic seed
    ├─ Apply persona-specific base metrics:
    │  - agency_owner: 43% open, 9.1% click, 1.2% unsub (base)
    │  - operations_manager: 39% open, 7.4% click, 1.0% unsub
    │  - creative_lead: 46% open, 10.3% click, 1.5% unsub
    ├─ Add deterministic variance (±3%, ±2%, ±0.4%)
    └─ Return PerformanceRecord
    ↓
Output: data/performance_history.jsonl (3 new lines)
```

### Metrics → AI Summary
```
PerformanceRecord array
    ├─ Organize by persona with click rate, open rate, unsub rate
    │
    ├─ IF OPENAI_API_KEY is set:
    │  └─ Call OpenAI /chat/completions
    │     Payload: {
    │       "system": "You are a marketing performance analyst...",
    │       "user": "Summarize these metrics and recommend next experiment: {...}"
    │     }
    │
    └─ ELSE:
       └─ Use deterministic mock summary
          "Top click: {persona} at {rate}%. Lowest unsub: {persona}. 
           Next experiment: test personalized subject lines..."
    ↓
Output: AI summary string in reports/latest_report.json
```

---

## Key Design Patterns

### 1. Idempotency via Stable Keys
- **Contacts**: Keyed by email (idProperty in HubSpot upsert)
- **Campaigns**: ID deterministically derived from timestamp + persona
- **Emails**: ID derived from stable hash of persona + subject
- **Result**: Rerunning pipeline doesn't duplicate contacts or campaigns

### 2. Dry-Run Mode
- All CRMClient methods detect `dry_run=True` flag
- Log realistic endpoint paths and payloads without making real API calls
- Allows demo and testing without HubSpot credentials
- Transparent in reports: shows `crm_mode: "dry_run"` vs `"live"`

### 3. Graceful Fallback
- AI generation: OpenAI → mock if API fails or no key
- Performance summary: OpenAI → mock if API fails or no key
- Ensures pipeline always produces output even without API access

### 4. Persona Mapping
- Single source of truth: `PERSONA_RULES` in pipeline.py
- Maps persona name → segment_id + newsletter variant key
- Makes adding/removing personas a one-place change

### 5. JSONL for History
- `campaign_log.jsonl`: append-only campaign records
- `performance_history.jsonl`: append-only performance records
- Enables trend analysis across multiple runs without overwriting

---

## Execution Sequence (Detailed)

```
1. main.py entrypoint
   └─ Parse --topic, --live-crm from command line
   └─ Load config from .env
   └─ Initialize AIClient(api_key, model)
   └─ Initialize CRMClient(access_token, base_url, dry_run=...)
   └─ Create CampaignPipeline instance

2. CampaignPipeline.run(topic, contacts_path)
   │
   ├─ [LOAD CONTACTS]
   │  └─ Contact list = load_contacts(data/mock_contacts.json)
   │  └─ Extract list of personas → ["agency_owner", "operations_manager", "creative_lead"]
   │
   ├─ [GENERATE CONTENT]
   │  └─ ContentAsset = ai_client.generate_content(topic, personas)
   │  └─ Save to content/TIMESTAMP_SLUG.json
   │  └─ Log: "Content generated | file={path}"
   │
   ├─ [SYNC CRM]
   │  └─ result = crm_client.upsert_contacts(Contact list)
   │  └─ Log: "Upserted {count} contacts | endpoint=/crm/v3/objects/contacts/batch/upsert"
   │
   ├─ [DISTRIBUTE EMAILS]
   │  └─ FOR persona in PERSONA_RULES:
   │     ├─ email_id = crm_client.create_marketing_email(persona, subject, body)
   │     ├─ send_result = crm_client.send_marketing_email(email_id, segment_id)
   │     ├─ audience = count contacts by persona
   │     ├─ campaign = CampaignLog(id, blog_title, persona, email_id, status, ...)
   │     ├─ storage.append_jsonl(campaign_log.jsonl, campaign)
   │     └─ crm_client.log_campaign(campaign)  # As CRM note
   │
   ├─ [COLLECT METRICS]
   │  └─ performance_records = simulate_performance(campaigns)
   │  └─ FOR record in performance_records:
   │     └─ storage.append_jsonl(performance_history.jsonl, record)
   │
   ├─ [GENERATE AI SUMMARY]
   │  └─ summary = ai_client.summarize_performance({by_persona: metrics})
   │
   └─ [ASSEMBLE & SAVE REPORT]
      └─ report = {
           topic, content_file, crm_mode, crm_upsert_result,
           campaigns[], performance[], ai_summary, generated_at
         }
      └─ storage.write_json(reports/latest_report.json, report)
      └─ return report

3. main.py outputs
   └─ Print to console: topic, content_file, crm_mode, summary
   └─ Log to stdout: structured timestamps
   └─ Exit with code 0 (success) or 1 (error with traceback)
```

---

## Error Handling

| Error | Handling |
|-------|----------|
| Missing OPENAI_API_KEY | Use deterministic mock generation |
| OpenAI API timeout/failure | Catch exception, fallback to mock |
| Invalid JSON in AI response | Try JSON extraction with regex, fallback to mock |
| Missing HUBSPOT_ACCESS_TOKEN | Use dry-run mode (no real API calls) |
| HubSpot API error | Log error, continue (dry-run mode masks this) |
| Missing .env | Load defaults (all optional, dry-run enabled) |
| Missing mock_contacts.json | Explicit error with helpful message |
| Storage write error | Propagate to main.py, log with traceback |

---

## File I/O Contracts

| File | Mode | Format | Append? |
|------|------|--------|---------|
| content/*.json | Write | JSON | No (new file per run) |
| campaign_log.jsonl | Append | JSONL | Yes (one line per campaign) |
| performance_history.jsonl | Append | JSONL | Yes (one line per perf record) |
| reports/latest_report.json | Write | JSON | No (overwrite latest) |
| .env | Read | KEY=VALUE | N/A |
| mock_contacts.json | Read | JSON Array | N/A |

---

## Extensibility Points

### Add a New Persona
1. Add to `PERSONA_RULES` in pipeline.py:
   ```python
   "new_persona": {
       "segment_id": "seg_new_persona",
       "newsletter_key": "new_persona"
   }
   ```
2. Add sample contacts with `persona: "new_persona"` to mock_contacts.json
3. Update AI prompt if custom messaging needed

### Add Custom Content Attributes
1. Extend `ContentAsset` in models.py
2. Update AI prompt in ai_client.py to include new field
3. Update storage/report handling to include new field

### Switch AI Provider
1. Replace OpenAI SDK with Claude SDK (or Gemini) in ai_client.py
2. Update prompt format to match new provider's API
3. Fallback to mock still works

### Add Live Email Sending
1. Switch `dry_run=False` in main.py when HubSpot token is available
2. Ensure HubSpot account has email sending capability
3. Real emails will be created and sent to segments

---

## Performance & Scalability Considerations

**Current Design**:
- Single-threaded execution
- 3 personas × 1 blog topic per run
- ~2-5 seconds per run (with OpenAI), <1 second dry-run
- JSONL files grow linearly with runs

**Future Optimizations**:
- Parallel persona processing (threading/asyncio)
- Batch multiple topics in one run
- Archive old JSONL records
- Add caching for repeated topics
- Implement database backend (SQLite) instead of JSONL
