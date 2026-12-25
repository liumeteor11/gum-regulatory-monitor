# Part 4 — Source Coverage Audit and Missed High-Impact Items

| | |
|---|---|
| **Status** | Audit completed 2026-12-25 after the user challenged whether 115 items in 3 months is too few |
| **Verdict** | **115 is not the full 3-month universe; it is the output of the prototype's current watch pages. Several material MPFA/IA publications were missed, including at least one High-impact rule change.** |
| **Consequence for Part 4** | The 96.4% recall in `PART4_BACKTEST_AND_ONGOING_PLAN.md` and `backtest_90d_v4.md` is **conditional on the 115 collected items**. It must not be read as full-market recall until sources are expanded and the golden set is re-labelled. |

---

## 1. Why the dataset is 115 items

| Source | Collected (3m) | What the adapter watches | What is missing from the adapter |
|---|---:|---|---|
| **SFC** | 82 | e-Distribution `news` + `circular` search APIs (paginated from `pageNo=0`), detail HTML | `consultation` API exists (checked: latest consultation is Jan 2026, none in Sep–Dec 2026); guidelines/policy statements/speeches are not a separate watched stream. Coverage of news/circulars looks broad. |
| **IA** | 16 | Official RSS (`rss_news_en.xml`) only; headline-only | **Circulars on regulatory matters, guidelines, consultations, Conduct in Focus, CPD/intermediary supervision pages, enforcement news.** IA pages and circular PDFs return Cloudflare blocks to plain HTTP/browser from this network (403); no bypass attempted. |
| **AMCM** | 16 | `home_news` JSON API, latest 5 per each of 4 categories; Chinese content | Regulatory guidelines/notices pages and older items beyond latest-5; no major new Macau insurance/pension rule was found in the Sep–Dec 2026 pages reviewed, but historical completeness is not proven. |
| **MPFA** | 1 | Only `https://www.mpfa.org.hk/en/supervision/mpf-intermediaries/circulars` | **MPF circulars page** (`/info-centre/laws-and-regulations/circulars/mpf`), **ORSO circulars page**, **press releases**, **enforcement news**, **revised MPFA Guidelines / Code on Disclosure** (December 2026), eMPF announcements. The single watched page hides nearly all MPFA activity in the window. |

**Conclusion:** the 115 count is consistent with what the current adapters watch, but it is **not** a complete count of four regulators' announcements. MPFA in particular is materially under-covered (1 item vs multiple relevant press releases/circulars/guidelines/enforcement updates), and IA is RSS-only.

---

## 2. How the search was done

- Direct regulator pages/APIs rendered with HttpClient/Playwright (MPFA sitemap, circular/press-release/guideline/enforcement pages; SFC e-Distribution APIs; AMCM news/rules pages).
- Google News RSS queries for `site:mpfa.org.hk`, `site:ia.org.hk`, `site:amcm.gov.mo` and titles, used to surface IA items that the IA site/Cloudflare blocks from direct retrieval; IA PDF URLs were resolved from indexed links and cross-checked against a trade-press summary ((Re)in Asia, 23 Dec 2026).
- No access control bypass was attempted. IA direct PDF/page fetches return 403; findings for IA are based on indexed title/URL/date plus public reporting, and should be confirmed in the IA portal by a reviewer with normal access/email subscription.

---

## 3. Missed items that matter to GUM (Sep–Dec 2026)

### 3.1 High impact

1. **MPFA — Phase One MPF Full Portability starts 21 December 2026; trustees begin issuing member notices (press release 25 Nov 2026)**
   - Link: <https://www.mpfa.org.hk/en/info-centre/press-releases/20261125>
   - Why it matters to GUM: employees who joined/started jobs on or after 1 May 2025 can transfer MPF derived from **employer mandatory contributions** (in addition to employee contributions) to an MPF scheme of their choice once per calendar year. GUM advises employers on MPF scheme design/trustee selection and supports members with account consolidation/transfer/retirement decisions; trustee notices and member communications are already going out.
   - Estimated impact: **High** — broad change to MPF transfer rights, member advice, trustee notices and GUM's MPF advisory/communication workflow; effective 21 Dec 2026.

2. **MPFA — Four revised MPF Guidelines/Code for Phase One Full Portability (December 2026)**
   - Guidelines page: <https://www.mpfa.org.hk/en/info-centre/laws-and-regulations/guidelines> · brief: <https://www.mpfa.org.hk/en/-/media/files/information-centre/legislation-and-regulations/guidelines/brief-for-website/dec-2026/brief_for_website.pdf>
   - Revised: Guidelines on Election for Transfer of Accrued Benefits (IV.3), **Guidelines on Conduct Requirements for Registered Intermediaries (VI.2)**, Guidelines on Annual Returns to be Delivered by Registered Intermediaries (VI.3), and the Code on Disclosure for MPF Investment Funds.
   - Effective: Code on 18 Dec 2026; Guidelines IV.3/VI.2/VI.3 on 21 Dec 2026 (per MPFA brief).
   - Why it matters to GUM: GUM is a registered MPF intermediary and advises on transfers and fund disclosure; conduct requirements, annual return obligations and disclosure code directly affect its compliance and client advice.
   - Estimated impact: **High** — direct change to GUM's own intermediary conduct/annual return/disclosure obligations and client transfer advice; already effective.

