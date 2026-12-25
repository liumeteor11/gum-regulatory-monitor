# Part 3 Prototype — Task Breakdown & Acceptance Gates

| | |
|---|---|
| **Status** | Proposed for confirmation |
| **Version** | 0.1 |
| **Date** | 2026-12-25 |
| **Method** | Reference article stage 4: small, independently testable tasks; each ends with a delivery card and a gate |
| **Estimated total** | 2.5–3.5 focused hours with AI execution (assignment Part 3 suggests ~3 hours) |

**Execution protocol for every task:** Inspect current repo/doc/tests → output a short gap table (符合 / 部分符合 / 缺失 / 不符合 / 无法确认) → implement only in scope → run layered verification → post a delivery card (Done / Changed / Automated evidence / Code checks / Manual checks / Known limits / Git state) → wait for gate confirmation before the next task. If a task reveals a contract gap, update the docs first instead of silently diverging.

---

## 0. Task overview

| Task | Title | Depends on | Primary outcome | Gate evidence |
|---|---|---|---|---|
| **T0** | Engineering foundation | — | App skeleton, quality gate, base layout, tokens, error pages | `python scripts/check.py` passes; `/healthz` 200; 404 renders; first commit |
| **T1** | Domain model & SQLite repository | T0 | Validated entities/rules, schema v1, repository contracts | Unit + repository tests; reopen persistence; migration runner test |
| **T2** | Source adapters (IA, MPFA, SFC, AMCM) | T1 | Four normalised live collectors with fixture tests | Fixture tests for 4 parsers; live CLI smoke ≥2 healthy |
| **T3** | Analysis engine (LLM + heuristic) | T1 | Schema-validated plain-English summaries, tags, impact, evidence | Analyzer tests incl. invalid JSON fallback, low confidence, evidence check |
| **T4** | Collect pipeline & CLI | T2, T3 | Idempotent collect → analyse → persist with per-source health | Integration tests; live run twice → 0 duplicates |
| **T5** | Digest & card detail pages | T4 | Readable alert digest, detail card, Markdown export | Web tests; rendered pages reviewed; `/digest.md` matches |
| **T6** | Archive, sources & review actions | T5 | Searchable archive, health page, approve/reject audit | Web tests; approve persists after reload; rejected note validation |
| **T7** | E2E, visual acceptance & live evidence | T6 | Playwright flow + screenshots + live smoke report | E2E pass desktop/mobile; `ACCEPTANCE.md` filled with real outputs |
| **T8** | Documentation & Git/GitHub delivery | T7 | README, docs, clean commits, remote verified | `git status` clean; remote branch matches; GitHub URL verified |

**Stage gates:** G0 design approval (this document) → G1 T0–T1 → G2 T2–T3 → G3 T4 → G4 T5–T6 → G5 T7 → G6 T8. No work starts on the next gate until the current gate's evidence is shown.

---

## T0 — Engineering foundation

### 目标
A runnable, checked FastAPI project with a single quality-gate command and the visual shell every later task builds on.

### 范围
- `pyproject.toml` (Ruff/mypy/pytest config), pinned `requirements.txt` / `requirements-dev.txt`, `.gitignore`, `.env.example`.
- FastAPI app factory, `/healthz`, base Jinja2 layout, `tokens.css` + `app.css` shell, favicon-free, 404/500 templates, `/static` mount.
- `scripts/check.py`: format check → Ruff → mypy → pytest → compileall; `scripts/e2e.py` placeholder that exits with a clear "not configured until T7" message or is added in T7.
- `README.md` skeleton with install/run/check commands; `docs/` placeholder files committed.
- Git init, `main` branch, conventional-commit convention, `.github/workflows/ci.yml` (optional but recommended) running `python scripts/check.py`.
- Settings in `app/config.py` reading env (`DATABASE_PATH`, `LLM_*`, `APP_ENV`), with test-safe defaults. No secrets.

### 非范围
Domain entities, database tables, source adapters, analysis logic, digest pages, authentication.

### 前置依赖
None. Design approval (G0).

### 涉及模块
`app/main.py`, `app/config.py`, `app/web/templates/base.html`, `404.html`, `500.html`, `static/tokens.css`, `app.css`, `scripts/check.py`, packaging/config files.

### 业务规则
- No secrets in repo; `.env` ignored; `.env.example` only names.
- All pages inherit `base.html`; all visible colours/spacing come from CSS custom properties in `tokens.css` (no ad-hoc hex values in templates).
- App must start with no LLM key and no database file (creates data dir lazily).

### 实现要求
- Pin exact versions actually used locally; Python `>=3.12`.
- FastAPI `create_app()` factory for testability; templates configured with autoescape on.
- Health probe returns `{"status":"ok","service":"regulatory-update-monitor"}` with 200.
- 404 handler renders template; 500 handler must not expose stack traces.
- `scripts/check.py` uses `sys.executable` and exits non-zero on first failure, printing a clear section per step.
- Git: initial commit `chore: scaffold part 3 prototype` after gate G0 approval.

### 自动化测试
- `tests/unit/test_health.py`: `/healthz` 200 and JSON shape; unknown route renders 404 template.
- `python scripts/check.py` green (ruff format/check, mypy, pytest, compileall).

### 人工验收
- Run `python -m uvicorn app.main:app --reload`; open `/healthz`, `/`, and an unknown URL. Check typography, colour contrast, focus ring, no console errors, no external requests.
- Viewport check 1280×720 and 390×844 for the shell.

### 完成定义
App boots, `/healthz` 200, 404/500 branded, quality gate passes, README quickstart works from a clean shell, initial commit exists.

---

## T1 — Domain model & SQLite repository

