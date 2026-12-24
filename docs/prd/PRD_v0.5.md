# GUM Regulatory Update Monitor — Product Requirements Document

| | |
|---|---|
| **Owner** | Department of Efficiency (DoE), GUM |
| **Status** | Draft for approval |
| **Version** | v0.5 |
| **Scope** | v1 — HKIA/IA, MPFA, SFC and AMCM |

**Overview.** GUM's consultants and compliance team monitor four regulators — HKIA (IA), MPFA, SFC and AMCM — by hand. The Regulatory Update Monitor is an internal, always-on service that detects new regulator publications, judges whether they matter to GUM, summarises them in plain English with cited evidence, rates urgency and routes an action card to the right people. Every High-impact call is approved by a person, and every High reaches its audience within 4 business hours.

---

## 1. Problem and context

GUM advises 900+ employers on MPF, ORSO, employee benefits and insurance, under four regulators: MPFA, IA, SFC and AMCM. Each regulator publishes announcements, circulars, guidelines and consultations on its own website. Staff check these sites by hand, read each item and decide whether it matters to GUM or its clients. The work is time-consuming, depends on someone remembering to look, and updates can be missed or noticed late.

**Today's process**
1. A compliance or consultant owner opens the four regulator websites two to three times a week — no single list, different layouts.
2. They scan new items, open PDFs, read, and judge relevance from personal knowledge.
3. Relevant items are forwarded by email or chat; sometimes a short client note is written.
4. Nothing is logged; there is no coverage guarantee, SLA or consistent rating.

**Estimated effort**

| Step | Assumption | Time / week |
|---|---|---|
| Manual scan | 4 sites × 3 passes × 10 min | 2.0 h |
| Read and judge | ~25 new items/week × 5 min | 2.1 h |
| Write and forward | ~6 relevant items/week × 20 min | 2.0 h |
| **Total** | | **~6 h/week (range 5–9 h), ~300 h/year** |

Excludes deep reading of consultation papers, drafting client communications and the cost of late or missed updates. To be validated with a 2-week time log and a 3-month crawl count.

**Pain points:** memory-dependent; days of delay; inconsistent relevance calls; duplicated reading; no audit trail; weekend and holiday blind spots.

---

## 2. Goals

1. Never miss a High-impact update; deliver every High within **4 business hours** of publication.
2. Cut manual monitoring, reading and routing effort by **≥70%**.
3. Keep an auditable, cited record of what changed and who decided what it means.

---

## 3. Users and use cases

| User | Role | What they need | Cadence |
|---|---|---|---|
| **Consultants** | Primary user | "What changed, does it affect my clients, what do I say and do?" — one-page card filtered to their business line | Daily |
| **Compliance** | Approver and risk owner | GUM's own obligations, full coverage, audit trail, sign-off | Daily |
| **Management** | Sponsor | High-impact items only plus a weekly roll-up | Weekly |
| **Marketing & Research** | Secondary user | Updates for client communications, seminars and index commentary | Weekly / monthly |
| **DoE operator** | Source and rules owner | Healthy sources, runbook, evaluation, cost | Continuous |

**Core use cases**
- **Daily triage** — each user receives only items relevant to their business line, with a "what changed / why it matters / what to do" card.
- **High-impact response** — compliance and affected consultants are alerted within 4 business hours and can act before clients ask.
- **Client meeting prep** — search the archive by business line, date and keyword.
- **Weekly management view** — one roll-up of high-impact changes and their business implications.
- **Content reuse** — marketing turns relevant updates into client communications and seminar material.

---

## 4. Scope (v1)

**In scope**
- Monitoring of the four regulators' public announcement pages (about 20 watch pages).
- Relevance judgement, plain-English summary, business-line tagging, urgency rating with reason and confidence.
- Alerting and digests: immediate High alerts; 08:30 HKT daily digest for Medium; Monday 08:30 HKT weekly digest for Low; role-based routing.
- Review queue with approve / edit / reject, correction notices, audit trail and searchable archive.
- 3-month backtest against a human-labelled golden set; time-saved measurement.

