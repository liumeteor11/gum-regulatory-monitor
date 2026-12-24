# Part 3 Prototype — Acceptance Evidence

| | |
|---|---|
| **Status** | T0–T9 complete (Part 3 + encrypted LLM settings); real DeepSeek `deepseek-flash` live verification passed; GitHub remote updated in delivery commit |
| **Date** | 2026-12-25 (HKT) |
| **Repository** | `https://github.com/liumeteor11/gum-regulatory-monitor` (public) · tag `part3-prototype-v1` |
| **Scope** | PRD v0.5 vertical slice — Part 3 prototype + T9 encrypted LLM settings (Technical Contract v0.2 addendum) |
| **Evidence owner** | AI execution under user-confirmed Technical Contract v0.1 + v0.2 addendum |

> Rule: only what was actually run or viewed is marked verified. Unverified items are listed in §7.

---

## 1. Part 3 requirement traceability

| Requirement | What was built | Evidence | Status |
|---|---|---|---|
| Collect announcements from at least 2 of 4 regulators | 4 adapters: IA official RSS, MPFA circular listing + PDF text, SFC e-Distribution JSON API + detail, AMCM news JSON API | Live smoke §3: 4/4 healthy, 25 items; fixture tests for every parser | **Verified live (4/4)** |
| Summarise each announcement in plain English | LLM prompt v1 + schema validation + heuristic fallback; fixed card sections TL;DR / What changed / Why it matters / Recommended action | LLM path verified with fake-client unit tests; live demo ran in heuristic mode (no API key) → English sources summarised, Chinese AMCM items explicitly `Unrated — needs review` | **Partial (see §7: no live LLM call)** |
| Tag affected business line (MPF, ORSO, Insurance & Benefits, Macau) | Enumerated `business_lines` + `geography`; `Macau` derived into display tags; validator requires ≥1 tag for relevant items | Unit tests (`test_domain_rules.py`), parser fixtures, live digest shows MPF / ORSO / Insurance & Benefits / Macau | **Verified** |
| Rate impact High/Medium/Low with a short reason | Rubric in prompt; heuristic classifier; `confidence < 0.6` or missing evidence ⇒ `Unrated — needs review`; never auto-Low | Unit tests for caps, evidence, confidence, title-only rules; live digest + E2E cards | **Verified (heuristic live; LLM unit-tested)** |
| Produce an alert digest (email, Teams or simple page) | Digest page with impact groups, filters, counts, empty states; card detail; searchable archive; sources/runs; Markdown export `/digest.md` | Web tests + E2E + visual review; screenshots in `docs/evidence/screenshots/` | **Verified** |
| Human review / audit (PRD §5.6, lightweight prototype scope) | Approve / Reject / Reopen with note (reject requires note); append-only review history; ignored items excluded | Unit tests + web tests + E2E approve/reject/reopen flows | **Verified** |
| Idempotent collection, failure isolation, persistence | Unique `(source, external_id)`, content-hash skip, per-source error isolation, SQLite reopen test | Integration tests; live second run: 0 new / 0 analysed; run 1 first live: 25 new / 25 analysed | **Verified** |
| T9 — LLM settings UI, ChatGPT / DeepSeek presets, test connection, encrypted save, errors | `/settings` page, `LLMConfigService`, `FernetSecretBox`, `OpenAICompatibleTester`, schema v2 `llm_config`, env fallback, runtime analyzer resolution | 53 new tests (169 total), 9 new E2E assertions (57 total), real OpenAI SDK vs local mock (success + 401), **real DeepSeek `deepseek-flash` connection test + 25/25 live items analysed via LLM**, settings screenshots, DB ciphertext check | **Verified live (DeepSeek `deepseek-flash`)** |

---

## 2. Automated verification

Commands run from the repo root on Windows (Python 3.14.0 local; project targets `>=3.12`, CI uses 3.12):

