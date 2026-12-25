# Part 3 Prototype — Engineering Setup

| | |
|---|---|
| **Status** | Proposed for confirmation |
| **Version** | 0.1 |
| **Date** | 2026-12-25 |
| **Reference** | Article stage 5 "建立工程基础" + stage 9–11 (evidence, Git delivery, project knowledge) |

This document fixes how the prototype is built, checked and delivered so that "it works" has one repeatable meaning.

---

## 1. Toolchain and fixed versions

| Layer | Choice | Why |
|---|---|---|
| Language | Python `>=3.12` (local 3.14; CI 3.12) | Data collection/scraping and LLM SDKs are fastest here; no Node build step |
| Web | FastAPI + Uvicorn + Jinja2 | Server-rendered pages, small surface, easy tests |
| Validation | Pydantic v2 | One schema shared by LLM output, domain, and API boundaries |
| Storage | SQLite via stdlib `sqlite3` | Zero-ops persistence; inspectable; survives restart |
| HTTP / parsing | `httpx`, BeautifulSoup + lxml, `pypdf` | Timeouts/retries, robust HTML/PDF extraction |
| LLM | `openai` SDK (OpenAI-compatible) | Works with ChatGPT/OpenAI, DeepSeek and custom `/v1` endpoints; optional |
| Secrets | `cryptography` (Fernet: AES-128-CBC + HMAC) | Encrypts saved LLM API keys at rest |
| Tests | pytest, FastAPI TestClient, Playwright (Chromium) | Unit, integration, web, E2E |
| Quality | Ruff (format + lint), mypy | Fast, single config in `pyproject.toml` |
| Packaging | `requirements.txt` + `requirements-dev.txt` (exact `==` pins) | No `uv` dependency; reproducible installs |

**Dependency policy:** all runtime and dev dependencies pinned to exact versions in `requirements*.txt`; versions are generated from the environment used for the passing build. No unpinned installs in CI. New dependency requires a task-level reason in the delivery card.

**Environment variables (`.env.example`, never committed values):**

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | `development` / `test` / `production` |
| `DATABASE_PATH` | `data/app.db` | SQLite file path |
| `APP_SECRET_KEY` | unset | Fernet key for encrypting saved LLM API keys; if unset a key file is generated at `SECRET_KEY_PATH` |
| `SECRET_KEY_PATH` | `data/.secret_key` | Gitignored local Fernet key file (auto-created, `0600` where supported) |
| `ATTACHMENTS_DIR` | `data/attachments` | Gitignored local store for original PDFs/attachments (SHA-256 filenames, traversal-safe) |
| `LLM_API_KEY` | unset | Fallback LLM key when no settings are saved in `/settings` |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | Fallback OpenAI-compatible endpoint |
| `LLM_MODEL` | `gpt-4o-mini` | Fallback model name (e.g. `deepseek-flash`) |
| `LLM_TIMEOUT_SECONDS` | `60` | Per-call timeout for analysis |
| `COLLECT_DAYS` | `90` | Default collection window |
| `COLLECT_LIMIT` | `8` | Max items per source per run |
| `SCHEDULER_ENABLED` | `true` (dev); `false` in `APP_ENV=test` | In-process background collection scheduler in the web app |
| `SCHEDULER_INTERVAL_MINUTES` | `15` | Weekday 07:45–20:00 HKT cadence |
| `SCHEDULER_OFF_HOURS_INTERVAL_MINUTES` | `60` | Off-hours/weekend cadence |
| `SCHEDULER_RUN_ON_START` | `true` | Run a collection shortly after app startup |

Saved settings from `/settings` take precedence over the `LLM_*` environment fallback. Never commit `.env` or `data/.secret_key`.

---

## 2. Local setup and commands

```bash
# from Part3_Prototype/
python -m venv .venv
# Windows Git Bash:
source .venv/Scripts/activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m playwright install chromium   # only needed for E2E

cp .env.example .env                     # optional; LLM keys can also be saved encrypted at /settings

python -m app.cli collect --days 90 --limit 8   # collect + analyse + persist
python -m app.cli digest --days 30               # print Markdown digest
python -m app.cli serve                          # http://127.0.0.1:8000

python scripts/check.py                          # unified quality gate
python scripts/e2e.py                            # browser flow + screenshots
```

Windows notes: use `python` (not `python3`); `scripts/check.py` calls `sys.executable` so it works inside the venv; `scripts/e2e.py` terminates the Uvicorn child process on Windows and reuses a free port.

---

## 3. Directory and module boundaries

