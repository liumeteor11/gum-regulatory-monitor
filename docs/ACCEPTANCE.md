# Part 3 Prototype — Acceptance Evidence

| | |
|---|---|
| **Status** | T0–T14 complete locally (Part 3 + encrypted LLM settings + prompt v4/regulator tags + Part 4 backtest/ongoing plan + MPFA source expansion/web discovery + background scheduler/in-app notifications); real DeepSeek `deepseek-flash` live verification passed on 133 items |
| **Date** | 2026-12-25 (HKT) |
| **Repository** | `https://github.com/liumeteor11/gum-regulatory-monitor` (public) · tag `part3-prototype-v1` |
| **Scope** | PRD v0.5 vertical slice — Part 3 prototype + T9–T11 (LLM settings, full text/PDF, prompt v2/regulator tags) + T12 Part 4 backtest & ongoing plan + T13 expanded MPFA sources/web-search discovery + T14 background scheduler/in-app notifications (Technical Contract v0.6) |
| **Evidence owner** | AI execution under user-confirmed Technical Contract v0.1 + v0.2 addendum |

> Rule: only what was actually run or viewed is marked verified. Unverified items are listed in §7.

---

## 1. Part 3 requirement traceability

| Requirement | What was built | Evidence | Status |
|---|---|---|---|
| Collect announcements from at least 2 of 4 regulators | 4 adapters: IA official RSS, MPFA circular listing + PDF text, SFC e-Distribution JSON API + detail, AMCM news JSON API | Live smoke §3: 4/4 healthy, 25 items; fixture tests for every parser | **Verified live (4/4)** |
| Summarise each announcement in plain English | LLM prompt v4 (researched GUM business context) + schema validation + title-only/Unrated rules + heuristic fallback; fixed card sections TL;DR / What changed / Why it matters / Recommended action | Live DeepSeek `deepseek-flash` run on all 133 3-month items (prompt `analysis-v4`); Chinese AMCM items translated; title-only IA items state the limit; fake-client tests cover repair/fallback; expanded Part 4 recall 97.6% on the manual golden set | **Verified live (DeepSeek prompt v4)** |
| Tag affected business line + regulator (user update: drop geography tags) | `business_lines` (`MPF`, `ORSO`, `Insurance & Benefits`) + `regulators` (`MPFA`, `IA`, `SFC`, `AMCM`); display tags = lines + regulators; no `Macau`/geography tag; validator requires ≥1 regulator for relevant items; schema v4 `regulators_json` with source backfill | Unit tests (`test_domain_rules.py`), prompt scope/tag tests, migration backfill test, E2E/seed updates, live digest tag filters show all 7 tags; live tags include `MPF`+`MPFA`, `Insurance & Benefits`+`IA`, `SFC`, `AMCM`, and one cross-regulator item `IA`+`MPFA`+`SFC` | **Verified live + tests** |
| Rate impact High/Medium/Low with a short reason | Rubric in prompt; heuristic classifier; `confidence < 0.6` or missing evidence ⇒ `Unrated — needs review`; never auto-Low | Unit tests for caps, evidence, confidence, title-only rules; live digest + E2E cards | **Verified (heuristic live; LLM unit-tested)** |
| Produce an alert digest (email, Teams or simple page) | Digest page with impact groups, filters, counts, empty states; card detail; searchable archive; sources/runs; Markdown export `/digest.md` | Web tests + E2E + visual review; screenshots in `docs/evidence/screenshots/` | **Verified** |
| Human review / audit (PRD §5.6, lightweight prototype scope) | Approve / Reject / Reopen with note (reject requires note); append-only review history; ignored items excluded | Unit tests + web tests + E2E approve/reject/reopen flows | **Verified** |
| Idempotent collection, failure isolation, persistence | Unique `(source, external_id)`, content-hash skip, per-source error isolation, SQLite reopen test | Integration tests; live second run: 0 new / 0 analysed; run 1 first live: 25 new / 25 analysed | **Verified** |
| T9 — LLM settings UI, ChatGPT / DeepSeek presets, test connection, encrypted save, errors | `/settings` page, `LLMConfigService`, `FernetSecretBox`, `OpenAICompatibleTester`, schema v2 `llm_config`, env fallback, runtime analyzer resolution | Real OpenAI SDK vs local mock (success + 401), **real DeepSeek `deepseek-flash` connection test + 25/25 live items analysed via LLM**, settings screenshots, DB ciphertext check | **Verified live (DeepSeek `deepseek-flash`)** |
| T10 — Test-and-save UX, full text/PDF storage, LLM chain review | Single `Test connection` action auto-saves on success / leaves config unchanged on failure; schema v3 `attachments`; `AttachmentStore`; MPFA PDF + full text (200k cap, prompt 30k); detail download; safe fallback Unrated; `LLM_ANALYSIS_CHAIN.md` | 67 E2E assertions (local mock 401 + auto-save), live MPFA 19,891 chars + 228,185-byte PDF downloadable, final 28/28 `llm` analyses | **Verified live + tests** |
| T11 — GUM business research prompt v2 + regulator tags + Telegram deferred | Public GUM website research embedded in `SYSTEM_PROMPT` (services, clients, obligations, indices, Macau-staff clients); `Regulator` enum + `AnalysisResult.regulators`; geography removed from domain/UI; schema v4 migration/backfill; heuristic source regulator; filters/templates/seed/tests updated; design doc moves Telegram Bot to future W2 backlog | 67 E2E assertions, prompt content tests, legacy migration backfill test, live DB v3→v4 migration; live screenshots `live-digest-v2-*`, `live-detail-v2-*` | **Verified live + tests** |
| T12 — Part 4 backtest + ongoing plan | `app/application/backtest.py` + `python -m app.cli backtest`; manual golden sets for 30d/60d/90d; SFC zero-based pagination fix; ignored-item word-cap validation fix; prompt v4 scope/tag refinements; `PART4_BACKTEST_AND_ONGOING_PLAN.md` and `ONGOING_RUNNING_PLAN.md` | Initial 115-item pass: 96.4% recall / 100% precision / 0 false High; coverage audit found missed MPFA/IA items → T13 | **Verified + expanded in T13** |
| T13 — Source expansion + web-search discovery fallback | MPFA official listing APIs/HTML for MPF/ORSO circulars, press releases, enforcement news and guidelines latest changes (PDF text + attachments); SFC pagination; `python -m app.cli discover --source IA` (Google News RSS, discovery-only, rate-limited); HTTP allowlisted redirect support; duplicate HKT-date fix | **133 cards** (SFC 82, MPFA 19, IA 16, AMCM 16); 133/133 `llm` / `deepseek-flash` / `analysis-v4`; expanded 3m golden set 42 relevant/91 Ignore: **recall 97.6%, precision 97.6%, rating exact 90.5%, false High 1, fallback 0, 0 missed High (2 manual Highs both caught High)**; 191 tests, 67 E2E | **Verified live + tests; IA circulars still a gap** |
| T14 — Background scheduler + in-app notifications | FastAPI lifespan `CollectionScheduler` (weekday 07:45–20:00 HKT / 15 min; otherwise 60 min; env config; run-on-start; status on Sources); schema v5 `notifications` + repository/service; `CollectService` callback on new/updated relevant analyses; nav unread badge, `/notifications` inbox, mark-read/open/read-all, unread-count JSON, 20s JS polling + toast | 202 tests, 67 E2E; scheduler/notification service/pipeline/lifespan/routes/config tests; local DB v4→v5 migration (133 cards preserved); manual `/run` and scheduled runs share notifications | **Verified tests + local migration** |