| Command | Result |
|---|---|
| `python scripts/check.py` | **PASS** — format, Ruff lint, mypy (38 source files), 169 unit/integration/web tests, compileall |
| `python scripts/e2e.py` | **PASS** — 57 browser assertions; Chromium; seeded temp DB; desktop 1280×900 + mobile 390×844; includes settings preset/validation/encrypted save/remove; screenshots saved |
| Fresh-clone smoke (commit `307e904`, after T9) | **PASS** — cloned to a temp dir, created a clean `.venv`, `pip install -r requirements-dev.txt` (including `cryptography`) succeeded, `python scripts/check.py` passed 169 tests (one third-party Starlette/anyio deprecation warning, no failures) |
| GitHub remote delivery | **PASS** — public repo created; `main` + tag `part3-prototype-v1` pushed; `git ls-remote origin` verified remote `main` equals local `HEAD`; GitHub Actions CI workflow passed on the pushed commits |
| `python -m ruff format .` / `ruff check .` | PASS (used before gates) |
| `git diff --check` | clean before commits |

Test inventory (169 passing):

- Domain & text: word caps, tag derivation, evidence normalisation, hashing, Unrated rules, title-only exceptions.
- Repository & migration: upsert/dedupe/update, latest analysis, append-only reviews, source runs, reopen persistence, newer-schema failure, **v1→v2 migration with data preservation**, `llm_config` CRUD.
- Sources: fixture parsers for IA RSS, MPFA HTML (+ PDF failure path), SFC search/detail/partial failure, AMCM JSON; HTTP allowlist/retry/403/redirect/size/JSON tests.
- Analyzers: heuristic determinism and degraded Chinese mode; LLM valid/repair/fallback/timeout/evidence/confidence tests (fake client, no network).
- Services: collect pipeline idempotency/change detection/failure isolation/recovery; digest grouping/filters/Markdown; archive filters/pagination; review rules; source health.
- **LLM settings (53 new tests)**: Fernet roundtrip/key-file/env-key/invalid-key errors; provider presets/order; Base URL/provider/model validation; encrypted save; blank-key retention; env fallback/precedence; corrupt-key detection/recovery; runtime resolution saved > env > heuristic + analyzer construction; connection tester success/empty choices and 401/403/404/429/400/timeout/connection/500 mapping without key leakage; settings web flows (save/test/remove/env/corrupt/validation/no key in HTML or DB plaintext).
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
- **Stored state after real LLM run:** 25 cards, latest analyses `{'llm': 25}`, models `{'deepseek-flash': 25}`; impacts `Ignore 17, Low 8` (0 Unrated); evidence basis `title 8, content 17`; tags `Macau 8, Insurance & Benefits 4, MPF 4, ORSO 1`; default 30-day digest: Low 7, pending 7, ignored 11.
- **Quality spot-checks:**
  - MPFA cybersecurity circular: plain-English TL;DR, MPF tag, 3 verbatim quotes, board-oversight action and key dates; rating observed **Medium** in the direct sample call and **Low** after full re-run (temperature 0.1; the LLM re-rated the reminder as reiterating existing guidance with no new obligations). This variance is an honest Part 4 backtest finding — human review still matters.
  - AMCM Bond Connect “Southbound Trading” item (Chinese): title translated to English (`Bond Connect "Southbound Trading" Officially Extends to the Macau Bond Market`), TL;DR in English, correctly rated **Ignore** as bond-market infrastructure outside GUM's MPF/ORSO/insurance scope, with two verbatim Chinese quotes preserved as evidence.
  - IA title-only items: summaries explicitly state that only the headline is available; `evidence_basis = title`; no invented detail.
- **Security:** the key appears only inside the local encrypted DB row; page HTML, logs and repository files do not contain it (tests assert key absence in responses; redacted output scripts never print it). Remove the saved settings in `/settings` to return to heuristic mode.

**Observed source caveats (honest limits):**