### 3.2 High / Medium impact

3. **IA — Circular on Expectations on Cybersecurity Testing and Incident Notification (18 December 2026, INS/TEC/10/48)**
   - PDF link (Cloudflare-blocked here): <https://www.ia.org.hk/en/legislative_framework/circulars/reg_matters/files/Circular_Expectations_on_Cybersecurity_Testing_and_Incident_Notification.pdf>
   - Public summary: (Re)in Asia, 23 Dec 2026 — “Hong Kong’s Insurance Authority renews cyber warning after attacks on local insurers”; the report states the circular covers **licensed brokers and agencies as well** and reiterates internal controls, security testing and timely incident notification.
   - Why it matters to GUM: if GUM holds IA insurance intermediary/broker permissions, this is a direct supervisory expectation; group medical/corporate insurance and employee-benefits client data are in scope. It also reinforces the same cyber-resilience theme as the MPFA 30 Nov/14 Dec circulars.
   - Estimated impact: **High/Medium** — direct conduct/cyber notification expectations for licensed insurance intermediaries; no new deadline confirmed in the excerpt, but incident-notification readiness is expected now. Needs IA portal confirmation.

4. **MPFA — Enhanced measures to combat false early withdrawal of MPF (press release 28 September 2026)**
   - Link: <https://www.mpfa.org.hk/en/info-centre/press-releases/20260928>
   - Key content: MPFA + eMPF Company stepped up detection/deterrence of fraudulent early-withdrawal applications; claimants may be required to produce **original copies of supporting documents**; withdrawal claim form **MPF(S)-W(O)** updated.
   - Why it matters to GUM: members may ask GUM about early withdrawal/retirement benefits and document requirements; advisers and member-service teams need updated process guidance and fraud-awareness messaging.
   - Estimated impact: **Medium/High** — immediate process/form change affecting member withdrawal claims.