**Out of scope (v1)**
- Legal or compliance advice; AI output supports, never replaces, professional judgement.
- Client-level personalisation, CRM integration or automatic sending to clients.
- Q&A chatbot; monitoring of non-regulator sources; policy-lifecycle tracking beyond key dates.
- UI beyond the review queue and archive; mobile app; model fine-tuning; 24/7 SLA; full-document translation.

---

## 5. Functional requirements

### 5.1 Sources and collection

| Regulator | Pages watched and why | Collection approach | Poll |
|---|---|---|---|
| **HKIA / IA** | News Centre: press releases, circulars (by year), consultations, legislation, enforcement news; guidelines; gazette notices; What's New. *Why:* insurance intermediaries, employee benefits and corporate insurance advice. | RSS for press releases + email subscription covering codes, guidelines, explanatory notes, circulars and gazette notices. Full text via a persistent browser session; manual link capture as fallback. | 15 min (RSS); email real-time |
| **MPFA** | Press releases; circulars (intermediaries, MPF, ORSO); guidelines; consultations and conclusions; What's New; intermediary enforcement news. *Why:* MPF/ORSO core; GUM's own obligations as a registered MPF intermediary. | Server-rendered HTML listings for circulars and guidelines (dated PDF links); press-release listing is JS-driven. Backup: email subscription (circulars, guidelines, codes, press releases) + hourly sitemap diff. | 15 min |
| **SFC** | News; circulars; consultations and conclusions; policy statements; guidelines. *Why:* funds used in MPF/ORSO schemes; investment advice; SFC-licensed activities. | e-Distribution JSON search API for news, circulars and consultations (includes document type and comment deadlines). Backup: RSS feeds + hourly sitemap diff. | 15 min |
| **AMCM** | News — 新聞發佈 (press releases), 通知公告 (notices); laws and regulations. *Why:* Macau insurance and pension rules for clients with Macau staff. | JSON news API (date, title, content, attachments per category). Fallback: headless render of the Vue site. No RSS or email subscription found. | 15 min |

*Implementation notes (verified during research):* IA's HTML/PDF pages return 403 to plain HTTP behind Cloudflare but pass in a browser session; its RSS and email subscription are open. SFC's search APIs are live and unauthenticated; AMCM returns Chinese text even when the UI language is English. MPFA's sitemap has ~2,040 English URLs.

**Collection rules**
- Prefer official JSON API → RSS → email subscription → server-rendered HTML → sitemap diff → headless browser → manual capture.
- Poll APIs, RSS and HTML listings every 15 min, Mon–Fri 07:45–20:00 HKT, and every 60 min otherwise. Email subscriptions are parsed on arrival as a safety net, not as the SLA clock.
- Dedupe by source reference (SFC refNo, AMCM id) or canonical URL + content hash; pair EN/zh versions of the same item; store an immutable raw snapshot of every item.

### 5.2 Relevance

**Relevant**
- Anything that changes an obligation or right of GUM as a regulated intermediary, or of clients as employers, trustees or members.
- Changes to MPF/ORSO rules, contributions, fees, thresholds, deadlines, reporting, disclosure, conduct requirements or licensing.
- SFC rules on funds and advice that touch MPF/ORSO.
- AMCM insurance and pension rules for clients with Macau staff.
- Related consultations and conclusions; enforcement only where it sets a precedent or names an intermediary, trustee or insurer GUM works with (a human confirms).

**Ignored**
- Statistics releases, speeches, events, awards, appointments, investor education, adverts, careers, tenders, office arrangements, enforcement against unrelated parties.
- Anything not published by the four regulators.

**Boundary rule:** unsure between Low and Ignore → **Low** (a human sees it). Every ignored item is stored with a reason and never silently dropped. Confidence below 0.6 → `Unrated — needs review`, never auto-Low.

### 5.3 Summary format

Every relevant item becomes one card with a fixed template (≤180 words):

> **Title** — source · published date · effective/deadline date
> **TL;DR** (≤40 words): what happened, in plain English.
> **What changed** (2–3 bullets, ≤60 words): the concrete rule or requirement; each bullet carries a quote anchor to the source.
> **Why it matters to GUM** (≤40 words): the affected business line and the "so what".
> **Recommended action** (≤30 words): one next step and owner role.
> **Key dates**: effective date / comment deadline / compliance deadline.
> **Evidence**: link to the original + 1–3 verbatim quotes.
> **Tags**: business line(s) · geography · urgency · audience · confidence.
> **Review**: AI-drafted · human-verified by [name] at [time] · or "Draft".