---

## 2. Automated verification

Commands run from the repo root on Windows (Python 3.14.0 local; project targets `>=3.12`, CI uses 3.12):

| Command | Result |
|---|---|
| `python scripts/check.py` | **PASS** — format, Ruff lint, mypy (43 source files), **202** unit/integration/web tests, compileall |
| `python scripts/e2e.py` | **PASS** — **67** browser assertions; Chromium; seeded temp DB + local OpenAI-compatible mock; desktop 1280×900 + mobile 390×844; includes single Test connection: missing-key failure, real SDK 401 failure no-save, successful auto-save, remove; screenshots saved |
| Fresh-clone smoke (final T11 commit `c8af0d9`) | **PASS** — clean local clone of `c8af0d9` (42 files changed in T11 commit); `python scripts/check.py` passed **177 tests** (format, lint, mypy, compileall). |
| Fresh-clone smoke (final T12 commit `0ece6a2`) | **PASS** — clean local clone of `0ece6a2`; `python scripts/check.py` passed **183 tests** (format, lint, mypy, compileall). |
| Fresh-clone smoke (final T13 commit `3c02d92`) | **PASS** — clean local clone of `3c02d92`; `python scripts/check.py` passed **191 tests** (format, lint, mypy, compileall). |
| Fresh-clone smoke (final T14 commit `2299ff2`) | **PASS** — clean local clone of `2299ff2`; `python scripts/check.py` passed **202 tests** (format, lint, mypy, compileall). |
| GitHub remote delivery | **PASS** — public repo `https://github.com/liumeteor11/gum-regulatory-monitor`; `main` pushed through T11 commit `c8af0d9`; remote `main` and tag `part3-prototype-v1` both verified at `c8af0d9` via GitHub API; GitHub Actions CI run `51706577373` completed **success** on `c8af0d9` |
| `python -m ruff format .` / `ruff check .` | PASS (used before gates) |
| `git diff --check` | clean before commits |

Test inventory (202 passing):