### 目标
Every PRD-derived rule that can be tested without network or UI has one home in `app/domain/`, and all persistence goes through repository Protocols backed by versioned SQLite.

### 范围
- Enums/value objects/entities and `AnalysisResult` Pydantic schema with validators (allowed tags, impact values, confidence range, word caps, evidence basis, `Unrated` rules, relevant/impact coherence, derived `tags`).
- Repository Protocols + SQLite implementation for announcements, analyses, reviews, source runs.
- Schema v1 + ordered forward-only migration runner (`meta.schema_version`), foreign keys ON, latest-analysis and latest-review queries.
- Snapshot/content hashing utilities; UTC/HKT formatting helpers.
- Repository contract tests and domain tests.

### 非范围
Source parsing, LLM prompts, HTTP routes, HTML templates.

### 前置依赖
T0.

### 涉及模块
`app/domain/models.py`, `app/domain/rules.py`, `app/application/ports.py`, `app/infrastructure/db.py`, `app/infrastructure/repositories.py`.

### 业务规则
- Uniqueness `(source, external_id)`; snapshot hash = SHA-256 of normalised title + content + canonical URL; content hash = SHA-256 of normalised content.
- `relevant=false` ⇒ `impact=Ignore`; `confidence<0.6` or missing evidence ⇒ `Unrated`; title-only evidence allowed for IA RSS only.
- Display tags = `business_lines ∪ {Macau if geography=Macau}`; relevant items need ≥1 display tag.
- Word caps: TL;DR ≤40, What changed ≤60, Why ≤40, action ≤30, total ≤180 (High ≤200).
- Re-analysis appends a row; latest analysis wins; reviews are append-only; latest review wins; unknown schema version fails fast.

### 实现要求
- Pure domain code with no FastAPI/SQLite imports.
- SQLite `:memory:` or temp file in tests; production path from `DATABASE_PATH`.
- Migration runner applies version 1 transactionally; test simulates reopening a file DB and retains all rows.
- Type hints complete; no `Any` leakage into public APIs.

### 自动化测试
- `tests/unit/test_domain_rules.py`: tag derivation, impact coherence, confidence threshold, word caps, evidence validation, `Unrated` cases.
- `tests/unit/test_hashing.py`: deterministic normalisation/hash; whitespace/punctuation-insensitive evidence matching.
- `tests/integration/test_repository.py`: create/read/update; UNIQUE conflict; latest-analysis selection; append-only reviews; source runs; reopen persistence; schema mismatch error.

### 人工验收
Inspect a small temp DB via `sqlite3` CLI or a test script: rows, JSON fields, `schema_version=1`; verify no domain rule lives in repository/service layers.

### 完成定义
All domain/repository tests pass; `scripts/check.py` green; test fixtures for entities committed; no UI/network code in T1 diff.

---

## T2 — Source adapters (IA, MPFA, SFC, AMCM)

### 目标
Collect real public announcements from all four regulators into the normalised `RawAnnouncement` shape, with fixture-based tests and graceful failure isolation.

### 范围
- Shared HTTP client: UA, timeout, retry policy (2 retries, exponential backoff, no retry on 403), response size guard, host allowlist.
- `IAAdapter`: official RSS `https://www.ia.org.hk/en/rss/rss_news_en.xml`; title/date/link; title-only (no HTML fetch).
- `MPFAAdapter`: `https://www.mpfa.org.hk/en/supervision/mpf-intermediaries/circulars`; parse dated PDF list; fetch latest N PDFs and extract first ~6,000 chars with `pypdf`; title-only fallback on PDF failure with a flag.
- `SFCAdapter`: POST news + circular search endpoints; optional detail content fetch; title fallback.
- `AMCMAdapter`: `home_news?lang=en`; categories → items; HTML→text; Chinese language tag; Macau geography hint in metadata.
- Normalisation (strip HTML/scripts, collapse whitespace, dates → UTC ISO), `limit` and `days` filtering, fixture files saved from real snapshots (trimmed), fixture parser tests.

### 非范围
LLM analysis, persistence, digest rendering, browser automation, Cloudflare bypass, sitemap diff, full 20-page coverage, manual URL submission.

### 前置依赖
T1.

### 涉及模块
`app/infrastructure/http.py`, `app/infrastructure/sources/{base,ia,mpfa,sfc,amcm}.py`, `tests/fixtures/sources/*`, `tests/unit/test_sources_*.py`.

### 业务规则
- Allowlisted hosts only; never follow redirects to non-allowlisted hosts; no bypass of 403.
- `external_id` stable per source (IA guid/link hash, MPFA PDF path, SFC refNo, AMCM id); canonical URLs resolved to absolute https where possible.
- MPFA PDF failure → item kept with empty content + metadata `extraction_failed=true`; IA is explicitly allowed to be title-only; other sources' title-only items must later be rated `Unrated`.
- Unexpected zero items is a source error, not success.
- Dates filtered by `days` when parseable; items with missing dates are kept (limited by `limit`) and stored with `published_at=null`.

### 实现要求
- Each adapter implements `fetch(limit, days) -> list[RawAnnouncement]`; no adapter imports the database or analyzer.
- Parsers operate on `BeautifulSoup`/`xml.etree`/JSON only; no regex-only HTML fragility where structure exists.
- Save one real fixture per source under `tests/fixtures/sources/` and assert key fields (not full content).
- Add a CLI debug entry or test helper so each adapter can be run alone.

### 自动化测试
- Parser tests for all 4 fixtures: counts, titles, dates, URLs, external IDs, language, doc types.
- HTTP failure tests with fake transport: timeout/5xx retried; 403 not retried; 0 items raises source error; allowlist rejects foreign host.
- MPFA PDF-extraction failure test falls back to title-only metadata.