Length limits: item card ≤180 words (High card ≤200); daily digest ≤600 words; weekly digest ≤500 words.
Rules: no legal advice; no claim without a source; if the source does not say, write "not stated"; keep official names and Chinese terms in brackets; working language is English.

### 5.4 Impact and urgency rules

**Business line tags** (`business_line`, multi-select) — **MPF** · **ORSO** · **Insurance & Benefits** · **Cross-cutting**. `geography`: **Hong Kong** · **Macau**.

| Label | Covers | Typical sources |
|---|---|---|
| **MPF** | MPF scheme rules, contributions, fees, intermediaries, disclosure | MPFA, SFC (funds), HKIA (MPF intermediaries) |
| **ORSO** | ORSO schemes, voluntary contribution schemes | MPFA |
| **Insurance & Benefits** | Employee benefits, corporate insurance, flexible benefits | HKIA |
| **Macau** | Macau insurance and pension rules for clients with Macau staff | AMCM |

*Macau is a geography tag, not a business line: the UI shows the Macau label whenever `geo=Macau`, so all four required labels appear without overlap.*

**Urgency ratings**

| Rating | Definition (any of) | Typical example |
|---|---|---|
| **High** | Changes an obligation, licence, conduct or disclosure requirement for GUM or clients; requires client action within 30 days; effective now or within 30 days and broad; precedent-setting enforcement involving intermediaries, trustees or insurers | New conduct rule for MPF intermediaries; new employer reporting duty; fee or threshold change |
| **Medium** | Advisory guidance, circular, form or process change; effective 31–90 days out; one business line or client segment; consultation with a response deadline | New guidance note; consultation on MPF reform; form change |
| **Low** | Informational or narrow; effective >90 days; statistics, speeches, events, reminders | Monthly statistics; seminar notice |
| **Ignore** | Outside GUM's regulatory scope | Careers, tenders, office hours |

| Time to action \ Reach | Broad (multi-line / most clients) | Narrow (one line / segment) |
|---|---|---|
| ≤30 days or already effective | **High** | Medium (High if a new obligation) |
| 31–90 days | Medium | Low–Medium |
| >90 days / advisory | Medium | Low |

**Overrides:** GUM licence or conduct obligation → at least Medium, usually High · consultation deadline ≤30 days → Medium · enforcement naming a trustee, insurer or MPF intermediary GUM works with → High (human confirms) · confidence < 0.6 → `Unrated — needs review`.
**Output:** rating + one-sentence reason, e.g. *"High — new conduct requirement for registered intermediaries, effective 1 Apr, applies to all MPF clients."*

### 5.5 Alerting and SLA

| Audience | High | Medium | Low |
|---|---|---|---|
| Compliance | Push + email immediately (approver) | Daily digest 08:30 | Weekly digest |
| Consultants (by business line) | Push + email immediately (`UNVERIFIED`, then `VERIFIED`) | Daily digest 08:30 | Archive only |
| Management | Push summary immediately + weekly roll-up | Weekly roll-up | — |
| Marketing & Research | Included if content-worthy | Daily digest | Weekly digest |
| DoE operator | Every failure and escalation | — | — |

| Priority | Path | Deadline |
|---|---|---|
| **High** | Reviewer notified, internal High channel gets `UNVERIFIED — AI draft`; after approval `VERIFIED` to all | Notify ≤1 min after draft; dispatch ≤5 min after approval; **end to end p95 ≤4 business hours**, median ~1.5 h |
| **Medium** | Routed by line, reviewed, then daily digest (previous 24 h) | Same day; digest 08:30 HKT |
| **Low** | Reviewed, then weekly digest | By Friday; digest Monday 08:30 HKT |
| **Ignored** | Archive with reason; searchable | — |

