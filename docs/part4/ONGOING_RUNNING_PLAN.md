# Part 4 — Ongoing Running Plan

**Purpose.** Keep the Regulatory Update Monitor running after the prototype: detect new regulator publications quickly, route attention to a reviewer, deliver approved alerts, prove the service is healthy, and improve it from review feedback and rolling backtests.

This plan aligns with the PRD v0.5 operating model (§4.3, §5.5, §7, FR-06–FR-11) and is explicit about what exists in the prototype versus what must be built for production. Telegram/IM adaptation is a future phase (see `docs/TOKEN_OPTIMIZATION_AND_WHATSAPP_DESIGN.md`); the prototype currently uses the in-app digest and review queue only.

---

## 1. Polling cadence

| Period (HKT) | Cadence | Sources | Rationale |
|---|---|---|---|
| Mon–Fri 07:45–20:00 | **Every 15 minutes** | IA RSS, MPFA circular listing + PDF, SFC e-Distribution search API, AMCM news API | Meets the ≤15-minute detection target during the working day; low request volume and polite intervals |
| Mon–Fri 20:00–07:45, weekends and HK public holidays | **Every 60 minutes** | Same four sources | Sources rarely publish overnight; reduces load while keeping a bounded gap before the next working day |
| Email/RSS subscriptions | On arrival (safety net) | IA/MPFA/SFC where available | Backup for the SLA clock, not the primary trigger; alert if an email item arrives that polling has not seen within 30 minutes |

**Per-cycle behaviour**

1. Run the four adapters independently; one failure never blocks the others.
2. Use allowlisted hosts, timeouts, retries with backoff only for transient errors, and no retry/bypass for 403/Cloudflare (IA remains RSS-only).
3. Normalise; upsert by `(source, external_id)` + content hash; save full text and attachments; skip unchanged items.
4. Analyse only new, changed, unanalysed or fallback items with the current prompt version; append an analysis version (never overwrite history).
5. Validate evidence/quotes/word caps/confidence; invalid output triggers one repair retry, then safe `Unrated — needs review` fallback (never a confident High/Low or silent Ignore).
6. Detect cross-source duplicates (same title/normalised publication) and link them to one canonical card; keep both original links.
7. Route alerts and write run logs, source health, and an append-only audit record.

**Layer order for source expansion (per methodology):**
1. Official API/open data first: SFC e-Distribution APIs, AMCM `home_news`, MPFA listing JSON APIs (`/api/feature/article/data`, `/api/feature/pressrelease/data`).
2. Official RSS/feeds: IA `rss_news_en.xml`; MPFA/IA/SFC email subscriptions where available.
3. Official HTML listings: MPFA guidelines latest changes, enforcement news.
4. Headless browser fallback: only robots-allowed public JS pages, single page, 1–2s delay; never bypass CAPTCHA/Cloudflare. Not used for IA because Cloudflare challenge blocks it and no bypass is permitted; not needed for MPFA because the official API works.
5. Web-search discovery fallback: `python -m app.cli discover --source IA --days 90` uses Google News RSS (multiple IA queries, 1.5s delay) as a **discovery-only** safety net; results carry a "verify on official site" warning and are not ingested as full regulatory text.

**Prototype implementation:** an in-process FastAPI lifespan scheduler now runs the 15-min weekday / 60-min off-hours cadence while the web app is alive, records status on the Sources page and creates in-app notifications for new relevant items. **Production additions:** a separate highly-available worker/scheduler, persistent cross-process job lock, conditional GET/ETag where supported, an IA official email-subscription/manual-link queue, and an external heartbeat/alert channel.

---

## 2. Alert routing and human review

### 2.1 Reviewer attention (per user decision: all attention-needed items)

| Analysis state | Impact | Route | Label |
|---|---|---|---|
| Analysed, pending review | High | Immediate notification to owner/reviewer | `UNVERIFIED — AI DRAFT · High` |
| Analysed, pending review | Medium | Immediate notification to owner/reviewer | `UNVERIFIED — AI DRAFT · Medium` |
| Analysed, pending review | Unrated / needs review | Immediate notification to owner/reviewer | `NEEDS REVIEW · Unrated` |
| Analysed | Low | No immediate push; daily digest / archive | — |
| Analysed | Ignore | Archive only | — |