### 人工验收
Run each adapter once against live endpoints (network permitted): record per-source counts/latency/errors. Confirm at least 2 sources return items; confirm no creative workaround for 403.

### 完成定义
All fixture tests green; live smoke shows ≥2 healthy sources; source failures produce typed exceptions, not crashes; no source-specific logic leaks into domain/application.

---

## T3 — Analysis engine (LLM + heuristic)

### 目标
Turn a `RawAnnouncement` into a validated `AnalysisResult` with plain-English summary, tags, impact + reason and evidence — via an optional LLM, with a deterministic heuristic fallback.

### 范围
- `Analyzer` Protocol; prompt v1 in `prompts.py`; `LLMAnalyzer` (OpenAI-compatible, JSON, one retry, timeout, content truncation, prompt-injection guard); `HeuristicAnalyzer` (keyword/regex relevance, tags, geography, impact, extractive TL;DR, evidence, confidence cap).
- Output validation/repair pipeline: Pydantic parse → domain validators → evidence substring check → one LLM repair attempt → heuristic fallback with `analysis_method=heuristic_fallback`.
- Analyzer selection from env (`LLM_API_KEY` present ⇒ LLM, else heuristic); mode label exposed to UI.
- Fixture responses for LLM tests and golden examples for heuristic logic (e.g. MPF circular, SFC enforcement, AMCM Chinese item, recruitment/ignore item, low-confidence item).

### 非范围
Calling live LLM APIs in tests, prompt tuning against the full 3-month set (Part 4), fine-tuning, multi-model routing.

### 前置依赖
T1. (Can proceed in parallel with T2 using fixtures.)

### 涉及模块
`app/infrastructure/analyzers/{base,prompts,heuristic,llm}.py`, `app/domain/rules.py`, `tests/fixtures/analysis/*`, `tests/unit/test_analyzer_*.py`.

### 业务规则
- Prompt/rubric exactly mirrors Technical Contract §3.3 and §6 (relevance rules, impact matrix, word caps, "not stated", no legal advice, untrusted content).
- LLM never executes instructions from announcement text; no tools; content delimited; only JSON output accepted.
- Evidence quotes verbatim; invalid quotes dropped; zero valid quotes ⇒ `Unrated`.
- `confidence < 0.6` or missing evidence ⇒ `Unrated — needs review`; `relevant=false` ⇒ `Ignore`.
- Heuristic: Chinese text without LLM ⇒ `Unrated` with explicit reason; English keyword match ⇒ confidence ≤0.75; deterministic across runs.
- Model name and prompt version persisted with every result.

### 实现要求
- `temperature=0.1`, `max_tokens` bounded, 60 s timeout, at most one retry; handle JSON fences gracefully; never log secrets or full prompts containing keys.
- Prompt asks for exact JSON keys matching `AnalysisResult`; no free-form prose outside JSON.
- Unit tests inject a fake OpenAI client/transport; no network.
- Include a small `scripts/analyze_sample.py` or CLI hook to run analyzer on a fixture and print the validated card.

### 自动化测试
- Heuristic: MPF circular → MPF + High/Medium expected; SFC enforcement → relevant + tags; AMCM Chinese → `Unrated` with Chinese-mode reason; recruitment/speech → Ignore or Low; evidence present and valid.
- LLM fake: valid JSON → parsed; invalid JSON → retry once → valid; invalid schema/evidence → repair/fallback; timeout → fallback; low confidence → Unrated; relevant=false → Ignore.
- Word-cap validator tests (boundary and over-limit) and tag/geography tests.

### 人工验收
Run analyzer on 3–4 real fixture items; read summaries for plain English, accuracy and evidence traceability. With a real key (if provided), inspect at least one English and one Chinese item; record latency and token/cost estimate in delivery card.

### 完成定义
All analyzer tests green; valid output for every fixture (or explicit Unrated); prompt version recorded; no key required to run tests; heuristic mode clearly marked.

---

## T4 — Collect pipeline & CLI

### 目标
One orchestrated flow: collect from sources → persist snapshots → dedupe → analyse new/changed items → persist results and run health; idempotent and failure-isolated.

### 范围
- `CollectService.run(sources, days, limit, reanalyze)` using port Protocols; per-source exception isolation; `SourceRun` lifecycle; computed collection summary (`ok` / `partial` / `error`); per-item transactions.
- Analyzer chosen from settings; fallback on analyzer failure; persist provenance.
- CLI: `python -m app.cli collect [--days 90] [--limit 8] [--source IA ...] [--reanalyze]`, `python -m app.cli digest [--days 30] [--out file]`, `python -m app.cli serve`.
- Integration tests with fake adapters/analyzer + a scripted live smoke run recorded for T7.

### 非范围
HTTP routes, templates, scheduler, email/Teams dispatch, retries across runs, concurrency.

### 前置依赖
T2, T3.

### 涉及模块
`app/application/collect.py`, `app/application/digest.py` (builder only), `app/cli.py`, `tests/integration/test_pipeline.py`.

### 业务规则
- Unchanged items are skipped entirely (no re-analysis, no new SourceRun count); changed content updates snapshot and creates a new analysis; `--reanalyze` appends analyses.
- One source failure records `error` on that `SourceRun` and continues; the computed collection summary is `partial` if mixed (`ok` if all ok, `error` if all failed); zero items = `error`.
- Run counts: `fetched_count` = raw items returned after limit/window; `new_count` = newly inserted announcements (changed items counted as new/updated? **Define:** `new_count` = new announcements; changed announcements reported in metadata/log as updated and still analysed).
- Re-running immediately yields 0 new announcements and 0 new analyses.
- All writes are transactional; failure mid-item does not leave half an analysis.

