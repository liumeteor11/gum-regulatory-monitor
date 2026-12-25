# Part 4 — Backtest and Plan for Ongoing Running

| | |
|---|---|
| **Status** | Backtest completed on the 3-month live dataset; ongoing plan documented; prompt/rules improved from v2 → v4 |
| **Date** | 2026-12-25 |
| **Windows** | Latest 30 days: 2026-11-25 12:00 UTC → 2026-12-25 12:00 UTC · Previous 60 days: 2026-09-26 12:00 UTC → 2026-11-25 12:00 UTC · Full 3 months: 2026-09-26 → 2026-12-25 |
| **Model / prompt** | DeepSeek `deepseek-flash` · final `analysis-v4` |
| **Artifacts** | `docs/part4/golden_set_30d.json`, `golden_set_60d_prev.json`, `golden_set_90d.json`, `backtest_30d_v2.md`, `backtest_30d_v3.md`, `backtest_30d_v4.md`, `backtest_60d_v4.md`, `backtest_90d_v4.md`, `ONGOING_RUNNING_PLAN.md`, `SOURCE_COVERAGE_AUDIT.md` |

> **Coverage correction (added after the user challenged the 115-item count):** 115 is the output of the prototype's current watch pages, **not the full 3-month regulator universe**. A web/source audit found material missed MPFA and IA items — including MPFA Phase One MPF Full Portability (High) and an IA cyber-testing/incident-notification circular covering licensed brokers (High/Medium). The 96.4% recall below is therefore **recall on the watched-source dataset only**; including the missed items would lower it to roughly 75% and introduce at least one missed High. See `SOURCE_COVERAGE_AUDIT.md` before using these metrics as a go-live gate.

---

## 1. Executive summary

We ran the tool on **115 announcements from the last 3 months** across the four regulators and compared its output with a manual desk review of every item (28 relevant, 87 Ignore).

The staged approach requested by the user worked:

1. **Latest 30 days first (48 items).** The baseline (prompt v2) caught 12 of 13 relevant items, missed one pension speech, raised two false positives (one caused by an LLM-fallback validation bug), overrated three items including one **false High**, and showed one duplicate pair. Fixing the root causes (SFC pagination bug, ignored-item word-cap validation, prompt scope rules) improved the 30-day result to **100% recall / 100% precision / 100% rating exact / 0 false High / 0 fallback** on prompt v4.
2. **Previous 60 days only after that passed (67 items).** Prompt v4 caught 14 of 15 relevant items (93.3% recall), with **100% precision**, no false High, no fallback, and one Low miss (an AMCM individual insurance-intermediary penalty notice).
3. **Combined 3 months (115 items):**

| Metric | Result | PRD A2 target |
|---|---|---|
| Relevant items caught (TP / manual relevant) | **27 / 28 — 96.4% recall** | ≥95% |
| Missed High items | **0** (no manual High items existed in this period) | 0 missed High |
| Precision (system relevant that were right) | **27 / 27 — 100%** | ≥90% |
| Rating exact agreement | **27 / 28 — 96.4%** (27/27 among caught items) | ≥80% |
| False High alarms | **0** | ≤1/week |
| Heuristic fallback | **0** of 115 | — |
| Business-line tag exact | 22 / 27 — 81.5% (all mismatches were extra conservative `ORSO`, plus one missing `MPF`) | not specified |
| Regulator tag exact | **27 / 27 — 100%** | not specified |
| Duplicate candidate | 1 pair (IA and SFC copies of the same joint scam warning) | — |

**What it caught:** 27 relevant items — 4 Medium (SFC retail-fund-code changes, IA AML/CFT enforcement against insurance intermediaries, IA consultation on annual fees/premium levy, MPFA cybersecurity circular) and 23 Low (pension/retirement speeches, SFC fund circulars/guidance, IA conduct updates, AMCM insurer data-security/fraud notices, etc.).