**Channels and routing:** Teams (channel + reviewer DM) and email; one filterable archive page. Business line maps to a distribution group; `Cross-cutting` goes to all consultants; Macau-tagged items go to the Macau/benefits owner.
**SLA clock:** starts at `published_at` when the source states a time, else at `first_seen_at`; counts only Mon–Fri 09:00–18:00 HKT, excluding Hong Kong public holidays; pauses outside these hours. Example: published Fri 17:30 → 0.5 h used → due Mon 12:30.
**High path:** reviewer notified and internal High channel receives `UNVERIFIED — AI draft` → reviewer approves, edits or rejects → `VERIFIED` within 5 min after approval; edits send a correction notice → no decision: reminders at 30/60 business minutes, escalation at 120, auto-dispatch `UNVERIFIED — pending review` at 180 (audit-logged). Undecided Medium/Low items appear only as a "pending" count and never silently drop.

### 5.6 Human review and accountability

| Output | Reviewed by | When | Allowed actions |
|---|---|---|---|
| High card | On-call reviewer (Compliance primary, senior consultant backup) | Target ≤90 min; auto `UNVERIFIED` dispatch at 180 business min | Approve / edit any field / reject with reason |
| Medium card | Reviewer for the business line | Same day, before the 08:30 digest | Approve / edit / reject |
| Low card | Reviewer; 10% weekly spot check by DoE | By Friday | Approve / edit / reject |
| Source, rule or prompt change | DoE + Compliance | On change; quarterly review | Approve / roll back |

- 100% of High are human-reviewed before `VERIFIED`; 100% of Medium before the digest; 10% of Low spot-checked weekly.
- **AI may not:** give legal advice, assess a named client's position, send anything to clients, or change its own rules or routing.
- **Audit trail per card:** snapshot hash, model and prompt version, rating, reviewer, edits, distribution list.
- **Fail-safe:** if the pipeline or reviewer is unavailable, a manual-sweep checklist and a one-click link-submission form keep coverage; DoE is alerted.

---

## 6. Non-functional requirements

- **Latency:** High end to end p95 ≤4 business hours, median ≤2 h; new-item detection ≤15 min.
- **Reliability:** ≥99% of scheduled polls succeed; no silent gaps; source health alerts within one cycle; documented manual fallback.
- **Security and privacy:** public sources only; no client data or PII; domain allowlist; page content treated as untrusted data (prompt-injection safe); least access.
- **Auditability:** every card reproducible from snapshot hash + model/prompt/rule versions; append-only audit log; default retention 2 years (to confirm).
- **Cost:** ≤HK$30/day (to verify); cheap model for triage, stronger model for High candidates.
- **Maintainability and politeness:** one adapter per source with contract tests; conditional GET, throttling, robots respected, no access-control bypass; versioned rules and a runbook.

---

## 7. Success metrics

| Area | Metric | Target | Measurement |
|---|---|---|---|
| Coverage | Watch-page polling success | ≥99% of scheduled polls; 0 silent gaps | Run logs, heartbeat |
| Recall | Relevant items caught (3-month backtest) | ≥95%; **0 missed High** | Human-labelled golden set |
| Precision / noise | Flagged items relevant; High false alarms | ≥90%; ≤1 per week | Reviewer sample, reject reasons |
| Rating | Agreement with human label | ≥80% exact; High recall ≥90% | Double-labelled sample |
| Faithfulness | Unsupported claims | 0 | Auto citation check + 50-item audit |
| Latency | High end to end | p95 ≤4 business hours; median ≤2 h | Timestamp log (publish → dispatch) |
| Efficiency | Manual time | 6 h/wk → ≤1.5 h/wk (~75% saved); reviewer ≤20 min/day | Time log + queue logs |
| Adoption | Consultant use | ≥70% open; ≥60% rate "useful" | Digest analytics + quarterly survey |
| Trust | Approve rate / edit rate | ≥70% / ≤20% | Review queue |

---

## 8. Risks and mitigations