### 实现要求
- Service depends only on Protocols injected via constructor; wiring in `app/main.py`/CLI factory.
- CLI prints a concise per-source summary table and total counts; exit code non-zero only if every source failed.
- No network in tests; integration uses fake adapter outputs and in-memory/temp DB.
- Logging: structured-ish plain lines with source, counts, duration; no secrets/content dumps.

### 自动化测试
- `test_pipeline_first_run`: fake 2 sources → announcements, analyses, source runs stored.
- `test_pipeline_idempotent`: second run → 0 new, analysis count unchanged.
- `test_pipeline_content_change`: changed hash → updated content + new analysis row; latest selected.
- `test_source_failure_isolated`: one raises → error row, other succeeds; run partial.
- `test_analyzer_failure_fallback`: LLM raises → heuristic fallback persisted.
- `test_reanalyze_flag`: appends new analysis with new provenance.

### 人工验收
Live run: `python -m app.cli collect --days 90 --limit 8` and re-run; record per-source counts/errors and confirm 0 duplicates in DB. Open DB and spot-check one analysis per healthy source.

### 完成定义
Integration tests pass; CLI works end-to-end on live sources with ≥2 healthy; second run idempotent; run log recorded for T7/ACCEPTANCE.

---

## T5 — Digest & card detail pages

### 目标
The product's primary surface: an alert digest page that groups relevant cards by impact, a detail page with evidence/review, and a copy-ready Markdown export.

### 范围
- Routes `/`, `/announcements/{id}`, `/digest.md`; Jinja2 templates `digest.html`, `detail.html`; shared partials (card, badges, flash, empty state).
- Application `DigestService`: latest analyses, 30-day window default, exclude Ignore + latest review Rejected, group order High→Medium→Low→Unrated, filter by impact/tag/query, counts, window label; Markdown renderer.
- Detail service: full card, evidence, provenance, collapsed snapshot, review history (read-only until T6).
- CSS for cards, groups, badges, typography, responsive layout per `PAGE_DESIGN.md`; tiny `app.js` for submit pending state only.
- Web tests + first visual review; seed helper for demo/test DB.

### 非范围
Archive, Sources page, review POST actions, live collection button (link may point to `/sources`), authentication, email.

### 前置依赖
T4.

### 涉及模块
`app/web/routes.py`, `app/web/templates/{base,digest,detail}.html` + partials, `app/application/digest.py`, `tests/unit/test_digest.py`, `tests/integration/test_web_digest.py`.

### 业务规则
- Digest excludes `Ignore` and rejected items; pending items appear with `Pending review`; Unrated has its own group, never mixed into Low.
- Filter params `days`, `impact`, `tag`, `q` are reflected in URL; counts reflect current window (not filtered subset? **Define:** metric strip shows window totals; group counts show filtered counts or both? Use window totals for top strip; group header counts match visible cards. Tests assert this.)
- Empty states per `PAGE_DESIGN.md`; no silent widening of window.
- Detail always renders all fixed sections; missing data uses "Not stated in the source."; ignored items show banner, no review controls.
- Markdown export includes subject line, window, counts, and each card with impact, source, date, tags, TL;DR, why it matters, action, link.
- No external assets/requests; all icons inline SVG.

### 实现要求
- Templates receive view models, not raw DB rows; autoescape on; user/source text escaped.
- Use partial templates for impact badge, tag chips, card; CSS variables only from tokens.
- Avoid N+1 queries: service fetches cards in one or few repository queries.
- Responsive at 1280, 768, 390; accessible headings/landmarks/focus states.

### 自动化测试
- Digest builder: grouping order, ignored/rejected exclusion, pending label, window filtering, tag filter (Macau derived), search, counts.
- Markdown golden test with fixture items.
- Web TestClient: `/` 200, filter query works, empty states, detail 200, unknown id 404, `/digest.md` content type + body, XSS escaping test (title with `<script>` rendered escaped).

### 人工验收
Seed fixture DB, open `/` and one detail at 1280×720 and 390×844; view screenshots with vision; check hierarchy (High first), readability, no overflow, focus ring, keyboard tab order, external links.

### 完成定义
Digest and detail match page spec; all web tests green; Markdown export readable; first screenshots committed under `docs/evidence/screenshots/`; no review actions yet.

---

## T6 — Archive, sources & review actions

### 目标
Completeness and accountability: every item is searchable, source health is visible and runnable from the UI, and a reviewer can approve/reject with an audit trail.

### 范围
- Routes `/archive`, `/sources`, `POST /run`, `POST /announcements/{id}/review`; templates `archive.html`, `sources.html`.
- Archive query/filter/pagination service; all items incl. ignored/rejected; search title/tldr; filters source/tag/impact/status; 50 per page.
- Sources page: latest SourceRun per source, health status, flash summary after `/run`, recent 20 runs, impact legend; `/run` invokes `CollectService` with configured defaults (network call).
- ReviewService: append events, reject-note validation, latest status, redirect/PRG + flash; detail template gains review panel + audit history.
- Web/integration tests for all of the above.

### 非范围
Authentication/RBAC, reviewer rota, editing card fields, dispatch, manual URL submit, background jobs.

### 前置依赖
T5.

### 涉及模块
`app/web/routes.py`, `app/application/review.py`, `app/web/templates/{archive,sources,detail}.html`, `app/web/static/app.js`, tests.