**What it missed or got wrong:** one Low AMCM individual enforcement notice was ignored; business-line tags were conservative (extra `ORSO` on five 30-day items and one missing `MPF` on a fund-guidance item); IA/SFC joint release was stored as two cards (same title, same Low rating after v4, links not merged). No High item was missed and no false High was raised.

**Ongoing plan:** poll every 15 min Mon–Fri 07:45–20:00 HKT and hourly otherwise; route pending High/Medium/Unrated immediately to the owner/reviewer with original source link; approved business digests at 08:30 HKT (Medium daily, Low Monday); monitor source health, scheduler heartbeat, fallback rate, queue SLA, dispatch failures and cost; run a monthly rolling 3-month backtest and feed reviewer overrides back into the golden set. Details: `docs/part4/ONGOING_RUNNING_PLAN.md`.

---

## 2. Method

### 2.1 Staged plan

1. Collect and analyse the **latest 30 days** with the tool.
2. Manually label every item in that window; run the backtest; identify bugs/misses/wrong ratings; fix and re-score.
3. Proceed to the **previous 60 days** only after the latest 30 days met the relevance/rating gate.
4. Combine into a **3-month** report and a production ongoing plan.

### 2.2 Data collection

- All four source adapters were used. Collection was done through the real CLI with saved DeepSeek config, prompt v4 for the final pass:
  - `python -m app.cli collect --days 30 --limit 200`
  - `python -m app.cli collect --days 90 --limit 200 --source SFC`
  - `python -m app.cli collect --days 90 --limit 200 --source IA --source MPFA --source AMCM`
- All 115 items in the 3-month window were collected with full available text/attachments; **115/115 latest analyses are `llm` / `deepseek-flash` / `analysis-v4`**, 0 fallback, 0 unanalysed.
- The 90-day run had a transient TLS failure on the MPFA fetch; its single circular was already stored from the 30-day run, so the 3-month MPFA coverage is complete for the one watch page used.
- **SFC pagination fix:** the SFC search API treats `pageNo` as zero-based. The original adapter sent `pageNo=1`, skipping the newest page (only 3 recent SFC items stored from the first 30-day check). After fixing it to start at `pageNo=0` and paginate in 50-row pages, the tool returned 28 SFC items in the last 30 days and 82 in 90 days. A regression test asserts `pageNo=0` and multi-page traversal.

### 2.3 Manual golden set

- Every collected card in each window was labelled by manual desk review of its title, stored source text and regulator context:
  - **Relevant:** changes or interprets obligations/expectations for GUM's MPF/ORSO/employee-benefits/insurance advisory work, its own intermediary compliance, or client employer/trustee/member duties.
  - **Impact:** uses the PRD/prompt rubric. Direct regulator circulars/guidance to GUM's intermediaries are normally Medium when they set/reiterate conduct, governance or reporting expectations; informational/benchmark items are Low; borderline Low vs Ignore goes to Low.
  - **Ignore:** routine corporate items, appointments, statistics, general market commentary/speeches, general securities/listed-company enforcement, virtual-asset/trading-system-only operational circulars, investor education, events.
  - **Tags:** business lines actually affected and regulators materially involved; no geography tags.
- Every item in the window is labelled (no unlabelled cards, no golden labels missing from the collection).
- **Important honesty note:** this is a single-reviewer manual baseline produced in this exercise (agent-led, based on the stored sources); it is not a double-blinded GUM Compliance sign-off. Labels and rationale are stored in the JSON files so a GUM reviewer can review and amend them.

### 2.4 Metrics

- **Recall** = system-relevant items correctly matching manual relevant / all manual relevant.
- **Precision** = system-relevant items matching manual relevant / all system-relevant items.
- **Rating exact** = caught items whose impact equals the manual impact / all manual relevant items collected (a missed item counts against exact agreement); we also report exact agreement among caught items in the narrative.
- **False High** = system High when manual label is not High.
- **Tag exact** = expected business-line or regulator tag set equals system output.
- **Duplicate candidate** = two cards with the same normalised title (≥25 characters after normalisation) in the same window.

---

## 3. Source coverage

