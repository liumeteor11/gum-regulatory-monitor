# GUM Regulatory Update Monitor — Part 3 Prototype

An internal briefing desk that collects public announcements from four regulators (IA, MPFA, SFC, AMCM), turns them into plain-English, tagged, impact-rated action cards, and publishes a reviewable alert digest.

Built as the Part 3 deliverable for the GUM Junior AI Product Manager take-home assignment, following the workflow in *From 0 to an Engineering-Grade Project: Our Vibe Coding Method*: confirm the product slice → technical contract → page design → task breakdown → engineering foundation → task-by-task execution with gates → acceptance evidence → Git delivery.

**Live collection snapshot after real DeepSeek `deepseek-flash` re-analysis (25 live items):**

![Live digest](docs/evidence/screenshots/live-digest-llm-viewport.png)

**Seeded E2E run (shows approved, rejected and needs-review states):**

![Digest with review states](docs/evidence/screenshots/digest-desktop.png)

**LLM settings (live encrypted DeepSeek config, LLM mode active):**

![LLM settings](docs/evidence/screenshots/live-settings-desktop.png)

More screenshots (archive, sources, detail, mobile, live run, settings errors): [`docs/evidence/screenshots/`](docs/evidence/screenshots/).

---

## What it does

- **Collects live from all four regulators** via public endpoints: IA official RSS (+ web-search discovery fallback CLI), **MPFA official listing APIs/HTML for MPF/ORSO circulars, press releases, enforcement news and guidelines** (plus PDF text), SFC e-Distribution JSON API + detail, AMCM news JSON API. One source failing never stops the others.
- **Deduplicates and persists** every announcement with an immutable snapshot, content hash and source-run health record in SQLite. Re-running collection is idempotent.
- **Analyses each item** through a validated `AnalysisResult` contract: plain-English TL;DR, what changed, why it matters to GUM, recommended action, key dates, 1–3 verbatim evidence quotes, business-line tags (`MPF`, `ORSO`, `Insurance & Benefits`) and affected-regulator tags (`MPFA`, `IA`, `SFC`, `AMCM`) — no geography tags — impact (`High` / `Medium` / `Low`, or `Unrated — needs review`) with a short reason and confidence.
- **Prevents silent failure**: confidence below 0.60, missing evidence, or title-only evidence outside IA becomes `Unrated — needs review`; ignored items are stored with a reason and never enter the digest; unsupported quotes are dropped.
- **Produces the alert digest**: Digest page grouped by impact with filters and counts, card detail page with evidence + provenance + snapshot, searchable Archive (including ignored/rejected), Sources & runs page, and a downloadable Markdown digest (`/digest.md`).
- **Human review**: Approve / Reject / Reopen with note (rejection requires a note); append-only review history; rejected cards leave the digest and remain in the Archive.
- **Automatic background collection + in-app notifications**: when the web app is running (`serve`), an in-process scheduler runs collection automatically (weekdays 07:45–20:00 HKT every 15 min; otherwise every 60 min, configurable via env). Newly collected relevant items create persisted in-app notifications, shown in the **Notifications** inbox with an unread badge and a lightweight toast while the app is open. Ignored items stay in the Archive.
- **LLM settings in the app** (`/settings`): first-class presets for **ChatGPT / OpenAI** and **DeepSeek** plus any OpenAI-compatible endpoint. There is one **Test connection** action: if the test passes, the settings are **saved automatically (encrypted)**; if it fails, the reason (401/403/404/429/400/timeout/connection/validation) is shown and saved settings stay unchanged. API keys are encrypted at rest with Fernet and never rendered back; saved settings take precedence over `.env` and apply to the next collection run.
- **Full text + original PDFs saved** (schema v4, attachments from v3): full extracted announcement body is stored up to 200k chars (LLM prompt now receives up to 30k chars instead of 6k); source PDFs (MPFA circulars) are stored under `data/attachments/` with SHA-256/size metadata, deduped, and downloadable from the card detail page. IA remains headline-only (Cloudflare-blocked; no bypass).

---

## Quickstart

Requirements: Python 3.12+ (tested locally on 3.14), pip. Runs on Windows, macOS or Linux.

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows Git Bash
# source .venv/bin/activate          # macOS / Linux
pip install -r requirements-dev.txt
python -m playwright install chromium   # only needed for E2E

cp .env.example .env                  # optional; see Configuration below