```
Part3_Prototype/
  app/
    main.py              create_app(), routes wiring, error handlers
    config.py            Settings from env (single source)
    bootstrap.py         dependency wiring: repository, adapters, analyzer resolution, LLM config service
    cli.py               collect | digest | serve
    domain/              models.py, rules.py — no framework/IO imports
    application/         ports.py, collect.py, digest.py, archive.py, review.py, source_health.py, llm_config.py
    infrastructure/
      db.py              connection, schema v5, ordered migrations
      repositories.py    SQLite repository implementations
      secrets.py         FernetSecretBox (encrypt/decrypt saved API keys)
      attachments.py     AttachmentStore (local PDF/full-file store, traversal-safe)
      llm_tester.py      OpenAI-compatible connection test + error mapping
      http.py            allowlist, UA, timeout, retry/backoff, size guard
      sources/           base.py, ia.py, mpfa.py, sfc.py, amcm.py
      analyzers/         prompts.py, heuristic.py, llm.py
    web/
      routes.py          HTML + form handlers; calls application services
      templates/         base + pages + partials (incl. settings.html)
      static/            tokens.css, app.css, app.js
  tests/
    fixtures/            real trimmed source snapshots + fake LLM payloads
    unit/ integration/ e2e/
  scripts/               check.py, e2e.py
  docs/                  contract, page design, tasks, this file, acceptance, evidence
  data/                  app.db (gitignored), .gitkeep
```

**Boundary checks (manual code review, listed in `ACCEPTANCE.md`):**

- `app/domain/**` imports no FastAPI, sqlite3, httpx, openai, BeautifulSoup, Jinja2.
- `app/web/**` never imports `infrastructure.db/repositories`; routes call services/ports.
- `app/infrastructure/sources/**` never imports analyzers or repositories.
- Only `app/infrastructure/analyzers/llm.py` and `app/infrastructure/llm_tester.py` import `openai`.
- API key plaintext never crosses into templates or logs; only `LLMConfigService`/`SecretCipher` handle it inside the application/infrastructure boundary.

---

## 4. Unified quality gate

`python scripts/check.py` runs, in order, and stops at the first failure:

1. `ruff format --check .`
2. `ruff check .`
3. `mypy app`
4. `pytest -q` (unit + integration + web; no network)
5. `python -m compileall -q app` (production-build proxy: every module compiles and imports cleanly)

Additional checks before every commit:

```bash
git diff --check
python scripts/e2e.py     # required before T7/T8 gates, not on every inner-loop edit
```

**Meaning of "green":** the exact command above exits 0 on the current tree. No oral "should work". If a step is not configured or skipped, the delivery card says so and it is listed as unverified in `ACCEPTANCE.md`.

**Ruff config (`pyproject.toml`):** `line-length = 100`, `target-version = "py312"`, select `E,F,I,B,UP`; exclude `.venv`, `data`, `docs/evidence`.
**mypy config:** `python_version = "3.12"`, `warn_unused_ignores`, `no_implicit_optional`; third-party libs without stubs use targeted `ignore_missing_imports` overrides only.
**pytest config:** `testpaths = ["tests"]`, markers `e2e`; E2E excluded from default run via `-m "not e2e"` in `check.py`.

**CI (optional, recommended):** `.github/workflows/ci.yml` on push/PR to `main`: Python 3.12 → `pip install -r requirements.txt -r requirements-dev.txt` → `python scripts/check.py`. Playwright E2E stays local/documented (browser install + time), or is added later as a separate job if the repo is public and CI minutes allow.

---

## 5. Error handling and recovery standards

- **Source failures:** typed `SourceError`; per-source isolation; retries only for transient errors; never retry 403; always persist `SourceRun` (including errors); Sources page is the single pane of glass.
- **Analyzer failures:** schema/evidence validation errors are data, not crashes; one LLM retry; heuristic fallback with `analysis_method=heuristic_fallback`; card is marked needs review.
- **Persistence failures:** transaction per item; DB errors bubble as 500 with branded error page; no partial analysis rows; schema version mismatch fails fast with a clear message.
- **Web errors:** 404/500 templates; no stack traces or secrets in responses; POST-redirect-GET everywhere; rejection note validated server-side.
- **Empty/edge states:** every list page has an explicit empty state with a next action; ignored items never silently vanish; missing dates say "Date not stated".

---

## 6. Data versioning and migrations

- `meta.schema_version` starts at `1`; `apply_migrations(conn)` applies ordered migrations in a transaction. Current schema version is **5**.
- Migration 2 adds `llm_config` (single-row encrypted LLM settings); migration 3 adds `attachments` (full PDF/file evidence with SHA-256, size, source URL, storage path); migration 4 adds `analyses.regulators_json` and backfills existing analyses with their source regulator; migration 5 adds `notifications` for in-app new-content alerts (deduped by `announcement_id` + `analysis_id`). A v1 database migrates automatically through v2→v3→v4→v5 on startup; the migration test builds a real v1 database with an announcement + analysis and proves the rows survive, the new tables exist and regulator tags are backfilled (article failure mode 17.4).
- No destructive migration, no automatic DB reset in any environment. If the file's version is newer than the code supports: fail fast with instructions.
- Old fixtures remain readable via the migration test; future schema changes must add a migration + a vN → vN+1 data-preservation test.
- Backups for demo: SQLite file can be copied; `data/*.db`, `data/.secret_key` and `.env` are gitignored and never committed.

---

## 7. Testing standards

