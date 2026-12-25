# Part 4 — Backtest and Plan for Ongoing Running

| | |
|---|---|
| **Status** | Backtest completed on the expanded 3-month dataset (MPFA press releases/ORSO circulars/guidelines added; IA RSS + web-search discovery fallback); ongoing plan documented; prompt `analysis-v4` |
| **Date** | 2026-12-25 |
| **Windows** | Latest 30 days: 2026-11-25 12:00 UTC → 2026-12-25 12:00 UTC · Previous 60 days: 2026-09-26 12:00 UTC → 2026-11-25 12:00 UTC · Full 3 months: 2026-09-26 → 2026-12-25 |
| **Model / prompt** | DeepSeek `deepseek-flash` · `analysis-v4` |
| **Artifacts** | `golden_set_30d.json`, `golden_set_60d_prev.json`, `golden_set_90d.json`; `backtest_30d_expanded_v4.md`, `backtest_60d_expanded_v4.md`, `backtest_90d_expanded_v4.md`; historical `backtest_30d_v2/v3/v4.md`; `SOURCE_COVERAGE_AUDIT.md`; `ONGOING_RUNNING_PLAN.md` |

> **Coverage note:** the first 115-item pass only covered SFC news+circulars, IA RSS, AMCM latest-5 and one MPFA circular page. After the user challenged the count, MPFA was expanded using its **official listing APIs/HTML** (MPF/ORSO circulars, press releases, enforcement news, guidelines latest changes), taking the dataset to **133 items**. IA circulars/guidelines (e.g. the 18 Dec 2026 cyber-testing/incident-notification circular for licensed brokers) are still outside the RSS-only adapter because IA blocks direct fetch with Cloudflare; a **web-search discovery CLI** (`discover --source IA`) is now provided as a discovery-only safety net. The metrics below are conditional on the expanded, still-partial source coverage.

---

## 1. Executive summary

We ran the tool on **133 announcements** across the four regulators and compared its output with a manual desk review of every item (**42 relevant, 91 Ignore**).