python -m app.cli collect --days 90 --limit 8   # live collection + analysis
python -m app.cli serve                         # http://127.0.0.1:8000
```

**Scheduler:** development mode enables the in-process scheduler by default (`SCHEDULER_ENABLED=true`); it runs a collection shortly after startup and then on the configured cadence. Set `SCHEDULER_ENABLED=false` to disable, or `APP_ENV=test` (disabled by default in test mode). Scheduler status (cadence, last/next run, last result/error) is shown on the **Sources** page.

Open <http://127.0.0.1:8000> and go to **Settings** to configure an LLM:

1. Choose **ChatGPT / OpenAI** or **DeepSeek** (or Custom for another OpenAI-compatible endpoint).
2. Click **Test connection** — it sends one tiny chat completion.
   - **Success:** the settings are saved automatically (API key encrypted with Fernet and stored in SQLite); the next collection run uses them.
   - **Failure:** the reason is shown (authentication, model, quota, timeout, network or validation) and nothing is saved / existing settings are unchanged.

Without saved settings or an `.env` key the app runs in deterministic **heuristic mode** and says so on the Digest and Sources pages. `.env` remains a headless fallback:

```dotenv
LLM_API_KEY=...
LLM_BASE_URL=https://api.openai.com/v1   # or e.g. https://api.deepseek.com/v1
LLM_MODEL=gpt-4o-mini                    # or e.g. deepseek-flash
```

Saved settings override `.env`. The same pipeline uses `LLMAnalyzer` (prompt v4 with researched GUM business context, SFC/scope boundaries and regulator tags, JSON schema validation, one repair retry, evidence check, heuristic fallback on failure).

### Commands

| Command | Purpose |
|---|---|
| `python -m app.cli collect [--days 90] [--limit 8] [--source IA ...] [--reanalyze]` | Fetch, dedupe, analyse and store announcements; prints a per-source summary |
| `python -m app.cli digest [--days 30] [--out file.md]` | Print or write the Markdown alert digest |
| `python -m app.cli backtest --days 90 --labels docs/part4/golden_set_90d.json --out report.md` | Score stored analyses against a manual golden set and list misses/wrong items (no network/LLM) |
| `python -m app.cli discover --source IA --days 90 --out candidates.md` | Discovery-only web-search fallback via Google News RSS (verify links on official site; not full text) |
| `python -m app.cli serve [--host 127.0.0.1] [--port 8000]` | Run the local web app |
| `python scripts/check.py` | Quality gate: Ruff format → Ruff lint → mypy → pytest → compileall |
| `python scripts/e2e.py` | Playwright E2E flow against a seeded temp DB (no network needed) |

### Configuration (`.env`)

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | Environment label |
| `DATABASE_PATH` | `data/app.db` | SQLite file (gitignored) |
| `APP_SECRET_KEY` | unset | Fernet key used to encrypt the saved LLM API key; if unset, a key is generated at `SECRET_KEY_PATH` |
| `SECRET_KEY_PATH` | `data/.secret_key` | Gitignored local encryption key file (used when `APP_SECRET_KEY` is unset) |
| `LLM_API_KEY` | unset | Fallback LLM key when no settings are saved in the app |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | Fallback OpenAI-compatible endpoint |
| `LLM_MODEL` | `gpt-4o-mini` | Fallback model name |
| `LLM_TIMEOUT_SECONDS` | `60` | Per-call timeout for analysis |
| `COLLECT_DAYS` | `90` | Default collection window (used by the scheduler and Run button) |
| `COLLECT_LIMIT` | `8` | Max items per source per run |
| `SCHEDULER_ENABLED` | `true` in development; `false` when `APP_ENV=test` | Enable the in-process background scheduler |
| `SCHEDULER_INTERVAL_MINUTES` | `15` | Poll cadence Mon–Fri 07:45–20:00 HKT |
| `SCHEDULER_OFF_HOURS_INTERVAL_MINUTES` | `60` | Poll cadence outside business window/weekends |
| `SCHEDULER_RUN_ON_START` | `true` | Run one collection shortly after app startup |

Never commit `.env` or `data/.secret_key`; only `.env.example` (names only) is tracked. For production, set `APP_SECRET_KEY` from a secret manager — changing it makes previously saved API keys unreadable (the UI reports this and asks you to re-enter the key).

---

## How it works

```text
UI / Web (FastAPI routes + Jinja2 templates)
        ↓
Application services (collect, digest, archive, review, source health, LLM config)
        ↓
Domain (entities, value objects, scoring/validation rules, hashing)
        ↑
Ports (SourceAdapter, Analyzer, AnnouncementRepository, LLMConfigRepository, SecretCipher, connection tester)
        ↑
