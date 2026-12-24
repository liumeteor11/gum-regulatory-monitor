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

- **Collects live from all four regulators** via public endpoints: IA official RSS, MPFA circular listing + PDF text, SFC e-Distribution JSON API + detail, AMCM news JSON API. One source failing never stops the others.
- **Deduplicates and persists** every announcement with an immutable snapshot, content hash and source-run health record in SQLite. Re-running collection is idempotent.
- **Analyses each item** through a validated `AnalysisResult` contract: plain-English TL;DR, what changed, why it matters to GUM, recommended action, key dates, 1–3 verbatim evidence quotes, business-line tags (`MPF`, `ORSO`, `Insurance & Benefits`, `Macau`), impact (`High` / `Medium` / `Low`, or `Unrated — needs review`) with a short reason and confidence.
- **Prevents silent failure**: confidence below 0.60, missing evidence, or title-only evidence outside IA becomes `Unrated — needs review`; ignored items are stored with a reason and never enter the digest; unsupported quotes are dropped.
- **Produces the alert digest**: Digest page grouped by impact with filters and counts, card detail page with evidence + provenance + snapshot, searchable Archive (including ignored/rejected), Sources & runs page, and a downloadable Markdown digest (`/digest.md`).
- **Human review**: Approve / Reject / Reopen with note (rejection requires a note); append-only review history; rejected cards leave the digest and remain in the Archive.
- **LLM settings in the app** (`/settings`): first-class presets for **ChatGPT / OpenAI** and **DeepSeek** plus any OpenAI-compatible endpoint; **Test connection** sends a tiny chat completion and maps 401/403/404/429/timeout/network errors to clear messages; saved API keys are **encrypted at rest** with Fernet and never rendered back; saved settings take precedence over `.env` and apply to the next collection run.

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

Open <http://127.0.0.1:8000> and go to **Settings** to configure an LLM:

1. Choose **ChatGPT / OpenAI** or **DeepSeek** (or Custom for another OpenAI-compatible endpoint).
2. Click **Test connection** — it sends one tiny chat completion and reports authentication, model, quota, timeout or network errors.
3. Click **Save settings** — the key is encrypted with Fernet and stored in SQLite; the next collection run uses it.

Without saved settings or an `.env` key the app runs in deterministic **heuristic mode** and says so on the Digest and Sources pages. `.env` remains a headless fallback:

```dotenv
LLM_API_KEY=...
LLM_BASE_URL=https://api.openai.com/v1   # or e.g. https://api.deepseek.com/v1
LLM_MODEL=gpt-4o-mini                    # or e.g. deepseek-flash
```

Saved settings override `.env`. The same pipeline uses `LLMAnalyzer` (prompt v1, JSON schema validation, one repair retry, evidence check, heuristic fallback on failure).

### Commands

| Command | Purpose |
|---|---|
| `python -m app.cli collect [--days 90] [--limit 8] [--source IA ...] [--reanalyze]` | Fetch, dedupe, analyse and store announcements; prints a per-source summary |
| `python -m app.cli digest [--days 30] [--out file.md]` | Print or write the Markdown alert digest |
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
| `COLLECT_DAYS` | `90` | Default collection window (used by the web Run button) |
| `COLLECT_LIMIT` | `8` | Max items per source per run |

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

**Persistence (SQLite schema v2):** `announcements`, `analyses` (append-only versions), `reviews` (append-only events), `source_runs`, `llm_config` (single encrypted row), `meta.schema_version`; forward-only migration runner with fail-fast on newer schema. Version 1 databases migrate to v2 automatically on startup without data loss.

**LLM key protection:** API keys are encrypted with Fernet (AES-128-CBC + HMAC) using `APP_SECRET_KEY` or the auto-generated gitignored file `data/.secret_key`. The plaintext key is never sent to templates, written to logs, or returned by any endpoint; `Settings` shows only "Saved (encrypted)". A wrong/rotated encryption key is detected and reported so the user can re-enter the key.

For the full contract — state rules, source endpoints, prompt, edge cases, security — see [`docs/TECHNICAL_CONTRACT.md`](docs/TECHNICAL_CONTRACT.md).

---

## Data sources and caveats