| Source | 30-day items | 60-day previous items | 3-month items | Manual relevant (3m) | Coverage note |
|---|---|---|---|---|---|
| **SFC** | 28 | 54 | 82 | 14 | Search API now paginated from `pageNo=0`; 82 detail bodies fetched with 0 detail failures; appendix PDFs not fetched |
| **IA** | 6 | 10 | 16 | 10 | Official RSS only; headline-only (Cloudflare blocks plain HTTP); no bypass; some items rated Low/Medium from title |
| **AMCM** | 13 | 3 | 16 | 3 | API returns latest 5 per category; Chinese content translated by LLM; historical coverage below is limited by API window |
| **MPFA** | 1 | 0 | 1 | 1 | One circular watch page; PDF full text + attachment saved; no older circular in window on that page |
| **Total** | **48** | **67** | **115** | **28** | 57 new items collected during the 90-day pass (46 SFC, 8 IA, 3 AMCM) |

**Blind spots not measurable from this dataset:** AMCM's latest-5-per-category endpoint cannot prove whether older notices were missed; MPFA's single circular page is one of many production watch pages; IA RSS may not cover every IA section (consultations/guidelines); SFC appendix PDFs and IA full text are not available. The ongoing plan includes email/sitemap safety nets and source expansion.

---

## 4. Backtest results by stage

### 4.1 Stage 1 — latest 30 days (48 items; 13 manual relevant, 35 Ignore)

| Iteration | System relevant | TP | FP | FN | Recall | Precision | Rating exact | False High | Fallback |
|---|---|---|---|---|---|---|---|---|---|
| **v2 baseline** | 14 | 12 | 2 | 1 | 92.3% | 85.7% | 9/13 (69.2%) | 1 | 1 |
| **v3** | 16 | 13 | 3 | 0 | 100% | 81.3% | 12/13 (92.3%) | 0 | 0 |
| **v4 (final)** | 13 | 13 | 0 | 0 | **100%** | **100%** | **13/13 (100%)** | **0** | **0** |

**What the v2 baseline missed or got wrong**

| Item | Issue | Why | Fix |
|---|---|---|---|
| SFC speech at 2026 Global Forum on Private Pensions (`26PR211`) | Missed relevant (Low) | Treated as a general speech despite pension/retirement subject | Prompt v3: speeches directly about MPF/ORSO/retirement policy may be Low relevant |
| SFC bans Xu Tao for 21 months (`26PR210`) | False positive (Low) | Treated an individual asset-manager representative ban as a GUM compliance reminder | Prompt v3: general securities/individual-licensee enforcement is Ignore unless it sets a principle directly affecting MPF/ORSO/benefits advice |
| SFC cybersecurity incident-reporting circular (`26EC87`) | False High (manual Low) | Model assumed GUM is SFC-regulated and subject to 12/24-hour reporting | Prompt v3/v4: GUM is not SFC-licensed; SFC licensed-firm-only cyber reporting is a Low industry benchmark, never High for GUM |
| SFC comprehensive cybersecurity guidance (`26PR217`) | Overrated (Medium → Low) | Treated licensed-firm guidance as direct GUM change | Same scope clarification; v4 also removed heuristic/validation noise |
| SFC copy of joint scam warning (`26PR203`) | Overrated (Medium → Low) | Joint public warning restating duties was treated as Medium | Prompt v4: joint regulator public warnings with no new duty are Low |
| SFC circular on virtual-asset examination requirements (`26EC76`) | False positive via heuristic fallback (`Unrated`) | LLM returned a verbose Ignore; irrelevant-item word cap rejected it, repair failed, fallback became provisional Unrated | Relaxed word caps for Ignore items (card caps apply to relevant cards only); re-ran as Ignore |
| IA + SFC joint scam warning | Duplicate pair | Same release appears on both feeds; both Low after v4, stored as two cards | Ongoing: cross-source duplicate linking (proposed); reported as duplicate candidate |