Infrastructure (IA/MPFA/SFC/AMCM adapters, LLM/heuristic analyzers, Fernet secret box, OpenAI-compatible tester, SQLite repositories, HTTP client)
```

Hard boundaries:

- Templates and routes never touch SQLite; they call application services.
- Source adapters only fetch and normalise; they never tag, rate or summarise.
- Domain rules (tags, impact coherence, word caps, confidence threshold, evidence rules) live in `app/domain/` and are reused by analyzers, services and tests.
- Infrastructure is replaceable behind Protocols; tests use fixtures and fakes, never live internet.

**Pipeline:** `CollectService.run()` → per-source `fetch(limit, days)` → normalise → `upsert_announcement` by `(source, external_id)` + content hash (unchanged items skipped) → analyse only new/changed/unanalysed items → append analysis version → record `SourceRun` (`ok` / `error`; collection summary `ok` / `partial` / `error`). The runtime analyzer resolves **saved encrypted settings → environment fallback → heuristic**; saving or removing settings invalidates the cached collection service so the next run picks up the change.

**Persistence (SQLite schema v4):** `announcements` (full extracted body up to 200k chars), `attachments` (saved source PDFs with SHA-256/size/source URL; files under gitignored `data/attachments/`), `analyses` (append-only versions; `regulators_json` added in v4 with source-based backfill), `reviews` (append-only events), `source_runs`, `llm_config` (single encrypted row), `meta.schema_version`; forward-only migration runner with fail-fast on newer schema. v1/v2/v3 databases migrate automatically to v4 on startup without data loss.

**LLM key protection:** API keys are encrypted with Fernet (AES-128-CBC + HMAC) using `APP_SECRET_KEY` or the auto-generated gitignored file `data/.secret_key`. The plaintext key is never sent to templates, written to logs, or returned by any endpoint; `Settings` shows only "Saved (encrypted)". A wrong/rotated encryption key is detected and reported so the user can re-enter the key.

For the full contract — state rules, source endpoints, prompt, edge cases, security — see [`docs/TECHNICAL_CONTRACT.md`](docs/TECHNICAL_CONTRACT.md).

---

## Data sources and caveats

| Source | Public endpoint used | Prototype coverage | Notes |
|---|---|---|---|
| **IA (HKIA)** | Official RSS `www.ia.org.hk/en/rss/rss_news_en.xml`; discovery-only `discover --source IA` | Press/news headlines; circulars/guidelines remain a coverage gap | Website/circular PDFs block plain HTTP and headless browser with Cloudflare (403/challenge); no bypass. Headline-only → `evidence_basis = title` allowed for IA. Use official email subscription/manual queue or discovery CLI for missing IA circulars |
| **MPFA** | Official listing APIs (`/api/feature/article/data`, `/api/feature/pressrelease/data`) + server-rendered pages | MPF/ORSO circulars (PDF text + attachment), press releases, enforcement news, guidelines latest changes | Legacy MPF-intermediaries page kept for stable identity; 19 MPFA items in the 3-month window after expansion; full PDF text + attachments saved |
| **SFC** | e-Distribution news + circular search APIs + detail content | Latest N news/circulars; detail fetched best-effort | Detail failure keeps search result title-only |
| **AMCM** | `home_news` JSON API (Chinese content) | Latest 5 items per category (API limit) | Chinese items require the LLM for plain-English summaries; in heuristic mode they become `Unrated — needs review` |

Only public data is used. No client data, PII or credentials are stored. Page content is treated as untrusted data in the prompt; scripts/styles are stripped; hosts are allowlisted; 403s are never retried or bypassed.

---

## Verification

| Evidence | Result |
|---|---|
| `python scripts/check.py` | **PASS** — format, lint, mypy, 202 tests, compileall |
| `python scripts/e2e.py` | **PASS** — 67 browser assertions (Chromium, desktop + mobile, seeded temp DB + local OpenAI-compatible mock: validation failure, real 401 failure without save, successful test auto-save, remove) |
| LLM settings | Encrypted save/keep/remove, single Test connection auto-save-on-success, failure leaves existing config unchanged, env precedence, schema v1→v3 migration, decrypt-error recovery, provider presets and error mapping covered by tests; real SDK path verified against local mock (success + 401) and **real DeepSeek `deepseek-flash`** |
| Real LLM live test (DeepSeek `deepseek-flash`, prompt v4) | Connection test **PASS**; **133/133 stored items latest analyses = `llm` / `deepseek-flash` / `analysis-v4`** (impacts Ignore 91, Low 30, Medium 9, High 3; 90-day digest High 3, Medium 9, Low 30, pending 42, ignored 91); AMCM Chinese items translated; MPFA full text **19,891 chars** + **228 KB PDF** saved/downloadable; regulator tags live (SFC/IA/AMCM/MPFA) |
| Prompt v4 + regulator tags | Researched GUM business profile in `SYSTEM_PROMPT` (services, clients, indices, Macau-staff clients), GUM not SFC-licensed scope rules, direct MPFA/IA circular guidance, low benchmark/joint-warning rules; tags = business lines + `MPFA`/`IA`/`SFC`/`AMCM` (geography tags removed); schema v4 `regulators_json` with source backfill; digest/detail tag chips show all 7 tags |
| Part 4 backtest (3 months, 133 items after MPFA expansion) | Manual golden set 42 relevant / 91 Ignore; **within this expanded dataset**: recall 97.6% (41/42), precision 97.6%, rating exact 90.5%, false High 1 (Chairman's Blog commentary), fallback 0, regulator tag exact 100%, business-line tag exact 85.4%; both manual High items (MPFA Full Portability press release + revised Guidelines/Code) caught High; 1 Low miss (AMCM individual penalty notice), 1 event FP, triple joint-warning duplicate. **IA circulars/guidelines remain a coverage gap (incl. 18 Dec cyber circular) — use `discover --source IA`/official email subscription; see [`docs/part4/SOURCE_COVERAGE_AUDIT.md`](docs/part4/SOURCE_COVERAGE_AUDIT.md)**. Report: [`docs/part4/PART4_BACKTEST_AND_ONGOING_PLAN.md`](docs/part4/PART4_BACKTEST_AND_ONGOING_PLAN.md) |
| Full text / PDF storage | MPFA PDF persisted to `data/attachments/` with SHA-256 (deduped, idempotent re-run), full text no longer truncated at 12k, prompt cap 30k; IA explicitly reports no full text/PDF (Cloudflare); attachment download route verified inline `application/pdf` |
| Live collection smoke | 30-day run **4/4 healthy**, 30 new analysed; 90-day backfill SFC 82 fetched/46 new, IA 16/8, AMCM 16/3; MPFA expansion fetched 19 / 18 new analysed; **133 cards total** (SFC 82, MPFA 19, IA 16, AMCM 16); web `/run` endpoint verified live |
| Visual review | Desktop 1280×900 and mobile 390×844 screenshots reviewed (including single-button Settings, live LLM digest/detail, saved PDF/full text section); defects fixed (logo mark, mobile metric gap, quote clipping, badge wrapping) |

Full evidence, code-inspection results, skill usage record and known limitations: [`docs/ACCEPTANCE.md`](docs/ACCEPTANCE.md).

### Current prototype limits (honest list)

- **Real LLM verified with DeepSeek `deepseek-flash` only** (connection test + 133-item live backtest dataset). The ChatGPT/OpenAI preset uses the same OpenAI-compatible SDK path and is covered by fake-client tests and the local mock, but no real OpenAI key was tested here. DeepSeek's available model names can change — the Settings page lists suggestions and accepts any model name.
- The live DeepSeek key is stored encrypted in the local `data/app.db` using the gitignored `data/.secret_key`; neither the key nor the key file is committed. To disable LLM mode, click **Remove saved settings** in `/settings` (or delete the local DB); the app falls back to heuristic mode.
- Part 4 backtest is a single-reviewer manual baseline (agent-led, not independently double-labelled by GUM Compliance). MPFA streams are expanded (19 items), but IA circulars/guidelines (e.g. 18 Dec 2026 cyber circular for licensed brokers), AMCM older-than-latest-5 and SFC guidelines/policy statements remain coverage limits; `discover --source IA` is a discovery-only fallback. See `docs/part4/SOURCE_COVERAGE_AUDIT.md`.
- Prototype scope only: no email/Teams/IM dispatch, external alerting/SLA reminders/escalation, authentication/RBAC, deployment, or the full ~20-page watch set. The in-process scheduler and in-app Notifications inbox are implemented; they run while the web app process is alive (not a separate highly-available worker). Token-optimization and IM integration are design-only in [`docs/TOKEN_OPTIMIZATION_AND_WHATSAPP_DESIGN.md`](docs/TOKEN_OPTIMIZATION_AND_WHATSAPP_DESIGN.md); **Telegram adaptation is explicitly in the future plan (not implemented)**.
- Review form has no authentication (labelled on the page).
- IA is headline-only and has no saved PDF/full text (Cloudflare blocks plain HTTP and headless browser; no bypass); MPFA now covers circulars/press/enforcement/guidelines but other pages may exist; SFC appendix PDFs are not fetched; AMCM is limited to the API's latest 5 per category and stores cleaned HTML text (no PDFs).
- Saved PDFs live locally under `data/attachments/` (gitignored), not in GitHub; production should move them to object storage with retention rules.
- Keyboard-only and screen-reader audits, Firefox/WebKit E2E and a hosted demo URL were not part of this pass.

---

## Project structure

```text
app/
  main.py                 FastAPI app factory, service wiring, error handlers
  config.py               Environment settings
  bootstrap.py            Dependency wiring shared by CLI and web
  cli.py                  collect | digest | serve
  domain/                 models, rules, text, hashing, time helpers
  application/            ports, collect, digest, archive, review, source_health, llm_config
  infrastructure/         sqlite db/repositories (schema v3), attachments store, secrets (Fernet), llm_tester, http client, sources/, analyzers/
  web/                    routes.py, formatting.py, templates/ (incl. settings.html), static/