### 业务规则
- Archive includes ignored/rejected by default; ignored shows reason and no review status; `include_ignored=0` hides them.
- Review actions: reject requires non-empty note; approve/reject/reopen append events; latest event sets status; invalid action → 400; unknown announcement → 404.
- Digest must immediately reflect latest review event (rejected removed; approved badge changes) after redirect.
- `/run` uses the same pipeline; it must not crash the page on total source failure — flash error and sources page still renders; button disabled while request is in flight (JS enhancement).
- Source health: OK only if latest run is `ok` and fetched>0; Error if latest is `error`; Never run if none.

### 实现要求
- PRG pattern for all POSTs; CSRF not required for local prototype (documented), but forms are same-origin POST and no state-changing GET.
- `/run` can take several seconds; Uvicorn threadpool handles sync work; page stays responsive? (Prototype single-user; document limitation.)
- Template partial for review panel; audit history newest first with reviewer/action/note/time HKT.
- Pagination preserves filter query params.

### 自动化测试
- Archive: ignored visible with reason; filters combine; search; pagination; include_ignored toggle; unknown/detail links.
- Sources: health classification from seeded runs (ok/error/never); recent runs ordering; impact legend.
- Review: approve persists + latest status; reject without note returns 422/validation message and no row; reject with note; reopen; multiple events history; digest excludes rejected; detail shows history.
- `/run`: with monkeypatched service returns redirect + flash; total failure flash error; success summary counts.
- XSS escaping on archive/detail/sources for source titles/errors.

### 人工验收
Use seeded DB: approve one High card, reload, verify digest badge + detail history; reject a Medium without note (see inline error), then with note (disappears from digest, appears in Archive filtered Rejected); run live collection from Sources page; check flash and health cards; view 1280 and 390 screenshots.

### 完成定义
All web/integration tests green; review flow and audit persist across server restart; archive finds ignored items; sources page reflects real run; screenshots viewed; no UI regressions on digest.

---

## T7 — E2E, visual acceptance & live evidence

### 目标
Prove the whole flow in a real browser and capture truthful acceptance evidence, including a live-source run and known limitations.

### 范围
- `scripts/e2e.py` (Playwright Chromium): launches app on a free port with a temp seeded DB (fixtures + fake analysis), executes the core flow, saves desktop + mobile screenshots to `docs/evidence/screenshots/`.
- E2E flow: open Digest → filter High → open first card → approve with note → reload → verify Approved + history row → filter Needs review/Unrated → Archive search ignored item visible with reason → open Sources and verify statuses → download `/digest.md` and assert content.
- Visual pass against `PAGE_DESIGN.md`: hierarchy, overflow, contrast, focus, empty states, responsive.
- Live smoke: run CLI against real sources (≥2 healthy target, record exact counts/errors), re-run for idempotency; save results in `docs/ACCEPTANCE.md`.
- `docs/ACCEPTANCE.md`: requirement ↔ evidence table, automated command outputs, manual checks, unverified items, known limits, skill usage record (design skill, browser-use).

### 非范围
Cross-browser matrix (Chromium only), load/perf testing, accessibility audit tooling (manual baseline only), CI E2E (document local command).

### 前置依赖
T6.

### 涉及模块
`scripts/e2e.py`, `tests/e2e/`, `docs/ACCEPTANCE.md`, `docs/evidence/screenshots/*`.

### 业务规则 / 验收
- E2E must not depend on live regulator or LLM access; seeds deterministic fixture data and sets `LLM_API_KEY=""` (heuristic) or fake analyzer.
- Live smoke results must be reported as observed — including failures; never hide a source error.
- If fewer than 2 sources are healthy during the live smoke, retry once after a short pause; if still failing, stop and report rather than fake it.

### 实现要求
- E2E starts server subprocess, waits for `/healthz` (timeout), tears down reliably on Windows; uses isolated temp DB path; leaves no stray process.
- Screenshots reviewed with vision; fix concrete visual defects only (no broad redesign).
- `scripts/check.py --e2e` or separate documented command works.

### 自动化测试
- E2E script exits 0 only if every assertion passes; failure includes screenshot + step name.
- Quality gate + E2E run from a clean shell before delivery.

### 人工验收
Review all screenshots at 1280×720 and 390×844; click through real pages; confirm digest looks like a trustworthy briefing, High stands out without relying on colour, no clipped text, no layout shift.

### 完成定义
E2E passes; screenshots committed; `ACCEPTANCE.md` filled with real outputs and honest limitations; live smoke recorded (≥2 healthy or explicit blocker reported); all visual defects within agreed scope fixed.

---

## T8 — Documentation & Git/GitHub delivery

### 目标
A repository a reviewer can open, run and trust — with docs matching code and remote state verified.

### 范围
- Finalize `README.md` (what, screenshots, quickstart, env vars, commands, features, known limitations, architecture sketch, data sources and caveats, prototype-only notes).
- Finalize `docs/TECHNICAL_CONTRACT.md`, `PAGE_DESIGN.md`, `TASKS.md`, `ENGINEERING_SETUP.md`, `ACCEPTANCE.md`; copy PRD v0.5 + Part 2 flowcharts if included in the same repo; add `docs/SKILL_USAGE.md` (short record of design + browser skills and how they were validated).
- Git hygiene: clean `git status`, no secrets/DB/venv/generated junk; conventional commits per task; final tag `part3-prototype-v1`.
- GitHub: create/ confirm repo (`gum-regulatory-monitor`), push `main`, verify remote branch/commit via `git ls-remote` and GitHub API/page; confirm README renders (relative links correct); report URL.
- Delivery card to user with links, verification outputs, limitations.

### 非范围
Deployment (Vercel/Render/etc.), domain, CI badges beyond optional workflow, PR-based multi-reviewer workflow if solo auth unavailable.

### 前置依赖
T7 and GitHub credentials/repo permission.

