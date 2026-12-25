# Part 3 Prototype — Page Design

| | |
|---|---|
| **Status** | Implemented (v0.2 adds the LLM Settings screen) |
| **Version** | 0.2 |
| **Date** | 2026-12-25 |
| **Working language** | English (GUM working language; Chinese source content is summarised into English) |
| **Scope** | 6 screens + 2 error pages, server-rendered, desktop-first with mobile support |

---

## 1. Design direction

**Concept — "The Regulatory Desk."** The product should feel like a trusted internal briefing desk, not a generic admin template: warm paper surfaces, ink-dark text, editorial serif headlines, monospaced metadata, thin rules, and stamped impact labels. The page is the alert digest, so the highest-impact item should be readable before any filtering or clicking.

**Principles**

1. **Answer first, evidence second.** Every card answers: what happened, does it matter, how urgent, what to do next. Evidence and provenance sit one level down on the detail page.
2. **Stamped urgency, not decoration.** High/Medium/Low are text + colour + short reason, never colour alone. No emoji; icons are inline SVG.
3. **Calm density.** One column of briefing cards; metadata is small and quiet; no card-within-card nesting.
4. **Trust through provenance.** Source, published date, analyzer mode and review state are always visible. "Unrated — needs review" is treated as a first-class state, not an error.
5. **Offline-safe.** System fonts only, no external requests, no CDN assets, no client-side framework.

**Tokens (in `static/tokens.css`):**

| Token | Value | Use |
|---|---|---|
| `--paper` | `#F5F1E8` | Page background |
| `--surface` | `#FFFDF8` | Cards, panels |
| `--ink` | `#1B2430` | Primary text |
| `--muted` | `#5F6A75` | Metadata, secondary text |
| `--rule` | `#D6D0C2` | Hairlines, borders |
| `--accent` | `#0E5B57` | Brand teal, links, primary actions, focus ring |
| `--accent-soft` | `#E2EFEC` | Active nav, selected chips |
| `--high` / `--high-soft` | `#B3261E` / `#FAE6E3` | High impact |
| `--medium` / `--medium-soft` | `#9A5B00` / `#FBF0DB` | Medium impact |
| `--low` / `--low-soft` | `#45627A` / `#E9EFF4` | Low impact |
| `--unrated` / `--unrated-soft` | `#69479B` / `#EEE8F8` | Unrated / needs review |
| `--ok` / `--ok-soft` | `#2C6E49` / `#E5F0E9` | Healthy source, approved |
| `--error` / `--error-soft` | `#B3261E` / `#FAE6E3` | Source error, rejected |

**Typography:** display/titles — `"Palatino Linotype", "Book Antiqua", Palatino, Georgia, serif`; body/UI — `"Segoe UI", system-ui, -apple-system, sans-serif`; metadata/code — `"Cascadia Mono", Consolas, "Courier New", monospace`. Type scale: 13 / 14 / 16 / 20 / 28 / 40 px; line height 1.5 body, 1.15 headings.

**Layout:** max-width 1160 px, 24 px gutter; 12-column mental grid collapsed to main + optional 300 px side rail on detail page. Sticky top bar with brand, nav, and primary "Run collection" action. Breakpoints: 1024 px (side rail drops below), 720 px (single column, nav wraps, tables become stacked cards). Touch targets ≥ 40 px. Motion limited to 150 ms colour/transform transitions; respect `prefers-reduced-motion`.

**Iconography:** inline SVG only — arrow-up-right for source link, chevron-right for card link, refresh icon for Run, check/x for review, circle for status. No icon fonts, no emoji.

---

## 2. Navigation & route map

```
Top bar:  GUM · Department of Efficiency  |  Regulatory Update Monitor
          [Digest]  [Archive]  [Sources]  [Settings]        [Run collection]

GET  /                         Digest (default: last 30 days)
GET  /announcements/{id}       Card detail + review panel
GET  /archive                  All items incl. ignored/rejected
GET  /sources                  Source health + recent runs
GET  /settings                 LLM provider settings + encrypted key
GET  /attachments/{id}         Saved original PDF/attachment (inline download)
GET  /digest.md                Markdown alert digest (download)
POST /run                      Run collection -> redirect /sources
POST /announcements/{id}/review   approve | reject | reopen -> redirect detail
POST /settings/test            test connection; success auto-saves, failure shows reason
POST /settings/delete          remove saved config -> redirect /settings
GET  /healthz                  JSON health probe (not in nav)
404 / 500                      Branded error pages
```