| Risk | What could go wrong | Mitigation |
|---|---|---|
| Hallucinated or overconfident summary | Wrong advice | Verbatim quote required for every claim; no quote → "insufficient evidence" → `needs_review`; human approval before `VERIFIED`; zero-unsupported-claim audit; correction notice if already dispatched |
| Wrong urgency rating | Attention misrouted | Matrix + examples + human override with reason; monthly calibration; overrides become labelled examples |
| Missed item | False comfort | Source health checks, sitemap diff, weekly manual spot check; SLA reporting paused when a source is unhealthy |
| IA full text blocked (Cloudflare) | Missed or slow High | RSS + email subscription + browser session + manual fallback; health alert; re-verify day 1 |
| Alert fatigue | Alerts ignored | Tiered digests, ignore rules, weekly tuning, ≤1 High false alarm/week |
| Reviewer bottleneck | SLA breach | Rota, reminders, escalation, 180-min unverified dispatch, SLA dashboard |
| Prompt injection / PII | Content or data abuse | Page content is data, never instructions; no tool execution from content; public sources only; no client data; access control |

---

## 9. Assumptions and open questions

**Assumptions (to validate)**
1. Current manual effort is ~6 h/week (range 5–9) for one owner; ~25 new items/week across four sites, ~6 relevant.
2. Hong Kong public holidays pause the SLA clock; Macau holidays do not.
3. Compliance can staff a reviewer rota on business days; two-state distribution (`UNVERIFIED` → `VERIFIED`) is acceptable.
4. AMCM's news API returns only the latest 5 items per category; a full-list endpoint or pagination will be confirmed on day 1.

**Open questions for GUM**
1. Which client segments and business-line ownership should routing follow?
2. Who is on the reviewer rota, and what (if anything) may bypass pre-approval?
3. How timely and reliable are the IA and SFC email/RSS alerts in practice? (Measure arrival vs web publication for 2 weeks.)
4. What retention is required for snapshots and quotes, and where should data live?
5. What is the one "missed High" that would be unacceptable? (This defines the golden-set bar.)

---

*Appendices A–C are supporting reference material for the prototype build (from the working PRD). They are not part of the main PRD narrative.*

---

## Appendix A — Engineering detail

### A.1 Functional requirements (observable)

Format: *When [precondition], [actor] does [action], the system shall produce [observable result]; after refresh or restart the persistent state remains.*

| ID | Requirement |
|---|---|
| FR-01 | When a poll cycle runs, the system fetches every active watch page and creates at most one item per external ID, storing an immutable snapshot with hash and `first_seen_at`; re-running creates 0 duplicates; items survive restart. |
| FR-02 | When an item matches an existing external ID or canonical URL + content hash (including EN/zh pairs), it links to the existing item and creates no new card. |
| FR-03 | When an item is triaged, the system records relevant/ignore, business line, geography, doc type, audience and reason; ignored items are stored, searchable and never in digests. |
| FR-04 | When an item is relevant, the system produces a card ≤180 words (§5.3) with 1–3 verbatim quotes; a claim without a quote is flagged "insufficient evidence" and routed to a human. |
| FR-05 | When triage completes, the system assigns High/Medium/Low with a reason (§5.4) and a confidence score; <0.6 → `Unrated — needs review`; reviewer overrides persist with reason. |
| FR-06 | When an item is High, the reviewer is notified ≤1 min after drafting and the internal High channel receives `UNVERIFIED — AI draft`; after approval `VERIFIED` is dispatched ≤5 min later. |
| FR-07 | When no reviewer decision is recorded, reminders fire at 30 and 60 business minutes, escalation at 120, and `UNVERIFIED — pending review` auto-dispatches at 180, audit-logged. |
| FR-08 | At 08:30 HKT the system sends the Medium digest (previous 24 h, reviewed only); on Monday the Low weekly digest; undecided items appear only as a pending count. |
| FR-09 | A reviewer can Approve / Edit any field / Reject with reason; decision, reviewer and timestamp persist across refresh and restart; history is append-only. |
| FR-10 | Archive search filters all items (including Ignored) by source, date, business line, status and keyword; each card shows its audit trail; reviewer overrides become labelled examples and appear in the monthly calibration report; an on-demand backtest scores a 3-month golden set and lists misses. |
| FR-11 | When a source fails (non-200, parse error, schema mismatch, zero items, stale >N days), the operator is alerted within one cycle, the source is marked unhealthy and its SLA paused; a submitted URL (optional PDF) creates an item through the same flow and is recorded as "manual"; every dispatch logs recipients, state, version, reviewer and timestamps. |