- IA pages return Cloudflare 403 to plain HTTP; only the official RSS is used, headline-only (`evidence_basis = title`). No bypass attempted.
- MPFA public site reset connections intermittently during research; the HttpClient retries transient failures. Only one circular fell inside the 90-day window at run time; the adapter parses the dated PDF list and extracts PDF text (12,000-char cap).
- SFC detail calls are best-effort; search results are kept if detail fails. The 8 SFC items collected in this window included low-value news items that heuristic mode mostly ignored.
- AMCM API returns at most the latest 5 items per category (4 categories); the adapter collected 8 (2 categories × 5, limited to 8). Chinese content is marked Unrated until an LLM key is configured.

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
| `live-settings-desktop.png`, `live-settings-mobile.png` | Live Settings page with real saved DeepSeek `deepseek-flash` config: LLM analysis, encrypted key, no key shown; mobile layout |
| `live-digest-llm-viewport.png`, `live-digest-llm-desktop.png`, `live-detail-llm-desktop.png` | Live digest and detail after 25-item real LLM re-analysis: LLM summaries, `llm · deepseek-flash` provenance, evidence, title-only IA handling |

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

**Not manually verified:** a real ChatGPT/DeepSeek network call with a live key (pending user key in `/settings`), full keyboard-only walkthrough, screen-reader pass, Firefox/WebKit rendering, print stylesheet. See §7.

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
| LLM rating variance | MPFA cybersecurity circular rated **Medium** in one sample call and **Low** in the full re-run (temperature 0.1, same model) | Human review/Part 4 calibration still required; stored analyses are versioned and re-analysis appends a new version; the UI/provenance records model & prompt version |
| LLM settings access control | `/settings` has no login in the prototype (consistent with the no-auth review form) | Local demo only; production should put settings behind admin auth/RBAC and keep `APP_SECRET_KEY` in a secret manager |
| Live DeepSeek key storage | Stored encrypted in local `data/app.db` (gitignored) with generated `data/.secret_key` (gitignored); not committed; remove via `/settings` | Rotate the key if it was shared in chat or after evaluation; keep the encryption key out of backups/logs |
| IA full text | Cloudflare blocks plain HTTP; only official RSS headlines are used | Summaries/evidence are title-only; `evidence_basis=title` shown on the card |
| MPFA coverage | One watch page (circulars to MPF intermediaries) in the prototype, not the full ~20-page set | Sparse recent volume (1 item in 90 days at run time); no ORSO-specific page yet |
| AMCM coverage | API returns latest 5 items per category; Chinese content | Backtest coverage limited; no full archive paging |
| SFC relevance noise | Heuristic keyword mode ignores financial-news items that a human might consider Low | With an LLM key the relevance rubric applies; otherwise review Archive for ignored SFC items |
| Dispatch and SLA | No email/Teams send, scheduler, 4-hour SLA, escalation ladder or two-state fan-out | Out of Part 3 scope; documented in Technical Contract non-goals |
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
- [x] `python scripts/check.py` and `python scripts/e2e.py` pass on the delivered tree (169 tests, 57 E2E assertions).
- [x] Fresh clone + clean venv install + `check.py` passes (baseline commit `762cdb5`; re-run for T9 delivery).
- [x] Evidence screenshots reviewed; defects fixed; no secrets/DB/venv tracked.
- [x] T9: `/settings` supports ChatGPT/OpenAI + DeepSeek presets, test connection, encrypted save, clear errors, env fallback and removal; key plaintext never rendered/logged; v1→v2 migration preserves data.
- [x] T9 real LLM: DeepSeek `deepseek-flash` connection test passed; 25/25 live items re-analysed with `llm` (`deepseek-flash`); live digest/detail/settings screenshots reviewed.
- [x] Remote GitHub `main` SHA equals local `HEAD`; tag `part3-prototype-v1` pushed and verified — public repo at `https://github.com/liumeteor11/gum-regulatory-monitor` (re-verified after T9 push).
- [x] Known limitations stated plainly above.