**v3 intermediate regression:** fixing the SFC scope made SFC virtual-asset withdrawal / internet-trading circulars (`26EC88`, `26EC89`) and a general AMCM NFC scam notice (`1464`) Low relevant — three false positives, and MPFA was under-rated Low once. Prompt v4 added explicit Ignore rules for VASP/trading-system operational circulars and general public scam notices, restored MPFA direct-circular Medium guidance, and returned to 100% precision/rating.

**Final v4 30-day result:** caught all 13 relevant (including both copies of the joint warning at Low); no misses, no false positives, no false High, no fallback. Remaining discrepancy: business-line tag over-tagging on 4 items (extra `ORSO` on MPFA circular, joint warning copies and SFC AML webinar materials), while regulator tags were 13/13 exact.

### 4.2 Stage 2 — previous 60 days (67 items; 15 manual relevant, 52 Ignore)

| Metric | Result |
|---|---|
| TP / FP / FN / TN | 14 / 0 / 1 / 52 |
| Recall | 93.3% (14/15) |
| Precision | 100% (14/14) |
| Rating exact | 14/15 (93.3%; 14/14 among caught) |
| False High | 0 |
| Fallback | 0 |
| Business-line tag exact | 13/14 (92.9%) |
| Regulator tag exact | 14/14 (100%) |

**Miss:** AMCM notice `第009/2023號違法行為程序｜科處行政處罰的公示通知` (12 Oct 2026) — an individual administrative fine under Macau's insurance-intermediary law. Manual label: **Low** (relevant conduct awareness for Macau insurance advisory); system: Ignore. This is a narrow individual enforcement notice, not a High or systemic change; adding an example for AMCM insurance-intermediary enforcement notices is a candidate for the next prompt version.

**Tag mismatch:** SFC `SFC issues guidance to support enhancements to Hong Kong's retail fund regime` (`26PR176`) — system `ORSO, SFC`, manual `MPF, ORSO, SFC` (missing `MPF`).

### 4.3 Combined 3 months (115 items; 28 manual relevant, 87 Ignore)

| Metric | Result |
|---|---|
| Labelled / collected / unlabelled / missing | 115 / 115 / 0 / 0 |
| Manual relevant / Ignore | 28 / 87 |
| TP / FP / FN / TN | 27 / 0 / 1 / 87 |
| Recall | **96.4%** |
| Precision | **100%** |
| Rating exact | **96.4%** (27/28; 27/27 among caught) |
| Overrated / underrated among caught | 0 / 0 |
| False High | **0** |
| Heuristic fallback | **0** |
| Business-line tag exact | 22/27 (81.5%) |
| Regulator tag exact | **27/27 (100%)** |
| Duplicate candidate | 1 pair (IA + SFC joint scam warning) |

Manual impact distribution of the 28 relevant items: **Low 24, Medium 4, High 0**. Therefore "0 missed High" is satisfied but **not stress-tested on a real High item** in this window; the 4 Medium items were all caught with exact Medium ratings, which is the strongest rating signal available here.

---

## 5. What it caught, missed or got wrong — comparison with reading by hand

### 5.1 What it caught well

- **MPF/ORSO fund-rule changes:** SFC retail fund regime enhancements (`26PR161` Medium), fund guidance/KFS (`26PR176`), fund authorisation/liquidity circulars (`26EC68`, `26EC67`), SFC pension/private-assets speech (`26PR201`) and private-pensions forum speech (`26PR211`) were all caught with relevant evidence.
- **Insurance/intermediary conduct:** IA AML/CFT disciplinary actions (`d5d8…` Medium), IA annual fees/premium levy consultation (`503c…` Medium), IA intermediary ban (`9087…` Low), AGM/conduct updates, AMCM insurer data-security/fraud alerts (`1453`, `1458`) were caught.
- **GUM's own direct regulatory item:** MPFA cybersecurity circular was caught as Medium with full PDF evidence, correct `MPF`+`MPFA` tags, and source/action alignment.
- **Noise suppression:** 87/87 manual Ignore items were correctly Ignored after v4; zero false Highs across 115 items.
- **Consistency:** after the v4 prompt fixes, both copies of the IA/SFC joint warning received Low and the same regulator/business-line sets; v2 had rated them Low and Medium.