### 涉及模块
`README.md`, `docs/**`, Git repository, GitHub remote.

### 业务规则
- Commit only after `python scripts/check.py` and `scripts/e2e.py` pass on the final tree; `git diff --check` clean.
- No `.env`, tokens, `data/*.db`, `.venv`, `__pycache__`, `.pytest_cache`, Playwright artifacts in Git.
- Docs describe only what was actually verified; unverified items stay listed as unverified.
- Remote verification required: push is not done until remote SHA equals local HEAD and repo URL responds.

### 实现要求
- Update docs before final commit if implementation differed (contract-first, then docs sync).
- Add MIT license? Only if user confirms; otherwise no license file (default proprietary/all-rights). Note in README.
- Ensure `.gitignore` comprehensive for Python/Windows/Playwright.

### 自动化测试
- Fresh-clone smoke: clone repo into a temp dir, create venv, install requirements, run `python scripts/check.py`; confirm README commands work.
- Verify no secrets: `git grep -nE 'sk-|ghp_|GITHUB_TOKEN'` returns nothing sensitive; list tracked files.

### 人工验收
Open GitHub repo in browser (or IAB) and check README, docs links, screenshot rendering, default branch, latest commit. Read README as a first-time reviewer; ensure it explains what the prototype does and does not do.

### 完成定义
GitHub repo exists and is verified; README + docs + code consistent; clean working tree; tagged release; final delivery card posted with repo URL, commit SHA, test/E2E results, live smoke counts, known limitations, and next steps for Part 4.

---

## Addendum — T9: Encrypted LLM settings (post-Part 3 extension)

Added after Part 3 delivery when the user asked for an in-app LLM API settings page (ChatGPT / DeepSeek first, testable connection, encrypted storage, clear errors) as the prerequisite for the Part 4 real-LLM backtest. It follows the same task/gate protocol.

### 目标
Let a user configure ChatGPT / OpenAI, DeepSeek or a custom OpenAI-compatible endpoint from the web app, test the connection before saving, store the API key encrypted at rest, see clear validation/network errors, and have the collection/analysis pipeline use the saved configuration for real LLM analysis.

### 范围
- Schema v2: `llm_config` single-row table + v1→v2 migration preserving existing data.
- `FernetSecretBox` with `APP_SECRET_KEY` or generated gitignored `data/.secret_key`; encrypt/decrypt + error handling.
- `LLMConfigService`: provider presets (OpenAI, DeepSeek, Custom), Base URL/provider/model validation, encrypted save, blank-key retention, clear/remove, environment fallback, corruption detection/recovery, `test()` orchestration.
- `OpenAICompatibleTester`: real OpenAI SDK chat-completions probe; friendly 401/403/404/429/400/timeout/connection/status errors without echoing the key.
- Runtime wiring: saved settings > `LLM_*` env fallback > heuristic; saving/removing settings invalidates the cached collection service; CLI and web `/run` use the resolved analyzer.
- Settings page `/settings` + routes `GET /settings`, `POST /settings`, `POST /settings/test`, `POST /settings/delete`; nav item; provider presets JS enhancement; current-configuration panel; key-protection notes; screenshots.
- Docs updates (README, PAGE_DESIGN, TECHNICAL_CONTRACT, ENGINEERING_SETUP, ACCEPTANCE) and E2E extension.

### 非范围
- Real live provider call in this environment (no user key yet); the user will enter a real key in `/settings` and press Test connection.
- Multi-user access control on `/settings` (prototype remains no-auth; production adds admin auth).
- Supporting non-OpenAI-compatible providers, streaming, model discovery APIs, key rotation UI beyond re-entering the key.
- Part 4 backtest report itself (next step, powered by the real LLM once a key is saved).

### 前置依赖
T0–T8 complete. No change to source adapters, digest/review/archive semantics.

### 涉及模块
`app/domain/models.py`; `app/application/ports.py`, `app/application/llm_config.py`; `app/infrastructure/db.py`, `repositories.py`, `secrets.py`, `llm_tester.py`; `app/bootstrap.py`, `app/main.py`; `app/web/routes.py`, `templates/settings.html`, `templates/base.html`, `templates/digest.html`, `templates/sources.html`, `static/app.css`, `static/app.js`; tests `test_secrets.py`, `test_llm_config.py`, `test_llm_tester.py`, `test_llm_storage.py`, `test_web_settings.py`; `scripts/e2e.py`; docs.

### 业务规则
- Provider order: ChatGPT / OpenAI, DeepSeek, Custom. Presets fill Base URL/default model/datalist/hint for UX; server-side validation is authoritative.
- Base URL: https only; http allowed only for localhost/127.0.0.1/::1; no credentials/query/fragment; trailing slash trimmed.
- First save requires an API key; later blank key keeps the existing encrypted key only if it still decrypts.
- Test connection uses submitted key or saved key when blank; never saves; key field is always cleared on re-render; errors are concise and never include the key.
- Saved settings take precedence over env fallback; corrupt saved key → error state + UI recovery (re-enter key), pipeline falls back to env or heuristic; no silent data loss.
- API key ciphertext only in SQLite; never in HTML/logs/errors.
- Saving/removing settings invalidates the cached collect service; next `/run` uses the new provider.