- Domain & text: word caps, tag derivation, evidence normalisation, hashing, Unrated rules, title-only exceptions.
- Repository & migration: upsert/dedupe/update, latest analysis, append-only reviews, source runs, reopen persistence, newer-schema failure, **v1→v4 migration with data preservation + regulator backfill**, `llm_config` CRUD, attachment CRUD.
- Sources: fixture parsers for IA RSS, MPFA HTML (+ PDF failure path), SFC search/detail/partial failure, AMCM JSON; HTTP allowlist/retry/403/redirect/size/JSON tests.
- Analyzers: heuristic determinism and degraded Chinese mode; LLM valid/repair/fallback/timeout/evidence/confidence tests (fake client, no network).
- Services: collect pipeline idempotency/change detection/failure isolation/recovery; digest grouping/filters/Markdown; archive filters/pagination; review rules; source health.
- **LLM settings (T9/T10)**: Fernet roundtrip/key-file/env-key/invalid-key errors; provider presets/order; Base URL/provider/model validation; single Test connection success auto-saves encrypted settings, failure shows reason and does not save/overwrite existing config, save-failure branch, blank-key reuse, env fallback/precedence, corrupt-key recovery; runtime resolution saved > env > heuristic; connection tester success/empty choices and 401/403/404/429/400/timeout/connection/500 mapping without key leakage; key absent from HTML and DB plaintext.
- **Full text/PDF storage (T10)**: `AttachmentStore` path traversal safety/sha/dedupe/empty rejection; repository attachment CRUD + dedupe; pipeline saves full body >12k exactly + PDF attachment idempotently; web detail lists attachment/download (inline `application/pdf`), 404 for unknown/missing, IA explicit no-full-text message; MPFA adapter attaches PDF; v1→v4 migration; prompt cap 30k + `[truncated]`; LLM fallback forced provisional Unrated (including when heuristic would have Ignored).
- **Prompt v4 + regulator tags (T11/T12)**: GUM context includes researched profile (`900+ corporate clients`, MPF consolidation, group medical/life/disability, PowerUp/MVP, GUM MPF Performance Index), regulator list and explicit no-geography rule; v3/v4 scope rules (GUM not SFC-licensed, VASP/trading-only Ignore, public scam notice Ignore, direct MPFA/IA circular Medium, joint-warning Low); `geography` removed from schema; AMCM Chinese item tags `AMCM` (not `Macau`); tag derivation lines+regulators dedupes; missing regulator rejected; archive/digest/web tag filters use `AMCM`/`MPFA`/`IA`/`SFC`; legacy v1 analysis gets `MPFA` regulator after migration; E2E seed/UI updated.
- **Part 4 backtest (T12/T13)**: golden-set load/validation, TP/FP/FN/TN metrics, recall/precision/rating/False-High, tag exactness, missing/unlabelled coverage, duplicate-title detection (HKT date + short/non-Latin filtering), Markdown/JSON output; SFC pagination test (`pageNo=0` + multi-page); ignored-item long explanation accepted; prompt v4 content assertions.
- **Source expansion/discovery (T13)**: MPFA expanded stream test (official API payloads, MPF/ORSO circulars, press detail, enforcement dedupe, guidelines brief effective date/attachment); web-search discovery parsing/window filtering/markdown; HTTP allowlisted redirect following/depth/external-host blocking.
- **T14 notifications/scheduler**: notification service dedupe/read/ignored/mark-all; collection callback on create/update/ignore and no-callback compatibility; scheduler HKT cadence (weekday/off-hours/boundaries), run_once status/error, loop start/stop, FastAPI lifespan startup with fake service, config env defaults/overrides; notification routes/badge/unread-count/open/read/read-all/404; schema v5 migration and table presence.
- Web: digest/detail/archive/sources/run/review routes, empty states, XSS escaping, 422 validation, 404s.

---

## 3. Live regulator smoke (real network; 2026-12-25)

Live DB is local `data/app.db` (gitignored) — no regulator content is committed.

**Final live collection via CLI (after heuristic quote fix):**

```text
$ python -m app.cli collect --days 90 --limit 8 --reanalyze
Collection summary: 4/4 healthy · 0 new · 25 analysed (ok)
  IA    OK    fetched=8 new=0 updated=0 analysed=8 1.6s
  MPFA  OK    fetched=1 new=0 updated=0 analysed=1 1.5s
  SFC   OK    fetched=8 new=0 updated=0 analysed=8 3.2s
  AMCM  OK    fetched=8 new=0 updated=0 analysed=8 2.5s

$ python -m app.cli collect --days 90 --limit 8
Collection summary: 4/4 healthy · 0 new · 0 analysed (ok)
  IA    OK    fetched=8 new=0 updated=0 analysed=0 0.4s
  MPFA  OK    fetched=1 new=0 updated=0 analysed=0 1.2s
  SFC   OK    fetched=8 new=0 updated=0 analysed=0 2.0s
  AMCM  OK    fetched=8 new=0 updated=0 analysed=0 0.9s
```

**First live run earlier the same day:** 4/4 healthy, 25 new, 25 analysed (IA 8, MPFA 1, SFC 8, AMCM 8); second run 0 new / 0 analysed. This proves first-run collection and re-run idempotency.

**Stored state after final run:** 25 announcements, each with a latest analysis (IA 8, MPFA 1, SFC 8, AMCM 8). Latest shown impacts across all stored items: Ignore 11, Unrated 8, Low 4, High 2. Default 30-day digest: 1 High, 0 Medium, 3 Low, 8 Needs review, 12 pending review, 6 ignored in window.

**Web run endpoint exercised against live server:**

```text
$ curl -i -X POST http://127.0.0.1:8010/run
HTTP/1.1 303 See Other
location: /sources?flash=Collection+finished%3A+4%2F4+sources+healthy%2C+0+new+item%28s%29%2C+0+analysed.&flash_type=success
```

### 3.1 Real LLM live test — DeepSeek `deepseek-flash` (2026-12-25)

A real DeepSeek API key was configured through the same encrypted-save path used by `/settings` (plaintext checked and never displayed or committed). The live key is stored encrypted in local `data/app.db`; `data/.secret_key` and the DB are gitignored.