| Layer | Location | Scope | Network? |
|---|---|---|---|
| Unit | `tests/unit` | Domain rules, validators, hashing, heuristic analyzer, parsers on fixtures, digest builder | No |
| Integration | `tests/integration` | SQLite repository, migration/reopen, pipeline with fake adapters/analyzers, FastAPI routes | No |
| E2E | `tests/e2e` + `scripts/e2e.py` | Chromium: digest → detail → approve → reload → archive → sources | Local server only |
| Live smoke | Manual/CLI | Real regulator endpoints and optional real LLM | Yes; never in automated gate |

- Fixtures: real trimmed snapshots saved under `tests/fixtures/sources/` (one per source), plus fake LLM JSON responses; no live calls in tests.
- Every bug fix adds a regression test that fails before the fix.
- Coverage threshold is not enforced; the delivery card lists what is covered and what remains unverified (article stage 9 honesty rule).

---

## 8. Git and GitHub workflow

**Branching:** `main` is always runnable. Each task is done on `task/T0-foundation`, `task/T1-domain`, … and merged back after the gate (fast-forward or merge commit; no force-push). If PR-based review is available, open a PR per task and merge after `check.py` is green; if solo/auth-limited, merge locally and record commit SHA in the delivery card.

**Commit convention:** Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`, `refactor:`), imperative, scoped when useful (`feat(sources): add SFC adapter`). One task per commit group; never commit `.env`, DBs, venv, caches, or screenshots not meant as evidence.

**Pre-commit checklist:**

- [ ] Current task diff only; no unrelated refactor; user work preserved.
- [ ] `python scripts/check.py` green; `git diff --check` clean; E2E green at T7/T8.
- [ ] Docs updated if behavior/contract changed.
- [ ] No secrets/PII/client data in diff or fixtures.
- [ ] Delivery card written with automated / code inspection / manual / known limits / git state.

**GitHub delivery (T8):**

1. Confirm repo name/visibility with user; create repo via authenticated `gh` or GitHub web/API.
2. `git remote add origin …`; push `main` and tags (`part3-prototype-v1`).
3. Verify: `git ls-remote origin` SHA equals local `git rev-parse HEAD`; repo URL responds; README relative links and images render; default branch is `main`; working tree clean.
4. If GitHub auth/network is unavailable, stop and report the exact blocker — do not claim delivery from local commits alone.

> Current environment note (for the user, not the public README): `gh` is not installed and `GITHUB_TOKEN` in this shell returns HTTP 401. GitHub auth will need to be refreshed (or the user can create the repo and authenticate `git push`) before T8. `api.github.com` is reachable; `github.com` HTTPS timed out in earlier probes.

---

## 9. Documentation set and traceability

| File | Audience | Contents | When |
|---|---|---|---|
| `README.md` | First-time reviewer | What it is, screenshot, quickstart, env, commands, features, limitations, data sources, architecture sketch | Skeleton T0; final T8 |
| `docs/TECHNICAL_CONTRACT.md` | Developers | Architecture, domain rules, schema, adapter/analyzer contracts, edge cases | G0, maintained |
| `docs/PAGE_DESIGN.md` | Implementers/reviewers | Visual system, screens, states, accessibility, page acceptance | G0, maintained |
| `docs/TASKS.md` | Implementers | Task scope, evidence, gates | G0, updated at each gate |
| `docs/ENGINEERING_SETUP.md` | Developers | Toolchain, quality gate, testing, Git workflow | G0 |
| `docs/ACCEPTANCE.md` | Evaluators | Requirement ↔ evidence, command outputs, live smoke counts, unverified items, skill usage record | T7–T8 |
| `docs/evidence/screenshots/` | Evaluators | Desktop/mobile renders of key screens | T5–T7 |
| `docs/PRD.md` + `docs/flowcharts/` | Evaluators | Copy of PRD v0.5 + Part 2 outputs, if this repo is the single submission | T8 (confirm) |

**Skill usage record (article stage 9):** record skill name, why used, scope affected, how it changed the work, and project-level verification. Expected in Part 3: `design` (page direction/consistency review) and `browser-use:control-browser` (reading the reference article and inspecting live sources/GitHub). Skills never replace `check.py`, E2E, or manual viewing.

---

## 10. Definition of Done for the prototype (gate G6)

A reviewer can clone the repo and, following only the README, be confident that:

- [ ] The app installs and starts offline with no LLM key; with a key it runs in LLM mode.
- [ ] Collection hits all 4 adapters; the recorded live run shows ≥2 healthy sources and honest error reporting for the rest.
- [ ] Digest and detail pages demonstrate all five Part 3 bullets with evidence and plain English.
- [ ] Approve/Reject persists with append-only audit; ignored items are stored and searchable, never in the digest.
- [ ] `python scripts/check.py` and `python scripts/e2e.py` pass on the delivered tree; outputs are in `ACCEPTANCE.md`.
- [ ] No secrets/PII/DB/venv in the repo; README + docs match the code.
- [ ] Remote GitHub `main` SHA equals local `HEAD`; tag exists; working tree clean.
- [ ] Known limitations (IA headline-only, AMCM latest 5 per category, network flakiness, no auth/dispatch/SLA) are stated plainly.