### A.2 Data and state rules

**Card record (minimum):** `id`, `source`, `url`, `external_id`, `title`, `published_at`, `first_seen_at`, `snapshot_hash`, `language`, `doc_type`, `business_line[]`, `geography`, `audience[]`, `summary`, `impact_level` + `reason`, `confidence`, `evidence_quotes[]`, `state`, `reviewer`, `decision_at`, `versions[]` (rule, prompt, model), `edits[]`, `dispatch_log[]`.

| State | Meaning | Set by | Allowed next |
|---|---|---|---|
| `discovered` | Item + immutable snapshot exist | System | `triaged` |
| `triaged` | Relevance, tags, rating, confidence recorded | System | `drafted`, `pending_review` |
| `drafted` | Card generated and validated (quotes present) | System | `unverified_sent` (High), `pending_review` (Medium/Low) |
| `unverified_sent` | High draft pushed to reviewer + internal High channel | System | `verified`, `rejected` |
| `pending_review` | Queued for review (Medium/Low) or low confidence / missing quote | System | `verified`, `rejected` |
| `verified` | Reviewer approved or edited; may be dispatched | Reviewer only | `verified` (new version), `rejected` |
| `rejected` | Archived with reason; searchable | Reviewer only | terminal |

**Transition and time rules:** system only `discovered → triaged → drafted → unverified_sent / pending_review`; reviewer only `→ verified`, `→ rejected`, edits and overrides (with reason); no self-approval. `verified` is append-only — an edit creates a new version and a correction notice if an earlier version was dispatched. Snapshots, evidence quotes and audit logs are immutable. Times stored in UTC, shown in HKT; SLA computed in business minutes; queue state, decisions, overrides, versions and audit logs survive refresh, restart and re-run; re-running discovery is idempotent.

### A.3 Edge cases (required behaviour)

| Case | Required behaviour |
|---|---|
| Source error, 403, timeout, unexpected zero items or stale >N days | Exponential retry; 3 consecutive failures → source unhealthy, operator alert, its SLA paused, fallback channel used |
| HTML layout change | Alert; stop auto-processing that page until the parser is re-verified; no partial cards |
| API schema or field missing | Contract check fails → source unhealthy; fall back to RSS or manual; never silently drop |
| PDF-only / attachment-only notice | Follow the attachment and extract text; if extraction fails, route the link to a reviewer marked "PDF — needs manual read" |
| Duplicate EN/zh or repost | Pair by reference or URL; one card; both links shown |
| Missing published time / correction or republish | Use `first_seen_at` and state "time not stated"; a correction links a new version with diff and sends a correction notice if the old version was dispatched |
| Confidence < 0.6 or no quote | `pending_review` / "insufficient evidence"; never auto-Low, never auto-dispatch |
| Reviewer unavailable or conflicting decision | Escalation ladder; latest decision wins; full history kept; DoE notified |
| Partial pipeline failure or crash | Item remains in last good state; re-run idempotent; no partial dispatch; operator alert |
| Prompt injection in page text | Page content is data, never instructions; no tool execution from content; domain allowlist; sanitise |

### A.4 Non-functional requirements

| ID | Requirement | Target |
|---|---|---|
| NFR-1 Latency | High end to end | p95 ≤4 business hours; median ≤2 h; detection ≤15 min |
| NFR-2 Reliability and availability | Scheduled polls succeed; failures surfaced | ≥99% of scheduled polls; 0 silent gaps; alert within one cycle; manual fallback documented |
| NFR-3 Security and privacy | Public sources only; no PII or client data; injection-safe | 0 PII; domain allowlist; untrusted content isolation; least access |
| NFR-4 Auditability and retention | Every card reproducible; records kept | Snapshot hash + model/prompt/rule versions; append-only audit; 100% of High traceable; default retention 2 years (confirm), encrypted |
| NFR-5 Cost | LLM + hosting | ≤HK$30/day (assumption, to verify); cheap model for triage, stronger for High |
| NFR-6 Politeness and legal | Fetching behaviour | Conditional GET, throttling, robots respected, no access-control bypass |
| NFR-7 Maintainability | New source or rule change | One adapter + contract tests per source; prompts/rules versioned; runbook exists |
| NFR-8 Language | Inputs and outputs | English working language; official Chinese names kept; Chinese/Portuguese source text understood (AMCM) |