Active nav item: teal text + 2 px underline. "Run collection" is the only primary button in the top bar; while running it shows "Running…" and is disabled (server round-trip, no fake progress).

---

## 3. Screen 1 — Digest (`GET /`)

**Purpose:** the alert digest. A reader who opens only this page should see the most urgent changes, why they matter, and what to do.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ GUM · DEPARTMENT OF EFFICIENCY   Regulatory Update Monitor                  │
│ Digest      Archive      Sources                         [↻ Run collection] │
├──────────────────────────────────────────────────────────────────────────────┤
│ ALERT DIGEST · 25 NOV – 25 DEC 2026                  Heuristic mode  [?]   │
│                                                                              │
│ 2 High   4 Medium   6 Low   1 Needs review        [Download .md]            │
│                                                                              │
│ [ All relevant ] [ High 2 ] [ Medium 4 ] [ Low 6 ] [ Needs review 1 ]       │
│ Tags: (All) (MPF) (ORSO) (Insurance & Benefits) (MPFA) (IA) (SFC) (AMCM)  │
│                                                                              │
│ ── HIGH ───────────────────────────────────────────────────────────────────  │
│ ┌──────────────────────────────────────────────────────────────────────────┐ │
│ │ [HIGH]  MPFA · 30 Nov 2026 · Circular                    Pending review │ │
│ │ Heightening Vigilance Against Cybersecurity Risks …                      │ │
│ │ TL;DR  MPFA reminds registered intermediaries to strengthen …            │ │
│ │ High — affects all MPF intermediaries' conduct obligations, effective …  │ │
│ │ Tags: MPF   Insurance & Benefits        [Open card →]   [Source ↗]      │ │
│ └──────────────────────────────────────────────────────────────────────────┘ │
│                                                                              │
│ ── MEDIUM ─────────────────────────────────────────────────────────────────  │
│ ┌──────────────────────────────────────────────────────────────────────────┐ │
│ │ [MEDIUM]  SFC · 17 Dec 2026 · News                        Pending review │ │
│ │ SFC shares latest data on Hong Kong's 2026 markets                       │ │
│ │ TL;DR  …                                                                 │ │
│ │ Medium — information release; no new obligation …                        │ │
│ │ Tags: MPF   Insurance & Benefits        [Open card →]   [Source ↗]      │ │
│ └──────────────────────────────────────────────────────────────────────────┘ │
│  …                                                                           │
│ ── LOW ────────────────────────────────────────────────────────────────────  │
│  …                                                                           │
│ ── NEEDS REVIEW ──────────────────────────────────────────────────────────  │
│  …                                                                           │
│                                                                              │
│ Digest excludes ignored items. 18 items in archive since 25 Nov.             │
└──────────────────────────────────────────────────────────────────────────────┘
```

**Above the fold:** masthead, window + mode, counts, filter row, first High card. If there are no High items, the first group is Medium and a quiet line says "No High-impact items in this window."

**Components**

- **Impact group header:** uppercase section label, hairline rule, count. Order: High, Medium, Low, Needs review. Unrated is never mixed into Low.
- **Digest card:** 2 px left rule coloured by impact; impact badge + reason on first line; source, date, doc type; status pill (`Pending review`, `Approved`, `Rejected`, `Needs review`); title (English; if translated, original title in small muted text beneath); TL;DR; derived tags; actions `Open card` and `Source ↗` (external link opens original, `rel="noopener noreferrer"`). If rejected, card stays visible in the digest list only if filter includes rejected? **Decision:** rejected items are excluded from the default digest (treated as not approved for distribution), remain in Archive and via a "Rejected" filter in Archive. Approved and pending items both show; pending items are labelled "Pending review".
- **Metric strip:** each count is also a filter shortcut; current filter is reflected in the URL query string so refresh/back keeps state.
- **Mode badge:** `LLM analysis` (teal) or `Heuristic mode` (amber) with tooltip/description below; if heuristic, a one-line note: "Keyword-based fallback. Add LLM_API_KEY for plain-English summaries and calibrated ratings."
- **Empty states:**
  - No items at all: "No announcements collected yet." + primary `Run collection` + link "Check source status".
  - Items collected but none relevant in window: "No relevant updates in this window." + link "Open Archive" + "Try 90 days" (sets `?days=90`).
  - Filter returns zero: "No cards match these filters." + `Clear filters`.
  - Window with only ignored items: "All items in this window were ignored as outside GUM's scope." + link to Archive.
- **Window:** displays `DD Mon – DD Mon YYYY` based on `days` param; default 30. A small row of links "30 / 90 days" allows backtest exploration.
- **Markdown export:** `Download .md` links to `/digest.md?days=...` with current filters excluded (full digest). The export includes subject line, window, counts and one block per item.

**Interaction/state:** filters are GET links/forms (no JS required); search submits GET; `Run collection` POSTs `/run`; if a run is triggered from Digest, redirect to `/sources` with flash summary then user clicks back to Digest.

---

## 4. Screen 2 — Card detail (`GET /announcements/{id}`)

**Purpose:** the evidence-backed action card and human review point.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ ← Back to digest                                                             │
│                                                                              │
│ MPFA · CIRCULAR · 30 NOV 2026                                [HIGH]         │
│ Heightening Vigilance Against Cybersecurity Risks and Continuously …         │
│ Original title (if translated): …                                            │
│ High — affects all MPF intermediaries' conduct obligations, effective …     │
│ Tags: [MPF] [Insurance & Benefits]        Status: Pending review            │
│                                                                              │
│ ┌───────────────────────────────────────────────┐  ┌───────────────────────┐ │
│ │ TL;DR                                         │  │ REVIEW                │ │
│ │ …                                             │  │ Prototype review      │ │
│ │                                               │  │ (no authentication)   │ │
│ │ WHAT CHANGED                                  │  │ Reviewer [Demo …    ] │ │
│ │ • …                                           │  │ Note [______________] │ │
│ │ • …                                           │  │ [Approve] [Reject]    │ │
│ │                                               │  │ [Reopen]              │ │
│ │ WHY IT MATTERS TO GUM                         │  │                       │ │
│ │ …                                             │  │ TRIAGE                │ │
│ │                                               │  │ Relevance  Relevant   │ │
│ │ RECOMMENDED ACTION                            │  │ Confidence 0.82       │ │
│ │ …                                             │  │ Analyzer   llm:…      │ │
│ │                                               │  │ Prompt     analysis-v4│ │
│ │ KEY DATES                                     │  │ First seen 25 Dec …   │ │
│ │ Effective 1 Apr 2027 · not stated elsewhere   │  │ Snapshot   a1b2c3d4   │ │
│ │                                               │  │ External   cir-…      │ │
│ │ EVIDENCE                                      │  │                       │ │
│ │ “verbatim quote from source …”                │  │ SOURCE                │ │
│ │ [Open original source ↗]                      │  │ MPFA circular (PDF) ↗ │ │
│ │                                               │  │                       │ │
│ │ ORIGINAL SNAPSHOT (collapsed)                 │  │                       │ │
│ │ [Show extracted text]                         │  │                       │ │
│ └───────────────────────────────────────────────┘  └───────────────────────┘ │
│                                                                              │
│ REVIEW HISTORY                                                               │
│ 25 Dec 2026, 14:05 HKT — Approved by Demo Reviewer — "Looks accurate."      │
└──────────────────────────────────────────────────────────────────────────────┘
```