- The reviewer approves, edits or rejects in the app queue. No external distribution of an unapproved draft.
- Every message carries the source, date, title, impact reason, recommended action and the **original source URL**; internal card links are optional and, per the user decision, are not included in IM messages. IM adaptation is deferred to the future plan.
- High reminder ladder (production): reminder at 30 and 60 business minutes, escalation at 120, auto-dispatch `UNVERIFIED — pending review` at 180 (audit-logged), matching PRD FR-07.
- Current prototype state: in-process background scheduler, in-app Digest/Detail/Archive/review form + append-only history, and an in-app Notifications inbox/badge/toast for new relevant items. No auth, outbound email/Teams/IM, external SLA timers or delivery acknowledgements yet.

### 2.2 Business distribution (after approval)

| Audience | Channel | Timing |
|---|---|---|
| Compliance reviewer | Immediate reviewer alert + daily digest | Immediate; daily 08:30 HKT |
| Business-line consultants | Approved `VERIFIED` alerts; daily Medium digest; Monday Low digest | Daily 08:30 HKT; Monday 08:30 HKT |
| Marketing & Research | Digest if content-worthy; archive | Daily / weekly |
| DoE operator | Every failure, source health alert, escalation | Immediate |

- The daily digest covers the previous 24 hours of **reviewed** items; Monday's weekly digest covers Low items. Undecided items appear only as a pending count in business digests.
- Recommended first production channel: email + Microsoft Teams/Slack webhook; WhatsApp/Telegram follows only after Compliance approves the tool and (for WhatsApp) after template/opt-in setup. Design is documented separately and is not needed for the Part 4 pilot.

---

## 3. Monitoring — how we know it is still working

### 3.1 Dashboards

1. **Source health:** last success time, items fetched/new, latency, error message, zero-item/stale warning, consecutive failures; SLA paused when a source is unhealthy (prototype: Sources page and `source_runs`; production: same plus alerting).
2. **Pipeline runs:** scheduler heartbeat, run duration, per-source outcomes, analysis counts, duplicate count, fallback count.
3. **Review queue:** pending High/Medium/Unrated age, SLA due times, reviewer decisions, rejection reasons, edit/override rate.
4. **LLM/quality:** model/provider, prompt version, repair rate, fallback rate, invalid-evidence rate, rating distribution, token/cost usage per run (token logging is a planned W0 in the token-optimization design).
5. **Delivery:** dispatch attempts, failures, retries; notification channel errors; bounce/undeliverable events.

### 3.2 Alerts and thresholds

| Signal | Trigger | Response |
|---|---|---|
| Scheduler heartbeat | No successful cycle for 2 expected intervals | On-call operator page; run manual cycle |
| Source failure | 3 consecutive failures, parse/schema mismatch, or unexpected zero items | Mark source unhealthy, alert operator within one cycle, pause its SLA, use fallback (manual URL/browser/email) |
| Stale source | Newest publication older than expected window for that source | Operator review; check page/API contract |
| LLM fallback rate | >10% of analyses in a day, or any fallback on a High candidate | Operator checks provider/key; reviewer sees `Unrated — needs review` |
| High pending SLA | 30/60 business-minute reminder; 120 min escalation; 180 min auto-dispatch per PRD | Reviewer/DoE escalation |
| Dispatch failure | Any permanent send failure | Outbox retry + operator alert |
| Budget | Daily LLM spend approaching HK$30 or token usage anomaly | Pause non-essential re-analysis; investigate |
| Duplicate spike | Same title/URL group or cross-source duplicate detected | Link/merge card; update dedupe rules if repeated |

### 3.3 Daily / weekly / monthly checks

- **Daily (5 min, DoE operator):** source health, overnight runs, pending queue/SLA, any failed dispatch or fallback.
- **Weekly (15 min, reviewer + DoE):** sample 5–10 cards against original sources, verify evidence quotes and ratings; review rejection/edit reasons; check Low items; confirm next week's reviewer rota.
- **Monthly (1 h, DoE + Compliance):** rolling 3-month backtest against the refreshed golden set; review recall/precision/rating/tag metrics, misses and false Highs; approve prompt/rule changes; review cost and manual-time savings.
- **Quarterly:** source coverage review (new pages/feeds, AMCM pagination/fallback, SFC appendix PDFs, IA full-text path), runbook drill and access/secret review.