5. **MPFA — ORSO cybersecurity circular (14 December 2026, circular letter SU/COT/2026/002)**
   - Link: <https://www.mpfa.org.hk/en/info-centre/laws-and-regulations/circulars/orso> · PDF: <https://www.mpfa.org.hk/-/media/files/information-centre/legislation-and-regulations/circulars/orso/20261214/heightening-vigilance-against-cybersecurity-risks-and-continuously-strengthening-cybersecurity-resil.pdf>
   - Why it matters to GUM: addresses administrators of ORSO registered schemes on cyber governance, AI-driven threats, incident notification to MPFA and preventive/recovery measures. GUM advises ORSO employers/administrators; the same cyber theme affects ORSO scheme servicing.
   - Estimated impact: **Medium** — direct supervisory expectation for ORSO administrators (GUM's clients/partners); no explicit new deadline.

6. **MPFA — Court ruling on unregistered MPF marketing (press release 3 December 2026)**
   - Link: <https://www.mpfa.org.hk/en/info-centre/press-releases/20261203>
   - Key content: individual convicted of holding himself out as carrying on MPF regulated activities without subsidiary-intermediary registration; fined; MPFA reiterates registration requirement and zero tolerance.
   - Why it matters to GUM: marketing/lead-generation partnerships and referral arrangements must not stray into unregistered MPF regulated activity; a useful compliance/enforcement precedent for GUM's marketing and intermediary oversight.
   - Estimated impact: **Medium** — enforcement precedent/conduct reminder for MPF intermediary marketing.

### 3.3 Low / Medium impact

7. **MPFA — ORSO statutory audit obligations reminder (press release 27 October 2026)**
   - Link: <https://www.mpfa.org.hk/en/info-centre/press-releases/20261027>
   - Why it matters: reminds ORSO administrators and employers of their statutory audit duties after AFRC disciplinary action against an audit firm; relevant to GUM's ORSO employer advisory/governance conversations.
   - Estimated impact: **Low/Medium** — governance reminder for ORSO clients.

8. **MPFA — eMPF one-stop MPF Account Information Enquiry Service (press release/blog 4 October 2026)**
   - Link: <https://www.mpfa.org.hk/en/info-centre/press-releases/20261004>
   - Why it matters: eMPF launched a one-stop account-information enquiry service on 5 October 2026; relevant to GUM's member-services/account-consolidation support (members can obtain trustee/scheme/account/balance information).
   - Estimated impact: **Low/Medium** — service enhancement used in member support.

9. **IA — Conduct in Focus Issue 13 / intermediary conduct and CPD items (Oct–Nov 2026, surfaced via IA-indexed pages)**
   - Items surfaced: “Conduct in Focus Issue 13 Article 5 — Self-Referral Arrangements? They don’t pass ‘The Duck Test’” (16 Nov 2026), “Conduct in Focus Issue 13 Article 1 — Complaint Statistics” (16 Nov 2026), “Continuing Professional Development (CPD) Requirements” (30 Oct 2026), “Supervisory Approach for Licensed Insurance Brokers” (5 Nov 2026), “Premium financing on the rise” (5 Nov 2026).
   - Why it matters: self-referral/remuneration arrangements, complaint handling and CPD are conduct topics for insurance intermediaries/benefits advisers; some page dates may be page-update dates rather than new publications, and direct IA content is Cloudflare-blocked here.
   - Estimated impact: **Low/Medium** — confirm exact IA publication/effective status via IA portal/email subscription.

10. **IA — 20 November 2026 circular INS/TEC/10/48**
    - PDF link (blocked here): <https://www.ia.org.hk/en/legislative_framework/circulars/reg_matters/files/cir_dd_20.11.2026.pdf>
    - Title/content not retrievable without IA access; it is in the same technology/circular series as the 18 Dec cyber circular and should be checked manually.
    - Estimated impact: **Unknown / possibly Medium** — pending manual retrieval.

### 3.4 Not missed / lower-value MPFA items confirmed

- MPFA provisional MPF investment-return data (6 Oct 2026), MPF Statistical Digest (23 Nov 2026), Chairman blogs/speeches, Global Forum/eMPF workshop/awards/appointments — statistical/informational or routine; Low or Ignore under the rubric.
- SFC: 82 news/circular items already include retail fund regime changes (7 Oct, caught as Medium), pension speech (30 Nov, Low), fund circulars/guidance; SFC consultation API shows no Sep–Dec 2026 consultation. No new major SFC item identified as missed in the audit.
- AMCM: no new major insurance/pension rule identified in the Sep–Dec 2026 window beyond the data-security/fraud notices already collected; remaining risk is historical completeness beyond the latest-5 API.

---

## 4. Effect on the Part 4 backtest

The existing 3-month golden set was built **only from the 115 collected cards**: 28 manually relevant, 87 Ignore; v4 caught 27/28 (96.4% recall), 0 false positives, 0 false High, 0 fallback.

Adding the clearly relevant missed items above (at minimum MPFA full portability + revised guidelines, ORSO cyber, false early withdrawal, ORSO audit reminder, unregistered marketing ruling, eMPF enquiry service, IA cyber circular = **8 additional relevant items**, including at least one **High**) changes the picture:

- Manual relevant count ≈ 36 instead of 28.
- Caught relevant remains 27 (those items were never in the collected set), giving **estimated recall ≈ 27/36 = 75%** on the expanded set.
- Missed High: **≥1** (MPFA Phase One Full Portability; IA cyber circular High/Medium).
- Precision on collected items remains 100% and false High 0, but **full-market recall is not 96.4%**.

Therefore:

1. Treat `96.4%` as **“recall on the currently watched-source dataset”**, not overall regulator-universe recall.
2. Expand source coverage, recollect the 3-month dataset, relabel the golden set, and re-run the staged backtest **before** using recall as a go-live gate.
3. Do not tune the prompt to the incomplete golden set; the first expanded backtest should be expected to show lower recall and missed Highs, which is the correct baseline.

---

## 5. Recommended next steps (source expansion)

| Priority | Source | Change | Notes |
|---|---|---|---|
| P0 | MPFA | Add watch pages/parsers for MPF circulars, ORSO circulars, press releases, enforcement news, and guidelines/latest-changes (PDF text for brief/guidelines) | MPFA is the largest blind spot; press-release/circular listing pages are JS-rendered (`/api/feature/article/data` or browser-rendered fallback); guidelines page exposes latest changes and PDF links |
| P0 | IA | Replace/augment RSS with IA circulars/guidelines/consultations/Conduct in Focus/CPD pages via official email subscription or approved browser session; add a manual-link review queue while blocked | IA returns Cloudflare 403 from this network; no bypass; email subscription is the production fallback already in PRD |
| P1 | AMCM | Add insurance rules/notices/circulars pages and pagination/archive checks beyond `home_news` latest 5 | No major Sep–Dec rule found, but historical backtest completeness is unproven |
| P1 | SFC | Add guidelines/policy statements/consultations pages/API checks; keep news+circular API | Consultation API checked: none in window |
| P1 | Backtest CLI | Count known “golden items not collected” as misses in an expanded-set mode; keep current report as watched-source baseline | Prevents missing-item bias in future scoring |
| P2 | Dedupe/tag calibration | Cross-source duplicate linking; tighten ORSO tag conservatism | See main Part 4 report |

Artifacts referenced: `PART4_BACKTEST_AND_ONGOING_PLAN.md`, `backtest_90d_v4.md`, `golden_set_90d.json`, `ONGOING_RUNNING_PLAN.md`.