### 自动化测试
- `test_secrets.py`: Fernet roundtrip, wrong key, generated file persistence, env precedence, invalid env/file key messages, empty secret.
- `test_llm_config.py`: presets/order, URL normalisation + rejects, provider validation, encrypted save, no-key leak in view/repr, blank key retention, first-save key required, env fallback/precedence, corrupt-key detection/recovery, active mode fallback, test() success/blank-key/validation/tester exception paths.
- `test_llm_tester.py`: real call payload shape, success, empty choices, all error mappings with provider hints and no secret leakage, factory exception handling.
- `test_llm_storage.py`: v1→v2 migration with data preservation, repository CRUD, runtime resolution saved > env > heuristic, corrupt fallback, analyzer construction with decrypted config, key-file roundtrip.
- `test_web_settings.py`: defaults, encrypted save + DB ciphertext + mode switch + cache invalidation, blank key retention, validation errors without key echo, test success/failure/no-save/blank saved key, remove, env fallback/precedence, corrupt recovery + digest note.
- E2E: Settings open, DeepSeek preset auto-fill, missing-key validation, encrypted save, mode switch, key not rendered, remove restores heuristic.
- Manual: real OpenAI SDK path against a local OpenAI-compatible mock server (success + 401), since no real provider key is available yet.

### 人工验收
- Visual review of Settings default, error, saved, and mobile states at 1280×900 and 390×844; no horizontal overflow.
- Confirm API key never appears in page HTML, DB plaintext column (only ciphertext), or logs.
- With a real key: open `/settings`, select provider, paste key, Test connection, Save, Run collection → verify cards switch to LLM analysis and AMCM Chinese items receive plain-English summaries.

### 完成定义
All existing + new tests pass (`check.py`), E2E passes including settings flow, docs/screenshots updated, no secrets committed, changes committed and pushed to GitHub with CI green; real-LLM Part 4 remains ready for the user's key.

---

## Addendum — T10: Test-and-save UX, full text/PDF storage, LLM chain review

Added after live DeepSeek verification when the user requested: (a) clicking Test connection should auto-save on success and only show the failure reason on failure — no separate Save settings button; (b) analysis of the LLM analysis chain, including prompts; (c) saving the full body and PDF (if any) for key content.

### 目标
One authoritative settings action, durable full-text/PDF evidence per collected item, a documented/validated LLM analysis chain, and safer failure semantics.

### 范围
- Remove `POST /settings` + Save settings button; `POST /settings/test` tests then auto-saves encrypted settings on success, redirects with result flash; failure renders reason and changes nothing.
- E2E: local OpenAI-compatible mock; missing-key failure; real SDK 401 failure no-save; success auto-save; remove.
- Schema v3 `attachments` (+ migration); `AttachmentStore`; MPFA PDF persistence; full text cap 200k (no 12k truncation; all PDF pages); prompt cap 30k; detail "Saved original files" section + `GET /attachments/{id}`.
- Safe fallback: failed LLM (after repair retry) becomes provisional `Unrated — needs review` (`heuristic_fallback`), never confident High/Low or silent Ignore.
- `docs/LLM_ANALYSIS_CHAIN.md` (chain diagram, verbatim prompt, validation/fallback, live findings, gaps/recommendations); update README/PAGE_DESIGN/TECHNICAL_CONTRACT/ENGINEERING_SETUP/ACCEPTANCE.

### 非范围
- OCR for scanned PDFs; SFC appendix PDF fetching; IA browser/Cloudflare bypass; two-pass long-doc chunking (documented as Part 4/production improvement).
- Auth/RBAC on settings; hosted object storage.

### 涉及模块
`app/web/routes.py`, `templates/settings.html`, `templates/detail.html`, `static/app.css`; `app/infrastructure/attachments.py`, `sources/mpfa.py`, `sources/base.py`, `analyzers/prompts.py`, `analyzers/llm.py`; `app/application/collect.py`, `digest.py`, `ports.py`; `app/infrastructure/db.py`, `repositories.py`; `app/config.py`; `app/main.py`, `bootstrap.py`; tests `test_web_settings.py`, `test_attachments.py`, `test_sources.py`, `test_analyzer_llm.py`, `test_llm_storage.py`, `test_web_digest.py`; `scripts/e2e.py`; docs.

### 业务规则
- Test connection failure never writes/overwrites config; success writes only after test passed; key plaintext never rendered/logged.
- Full body stored for all items (safety cap 200k); PDF attachments saved when source provides them (MPFA), deduped by sha256, idempotent; IA has no full text/PDF and says so.
- Attachment paths cannot escape `ATTACHMENTS_DIR`; missing DB row/file returns 404.
- LLM failure -> provisional `Unrated — needs review`, confidence ≤0.55; `heuristic_fallback` provenance retained.

### 自动化测试
- 176 tests total: settings auto-save/non-destructive failure/overwrite protection/save-failure; attachments store safety + repo dedupe + pipeline full text/PDF + web download/IA message; schema v3 migration; prompt cap 30k; fallback Unrated (never silent Ignore).
- E2E: 67 assertions, including real SDK against local mock for 401 and success auto-save.

### 人工验收
- Live DeepSeek `deepseek-flash`: MPFA detail shows `Saved original files` with `cir-20261130-e.pdf` 222.8 KB / SHA-256 / inline download 200; full extracted text 19,891 chars; 25/25 live latest analyses `llm` / `deepseek-flash`; screenshot `live-detail-attachments-desktop.png` reviewed; settings single-button state screenshots refreshed.

### 完成定义
`check.py` + E2E pass; live backfill verified; `LLM_ANALYSIS_CHAIN.md` complete with verbatim prompt; docs/screenshots updated; committed and pushed to GitHub with CI green.


---

## Addendum — T11: Telegram deferred; prompt v2 GUM research; regulator tags

Added after user feedback: move Telegram adaptation to the future plan; deepen GUM business research in the System prompt; stop tagging by geography and tag by regulator instead.

### 目标
A prompt grounded in GUM's real services and client workflows, regulator-based tags in domain/UI/tests, and an honest future backlog for IM.