- **Available models:** `GET https://api.deepseek.com/models` → 200, IDs `['deepseek-flash', 'deepseek-v4-pro']`. The DeepSeek preset now defaults to `deepseek-flash` and also suggests `deepseek-v4-pro`, `deepseek-chat`, `deepseek-reasoner`.
- **Connection test via app service:** `ok=True` — `"Connection successful — deepseek-flash responded in 7461 ms."`
- **Encrypted save:** stored provider `deepseek`, model `deepseek-flash`, source `settings`; ciphertext does not contain the plaintext key; `key_error=None`; mode becomes `LLM analysis`.
- **Full live re-analysis through CLI** (`python -m app.cli collect --days 90 --limit 8 --reanalyze`, using saved DB config):
  ```text
  Collection summary: 4/4 healthy · 0 new · 25 analysed (ok)
    IA    OK    fetched=8 new=0 updated=0 analysed=8 27.1s
    MPFA  OK    fetched=1 new=0 updated=0 analysed=1 8.8s
    SFC   OK    fetched=8 new=0 updated=0 analysed=8 38.0s
    AMCM  OK    fetched=8 new=0 updated=0 analysed=8 33.9s
  ```
- **T10 backfill with full text + PDF** (`collect --days 90 --limit 8 --reanalyze`): MPFA item became **updated=1** with full extracted PDF text **19,891 chars** (previously truncated at 12,000) and original PDF **`cir-20261130-e.pdf` 228,185 bytes** saved under `data/attachments/`; full re-run summary 4/4 healthy, 0 new, 25 analysed. One SFC item (DA YUE restriction notice) hit a transient LLM validation failure after the repair retry and fell back to heuristic; a direct retry returned Ignore 0.9. Fallback was hardened to provisional `Unrated — needs review` (never a confident High/Low or silent Ignore), and `collect --source SFC --reanalyze` re-analysed all 8 SFC items (`1/1 healthy, 8 analysed`).
- **Final stored state after real LLM run:** 25 cards, latest analyses `{'llm': 25}`, models `{'deepseek-flash': 25}`; impacts `Ignore 15, Low 9, Medium 1` (0 Unrated; 10 relevant, 15 ignored); default 30-day digest: **Medium 1, Low 7, pending 8, ignored 10**; MPFA attachment downloadable (`GET /attachments/1` → 200, `application/pdf`, 228,185 bytes, `Content-Disposition: inline`).
- **Quality spot-checks:**
  - MPFA cybersecurity circular: full 19,891-char PDF read by the LLM; plain-English TL;DR, MPF tag, 3 verbatim quotes, board-oversight action, key dates; rating observed **Medium → Low → Medium** across runs at temperature 0.1 (same prompt/model). This variance is an honest Part 4 backtest finding — human review still matters.
  - AMCM Bond Connect “Southbound Trading” item (Chinese): title translated to English (`Bond Connect "Southbound Trading" Officially Extends to the Macau Bond Market`), TL;DR in English, correctly rated **Ignore** as bond-market infrastructure outside GUM's MPF/ORSO/insurance scope, with two verbatim Chinese quotes preserved as evidence.
  - IA title-only items: summaries explicitly state that only the headline is available; `evidence_basis = title`; no invented detail.
  - Failed-LLM fallback test: heuristic draft is forced to `Unrated — needs review` (`confidence ≤ 0.55`) with a review prompt; a heuristic Ignore is converted to Unrated rather than silently dropped.
- **Security:** the key appears only inside the local encrypted DB row; page HTML, logs and repository files do not contain it (tests assert key absence in responses; redacted output scripts never print it). The single **Test connection** action auto-saves only after a successful real call; failed tests show the reason and leave saved settings untouched. Remove the saved settings in `/settings` to return to heuristic mode.

### 3.2 T11 prompt v2 and regulator-tag live verification (2026-12-25)

- **Schema v3 → v4:** local `data/app.db` backed up to `.work/app.db.bak-before-v4` (outside repo), migrated to v4; all existing analyses backfilled `regulators_json` from `announcements.source` (AMCM 16→AMCM, IA 16→IA, MPFA 2→MPFA, SFC 23→SFC prior rows).
- **Network run caveat:** the next live CLI `collect --days 90 --limit 8 --reanalyze` hit transient TLS `UNEXPECTED_EOF` on IA/MPFA/AMCM and SFC news search; SFC was healthy and fetched **3 new items** (`1/4 healthy`, 3 analysed). No source bypass attempted.
- **Prompt v2 reanalysis of all stored cards:** using the saved encrypted DeepSeek `deepseek-flash` config, 25 stored cards still on prompt v1/heuristic were re-analysed directly from stored full text (no refetch); 3 newly fetched SFC cards were already prompt v2. Result: **28/28 latest analyses = `llm` / `deepseek-flash` / `analysis-v2`**, 0 failures.
- **Final stored state:** 28 announcements (IA 8, MPFA 1, SFC 11, AMCM 8); impacts **Ignore 23, Low 4, Medium 1, High 0, Unrated 0**; 5 relevant items in both 30-day and 90-day digests: **Medium 1 (MPFA), Low 4 (3 IA, 1 SFC), pending 5, ignored 13 in 30-day window** (23 ignored overall).
- **Regulator tags live:** regulator occurrences across latest analyses: SFC 12, IA 8, AMCM 8, MPFA 2; business-line occurrences: MPF 3, Insurance & Benefits 3, ORSO 1 (some cards carry multiple). Example: MPFA cybersecurity item → `MPF`, `MPFA`; IA joint scam warning → `MPF`, `Insurance & Benefits`, `IA`, `MPFA`, `SFC`; SFC pension speech → `MPF`, `ORSO`, `SFC`; AMCM Chinese items → `AMCM` only; no `Macau` or `Hong Kong` tag anywhere.
- **Quality spot-checks (prompt v2):**
  - MPFA cybersecurity circular: Medium 0.75, `MPF`+`MPFA`; `why_it_matters` names "GUM's own MPF intermediary compliance ... and the member data it handles ... trustee clients"; `analysis-v2` shown on detail.
  - IA title-only items: Low with explicit "title-only notice sets out no specific new rule" and named GUM service context.
  - SFC pension speech: Low, `MPF`/`ORSO`/`SFC`, mentions GUM's fund-menu advisory and investment communications.
  - AMCM Chinese items remain correctly out of GUM scope (bond/market infrastructure etc.) and are translated to English.