### 5.2 What it missed or got wrong

| Type | Item(s) | Impact on GUM / severity | Explanation / follow-up |
|---|---|---|---|
| Missed Low | AMCM `第009/2023號違法行為程序` | Low: individual insurance-intermediary fine; conduct awareness only | Narrow individual enforcement; candidate prompt example or rules enhancement; no High/Medium missed |
| Business-line tags | 5 cards: SFC `26PR176` missing `MPF`; 30-day MPFA joint warning/AML cards extra `ORSO` | Low operational noise: extra tag filters or a missing filter; regulator tags 100% | Tag set is conservative; next calibration pass should tighten ORSO scope and add MPF fund-guidance example |
| Duplicate cards | IA `6cf5…` and SFC `26PR203` same joint release | Reviewer sees two cards for one publication | Dedupe/link cross-source duplicates before digest; both keep original links; add canonical-card rule |
| Source blind spots | AMCM older-than-latest-5/category; MPFA one watch page; IA headline-only; SFC appendix PDFs | Could miss older/other-page items not in the available feeds | Production source expansion + email/sitemap safety nets in ongoing plan; measured as coverage gaps, not model errors |

### 5.3 Manual reading vs tool — time and coverage

| Dimension | Manual reading (estimate, single reviewer) | Tool run (measured) |
|---|---|---|
| Latest 30 days (48 items) | ~45–60 min to skim titles + read full text for ~16 candidates and record labels | Collection + 30 new analyses: **4.1 min** (SFC 187s, AMCM 47s, IA 12s, MPFA 1s); one failed network attempt before success |
| Full 3 months (115 items) | ~2–3 h to read titles + ~30 full texts and label all items | SFC 82 fetched/46 new analysed 217s + IA 16 fetched/8 new 36s + AMCM 16 fetched/3 new 48s + 10 older reanalysed ~30s ≈ **5.5 min** for 57 new items (plus one prompt-evaluation reanalysis pass during tuning) |
| Consistency | Effort grows linearly; human fatigue can vary ratings | 115/115 `analysis-v4`; same rubric/prompt, evidence-backed; rating exact 96.4% |

Manual reading had two advantages the tool lacked: it noticed the narrow AMCM individual-enforcement nuance and the cross-source duplicate immediately. The tool is much faster, scales with volume, records verbatim evidence/provenance, and had a better false-High record after prompt v4. Time figures are estimates for manual work and measured wall-clock for tool runs; they are not a controlled time study.

---

## 6. Ongoing running plan (summary)

Full operational detail, roles and runbook: [`docs/part4/ONGOING_RUNNING_PLAN.md`](ONGOING_RUNNING_PLAN.md).

- **How often it checks:** every **15 minutes** Mon–Fri 07:45–20:00 HKT; every **60 minutes** otherwise/weekends/HK public holidays. Per-source isolation, allowlist, backoff only for transient errors, no Cloudflare bypass. Email/RSS subscriptions act as a safety net.
- **What happens on a new item:** fetch → normalise → upsert by `(source, external_id)` + content hash → save full text/PDF → analyse with prompt v4 (one repair retry; safe provisional Unrated fallback) → validate evidence/quotes/word caps → dedupe/link cross-source → append analysis version → route alerts.
- **How alerts are sent:**
  - Pending **High, Medium and Unrated** items go immediately to the single owner/reviewer with `UNVERIFIED — AI DRAFT` / `NEEDS REVIEW`, impact reason, action and **original source link** (no internal card link required; Telegram/IM deferred to future plan).
  - **High** reminder ladder in production: 30/60 business-minute reminders, 120-minute escalation, 180-minute auto-dispatch `UNVERIFIED — pending review`.
  - Reviewed **Medium** digest daily 08:30 HKT; reviewed **Low** digest Monday 08:30 HKT; business subscribers receive only approved `VERIFIED` items.
  - Current prototype exposes the in-app digest/review queue; email/Teams/Slack dispatch and scheduler are the first production additions.