tests/
  fixtures/               Real trimmed source snapshots + LLM response fixture
  unit/ integration/      Parser, analyzer, settings/encryption, service and web tests (no network)
scripts/                  check.py (quality gate), e2e.py (Playwright flow)
docs/                     Contract, page design, tasks, engineering setup, acceptance, evidence
  prd/                    PRD v0.5 (English + Chinese)
  flowcharts/             Part 2 flowcharts (PDF, PNG, notes)
data/                     SQLite file at runtime (gitignored)
```

---

## Documentation

| Document | What it covers |
|---|---|
| [`docs/TECHNICAL_CONTRACT.md`](docs/TECHNICAL_CONTRACT.md) | Architecture, domain rules, SQLite schema, source adapters, analysis contract, edge cases, security |
| [`docs/PAGE_DESIGN.md`](docs/PAGE_DESIGN.md) | "Regulatory Desk" visual direction, wireframes, components, states, accessibility |
| [`docs/TASKS.md`](docs/TASKS.md) | T0–T8 task breakdown + T9–T12 extensions (LLM settings, full text/PDF, prompt v4/regulator tags, Part 4 backtest) |
| [`docs/LLM_ANALYSIS_CHAIN.md`](docs/LLM_ANALYSIS_CHAIN.md) | LLM analysis chain review: provider resolution, full prompt v4, validation/fallback, live DeepSeek observations, storage policy, remaining gaps |
| [`docs/part4/PART4_BACKTEST_AND_ONGOING_PLAN.md`](docs/part4/PART4_BACKTEST_AND_ONGOING_PLAN.md) | Part 4 backtest method, staged 30-day → 60-day → 3-month results, caught/missed/wrong vs manual review, ongoing plan summary |
| [`docs/part4/ONGOING_RUNNING_PLAN.md`](docs/part4/ONGOING_RUNNING_PLAN.md) | Polling cadence, alert routing, monitoring, improvement loop, roles/runbook, prototype vs production gaps |
| [`docs/part4/SOURCE_COVERAGE_AUDIT.md`](docs/part4/SOURCE_COVERAGE_AUDIT.md) | Coverage audit: why 115 was partial, missed MPFA/IA items, MPFA expansion to 133 items, web-search discovery fallback and headless-browser policy |
| [`docs/ENGINEERING_SETUP.md`](docs/ENGINEERING_SETUP.md) | Toolchain, quality gate, testing layers, migrations, Git/GitHub workflow |
| [`docs/ACCEPTANCE.md`](docs/ACCEPTANCE.md) | Requirement traceability, command results, live smoke counts, code inspection, visual review, skills, limits |
| [`docs/prd/PRD_v0.5.md`](docs/prd/PRD_v0.5.md) | Full PRD (English); Chinese translation in [`PRD_v0.5_zh.md`](docs/prd/PRD_v0.5_zh.md) |
| [`docs/flowcharts/Part2_Flowcharts.pdf`](docs/flowcharts/Part2_Flowcharts.pdf) | Part 2 current vs proposed process flowcharts (+ PNGs and [`Part2_Flowchart_Notes.md`](docs/flowcharts/Part2_Flowchart_Notes.md)) |

---

*Prototype prepared for the GUM Department of Efficiency. Public regulatory sources only. AI output supports, never replaces, professional judgement.*