1. **Latest 30 days first (58 items; 19 relevant).** The original 48-item pass exposed bugs and prompt scope problems and was fixed to 100% recall/precision/rating (v2 baseline: 92.3% recall, 85.7% precision, 69.2% rating, 1 false High, 1 fallback). After MPFA expansion, the latest-30-day v4 result is **100% recall (19/19), 95.0% precision (19/20), 100% rating exact, 0 false High, 0 fallback**; the one false positive is an eMPF event workshop item.
2. **Previous 60 days only after that passed (75 items; 23 relevant).** v4 caught 22/23 relevant (**95.7% recall**), **100% precision**, 19/23 rating exact (82.6%), no miss of High, but **1 false High** (a Chairman's Blog commentary on Full Portability rated High instead of Low) and two other over-ratings; one Low miss (AMCM individual insurance-intermediary penalty notice).
3. **Combined 3 months (133 items):**

| Metric | Result | PRD A2 target |
|---|---|---|
| Manual relevant / Ignore | 42 / 91 | — |
| TP / FP / FN / TN | 41 / 1 / 1 / 90 | — |
| Recall | **97.6% (41/42)** | ≥95% |
| Missed High items | **0** — 2 manual Highs (MPFA Full Portability press release and revised Guidelines/Code), both caught High | 0 missed High |
| Precision | **97.6% (41/42)** | ≥90% |
| Rating exact agreement | **38/42 — 90.5%** (38/41 among caught items) | ≥80% |
| False High alarms | **1** (Chairman's Blog commentary, 25 Oct) | ≤1/week |
| Heuristic fallback | **0/133** | — |
| Business-line tag exact | 35/41 — 85.4% | not specified |
| Regulator tag exact | **41/41 — 100%** | not specified |
| Duplicate candidates | 1 group: IA + MPFA + SFC copies of the same joint scam warning | — |

**What it caught:** 41 relevant items including 2 High (MPFA Phase One Full Portability press release and revised Guidelines IV.3/VI.2/VI.3 + Code on Disclosure), 7 Medium (SFC retail fund code, IA AML discipline, IA fees/premium levy consultation, MPFA cyber circular, MPFA ORSO cyber circular, MPFA unregistered-marketing ruling, MPFA false early-withdrawal measures) and 32 Low (pension/retirement speeches, fund guidance, conduct updates, Macau insurer data/fraud alerts, statistics/thought leadership, etc.).

**What it missed or got wrong:** one Low miss (AMCM individual insurance-intermediary penalty notice); one false positive (eMPF workshop event); three over-ratings (25 Oct Chairman's Blog High vs Low — the only false High; 4 Oct eMPF blog Medium vs Low; 27 Oct ORSO statutory-audit reminder Medium vs Low); six business-line tag mismatches (mostly extra `ORSO`); a triple-source duplicate of the joint scam warning. Outside the collected set, **IA's 18 Dec cybersecurity-testing/incident-notification circular (covers licensed brokers/agencies)** and several IA Conduct in Focus items remain a coverage gap; the new discovery CLI surfaces candidates for verification.

**Ongoing plan:** 15-min weekday/60-min off-hours polling; pending High/Medium/Unrated routed immediately to the owner/reviewer with the original source link; approved Medium daily 08:30 HKT and Low Monday 08:30 HKT digests; monitor source health, heartbeat, fallback/validation rate, queue SLA, dispatch failures and cost; monthly rolling 3-month backtest and prompt/model versioning. Details: `docs/part4/ONGOING_RUNNING_PLAN.md`.

---

## 2. Method

### 2.1 Staged plan and source expansion

1. Collect and analyse the latest 30 days with the original watch pages; manually label; run backtest; fix bugs/prompt scope.
2. Add MPFA streams using the official JSON listing API (`/api/feature/article/data`, `/api/feature/pressrelease/data`) and server-rendered pages:
   - MPF intermediary circulars (legacy watch page kept for identity compatibility)
   - MPF circulars and ORSO circulars (PDF text + original PDF saved)
   - Press releases (detail body extracted)
   - Enforcement news (deduped against press releases)
   - Guidelines "Latest Changes to MPF Guidelines" (brief PDF text + attachment; effective date parsed)
3. Deduplicate MPFA aliases by `(title, date)` and URL; fetch content only for items selected by `days`/`limit`; a failing stream does not block the others.
4. Recollect the 3-month window, manually add labels for the new MPFA cards, rerun latest-30d → previous-60d → 3-month backtests.
5. For IA, direct circular/guideline pages still return Cloudflare blocks; add **Google News RSS discovery fallback** (`python -m app.cli discover --source IA --days 90`) for operator verification. This is discovery-only, not full text and not auto-ingested.

### 2.2 Data

- All 133 items in the 3-month window: `collect --days 90 --limit 200` (SFC/IA/AMCM) and `collect --days 90 --limit 200 --source MPFA` (expanded).
- **133/133 latest analyses are `llm` / `deepseek-flash` / `analysis-v4`**, 0 fallback, 0 unanalysed.
- One transient MPFA guidelines fallback occurred on first ingest (`what_changed exceeds 60 words` after repair); a direct retry produced High/llm and was appended; final dataset has 0 fallback.
- **Manual golden set:** every collected card in each window was labelled by manual desk review of title, stored source text and regulator context; labels and rationale are in `docs/part4/golden_set_*.json`. Boundary note: dates are UTC; a press release dated 25 Nov HKT (24 Nov 16:00 UTC) falls in the previous-60-day window under the 12:00 UTC boundary.
- **Single-reviewer limitation:** the manual baseline was produced in this exercise (agent-led); it is not a double-blinded GUM Compliance sign-off. An independent reviewer should validate the labels and expand them with IA circulars discovered via the web-search fallback.

### 2.3 Metrics

- **Recall** = system-relevant items matching manual relevant / all manual relevant.
- **Precision** = system-relevant items matching manual relevant / all system-relevant.
- **Rating exact** = caught items whose impact equals manual impact / all manual relevant items (a missed item counts against exact agreement; caught-only exact is given in narrative).
- **False High** = system High when manual is not High.
- **Duplicate candidate** = same normalised title (≥25 chars) + same HKT publication date in the window.

---

## 3. Source coverage after MPFA expansion

| Source | 30d items | Previous 60d items | 3m items | Manual relevant (3m) | Coverage note |
|---|---:|---:|---:|---:|---|
| **SFC** | 28 | 54 | 82 | 14 | News + circular API paginated from `pageNo=0`; consultations API checked (none Sep–Dec 2026); appendix PDFs not fetched |
| **IA** | 6 | 10 | 16 | 10 | Official RSS only; headline-only. **Still missing circulars/guidelines/Conduct in Focus/CPD** (e.g. 18 Dec cyber circular); Cloudflare blocks direct fetch; discovery CLI added |
| **AMCM** | 13 | 3 | 16 | 3 | `home_news` latest 5 per category; Chinese content; older/archival completeness unproven |
| **MPFA** | 11 | 8 | 19 | 15 | Legacy circular page + MPF/ORSO circular APIs, press releases, enforcement links, guidelines latest changes; full text + PDF where available |
| **Total** | **58** | **75** | **133** | **42** | 75 new items over the 90-day collection (46 SFC, 8 IA, 3 AMCM, 18 MPFA) |

**Remaining blind spots:** IA circulars/guidelines (the biggest remaining gap, including the 18 Dec cyber circular and Conduct in Focus Issue 13); AMCM older-than-latest-5/category; MPFA other pages (e.g. press releases JS list is now covered; other guideline revisions/consultations pages not yet); SFC guidelines/policy statements (not separately watched). See `SOURCE_COVERAGE_AUDIT.md`.

---

## 4. Backtest results by stage

### 4.1 Stage 1 — latest 30 days

**Original 48-item pass (before MPFA expansion; 13 relevant, 35 Ignore):**

| Iteration | System relevant | TP | FP | FN | Recall | Precision | Rating exact | False High | Fallback |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v2 baseline | 14 | 12 | 2 | 1 | 92.3% | 85.7% | 9/13 (69.2%) | 1 | 1 |
| v3 | 16 | 13 | 3 | 0 | 100% | 81.3% | 12/13 (92.3%) | 0 | 0 |
| v4 | 13 | 13 | 0 | 0 | 100% | 100% | 13/13 (100%) | 0 | 0 |

Fixes found here: SFC `pageNo=0` pagination (28 vs 3 recent SFC items); ignored-item word-cap validation (no false Unrated fallback); prompt v3/v4 scope rules (GUM not SFC-licensed; VASP/trading-only Ignore; public scam notices Ignore; direct MPFA/IA circulars Medium; joint warnings Low; pension speeches Low relevant).

**Expanded 30-day window (58 items; 19 relevant, 39 Ignore) — prompt v4:**

| Metric | Result |
|---|---|
| TP / FP / FN / TN | 19 / 1 / 0 / 38 |
| Recall | **100%** |
| Precision | **95.0%** (1 FP: 10 Dec eMPF workshop event) |
| Rating exact | **19/19 (100%)** |
| False High | 0 |
| Fallback | 0 |
| Business-line tag exact | 14/19 (73.7%; mostly extra `ORSO`) |
| Regulator tag exact | 19/19 (100%) |

New MPFA items caught correctly include the **High** revised MPF Guidelines/Code (high transfer/conduct/disclosure) and **Medium** ORSO cyber circular, unregistered-marketing ruling, plus the MPFA copy of the joint scam warning. The full-portability press release falls in the previous-60-day window under the UTC boundary and is assessed there.

### 4.2 Stage 2 — previous 60 days (75 items; 23 relevant, 52 Ignore)

| Metric | Result |
|---|---|
| TP / FP / FN / TN | 22 / 0 / 1 / 52 |
| Recall | 95.7% (22/23) |
| Precision | 100% (22/22) |
| Rating exact | 19/23 (82.6%; 19/22 among caught) |
| Overrated / underrated | 3 / 0 |
| False High | 1 — MPFA Chairman's Blog "A New Chapter for MPF Full Portability" (manual Low, system High) |
| Fallback | 0 |
| Business-line tag exact | 21/22 (95.5%) |
| Regulator tag exact | 22/22 (100%) |

Additional rating mismatches: eMPF one-stop enquiry blog (manual Low, system Medium) and ORSO statutory-audit reminder press release (manual Low, system Medium). Miss: AMCM individual insurance-intermediary penalty notice (Low vs Ignore). The actual Full Portability press release was caught **High**, as were the false early-withdrawal measures **Medium** and unregistered-marketing ruling **Medium**.

### 4.3 Combined 3 months (133 items; 42 relevant, 91 Ignore)

| Metric | Result |
|---|---|
| Labelled / collected / unlabelled / missing | 133 / 133 / 0 / 0 |
| Manual relevant / Ignore | 42 / 91 |
| TP / FP / FN / TN | 41 / 1 / 1 / 90 |
| Recall | **97.6%** |
| Precision | **97.6%** |
| Rating exact | **38/42 — 90.5%** (38/41 among caught) |
| Overrated / underrated among caught | 3 / 0 |
| False High | **1** |
| Heuristic fallback | **0** |
| Business-line tag exact | 35/41 (85.4%) |
| Regulator tag exact | **41/41 (100%)** |
| Duplicate candidate | IA + MPFA + SFC joint scam warning (3 cards, same title/date) |

Manual impact distribution: **Low 33, Medium 7, High 2**. Both High items (MPFA Full Portability press release and revised Guidelines/Code) were caught and rated High; "0 missed High" is now tested on two real Highs, though a larger High calibration set is still recommended.

---

## 5. What it caught, missed or got wrong — comparison with manual reading

### 5.1 Caught well

- **MPF Full Portability package:** press release (High) and revised Guidelines IV.3/VI.2/VI.3 + Code on Disclosure (High) were caught after MPFA expansion, with GUM-specific why/action and correct `MPF`+`MPFA` tags; the revised guidelines brief and PDFs are stored.
- **Other MPFA streams:** ORSO cyber circular (Medium), false early withdrawal measures (Medium), unregistered MPF marketing ruling (Medium), eMPF enquiry/service blogs (caught; overrated), retirement/MPF statistics, blogs and forum items (caught Low/Ignore appropriately).
- **SFC fund and pension items:** retail fund regime changes (Medium), fund guidance/KFS/liquidity circulars (Low), pension/private-asset speeches (Low).
- **Insurance/intermediary conduct:** IA AML/CFT disciplinary actions (Medium), IA annual-fees/premium-levy consultation (Medium), IA intermediary bans/conduct items (Low), AMCM insurer data-security/fraud alerts (Low).
- **Noise suppression:** 90/91 manual Ignore items correctly Ignored; false High limited to one blog commentary.

### 5.2 Missed or wrong

| Type | Item(s) | Impact on GUM / severity | Explanation / follow-up |
|---|---|---|---|
| Missed Low | AMCM `第009/2023號違法行為程序` (12 Oct) | Low: individual insurance-intermediary fine; conduct awareness | Narrow individual enforcement; add AMCM enforcement example in next prompt version |
| False High / over-rating | MPFA Chairman's Blog "A New Chapter for MPF Full Portability" (25 Oct) | Low: commentary describing the reform, not the rule itself | System rated High; prompt should distinguish a blog/commentary from the underlying circular/guidelines. Also eMPF blog (4 Oct) and ORSO audit reminder (27 Oct) rated Medium vs Low |
| False positive | MPFA eMPF workshop for overseas supervisors (10 Dec) | Low operational noise | Event/workshop item; tighten event/workshop Ignore rules |
| Business-line tags | 6 cards: extra `ORSO` on MPF/cyber/joint-warning cards; one missing `MPF` on SFC fund guidance | Extra tag filters; regulator tags 100% | Tighten business-line scope in prompt or calibrate with reviewer overrides |
| Duplicate cards | IA + MPFA + SFC copies of joint scam warning | Reviewer sees three cards for one release | Cross-source canonical linking before dispatch; keep all source links |
| Source blind spots | IA circulars/guidelines/Conduct in Focus (incl. 18 Dec cyber circular for brokers); AMCM archival; SFC guidelines/policy statements | Could miss high-impact IA requirements | IA official email subscription/manual queue; use `discover --source IA`; expand IA when access path approved |

### 5.3 Manual reading vs tool — time and coverage

| Dimension | Manual reading (estimate, single reviewer) | Tool run (measured) |
|---|---|---|
| Latest 30 days (58 items) | ~60–75 min to skim titles + read full text for ~20 candidates and record labels | Original 30d collection + 30 new analyses 4.1 min; MPFA expansion 19 fetched/18 new analysed 2.3 min → ~**6.4 min** (excluding tuning re-runs) |
| Full 3 months (133 items) | ~2.5–3.5 h to read titles + ~35 full texts and label all items | Earlier 90d pass (57 new) ~5.5 min + MPFA expansion (18 new) 2.3 min → ~**7.8 min** for 75 new items (excluding prompt-evaluation re-runs) |
| Consistency | Effort grows linearly; human fatigue can vary ratings | 133/133 `analysis-v4`; evidence-backed; recall 97.6%, precision 97.6%, rating 90.5%, false High 1 |

Manual reading still caught the narrow AMCM enforcement nuance, the false-High blog/commentary issue and the cross-source duplicate faster than the tool. Time figures are estimates for manual work and wall-clock for tool runs, not a controlled time study.

---

## 6. Ongoing running plan (summary)

Full operational detail: [`ONGOING_RUNNING_PLAN.md`](ONGOING_RUNNING_PLAN.md).

- **Polling:** every **15 minutes** Mon–Fri 07:45–20:00 HKT; every **60 minutes** otherwise/weekends/HK public holidays. Per-source isolation, allowlist, backoff for transient errors, no Cloudflare bypass. MPFA uses official listing APIs + HTML/pdfs; SFC/AMCM use official APIs; IA uses official RSS plus web-search discovery safety net.
- **Per item:** fetch → normalise → upsert by `(source, external_id)` + content hash → save full text/PDF → analyse with prompt v4 (one repair retry; safe Unrated fallback) → validate evidence/caps → dedupe/link cross-source → append analysis version → route alerts.
- **Alerts:** pending **High, Medium and Unrated** go immediately to the single owner/reviewer with `UNVERIFIED — AI DRAFT` / `NEEDS REVIEW`, impact reason, action and **original source link**; High reminder ladder in production (30/60/120/180 business minutes); approved Medium daily 08:30 HKT, Low Monday 08:30 HKT; business subscribers receive only approved `VERIFIED` items. Telegram/IM remains future plan.
- **Monitoring:** source health (last success, latency, fetched/new, error, stale/zero-item, consecutive failures), scheduler heartbeat, fallback/repair/validation rates, queue age/SLA, dispatch failures, token/cost (planned W0); daily 5-min check, weekly 5–10 card audit, monthly rolling backtest, quarterly source/runbook review.
- **Improvement:** reviewer approve/reject/edit reasons feed the golden set; prompt/rules/model versioned; shadow/golden-set regression before promotion; prompt v2→v4 and source expansion v1→v2 are the worked examples; token-optimization W0/W1 and source expansion follow the roadmap.

---

## 7. Reproduction

```bash
# from Part3_Prototype/ with saved DeepSeek settings
python -m app.cli collect --days 90 --limit 200 --source SFC
python -m app.cli collect --days 90 --limit 200 --source IA --source MPFA --source AMCM
python -m app.cli collect --days 90 --limit 200 --source MPFA   # expanded MPFA streams

# backtest scoring (no network, reads SQLite + golden JSON)
python -m app.cli backtest --days 30 --as-of 2026-12-25T12:00:00+00:00 \
  --labels docs/part4/golden_set_30d.json --out docs/part4/backtest_30d_expanded_v4.md
python -m app.cli backtest --days 60 --as-of 2026-11-25T12:00:00+00:00 \
  --labels docs/part4/golden_set_60d_prev.json --out docs/part4/backtest_60d_expanded_v4.md
python -m app.cli backtest --days 90 --as-of 2026-12-25T12:00:00+00:00 \
  --labels docs/part4/golden_set_90d.json --out docs/part4/backtest_90d_expanded_v4.md

# web-search discovery fallback for an operator (discovery-only; verify on official site)
python -m app.cli discover --source IA --days 90 --out discovery_ia.md
```

---

## 8. Limitations and next steps

- **IA source gap is still material:** the 18 Dec 2026 IA cyber-testing/incident-notification circular (covers licensed brokers/agencies) and Conduct in Focus Issue 13 are not in the 133-item dataset because IA blocks direct fetch; they must be reviewed via IA's official portal/email subscription or the `discover --source IA` candidate list before go-live.
- **No headless-browser bypass:** IA returns a Cloudflare challenge to headless Chromium; per the no-bypass rule we do not use it against IA. MPFA's official JSON API made a browser unnecessary there. A Playwright renderer with robots check/1–2s delay is only appropriate for future robots-allowed JS pages.
- **Manual baseline:** single-reviewer/agent-led desk review of 133 items, not double-labelled by GUM Compliance; expand the golden set with IA/AMCM items and a High-focused calibration set.
- **Prompt calibration still needed:** 1 false High (blog commentary), 2 over-ratings, 1 event false positive, 6 business-line tag mismatches; no missed High in the collected set.
- **Cross-source duplicates** are flagged (triple joint warning) but not merged in the UI.
- **Source coverage:** AMCM latest-5/category; MPFA still one primary listing set (other pages may exist); SFC guidelines/policy statements not separately watched; IA RSS-only.
- **Token/cost accounting** not yet instrumented; W0 token usage logging + Stage 1 shadow triage are the next steps in `docs/TOKEN_OPTIMIZATION_AND_WHATSAPP_DESIGN.md`. Full LLM runs used DeepSeek `deepseek-flash` (prompt v4 is a fixed cacheable prefix).
- **No scheduler/dispatch/auth** in the prototype; the ongoing plan distinguishes implemented prototype capability from production build items.
