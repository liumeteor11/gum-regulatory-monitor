# GUM Regulatory Update Monitor — Part 3 Prototype

An internal briefing desk that collects public announcements from four regulators (IA, MPFA, SFC, AMCM), turns them into plain-English, tagged, impact-rated action cards, and publishes a reviewable alert digest.

> **Status:** Part 3 prototype in progress. Quickstart and screenshots are finalised at T8; the technical contract, page design, task breakdown and engineering setup live in [`docs/`](docs/).

## Documents

- [Technical contract](docs/TECHNICAL_CONTRACT.md)
- [Page design](docs/PAGE_DESIGN.md)
- [Task breakdown](docs/TASKS.md)
- [Engineering setup](docs/ENGINEERING_SETUP.md)

## Quickstart (development)

```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash
pip install -r requirements.txt -r requirements-dev.txt
python -m app.cli serve         # added in T4
python scripts/check.py         # quality gate
```

## Scope of the prototype

- Collects live from IA (official RSS), MPFA (circular listing + PDF text), SFC (e-Distribution JSON API), and AMCM (news JSON API).
- Summarises, tags (MPF, ORSO, Insurance & Benefits, Macau) and rates impact (High / Medium / Low with reason; low confidence becomes `Unrated — needs review`).
- Produces a digest page, card detail pages, searchable archive, source-health page and Markdown digest.
- Does **not** include email/Teams dispatch, scheduling, SLA escalation, authentication or production deployment; those are v1 production scope in the PRD.