**Rules**

- **Title:** English `title_en` as H1; if `title_en != original title`, show original title in small muted text.
- **Sections order:** TL;DR → What changed → Why it matters to GUM → Recommended action → Key dates → Evidence → Original snapshot (collapsed `<details>`). Always show all section headings; if a list is empty, show "Not stated in the source."
- **Evidence:** quotes in serif italic with a left rule; each quote has a small "from source" label; if `evidence_basis = title`, label says "Title-only source — full text not collected (IA RSS)". Link to original.
- **Review panel:** reviewer text input default "Demo reviewer"; note textarea; buttons Approve / Reject / Reopen. Reject requires a note (inline error if blank). After POST, redirect back (PRG pattern) and show flash. Show all three buttons but disable invalid transitions (e.g., Reopen only when there is a latest reject/approve; Approve/Reject always available for relevant cards; simplest: show Approve + Reject always and Reopen only after a decision).
- **Ignored item:** no review panel; shows an "Ignored" banner with `relevance_reason`, and a note that it is excluded from the digest. Archive links to it.
- **Provenance:** show analyzer method + model, prompt version, confidence, first seen, snapshot hash (first 12 chars, full in title attr), external ID. This is how a reviewer reproduces the card.
- **Error:** unknown ID → branded 404 with "Back to digest".