- **Real screenshots captured from live DB:** `live-digest-v2-desktop.png`, `live-digest-v2-full.png`, `live-detail-v2-desktop.png`, `live-detail-v2-full.png` (viewed; tag filters show all 7 chips, MPFA card shows `analysis-v2`, saved PDF + full text).
- **Prompt size:** system prompt grew from ~657 words / ~4.6k chars (v1) to ~1,118 words / ~8.1k chars (v2), roughly +880 tokens per item; this is a fixed prefix (cacheable) and is the input to the future token-optimization design.

### 3.3 Part 4 3-month dataset and backtest (2026-12-25)

- **Dataset after staged collection + MPFA expansion (T13):** **133 announcements** — SFC 82, **MPFA 19**, IA 16, AMCM 16; all in 2026-09-26 12:00 UTC → 2026-12-25 12:00 UTC. **133/133 latest analyses = `llm` / `deepseek-flash` / `analysis-v4`**, 0 fallback, 0 unanalysed. Impacts: Ignore 91, Low 30, Medium 9, High 3; 90-day digest 3 High / 9 Medium / 30 Low / 42 pending / 91 ignored; 30-day digest 1 High / 3 Medium / 16 Low / 20 pending / 38 ignored.
- **Latest 30-day run:** `collect --days 30 --limit 200` → **4/4 healthy, 30 new, 30 analysed** (SFC 28 fetched/25 new 187.3s, AMCM 13/5 46.8s, IA 6/0 12.1s, MPFA 1/0 1.4s). The SFC fix revealed the old `pageNo=1` calls had skipped the newest page.
- **MPFA expansion:** `collect --days 90 --limit 200 --source MPFA` → **19 fetched / 18 new analysed** (16 press releases, ORSO cyber circular, December 2026 guidelines latest changes) in 137.9s; one transient guidelines fallback was retried directly to High/llm. MPFA streams use official JSON APIs (`/api/feature/article/data`, `/api/feature/pressrelease/data`) + server-rendered pages; legacy MPF-intermediaries page kept for stable identity.
- **Previous 60 days collection:** SFC 82 fetched / 46 new analysed 217.3s; IA 16/8 36.2s; AMCM 16/3 47.5s; 10 older stored cards upgraded to prompt v4 (~30s).
- **Manual golden sets (expanded):** 58 labels (30d; 19 relevant), 75 labels (previous 60d; 23 relevant), 133 labels (3m; 42 relevant), each with rationale. Manual desk review by the analyst/agent in this session; not double-labelled by GUM Compliance (stated limitation).
- **Staged backtest results (prompt v4, expanded):**
  - Latest 30d: 58/58 matched, TP19 FP1 FN0 TN38 → **recall 100%, precision 95.0%, rating exact 19/19, false High 0, fallback 0**; one FP = 10 Dec eMPF workshop event; regulator tags 19/19, business-line tags 14/19.
  - Previous 60d: 75/75 matched, TP22 FP0 FN1 TN52 → recall 95.7%, precision 100%, rating 19/23 (82.6%), false High 1 (Chairman's Blog commentary on Full Portability), fallback 0; miss = AMCM individual insurance-intermediary fine (Low).
  - Full 3m: 133/133 matched, TP41 FP1 FN1 TN90 → **recall 97.6%, precision 97.6%, rating exact 90.5% (38/42; 38/41 among caught), false High 1, fallback 0**; regulator tags 41/41, business-line tags 35/41; triple duplicate (IA+MPFA+SFC joint scam warning). Both manual High items (MPFA Full Portability press release + revised Guidelines/Code) were caught High.
- **Prompt iteration evidence:** initial 48-item 30d pass: v2 baseline recall 92.3%, precision 85.7%, rating 69.2%, false High 1, fallback 1 → v3 recall 100%, precision 81.3% → v4 100% recall/precision/rating, false High 0. Reports and JSON metrics are under `docs/part4/`; full narrative is `docs/part4/PART4_BACKTEST_AND_ONGOING_PLAN.md` and `docs/part4/SOURCE_COVERAGE_AUDIT.md`.
- **IA remaining gap / web-search discovery:** IA circulars/guidelines (incl. 18 Dec 2026 cybersecurity-testing/incident-notification circular covering licensed brokers/agencies) remain outside the RSS-only adapter due Cloudflare 403/challenge; no bypass. `python -m app.cli discover --source IA --days 90` queries Google News RSS across five IA-specific searches (1.5s delay; discovery-only, verify links) as an operator fallback. Headless browser was tested on IA and blocked by Cloudflare; not used.

**Observed source caveats (honest limits):**

- IA pages return Cloudflare 403 to plain HTTP; only the official RSS is used, headline-only (`evidence_basis = title`); no full text/PDF can be saved for IA without a browser session. No bypass attempted.
- MPFA public site reset connections intermittently during research; the HttpClient retries transient failures. Only one circular fell inside the 90-day window at run time; the adapter parses the dated PDF list, extracts text from all pages (200,000-char safety cap; MPFA item 19,891 chars) and saves the original PDF.
- SFC detail calls are best-effort; search results are kept if detail fails. SFC body is stored as cleaned HTML text; appendix PDFs are not fetched in the prototype (sampled live `appendixDocList` was empty).
- AMCM API returns at most the latest 5 items per category (4 categories); the adapter collected 8 (2 categories × 5, limited to 8). Stored body is cleaned HTML text; no PDF attachment is exposed by this feed. Chinese items are translated when an LLM key is configured; without a key they show `Unrated — needs review`.

---

## 4. Code inspection evidence

| Check | Result |
|---|---|
| No FastAPI/Starlette/SQLite/httpx/openai/bs4/Jinja imports in `app/domain/**` or `app/application/**` | `grep` returned none |
| `app/web/**` does not import `infrastructure.db` or `infrastructure.repositories` | `grep` returned none |
| `app/infrastructure/sources/**` does not import analyzers or repositories | `grep` returned none |
| Only `app/infrastructure/analyzers/llm.py` and `app/infrastructure/llm_tester.py` import `openai` | two matches |
| Templates contain no inline `style=` attributes | `grep` returned none |
| No emoji in templates/CSS/docs | scan returned none |
| No secrets in tracked files (`.env` ignored; `.env.example` has names only) | verified at T8 gate |
| No client/PII data or private sources | all four adapters use public regulator endpoints; fixtures are public content snapshots |

---

## 5. Manual and visual verification

**Viewed screenshots (native vision) in `docs/evidence/screenshots/`:**

| File | What it shows |
|---|---|
| `digest-desktop.png` | E2E seeded digest: groups High/Medium/Needs review, counts, filters, cards |
| `detail-desktop.png` | E2E approved card: flash, review panel, review history, fixed sections, provenance |
| `archive-desktop.png` | E2E archive including ignored reason and rejected row |
| `sources-desktop.png` | E2E sources: 2 healthy, 1 error with message, 1 never run, runs table, rating legend |
| `digest-mobile.png`, `sources-mobile.png`, `archive-mobile.png` | 390×844 responsive states |
| `live-digest-desktop.png`, `live-detail-desktop.png`, `live-sources-desktop.png`, `live-archive-desktop.png`, `live-digest-mobile.png` | Real live collection output (25 items, heuristic mode, all 4 sources healthy) |
| `settings-desktop.png`, `settings-error-desktop.png`, `settings-mobile.png` | Settings page before a key: default heuristic state, provider switch to DeepSeek with auto-filled URL/model, missing-key validation error, 390 px layout |
| `settings-saved-desktop.png` | E2E saved state: encrypted DeepSeek config, LLM analysis mode, key absent from form, remove action |
| `live-settings-desktop.png`, `live-settings-mobile.png` | Live Settings page with real saved DeepSeek `deepseek-flash` config: single Test connection action, LLM analysis, encrypted key, no key shown; mobile layout |
| `live-detail-attachments-desktop.png` | Live MPFA card after T10: full extracted text 19,891 chars, **Saved original files** `cir-20261130-e.pdf` 222.8 KB with SHA-256 and inline download |
| `live-digest-llm-viewport.png`, `live-digest-llm-desktop.png`, `live-detail-llm-desktop.png` | Earlier live digest/detail after the 25-item prompt v1 LLM re-analysis (historical) |
| `live-digest-v2-desktop.png`, `live-digest-v2-full.png`, `live-detail-v2-desktop.png`, `live-detail-v2-full.png` | Historical live digest/detail after prompt v2 (28 cards) |
| `live-digest-v4-desktop.png`, `live-digest-v4-full.png`, `live-detail-v4-desktop.png`, `live-detail-v4-full.png` | Current live digest/detail after prompt v4 + MPFA expansion (133 stored cards; 30-day digest 20 relevant): 7 tag chips, regulator tags, `Prompt analysis-v4`, saved MPFA PDF + 19,891 chars |
| `notifications-desktop.png`, `notifications-full.png`, `notifications-mobile.png` | T14 in-app Notifications inbox with unread badge/cards and Mark all as read; mobile no horizontal overflow (visual check) |
| `sources-scheduler-desktop.png` | T14 Sources page scheduler panel: Enabled, cadence, last/next run, result/error + source cards and runs |

**Defects found in visual review and fixed:**

1. Initial logo mark read as letters/menu; replaced with a document mark in `base.html` and `favicon.svg`.
2. Mobile metric strip left an empty grey cell for the 5th metric; last odd metric now spans the row.
3. Heuristic evidence quotes were cut mid-word; quote clipping now cuts at a word boundary (stored live items were re-analysed).
4. Impact/status badges wrapped awkwardly in tables; added `white-space: nowrap`.
5. Removed inline template spacing styles in favour of CSS classes.

**Manual checks performed:**

- Browser walkthrough of digest → detail → approve with note → reload → reject without note (422 error) → reject with note → archive search → sources → mobile viewport.
- Settings walkthrough: provider select auto-fills DeepSeek Base URL/model/hint; saving without a key shows the branded 422 error; save with a key succeeds with key absent from HTML; remove restores heuristic mode; mobile Settings has no horizontal overflow.
- E2E asserts no horizontal overflow at 390 px on digest, sources, archive and settings.
- No external asset requests from pages (system fonts, local CSS/JS/SVG only); outbound traffic only on explicit Test connection.

### LLM settings (T9) real-SDK probe

Because no real provider key was available, the default `OpenAICompatibleTester` (real `openai` SDK, not a fake) was exercised against a local OpenAI-compatible HTTP mock on 127.0.0.1:

- Success case: HTTP 200 chat completion → `ok=True`, `"Connection successful — mock-model responded in 9839 ms."`
- Auth failure: HTTP 401 → `ok=False`, `"Authentication failed for the custom endpoint (HTTP 401): the API key was rejected. Check that the key is valid and active."`

Encryption check (integration test): persisted `api_key_encrypted` differs from the plaintext and does not contain it; `FernetSecretBox` decrypts it back; page HTML and response bodies never contain the submitted key; `data/.secret_key` and `.env` are gitignored/tracked-file scans confirm no secrets.

**Not manually verified:** a real ChatGPT/OpenAI network call with a live OpenAI key (DeepSeek was verified live; OpenAI preset shares the SDK path and is covered by fakes + local mock), full keyboard-only walkthrough, screen-reader pass, Firefox/WebKit rendering, print stylesheet. See §7.

---

## 6. Skill usage record

| Skill | Why used | Scope affected | Validation |
|---|---|---|---|
| `design:design` (v0.8.0) | Establish the "Regulatory Desk" visual direction, tokens, type system, page wireframes, accessibility baseline; avoid generic template styling and emoji icons | `PAGE_DESIGN.md`, `tokens.css`, `app.css`, all templates, SVG favicon/logo | Playwright screenshots viewed via vision across 4 pages × 2 viewports; E2E visual/flow assertions; `grep` confirmed no emoji and no external assets |
| `browser-use:control-browser` | Read the reference article (direct HTTPS from this network was blocked) and earlier in the session confirm regulator source access | Technical Contract / Tasks / Engineering Setup methodology; source adapter strategy | Article full text saved to `.work/vibe_article.txt` for reference; resulting workflow gate applied; browser automation not used as a runtime dependency of the prototype |

Skills provided method and visual direction; the project's own `scripts/check.py`, `scripts/e2e.py`, and screenshot review remain the acceptance authority.

---

## 7. Known limitations and unverified items

| Item | Status / reason | Impact |
|---|---|---|
| Live LLM — provider coverage | **DeepSeek `deepseek-flash` verified live** (connection test + 25/25 items re-analysed). No real OpenAI/ChatGPT key was tested; that preset uses the same OpenAI-compatible SDK path and is covered by unit tests + local mock | ChatGPT preset unverified against the real OpenAI service; DeepSeek model names can vary by account (UI accepts any model name) |
| Part 4 manual baseline | Single-reviewer/agent-led desk review of all 133 items, not independently double-labelled by GUM Compliance; 2 manual Highs occurred after MPFA expansion (both caught High), but this is still a small High sample | Treat as an initial golden set; reviewer overrides should extend it; run a larger High-focused calibration set before production go-live |
| Part 4 source coverage | MPFA expanded to 19 items (official APIs + pages); dataset 133 (SFC 82, MPFA 19, IA 16, AMCM 16). IA circulars/guidelines (incl. 18 Dec cyber circular for licensed brokers) remain outside RSS-only adapter; AMCM older-than-latest-5 and SFC guidelines not watched | Expanded 97.6% recall is still conditional on source coverage; use `discover --source IA`/IA official email subscription/manual queue and expand sources before go-live — see `docs/part4/SOURCE_COVERAGE_AUDIT.md` |
| Cross-source duplicates / tag precision | IA and SFC copies of the same joint scam warning are stored as two cards; business-line tags are conservative (extra ORSO on some 30-day cards) | Add canonical duplicate linking and tighten ORSO tagging in the next calibration |
| LLM rating variance / transient failures | MPFA cybersecurity circular rated **Medium → Low → Medium** across runs at temperature 0.1 (same prompt/model); one SFC item transiently failed LLM validation and was re-run successfully (Ignore 0.9) | Human review/Part 4 calibration still required; stored analyses are versioned; LLM failures now force provisional `Unrated — needs review` (never confident High/Low or silent Ignore) |
| Full-text/PDF source coverage | MPFA PDFs saved with full text; SFC body stored as cleaned HTML text (appendix PDFs not fetched); AMCM body stored, no PDFs in feed; IA has neither full text nor PDF (Cloudflare) | Key items have body + PDF where the source exposes them; IA/SFC appendix gaps documented; production could add SFC appendix fetch, IA browser session/email parsing, OCR for scanned PDFs |
| Attachments storage | Local `data/attachments/` (gitignored) + SQLite metadata; SHA-256, size, path traversal-safe; not committed to Git | For production use object storage + retention/immutability; PDFs are local demo evidence only |
| LLM settings access control | `/settings` has no login in the prototype (consistent with the no-auth review form) | Local demo only; production should put settings behind admin auth/RBAC and keep `APP_SECRET_KEY` in a secret manager |
| Live DeepSeek key storage | Stored encrypted in local `data/app.db` (gitignored) with generated `data/.secret_key` (gitignored); not committed; remove via `/settings` | Rotate the key if it was shared in chat or after evaluation; keep the encryption key out of backups/logs |
| IA full text | Cloudflare blocks plain HTTP; only official RSS headlines are used | Summaries/evidence are title-only; `evidence_basis=title` shown on the card |
| MPFA coverage | One watch page (circulars to MPF intermediaries) in the prototype, not the full ~20-page set | Sparse recent volume (1 item in 90 days at run time); no ORSO-specific page yet |
| AMCM coverage | API returns latest 5 items per category; Chinese content | Backtest coverage limited; no full archive paging |
| SFC relevance noise | Heuristic keyword mode ignores financial-news items that a human might consider Low | With an LLM key the relevance rubric applies; otherwise review Archive for ignored SFC items |
| Dispatch and SLA | **In-process scheduler + in-app Notifications inbox/badge/toast implemented**; no email/Teams/IM send, external 4-hour SLA timers, escalation ladder or two-state fan-out; Token optimization + IM design are design-only in `docs/TOKEN_OPTIMIZATION_AND_WHATSAPP_DESIGN.md`; **Telegram Bot adaptation is explicitly future plan (W2 backlog), not implemented** | Out of Part 3 scope; scheduler is per-process (not separate HA worker); Telegram deferred per user instruction |
| Authentication / RBAC | Prototype review form has no login (labelled on page) | Local demo only; production v1 requirement |
| Keyboard-only / screen-reader audit | Not performed beyond semantic HTML, focus styles and labels | Stated as unverified; recommend before production |
| Cross-browser | E2E ran Chromium only | Firefox/WebKit not verified |
| Deployment | Local uvicorn only | No hosted demo URL; GitHub repo is the delivery |
| Live-source flakiness | MPFA/SFC reset connections intermittently; retries handle most; latest run 4/4 healthy | Re-run collection if a source reports Error |
| Test coverage metric | No coverage threshold enforced (per Engineering Setup) | Coverage percentage not claimed; test scope lists what is covered |

---

## 8. Definition of Done checklist (G6)

- [x] App installs and starts offline with no LLM key (heuristic mode banner shown).
- [x] LLM mode is implemented and unit-tested with fake client; live key needed for live verification.
- [x] All 4 adapters implemented; live run 4/4 healthy; failure isolation and zero-item error tested.
- [x] Digest, detail, archive, sources and Markdown export demonstrate the five Part 3 bullets.
- [x] Approve/Reject/Reopen persists with append-only audit; ignored stored/searchable, excluded from digest.
- [x] `python scripts/check.py` and `python scripts/e2e.py` pass on the delivered tree (**202 tests, 67 E2E assertions**).
- [x] Fresh clone + clean venv install + `check.py` passes (baseline commit `762cdb5`; re-run for T9 delivery).
- [x] Evidence screenshots reviewed; defects fixed; no secrets/DB/venv tracked.
- [x] T9: `/settings` supports ChatGPT/OpenAI + DeepSeek presets, test connection, encrypted save, clear errors, env fallback and removal; key plaintext never rendered/logged; v1→v2 migration preserves data.
- [x] T9 real LLM: DeepSeek `deepseek-flash` connection test passed; 25/25 live items re-analysed with `llm` (`deepseek-flash`); live digest/detail/settings screenshots reviewed.
- [x] T10: single Test connection auto-saves on success and shows failure reason without changing saved settings; full text (19,891 chars) + PDF (228,185 bytes) saved for MPFA and downloadable from detail; prompt cap 30k; safe Unrated fallback; `docs/LLM_ANALYSIS_CHAIN.md` written.
- [x] T11: prompt v2 with researched GUM business context; regulator tags (`MPFA`, `IA`, `SFC`, `AMCM`) replace geography/Macau tags; schema v4 migration/backfill; heuristic source regulator; filters/templates/tests/E2E updated; Telegram Bot adaptation moved to future plan in the design doc.
- [x] T12: staged Part 4 backtest (latest 30d → previous 60d → 3m) with manual golden sets, backtest CLI, SFC pagination/ignored-validation fixes, prompt v4 scope refinements and ongoing plan.
- [x] T13: MPFA source expansion (official APIs/pages for circulars, press releases, enforcement, guidelines) + web-search discovery CLI (`discover --source IA`); 133-item expanded dataset, 133/133 `llm`/`deepseek-flash`/`analysis-v4`; expanded 3m recall 97.6%, precision 97.6%, rating exact 90.5%, false High 1, fallback 0, both manual Highs caught High.
- [x] T14: background scheduler (15 min weekday 07:45–20:00 HKT / 60 min off-hours, run-on-start, env config, Sources status) starts in FastAPI lifespan; new/updated relevant analyses create persisted in-app notifications (deduped, read/unread, nav badge, `/notifications` inbox, unread-count JSON, 20s toast polling); manual `/run` shares the callback; schema v5 migration on local DB.
- [x] Remote GitHub `main` and tag `part3-prototype-v1` verified at T11 commit `c8af0d9`; CI run `51706577373` success; public repo at `https://github.com/liumeteor11/gum-regulatory-monitor`.
- [ ] T12/Part 4 commit pushed to GitHub and CI re-verified (local commit prepared; GitHub token file was removed after T11, so a fresh token is needed to push).
- [x] Known limitations stated plainly above.