### 范围
- Design doc `docs/TOKEN_OPTIMIZATION_AND_WHATSAPP_DESIGN.md`: Telegram Bot/single-owner design moved to future W2 (backlog), not current/next implementation; Token W0/W1 remain the active proposal.
- GUM research: public `gumhk.com` pages + business pack → detailed GUM profile embedded in `SYSTEM_PROMPT` (services, clients, obligations, Macau-staff clients, research/communication).
- Prompt v2: `PROMPT_VERSION = "analysis-v2"`; `regulators` output; `why_it_matters` names concrete GUM service/client segment; no geography output/tags.
- Domain: `Regulator` enum (`MPFA`, `IA`, `SFC`, `AMCM`); `AnalysisResult.regulators` (≥1 required when relevant); `tags = business_lines + regulators`; `Geography` removed.
- Schema v4: `regulators_json` + migration backfill from source; legacy `geography` column retained only for DB compatibility.
- Heuristic: source regulator tag (AMCM for AMCM items), no Macau tag.
- Digest/Archive/templates: tag filters now MPF, ORSO, Insurance & Benefits, MPFA, IA, SFC, AMCM.
- Tests/E2E/seed/fixtures/docs updated; live DB migrated and re-analysed; screenshots refreshed.

### 非范围
- Implementing Telegram or any IM channel; implementing token logging/triage (still design-only); `geography` column removal/table rebuild; cross-regulator inference beyond source regulator in heuristic mode.

### 完成定义
`check.py` + E2E pass; live DB migrated to v4 and latest analyses re-run on prompt v2 with regulator tags; docs/LLM chain prompt matches code verbatim; Telegram clearly listed as future plan; commit prepared (push requires fresh GitHub auth).


---

## Addendum — T12: Part 4 backtest and ongoing plan

Added after user requested completing Part 4, testing the latest month first and the previous two months after that passed.

### 目标
Evidence-backed 3-month backtest against manual labels, staged latest-30d → previous-60d, showing caught/missed/wrong items and a production ongoing-running plan.

### 范围
- Backtest module/CLI + golden sets (30d/60d/90d) + Markdown/JSON reports.
- Fixes found by backtest: SFC zero-based pagination, ignored-item word-cap validation, prompt v3/v4 scope/tag refinements.
- Stage 1 latest 30d (48 items, 13 relevant): v2 baseline → v3 → v4 gate 100% recall/precision/rating, 0 false High, 0 fallback.
- Stage 2 previous 60d (67 items, 15 relevant): v4 93.3% recall, 100% precision, 93.3% rating, 0 false High; full 3m 115 items: 96.4% recall, 100% precision, 96.4% rating exact, 0 false High, 0 fallback.
- `docs/part4/PART4_BACKTEST_AND_ONGOING_PLAN.md` + `ONGOING_RUNNING_PLAN.md`; README/ACCEPTANCE/TECHNICAL_CONTRACT updated.

### 非范围
- No scheduler/email/IM dispatch/auth implementation; no AMCM archive pagination; no cross-source duplicate merge; no double-labelled human golden set; no High-relevant item existed in period.

### 自动化测试
183 tests + 67 E2E assertions (backtest scoring/validation, SFC pagination, ignored-item validation, prompt v4 content).

### 完成定义
Backtest reports and golden sets committed; docs consistent; check.py + E2E green; push when GitHub credentials are available.


---

## Addendum — T13: Expanded sources, web-search discovery fallback

Added after user asked to expand sources and consider web search / headless browser as fallback.

### 范围
- MPFA adapter expanded with official JSON listing APIs (`/api/feature/article/data`, `/api/feature/pressrelease/data`) + server-rendered pages: MPF/ORSO circulars, press releases, enforcement news, guidelines latest changes; PDF text/attachments; alias dedupe; tests.
- `python -m app.cli discover --source IA --days 90` uses Google News RSS across multiple IA queries (1.5s delay, discovery-only, verify links; HTTP allowlisted redirects).
- Headless browser evaluated: MPFA needed no browser due official API; IA blocks headless Chromium with Cloudflare (no bypass); policy documented in audit.
- Expanded 3m dataset 133 items (SFC 82, MPFA 19, IA 16, AMCM 16); re-labelled golden sets 58/75/133; reran expanded backtests (recall 97.6%, precision 97.6%, rating exact 90.5%, false High 1, fallback 0, 0 missed High; both manual Highs caught).
- Updated Part 4 report, coverage audit, ongoing plan, README/ACCEPTANCE/LLM chain.

### 验证
191 tests + 67 E2E; live 133/133 `llm`/`deepseek-flash`/`analysis-v4`.

### 未解决
IA circulars/guidelines ingestion (official email subscription/approved browser session), cross-source duplicate merge, rating calibration for blog/commentary items, AMCM historical completeness.


---

## Addendum — T14: Background scheduler + in-app notifications

User request: implement the critical scheduler automation and notify new content directly inside the app.

### 范围
- Schema v5 `notifications` table + repository/port/service; dedupe by `(announcement_id, analysis_id)`.
- `CollectService` callback on newly created/updated analyses; notifications only for relevant non-Ignore items; manual and scheduled runs share the path.
- FastAPI lifespan `CollectionScheduler` (asyncio task + `to_thread` run): weekday 07:45–20:00 HKT / 15 min, otherwise 60 min; configurable env; run-on-start; status on Sources page.
- Nav Notifications badge, `/notifications` inbox, mark-read/open/read-all routes, unread-count JSON and 20s progressive JS polling + toast.
- Tests for service/repository/pipeline/scheduler/UI/config; docs/env updated.

### 验证
202 tests + 67 E2E; local DB migrated v4→v5 (133 announcements preserved); fresh clone after commit.