| Source | Public endpoint used | Prototype coverage | Notes |
|---|---|---|---|
| **IA (HKIA)** | Official RSS `www.ia.org.hk/en/rss/rss_news_en.xml` | Press/news headlines | Website blocks plain HTTP with Cloudflare 403; no bypass. Headline-only → `evidence_basis = title` allowed for IA |
| **MPFA** | Circulars to MPF intermediaries page (HTML list + PDF) | One circular watch page; PDF text extracted (12k char cap) | Site resets connections intermittently; retries handle it. Only 1 item fell inside the 90-day window at run time |
| **SFC** | e-Distribution news + circular search APIs + detail content | Latest N news/circulars; detail fetched best-effort | Detail failure keeps search result title-only |
| **AMCM** | `home_news` JSON API (Chinese content) | Latest 5 items per category (API limit) | Chinese items require the LLM for plain-English summaries; in heuristic mode they become `Unrated — needs review` |

Only public data is used. No client data, PII or credentials are stored. Page content is treated as untrusted data in the prompt; scripts/styles are stripped; hosts are allowlisted; 403s are never retried or bypassed.

---

## Verification

| Evidence | Result |
|---|---|
| `python scripts/check.py` | **PASS** — format, lint, mypy, 169 tests, compileall |
| `python scripts/e2e.py` | **PASS** — 57 browser assertions (Chromium, desktop + mobile, seeded temp DB, includes Settings save/remove and no-key validation) |
| LLM settings | Encrypted save/keep/remove, env precedence, schema v1→v2 migration, decrypt-error recovery, provider presets and error mapping covered by unit/integration tests; real OpenAI SDK path verified against a local mock (success + HTTP 401) and against **real DeepSeek** (`deepseek-flash`) |
| Real LLM live test (DeepSeek `deepseek-flash`) | Connection test **PASS** (7.5 s); key saved encrypted (ciphertext check) and `/models` listed `deepseek-flash`, `deepseek-v4-pro`; full live re-analysis **4/4 sources, 25/25 items analysed with `deepseek-flash`** (`llm` method); AMCM Chinese items translated and correctly triaged (e.g. Bond Connect → Ignore); live digest now shows LLM summaries/ratings |
| Live collection smoke | **4/4 sources healthy**, 25 announcements collected and analysed; re-run **0 new / 0 analysed**; web `/run` endpoint verified live |
| Visual review | Desktop 1280×900 and mobile 390×844 screenshots reviewed (including Settings default/saved/error/live states and live LLM digest/detail); defects fixed (logo mark, mobile metric gap, quote clipping, badge wrapping) |

Full evidence, code-inspection results, skill usage record and known limitations: [`docs/ACCEPTANCE.md`](docs/ACCEPTANCE.md).

### Current prototype limits (honest list)

- **Real LLM verified with DeepSeek `deepseek-flash` only** (connection test + 25-item live re-analysis). The ChatGPT/OpenAI preset uses the same OpenAI-compatible SDK path and is covered by fake-client tests and the local mock, but no real OpenAI key was tested here. DeepSeek's available model names can change — the Settings page lists suggestions and accepts any model name.
- The live DeepSeek key is stored encrypted in the local `data/app.db` using the gitignored `data/.secret_key`; neither the key nor the key file is committed. To disable LLM mode, click **Remove saved settings** in `/settings` (or delete the local DB); the app falls back to heuristic mode.
- Prototype scope only: no email/Teams dispatch, scheduler, 4-hour SLA/escalation, authentication/RBAC, deployment, or the full ~20-page watch set. `/settings` is local-admin only (same no-auth prototype boundary).
- Review form has no authentication (labelled on the page).
- IA is headline-only; MPFA covers one watch page; AMCM is limited to the API's latest 5 per category.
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
  infrastructure/         sqlite db/repositories, secrets (Fernet), llm_tester, http client, sources/, analyzers/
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
| [`docs/TASKS.md`](docs/TASKS.md) | T0–T8 task breakdown with scope, dependencies, tests, manual checks and gate evidence |
| [`docs/ENGINEERING_SETUP.md`](docs/ENGINEERING_SETUP.md) | Toolchain, quality gate, testing layers, migrations, Git/GitHub workflow |
| [`docs/ACCEPTANCE.md`](docs/ACCEPTANCE.md) | Requirement traceability, command results, live smoke counts, code inspection, visual review, skills, limits |
| [`docs/prd/PRD_v0.5.md`](docs/prd/PRD_v0.5.md) | Full PRD (English); Chinese translation in [`PRD_v0.5_zh.md`](docs/prd/PRD_v0.5_zh.md) |
| [`docs/flowcharts/Part2_Flowcharts.pdf`](docs/flowcharts/Part2_Flowcharts.pdf) | Part 2 current vs proposed process flowcharts (+ PNGs and [`Part2_Flowchart_Notes.md`](docs/flowcharts/Part2_Flowchart_Notes.md)) |

---

*Prototype prepared for the GUM Department of Efficiency. Public regulatory sources only. AI output supports, never replaces, professional judgement.*