- **How we monitor it is working:**
  - Source health: last success, latency, fetched/new, error, consecutive failures/unexpected zero items/stale source → mark unhealthy, alert operator within one cycle, pause SLA; prototype Sources page/`source_runs`, production adds scheduler heartbeat and alerting.
  - Pipeline/quality: scheduler heartbeat, per-source outcomes, fallback/repair/validation rates, pending queue age/SLA, dispatch failures, token/cost usage (planned W0), rating/tag distribution.
  - Daily 5-min health check; weekly 5–10 card manual audit; monthly rolling 3-month backtest + calibration; quarterly source coverage review and runbook/secret drill.
- **How it improves over time:** every reviewer approve/reject/edit reason feeds the golden set; prompts/rules/model versions are recorded per analysis; changes run against the golden-set backtest and shadow mode before promotion; prompt v2 → v4 in this exercise is the worked example; token-optimization W0/W1 and source expansion follow the roadmap.

---

## 7. Reproduction

```bash
# from Part3_Prototype/ with saved DeepSeek settings
python -m app.cli collect --days 30 --limit 200
python -m app.cli collect --days 90 --limit 200 --source SFC
python -m app.cli collect --days 90 --limit 200 --source IA --source MPFA --source AMCM

# backtest scoring (no network, reads SQLite + golden JSON)
python -m app.cli backtest --days 30 --as-of 2026-12-25T12:00:00+00:00 \
  --labels docs/part4/golden_set_30d.json --out docs/part4/backtest_30d_v4.md
python -m app.cli backtest --days 60 --as-of 2026-11-25T12:00:00+00:00 \
  --labels docs/part4/golden_set_60d_prev.json --out docs/part4/backtest_60d_v4.md
python -m app.cli backtest --days 90 --as-of 2026-12-25T12:00:00+00:00 \
  --labels docs/part4/golden_set_90d.json --out docs/part4/backtest_90d_v4.md
```

The backtest command prints metrics and writes Markdown + optional JSON; it does not call any LLM. Historical baseline reports (`backtest_30d_v2.md`, `backtest_30d_v3.md`) are kept as evidence of the iteration.

---

## 8. Limitations and next steps

- **Coverage bias / missed High items:** the 115-item dataset excludes several MPFA and IA publications; a post-backtest web audit found MPFA Phase One Full Portability (High), revised MPF Guidelines/Code, MPFA ORSO cyber/audit/withdrawal/marketing items, and an IA cyber circular for brokers. The 96.4% recall is conditional on the watched-source dataset; see `SOURCE_COVERAGE_AUDIT.md`. Expand sources and re-run the golden set before treating recall as a go-live gate.
- **No manual High item** was present in the collected 3-month window (4 Medium, 24 Low); High-recall remains to be stress-tested with a labelled High set before production go-live (the missed MPFA Full Portability item is a High candidate outside the collected set).
- **Single-reviewer baseline:** labels are manual desk judgements made in this exercise, not independently double-labelled by GUM Compliance; rationale is stored per item for review.
- **Source coverage:** AMCM latest-5/category limits historical backtest recall; MPFA one page; IA headline-only; SFC appendix PDFs not fetched. Manual reading of other pages/emails could find items outside this dataset; source expansion and safety nets are in the ongoing plan.
- **Cross-source duplicates** are flagged in the report but not yet merged in the UI; add canonical linking in the first production iteration.
- **Tag precision:** business-line tags are conservative (often extra `ORSO`); regulator tags are exact. Tighten with the next calibration set or reviewer overrides.
- **Token/cost accounting:** not yet instrumented; W0 token usage logging is the next step in `docs/TOKEN_OPTIMIZATION_AND_WHATSAPP_DESIGN.md`. Prompt v4 is a fixed cacheable prefix; full LLM runs for 115 items were performed with DeepSeek `deepseek-flash`.
- **No scheduler/dispatch/auth** in the prototype; the plan distinguishes implemented prototype capability from production build items.