---

## 5. Screen 3 — Archive (`GET /archive`)

**Purpose:** searchable record of every collected item, including ignored and rejected.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Archive                                                        [↻ Run collection] │
│ Every collected announcement, including ignored and rejected items.          │
│                                                                              │
│ Search [______________]  Source [All ▾]  Tag [All ▾]  Impact [All ▾]         │
│ Status [All ▾]  [ ] Include ignored (on by default)        [Apply] [Reset]   │
│                                                                              │
│ DATE        SOURCE  TITLE                              TAGS        IMPACT  REVIEW     │
│ 24 Dec 2026 IA      Insurance Authority welcomes …     —           Low     Pending    │
│ 23 Dec 2026 AMCM    … (Chinese original)               AMCM        Ignored —          │
│ 17 Dec 2026 SFC     SFC shares latest data …           MPF …       Medium  Approved   │
│ …                                                                                     │
│ Showing 1–50 of 63                                    [Newer] [Older]                │
└──────────────────────────────────────────────────────────────────────────────┘
```

- Table rows link to the detail page; title is truncated to two lines with a title attribute; source and impact badges are text + colour.
- Filters are GET form parameters; state persists on refresh. `include_ignored` defaults to on for Archive (it is the archive's purpose); user can uncheck.
- Ignored rows: impact badge `Ignored` (muted grey/amber outline), review column `—`, relevance reason in a second muted line.
- Empty archive: "Nothing collected yet." + `Run collection`.
- Mobile: table collapses to stacked records with labelled fields.

---

## 6. Screen 4 — Sources & runs (`GET /sources`)

**Purpose:** prove coverage and observability; show whether the collection actually worked.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Sources & runs                                                 [↻ Run collection] │
│ Last collection: 25 Dec 2026, 14:02 HKT · 3 of 4 sources healthy · 11 new items │
│                                                                              │
│ ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐ ┌────────────┐ │
│ │ IA       ● OK    │ │ MPFA     ● OK    │ │ SFC      ● ERROR │ │ AMCM  ● OK │ │
│ │ RSS · news       │ │ HTML + PDF       │ │ JSON API         │ │ JSON API   │ │
│ │ 8 fetched · 2 new│ │ 8 fetched · 4 new│ │ Connection reset │ │ 8 · 5 new  │ │
│ │ Latest 24 Dec    │ │ Latest 30 Nov    │ │ Last try 14:02   │ │ Latest 23 Dec│
│ │ [Open watch page]│ │ [Open watch page]│ │ [Open watch page]│ │ [Open]     │ │
│ └──────────────────┘ └──────────────────┘ └──────────────────┘ └────────────┘ │
│                                                                              │
│ RECENT RUNS                                                                  │
│ STARTED (HKT)     SOURCE  STATUS   FETCHED  NEW  DURATION  ERROR             │
│ 25 Dec 14:02      AMCM    ok       8        5    0.8s      —                 │
│ 25 Dec 14:02      SFC     error    0        0    20.1s     Connection reset  │
│ …                                                                            │
│                                                                              │
│ HOW IMPACT IS RATED                                                          │
│ High   Changes obligations/licence/conduct/disclosure, ≤30 days or in force  │
│ Medium Guidance/consultation/process change, 31–90 days, one business line   │
│ Low    Informational/narrow, >90 days, statistics/speeches/events             │
│ Unrated  Confidence <0.6 or no supporting evidence → human review             │
└──────────────────────────────────────────────────────────────────────────────┘
```

- Source card status: `OK` (green), `Error` (red with last error), `Never run` (grey). Shows endpoint type, run counts, latest publication date, watch-page link.
- Run collection button posts `/run`; after redirect, a flash banner summarises: "Collection finished: 3 healthy, 1 error, 11 new items." If all sources fail, banner is error-styled and detail is in the runs table.
- Recent runs table: latest 20, newest first; status badge; error message truncated with title.
- If no runs yet, source cards show "Never run" and a primary prompt to run collection.

---

## 7. Screen 5 — LLM settings (`GET /settings`)