---

## 4. Improvement loop

1. **Capture feedback as labels:** every reviewer Approve/Reject/Edit and rejection note is persisted; overrides become candidate golden-set labels and are reviewed in the monthly calibration meeting. (Prototype already stores append-only review events; edit fields and rejection taxonomy are production enhancements.)
2. **Version everything:** prompt version (currently `analysis-v4`), rules, model/provider, source adapters, snapshot hashes and analysis versions are stored with each card. No silent prompt changes.
3. **Offline regression before rollout:** run `python -m app.cli backtest --labels ...` on the rolling golden set; require no missed High, recall ≥95%, precision ≥90%, rating exact ≥80% before promoting a prompt/model change. Fixes from this Part 4 backtest (SFC pagination, ignored-item validation, GUM/SFC scope rules) are the template for future iterations.
4. **Shadow evaluation:** new prompts/models run in shadow on the same new items; compare impact, tags, evidence and cost against the active version before cut-over; roll back immediately if misses appear.
5. **Token/cost optimisation:** implement the staged plan in `TOKEN_OPTIMIZATION_AND_WHATSAPP_DESIGN.md` — W0 token usage logs + Stage 1 shadow triage, then W1 active triage only after shadow proves zero missed High; keep full-text/PDF storage and evidence validation.
6. **Source expansion:** add missing watch pages/feeds (MPFA press releases/ORSO, SFC consultations/appendix PDFs, IA email/browser path, AMCM archive/pagination) with contract tests and fixtures; expand the golden set whenever a source is added.
7. **Dedupe and consistency:** cross-source duplicate detection (seen in the IA/SFC joint scam warning) and single canonical rating; add tests when new joint publications appear.

---

## 5. Roles and runbook

| Role | Responsibility |
|---|---|
| DoE operator / product owner | Source health, runbook, evaluation, prompt/source changes, cost, monthly report |
| Compliance reviewer (rota) | Approve/edit/reject High/Medium/Unrated, confirm Low spot-checks, escalation decisions |
| Business-line leads | Receive approved `VERIFIED` alerts; give relevance feedback |
| IT/platform | Scheduler, hosting, secrets (`APP_SECRET_KEY`/secret manager), backups, monitoring |

**Incident runbook (summary)**

- **Source down / block:** mark unhealthy, pause its SLA, alert operator; use manual URL/PDF submission if available; do not bypass access controls; retry after backoff and verify parser fixture.
- **LLM outage/quota:** fallback cards become provisional `Unrated — needs review`; notify reviewer if High candidates are pending; retry with backoff; never drop items silently.
- **Wrong card already approved/dispatched:** append a correction version, send correction notice if dispatched, add the case to the golden set, retune prompt/rules with regression.
- **Duplicate found:** link/merge in Archive, keep both links, investigate dedupe logic; correct digest if already sent.
- **Secret/access incident:** rotate the LLM key in `/settings` and `APP_SECRET_KEY`, audit logs, revoke old key.

---

## 6. Prototype vs production build (honest gap list)

| Capability | Prototype (Part 3/4) | Production next step |
|---|---|---|
| Polling | **In-process scheduler** (15-min weekday / 60-min off-hours) + manual Run button; 4 adapters | Move to a separate worker/HA lock; add external heartbeat alert and conditional GET |
| Ingestion/dedupe | Persisted snapshots, content hash, attachments | Conditional GET, cross-source duplicate merge |
| Analysis | LLM prompt v4 + validation + safe fallback; heuristic offline | Shadow evaluation, token logs, budget guardrails |
| Review | In-app Approve/Reject/Reopen, append-only history | Auth/RBAC, edit/rejection taxonomy, rota/SLA timers |
| Alerts | **In-app Notifications inbox/badge/toast**, digest/detail, Markdown export | Email/Teams/Slack push, SLA reminders/escalation; future IM design |
| Monitoring | Sources page now shows scheduler status/cadence/last run; run logs, analysis provenance | External dashboard + operator alerts + failures/SLA pause |
| Measurement | Backtest CLI + golden set + report | Monthly rolling calibration, cost/time-saved dashboard |

The first production milestone is the scheduled worker + source-health alerting + reviewer notification; the second is approved distribution and monitoring; IM/WhatsApp/Telegram remains a future phase after compliance approval.