---

## Appendix B — Validation plan and acceptance gates

### B.1 Acceptance gates (Definition of Done for v1)

| ID | Gate | Evidence required |
|---|---|---|
| A1 | Sources: all 4 complete a live poll; health shows last success, item count, newest date | Dashboard log, 4/4 green |
| A2 | Backtest on 3-month human-labelled golden set: recall ≥95% of relevant, **0 missed High**, precision ≥90%, rating exact ≥80% | Backtest report with miss list |
| A3 | Faithfulness and audit: 50-card audit has 0 unsupported claims; every dispatched High has reviewer, decision, timestamps, snapshot hash, model/prompt version | Audit sheet |
| A4 | High drill and persistence: ≥20 simulated High items; reviewer notified ≤1 min after draft; `VERIFIED` ≤5 min after approval; p95 ≤4 business hours; restart mid-queue keeps states and decisions; re-run creates 0 duplicates | Timestamp and test logs |
| A5 | Digests and failure drill: Medium daily 08:30; Low Monday 08:30; undecided items shown as pending count; breaking one source alerts within one cycle, marks it unhealthy and pauses its SLA | Screenshot, test log |
| A6 | Scope: no outbound client sends; no client data in store; a submitted URL reaches review queue and dispatch | Config check, test log |

### B.2 Validation and drills before go-live

- **Backtest:** 3-month human-labelled golden set (A2) → recall, precision, rating agreement, latency, miss list.
- **Faithfulness audit:** 50 cards; 0 unsupported claims; every dispatched High has reviewer, decision, timestamps, snapshot hash, model/prompt version (A3).
- **High drill:** ≥20 simulated High items; reviewer notified ≤1 min after draft; `VERIFIED` ≤5 min after approval; p95 end-to-end ≤4 business hours (A4).
- **Persistence test:** restart mid-queue; states and decisions persist; re-running discovery creates 0 duplicates (A4).
- **Digest check:** Medium daily 08:30; Low Monday 08:30; undecided items shown as a pending count (A5).
- **Failure drill:** break one source; operator alert within one cycle; source marked unhealthy; SLA paused (A5).
- **Manual fallback test:** submit a URL; card reaches review queue and dispatch (A6).

### B.3 Assumption validation plan

| Assumption | How to validate | When |
|---|---|---|
| Manual effort ~6 h/week (range 5–9) for one owner | 2-week time log with the current owner; time one full manual sweep | Week 1 |
| ~25 new items/week across four sites; ~6 relevant | 3-month crawl count + human labelling (golden set) | Build week 1 (backtest) |
| HK public holidays pause the SLA clock; Macau holidays do not | Confirm with Compliance/HR; encode HK holiday calendar | Before launch |
| Compliance can staff a reviewer rota; two-state distribution is acceptable | Compliance sign-off on rota and on the `UNVERIFIED` → `VERIFIED` policy | Before launch |
| AMCM `home_news` returns only the latest 5 items per category; a full-list endpoint or pagination exists | Probe AMCM API on day 1; if not found, render the SPA or poll frequently enough | Day 1 |
| IA and SFC email/RSS alerts arrive in time to be a safety net | Measure email/RSS arrival vs web publication for 2 weeks; if lag >1 h, enable browser-session polling | Pilot weeks 1–2 |

---

## Appendix C — Future versions

| Version | Candidate scope (not committed) | Trigger to consider |
|---|---|---|
| v1.1 | Deadline reminders (comment / effective dates at 7 days and 1 day); per-segment routing; richer AMCM Chinese summarisation; rules tuning from review data | v1 stable for 4 weeks; feedback loop running |
| v2 | Client-level personalisation and CRM integration (with permission); Q&A over the archive with citations; policy lifecycle tracking; auto-drafted client communications; more DoE use cases | v1 success measures met; security and privacy review passed |