**Purpose:** configure a real LLM provider (ChatGPT / OpenAI or DeepSeek first; Custom OpenAI-compatible as fallback), verify the connection before saving, encrypt the API key at rest, and show the effective mode/source clearly.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ CONFIGURATION                                                                │
│ LLM settings                                                                 │
│ Connect ChatGPT / OpenAI or DeepSeek for plain-English summaries, calibrated │
│ impact ratings and the Part 4 backtest. Keys are encrypted before storage.   │
│                                                                              │
│ ┌─ PROVIDER & KEY ──────────────────────────┐ ┌─ CURRENT CONFIGURATION ───┐ │
│ │ Configure an LLM connection               │ │ (● LLM ANALYSIS)           │ │
│ │ [Provider ▾ ChatGPT / OpenAI | DeepSeek | │ │ Source   Saved in app      │ │
│ │   Custom]                                 │ │ Provider DeepSeek          │ │
│ │ hint text for selected provider           │ │ Model    deepseek-flash     │ │
│ │ Base URL [https://api.openai.com/v1     ] │ │ Base URL https://…         │ │
│ │ Model    [gpt-4o-mini                   ] │ │ API key  Saved (encrypted) │ │
│ │ API key  [Paste your API key / leave    ] │ │ Updated  25 Dec 2026       │ │
│ │          blank to keep the saved key     ] │ └────────────────────────────┘ │
│ │ [Test connection]  (success = auto-save)  │ ┌─ HOW THE KEY IS PROTECTED ─┐ │
│ │ [Remove saved settings] (when saved)      │ │ Fernet (AES-128-CBC+HMAC)  │ │
│ └───────────────────────────────────────────┘ │ APP_SECRET_KEY / file …    │ │
│                                               └────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────────┘
```

**Rules**

- Provider order and labels: **ChatGPT / OpenAI** (`https://api.openai.com/v1`; suggestions `gpt-4o-mini`, `gpt-4.1-mini`, `gpt-4o`), **DeepSeek** (`https://api.deepseek.com/v1`; suggestions `deepseek-flash` (default/fast), `deepseek-v4-pro`, `deepseek-chat`, `deepseek-reasoner`), **Custom (OpenAI-compatible)** (Base URL and model required). Selecting a preset fills Base URL/default model and the datalist via progressive-enhancement JS; manual editing always works without JS.
- **Validation (server-side, branded errors):** provider must be one of the three; Base URL must be https (http only for `localhost`/`127.0.0.1`/`::1`), no credentials/query/fragment; model required; first save requires an API key. Blank API key on a later save keeps the existing encrypted key.
- **Encrypted save:** key is encrypted with Fernet before SQLite write; table `llm_config` holds ciphertext only. The API key is never rendered back into an input, status panel, HTML, or logs. Status shows only `Saved (encrypted)` / `From environment` / `Not saved`.
- **Single action — Test connection = test + conditional save:** POST `/settings/test` sends one tiny chat completion through the OpenAI SDK using the submitted values (or the saved key when the key field is blank). **On success it immediately saves the settings (Fernet-encrypted), invalidates the cached collector, and redirects with a success flash that includes the latency/model result. On failure it renders the page with the failure reason and changes nothing — existing saved settings stay intact.** There is no separate Save settings button. Validation failures (provider/URL/model/missing key/undecryptable saved key) are shown in the same failure banner. Error messages map 401 authentication, 403 permission, 404 endpoint/model (with ChatGPT/DeepSeek hints), 429 rate/quota, timeout, connection/DNS/proxy, 400 request, and other HTTP errors without echoing the key. The API-key field is always empty after re-render; the copy tells the user to re-enter it to retry if it was not already saved.
- **Modes & precedence:** saved settings > environment `.env` fallback > heuristic. Saving or removing settings invalidates the cached collection service so the next `collect`/Run uses the new provider. Mode badges across Digest/Sources/Settings reflect the effective mode; a saved-key decryption failure shows a red banner on Settings and a note on Digest, and the user can re-enter the key to recover (no data loss).
- **Remove:** available only when saved settings exist; confirmation prompt (JS enhancement); redirects with flash and falls back to `.env` or heuristic.
- **Security note:** key encryption uses `APP_SECRET_KEY` or the gitignored `data/.secret_key`; the UI explains this and that changing the key requires re-entering the API key.

**States:** not configured (heuristic) · environment fallback · saved config (LLM) · unreadable saved key (error) · save validation error (422) · test success · test failure · removed fallback.

