# GUM Regulatory Update Monitor — Part 3 Prototype

An internal briefing desk that collects public announcements from four regulators (IA, MPFA, SFC, AMCM), turns them into plain-English, tagged, impact-rated action cards, and publishes a reviewable alert digest.

Built as the Part 3 deliverable for the GUM Junior AI Product Manager take-home assignment, following the workflow in *From 0 to an Engineering-Grade Project: Our Vibe Coding Method*: confirm the product slice → technical contract → page design → task breakdown → engineering foundation → task-by-task execution with gates → acceptance evidence → Git delivery.

**Live collection snapshot (no LLM key, heuristic mode):**

![Live digest](docs/evidence/screenshots/live-digest-viewport.png)

**Seeded E2E run (shows approved, rejected and needs-review states):**

![Digest with review states](docs/evidence/screenshots/digest-desktop.png)

More screenshots (archive, sources, detail, mobile, live run): [`docs/evidence/screenshots/`](docs/evidence/screenshots/).

---

## What it does

- **Collects live from all four regulators** via public endpoints: IA official RSS, MPFA circular listing + PDF text, SFC e-Distribution JSON API + detail, AMCM news JSON API. One source failing never stops the others.
- **Deduplicates and persists** every announcement with an immutable snapshot, content hash and source-run health record in SQLite. Re-running collection is idempotent.
- **Analyses each item** through a validated `AnalysisResult` contract: plain-English TL;DR, what changed, why it matters to GUM, recommended action, key dates, 1–3 verbatim evidence quotes, business-line tags (`MPF`, `ORSO`, `Insurance & Benefits`, `Macau`), impact (`High` / `Medium` / `Low`, or `Unrated — needs review`) with a short reason and confidence.
- **Prevents silent failure**: confidence below 0.60, missing evidence, or title-only evidence outside IA becomes `Unrated — needs review`; ignored items are stored with a reason and never enter the digest; unsupported quotes are dropped.
- **Produces the alert digest**: Digest page grouped by impact with filters and counts, card detail page with evidence + provenance + snapshot, searchable Archive (including ignored/rejected), Sources & runs page, and a downloadable Markdown digest (`/digest.md`).
- **Human review**: Approve / Reject / Reopen with note (rejection requires a note); append-only review history; rejected cards leave the digest and remain in the Archive.

---

## Quickstart

Requirements: Python 3.12+ (tested locally on 3.14), pip. Runs on Windows, macOS or Linux.

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows Git Bash
# source .venv/bin/activate          # macOS / Linux
pip install -r requirements-dev.txt
python -m playwright install chromium   # only needed for E2E

cp .env.example .env                  # optional: add LLM_API_KEY to enable LLM analysis

python -m app.cli collect --days 90 --limit 8   # live collection + analysis
python -m app.cli serve                         # http://127.0.0.1:8000
```

Open <http://127.0.0.1:8000>. Without an LLM key the app runs in deterministic **heuristic mode** and says so on the Digest and Sources pages. With an OpenAI-compatible key in `.env`:

```dotenv
LLM_API_KEY=...
LLM_BASE_URL=https://api.openai.com/v1   # or e.g. https://api.deepseek.com/v1
LLM_MODEL=gpt-4o-mini                    # or e.g. deepseek-chat
```

the same pipeline uses `LLMAnalyzer` (prompt v1, JSON schema validation, one repair retry, evidence check, heuristic fallback on failure).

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
| `LLM_API_KEY` | unset | Enables LLM analysis when set |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible endpoint |
| `LLM_MODEL` | `gpt-4o-mini` | Model name |
| `LLM_TIMEOUT_SECONDS` | `60` | Per-call timeout |
| `COLLECT_DAYS` | `90` | Default collection window (used by the web Run button) |
| `COLLECT_LIMIT` | `8` | Max items per source per run |

Never commit `.env`; only `.env.example` (names only) is tracked.

---

## How it works

```text
UI / Web (FastAPI routes + Jinja2 templates)
        ↓
Application services (collect, digest, archive, review, source health)
        ↓
Domain (entities, value objects, scoring/validation rules, hashing)
        ↑
Ports (SourceAdapter, Analyzer, AnnouncementRepository — Protocols)
        ↑
Infrastructure (IA/MPFA/SFC/AMCM adapters, LLM/heuristic analyzers, SQLite repositories, HTTP client)
```

Hard boundaries:

- Templates and routes never touch SQLite; they call application services.
- Source adapters only fetch and normalise; they never tag, rate or summarise.
- Domain rules (tags, impact coherence, word caps, confidence threshold, evidence rules) live in `app/domain/` and are reused by analyzers, services and tests.
- Infrastructure is replaceable behind Protocols; tests use fixtures and fakes, never live internet.

**Pipeline:** `CollectService.run()` → per-source `fetch(limit, days)` → normalise → `upsert_announcement` by `(source, external_id)` + content hash (unchanged items skipped) → analyse only new/changed/unanalysed items → append analysis version → record `SourceRun` (`ok` / `error`; collection summary `ok` / `partial` / `error`).

**Persistence (SQLite schema v1):** `announcements`, `analyses` (append-only versions), `reviews` (append-only events), `source_runs`, `meta.schema_version`; forward-only migration runner with fail-fast on newer schema.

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
| `python scripts/check.py` | **PASS** — format, lint, mypy, 116 tests, compileall |
| `python scripts/e2e.py` | **PASS** — 48 browser assertions (Chromium, desktop + mobile, seeded temp DB) |
| Live collection smoke | **4/4 sources healthy**, 25 announcements collected and analysed; re-run **0 new / 0 analysed**; web `/run` endpoint verified live |
| Visual review | Desktop 1280×900 and mobile 390×844 screenshots reviewed; defects fixed (logo mark, mobile metric gap, quote clipping, badge wrapping) |

Full evidence, code-inspection results, skill usage record and known limitations: [`docs/ACCEPTANCE.md`](docs/ACCEPTANCE.md).

### Current prototype limits (honest list)

- **LLM live call not verified in this environment** (no `LLM_API_KEY` provided). The LLM path is covered by fake-client unit tests; the live demo ran in heuristic mode, so Chinese AMCM items show `Unrated — needs review` until a key is configured.
- Prototype scope only: no email/Teams dispatch, scheduler, 4-hour SLA/escalation, authentication/RBAC, deployment, or the full ~20-page watch set.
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
  application/            ports, collect, digest, archive, review, source_health
  infrastructure/         sqlite db/repositories, http client, sources/, analyzers/
  web/                    routes.py, formatting.py, templates/, static/
tests/
  fixtures/               Real trimmed source snapshots + LLM response fixture
  unit/ integration/      Parser, analyzer, service and web tests (no network)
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