---

## 8. Error pages and global states

- **404:** "This page is not in the record." + explanation + `Back to digest`.
- **500:** "Something went wrong on our side." + "No data was changed. Check the server log or try again." + `Back to digest`. Never leak stack traces.
- **Flash messages:** top of content, dismissible via a link; success (teal), info, error (red). No auto-dismiss.
- **Loading:** server-rendered; only `Run collection` gets a pending label via a tiny progressive-enhancement script (`app.js`), with the form still usable without JS.
- **Long content:** long titles wrap to 3 lines on cards and full on detail; long Chinese titles can break at any character (`overflow-wrap: anywhere`); snapshot text inside `<details>` scrolls with max-height.
- **Accessibility:** semantic landmarks (`header`, `nav`, `main`, `footer`), one H1 per page, visible focus ring (`2px solid var(--accent)` with 2px offset), badges include text, colour contrast ≥ 4.5:1, form labels explicitly associated, error text linked with `aria-describedby`, external links announce "(opens in new tab)" via visually hidden text, no horizontal scroll at 390 px.

---

## 9. Copy and content rules

- UI copy is English, short, active voice, no jargon or hype. Buttons are verbs: `Run collection`, `Download .md`, `Open card`, `Approve`, `Reject`, `Reopen`, `Apply filters`, `Test connection`, `Remove saved settings`. There is no separate Save button on Settings; a successful Test connection saves automatically.
- Impact reason always starts with the level: `High — …`, `Medium — …`, `Low — …`; for Unrated: `Unrated — needs review: …`.
- Empty-state copy always offers the next action.
- Footer on every page: "Prototype for GUM Department of Efficiency · Public regulatory sources only · AI output supports, never replaces, professional judgement." plus link to "How this works" (a short static section/anchor on Sources page or README link).
- Dates: `DD Mon YYYY`; timestamps HKT. Never show raw UTC ISO strings in the UI.

---

## 10. Page-level acceptance criteria

| Page | Must hold |
|---|---|
| Digest | High/Medium/Low/Unrated groups in order; ignored and rejected excluded; counts match visible cards; filters via URL survive refresh; empty states render without error; Markdown export matches on-screen items; mode badge/note reflects effective LLM/heuristic state including saved-key errors. |
| Detail | All fixed sections present; evidence quotes render; original link works; approve/reject/reopen persists after reload; reject without note shows validation error; audit history shows reviewer, action, note, HKT timestamp; **Saved original files** shows downloadable PDF with size/SHA-256 when present and explicitly explains when full text/PDF is unavailable (IA / non-PDF sources); full extracted text and character count are visible in the snapshot. |
| Archive | Ignored items visible with reason; filters combine correctly; pagination works; search matches title/summary; links open detail. |
| Sources | Latest run per source shown; error message visible; recent runs listed; run button triggers collection and flash summary; rating legend present; link to LLM settings. |
| Settings | ChatGPT/OpenAI, DeepSeek and Custom options; provider preset fills Base URL/model; single Test connection button (no Save button); success auto-saves encrypted settings; failure shows reason and does not save or overwrite existing config; blank key keeps saved key on success; key absent from HTML/logs; unreadable saved key shows recovery error; remove falls back correctly; mode badge updates across pages. |
| Global | No external network requests from the page except explicit Test connection; 404/500 branded; keyboard-only navigation works; mobile 390×844 has no horizontal scrolling. |


---

## Addendum — Notifications inbox and scheduler panel

- **Navigation:** `Notifications` link between Digest and Archive with an unread count badge (hidden when zero); updates by server render and 20s in-app polling, which also shows a dismissible toast when new unread items appear.
- **`/notifications`:** inbox of new relevant items created by scheduled or manual collection. Each card shows impact badge, source, created time, title linking to the card, TL;DR message, `Open card` and `Mark as read`; unread cards have an accent left border and `NEW` tag; toolbar has unread/recent count and `Mark all as read`; empty state explains scheduled collection.
- **`/sources`:** adds a **Background scheduler** panel above source cards showing enabled/running/error status, cadence (15 min weekday 07:45–20:00 HKT; 60 min otherwise), last start/finish, next run, last result counts, last error, and a hint when `SCHEDULER_ENABLED=false`.
- **Responsive:** badges/cards/toast stack cleanly at 390px; no horizontal overflow (E2E checked).
