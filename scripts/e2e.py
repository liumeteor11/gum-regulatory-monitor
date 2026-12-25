"""End-to-end browser flow with Playwright against a seeded temp database.

Run from the repo root: python scripts/e2e.py
No regulator or LLM network access is required.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.domain.hashing import content_hash, snapshot_hash  # noqa: E402
from app.domain.models import (  # noqa: E402
    AnalysisMethod,
    AnalysisRecord,
    Announcement,
    BusinessLine,
    DocType,
    EvidenceBasis,
    Impact,
    Regulator,
    ReviewDecision,
    ReviewEvent,
    Source,
    SourceRun,
    SourceRunStatus,
)
from app.infrastructure.db import Database  # noqa: E402
from app.infrastructure.repositories import SqliteRepository  # noqa: E402

SHOTS = ROOT / "docs" / "evidence" / "screenshots"
MOCK_LLM_KEY = "sk-e2e-mock-key"


class _MockLLMHandler(BaseHTTPRequestHandler):
    """Tiny OpenAI-compatible endpoint so E2E can exercise the real SDK path offline."""

    def log_message(self, *args: object) -> None:
        return

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            body = {}
        if self.path.rstrip("/") != "/v1/chat/completions":
            self.send_response(404)
            self.end_headers()
            return
        if self.headers.get("Authorization") != f"Bearer {MOCK_LLM_KEY}":
            payload = {
                "error": {
                    "message": "Incorrect API key provided",
                    "type": "invalid_request_error",
                    "code": "invalid_api_key",
                }
            }
            self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode("utf-8"))
            return
        payload = {
            "id": "chatcmpl-e2e-mock",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": body.get("model", "mock-model"),
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "OK"},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 5, "completion_tokens": 1, "total_tokens": 6},
        }
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode("utf-8"))


def start_mock_llm_server() -> tuple[HTTPServer, int]:
    server = HTTPServer(("127.0.0.1", 0), _MockLLMHandler)
    port = int(server.server_address[1])
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, port


def _port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _analysis(
    announcement_id: str,
    *,
    created_at: datetime,
    relevant: bool,
    impact: Impact,
    business_lines: list[BusinessLine],
    regulators: list[Regulator],
    tags: list[str] | None = None,
) -> AnalysisRecord:
    title = {
        "high-1": "MPF conduct circular",
        "med-1": "ORSO guidance note",
        "rejected-1": "Rejected insurance item",
        "unrated-1": "Macau notice needing review",
        "ignored-1": "Ignored speech",
        "old-high": "Old high outside 30 days",
    }[announcement_id]
    return AnalysisRecord(
        announcement_id=announcement_id,
        relevant=relevant,
        relevance_reason=(
            f"Matches GUM scope: {', '.join(tags or [])}."
            if relevant
            else "Routine notice outside GUM's actionable regulatory scope."
        ),
        title_en=title,
        tldr=f"Summary for {title}.",
        what_changed=["Registered intermediaries must review access controls."] if relevant else [],
        why_it_matters=f"Relevant to GUM because {title}.",
        recommended_action=(
            "Ask Compliance to brief the affected business-line lead."
            if relevant
            else "No action — outside GUM's regulatory scope."
        ),
        key_dates=[],
        business_lines=business_lines,
        regulators=regulators,
        impact=impact,
        impact_reason=(
            f"Unrated — needs review: confidence 0.40 is below 0.60. {title}."
            if impact == Impact.UNRATED
            else f"{impact.value} — test reason for {title}."
        ),
        confidence=0.4 if impact == Impact.UNRATED else (0.85 if relevant else 0.7),
        evidence_quotes=(
            ["registered intermediaries must review access controls"] if relevant else []
        ),
        evidence_basis=EvidenceBasis.CONTENT,
        model_name="seed-fixture",
        prompt_version="e2e-seed",
        analysis_method=AnalysisMethod.HEURISTIC,
        created_at=created_at,
    )


def seed(db_path: Path) -> datetime:
    database = Database(db_path)
    database.initialize()
    repo = SqliteRepository(database)
    now = datetime.now(UTC)

    specs: list[dict[str, object]] = [
        {
            "id": "high-1",
            "source": Source.MPFA,
            "title": "MPF conduct circular",
            "days": 1,
            "impact": Impact.HIGH,
            "lines": [BusinessLine.MPF],
            "regs": [Regulator.MPFA],
            "relevant": True,
            "tags": ["MPF", "MPFA"],
        },
        {
            "id": "med-1",
            "source": Source.MPFA,
            "title": "ORSO guidance note",
            "days": 2,
            "impact": Impact.MEDIUM,
            "lines": [BusinessLine.ORSO],
            "regs": [Regulator.MPFA],
            "relevant": True,
            "tags": ["ORSO", "MPFA"],
        },
        {
            "id": "rejected-1",
            "source": Source.SFC,
            "title": "Rejected insurance item",
            "days": 3,
            "impact": Impact.LOW,
            "lines": [BusinessLine.INSURANCE_BENEFITS],
            "regs": [Regulator.SFC],
            "relevant": True,
            "tags": ["Insurance & Benefits", "SFC"],
        },
        {
            "id": "unrated-1",
            "source": Source.AMCM,
            "title": "Macau notice needing review",
            "days": 4,
            "impact": Impact.UNRATED,
            "lines": [],
            "regs": [Regulator.AMCM],
            "relevant": True,
            "tags": ["AMCM"],
        },
        {
            "id": "ignored-1",
            "source": Source.SFC,
            "title": "Ignored speech",
            "days": 5,
            "impact": Impact.IGNORE,
            "lines": [],
            "regs": [],
            "relevant": False,
            "tags": [],
        },
        {
            "id": "old-high",
            "source": Source.IA,
            "title": "Old high outside 30 days",
            "days": 45,
            "impact": Impact.HIGH,
            "lines": [BusinessLine.INSURANCE_BENEFITS],
            "regs": [Regulator.SFC],
            "relevant": True,
            "tags": ["Insurance & Benefits", "SFC"],
        },
    ]
    stored_ids: dict[str, str] = {}
    for spec in specs:
        published = now - timedelta(days=int(spec["days"]))  # type: ignore[arg-type]
        content = (
            "Registered intermediaries must review access controls and report incidents."
            if spec["relevant"]
            else "Careers and awards notice."
        )
        announcement = Announcement(
            id=str(spec["id"]),
            source=spec["source"],  # type: ignore[arg-type]
            external_id=str(spec["id"]),
            url=f"https://example.org/announcements/{spec['id']}",
            title=str(spec["title"]),
            published_at=published,
            first_seen_at=published,
            language="en",
            doc_type=DocType.CIRCULAR,
            raw_content=content,
            content_hash=content_hash(content),
            snapshot_hash=snapshot_hash(
                str(spec["title"]), content, f"https://example.org/{spec['id']}"
            ),
            metadata={},
        )
        _, stored = repo.upsert_announcement(announcement)
        stored_ids[str(spec["id"])] = stored.id
        repo.add_analysis(
            _analysis(
                stored.id,
                created_at=published + timedelta(minutes=5),
                relevant=bool(spec["relevant"]),
                impact=spec["impact"],  # type: ignore[arg-type]
                business_lines=spec["lines"],  # type: ignore[arg-type]
                regulators=spec["regs"],  # type: ignore[arg-type]
                tags=spec["tags"],  # type: ignore[arg-type]
            )
        )

    repo.add_review(
        ReviewEvent(
            announcement_id=stored_ids["med-1"],
            action=ReviewDecision.APPROVE,
            reviewer="Seed reviewer",
            note="Already checked",
            created_at=now - timedelta(hours=3),
        )
    )
    repo.add_review(
        ReviewEvent(
            announcement_id=stored_ids["rejected-1"],
            action=ReviewDecision.REJECT,
            reviewer="Seed reviewer",
            note="Not relevant",
            created_at=now - timedelta(hours=2),
        )
    )
    repo.add_source_run(
        SourceRun(
            source=Source.IA,
            started_at=now - timedelta(hours=3),
            finished_at=now - timedelta(hours=3) + timedelta(seconds=2),
            status=SourceRunStatus.OK,
            fetched_count=8,
            new_count=8,
            duration_ms=2000,
        )
    )
    repo.add_source_run(
        SourceRun(
            source=Source.MPFA,
            started_at=now - timedelta(hours=2),
            finished_at=now - timedelta(hours=2) + timedelta(seconds=1),
            status=SourceRunStatus.OK,
            fetched_count=1,
            new_count=1,
            duration_ms=1000,
        )
    )
    repo.add_source_run(
        SourceRun(
            source=Source.SFC,
            started_at=now - timedelta(hours=1),
            finished_at=now - timedelta(hours=1) + timedelta(seconds=1),
            status=SourceRunStatus.ERROR,
            fetched_count=0,
            new_count=0,
            error_message="connection reset by peer",
            duration_ms=1000,
        )
    )
    return now


def wait_for_health(base_url: str, proc: subprocess.Popen[bytes], timeout: float = 25.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited early with code {proc.returncode}")
        try:
            with urllib.request.urlopen(f"{base_url}/healthz", timeout=1) as response:
                if response.status == 200:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError("server did not become healthy in time")


def main() -> int:
    try:
        from playwright.sync_api import Page, sync_playwright
    except ImportError:
        print("Playwright is not installed. Run: pip install -r requirements-dev.txt")
        return 2

    SHOTS.mkdir(parents=True, exist_ok=True)
    port = _port()
    base = f"http://127.0.0.1:{port}"
    tmp = tempfile.TemporaryDirectory(prefix="gum-e2e-")
    tmp_path = Path(tmp.name)
    db_path = tmp_path / "e2e.db"
    seed(db_path)

    env = os.environ.copy()
    env["DATABASE_PATH"] = str(db_path)
    env["LLM_API_KEY"] = ""
    env["APP_ENV"] = "test"
    log_path = tmp_path / "server.log"
    log_file = log_path.open("wb")
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=str(ROOT),
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )

    def check(condition: bool, message: str) -> None:
        if not condition:
            raise AssertionError(message)
        print(f"PASS  {message}", flush=True)

    page: Page | None = None
    mock_server: HTTPServer | None = None
    failure_shot = SHOTS / "e2e_failure.png"
    try:
        wait_for_health(base, proc)
        mock_server, mock_port = start_mock_llm_server()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            page = context.new_page()
            page.set_default_timeout(30_000)

            # 1. Digest renders, excludes ignored/rejected/old, groups in order.
            page.goto(f"{base}/", wait_until="networkidle")
            body = page.locator("body").inner_text()
            check("What changed for GUM" in body, "digest page renders")
            check("MPF conduct circular" in body, "High card is visible")
            check("ORSO guidance note" in body, "Medium card is visible")
            check("Macau notice needing review" in body, "Needs review card is visible")
            check("Rejected insurance item" not in body, "rejected card is excluded from digest")
            check("Ignored speech" not in body, "ignored card is excluded from digest")
            check("Old high outside 30 days" not in body, "45-day-old card is outside window")
            check(
                body.index("MPF conduct circular") < body.index("ORSO guidance note"),
                "High group appears before Medium",
            )
            page.screenshot(path=str(SHOTS / "digest-desktop.png"), full_page=True)

            # 2. Filter to High via chip, then reset.
            page.goto(f"{base}/", wait_until="networkidle")
            page.locator(".filter-bar a.chip").filter(has_text="High").click()
            page.wait_for_url("**/?impact=High")
            check(page.locator(".card").count() == 1, "High filter shows one card")
            check(
                "MPF conduct circular" in page.locator("main").inner_text(),
                "High filter keeps the High card",
            )
            page.locator(".filter-bar a.chip").filter(has_text="All").first.click()
            page.wait_for_url(f"{base}/")
            check(page.locator(".card").count() == 3, "clearing filter restores three digest cards")

            # 3. Open card, reject without note (validation), then approve with note.
            page.locator(".card-title a").first.click()
            page.wait_for_url("**/announcements/*")
            detail = page.locator("main").inner_text()
            for label in [
                "TL;DR",
                "What changed",
                "Why it matters to GUM",
                "Recommended action",
                "Evidence",
                "Triage",
                "Review",
            ]:
                check(label.casefold() in detail.casefold(), f"detail page shows {label}")
            page.get_by_role("button", name="Reject", exact=True).click()
            check(
                "A rejection note is required." in page.locator("main").inner_text(),
                "reject without note shows validation error",
            )
            page.locator("#note").fill("Verified against the source in E2E.")
            page.get_by_role("button", name="Approve", exact=True).click()
            page.wait_for_load_state("networkidle")
            check(
                "Review recorded: Approve by Demo reviewer." in page.locator("main").inner_text(),
                "approve redirects with confirmation flash",
            )
            check(
                "Approved" in page.locator(".detail-header").inner_text(), "status becomes Approved"
            )
            page.reload(wait_until="networkidle")
            after_reload = page.locator("main").inner_text()
            check(
                "Approved" in page.locator(".detail-header").inner_text(),
                "Approved survives reload",
            )
            check(
                "Verified against the source in E2E." in after_reload,
                "review history shows the note",
            )
            check("Demo reviewer" in after_reload, "review history shows the reviewer")
            page.screenshot(path=str(SHOTS / "detail-desktop.png"), full_page=True)

            # 4. Reject an Unrated card with a note; it disappears from the digest.
            page.goto(f"{base}/?impact=Unrated", wait_until="networkidle")
            page.locator(".card-title a").first.click()
            page.wait_for_url("**/announcements/*")
            page.locator("#note").fill("Needs translation and a second look.")
            page.get_by_role("button", name="Reject", exact=True).click()
            page.wait_for_load_state("networkidle")
            check(
                "Rejected" in page.locator(".detail-header").inner_text(), "reject updates status"
            )
            check(
                "Review recorded: Reject by Demo reviewer." in page.locator("main").inner_text(),
                "reject redirects with confirmation flash",
            )
            page.goto(f"{base}/", wait_until="networkidle")
            check(
                "Macau notice needing review" not in page.locator("main").inner_text(),
                "rejected card is removed from the digest",
            )
            check(
                "MPF conduct circular" in page.locator("main").inner_text(),
                "approved High card remains in the digest",
            )

            # 5. Archive includes ignored item with reason, and search works.
            page.goto(f"{base}/archive", wait_until="networkidle")
            archive_text = page.locator("main").inner_text()
            check("Ignored speech" in archive_text, "archive includes ignored item")
            check("Ignored:" in archive_text, "archive shows the ignore reason")
            check("Rejected insurance item" in archive_text, "archive includes rejected item")
            page.screenshot(path=str(SHOTS / "archive-desktop.png"), full_page=True)
            page.locator("#archive-q").fill("ORSO")
            page.get_by_role("button", name="Apply filters").click()
            page.wait_for_url("**/archive?*q=ORSO*")
            filtered = page.locator("main").inner_text()
            check("ORSO guidance note" in filtered, "archive search finds ORSO item")
            check(
                "MPF conduct circular" not in filtered, "archive search excludes non-matching item"
            )

            # 6. Sources page shows health and recent runs.
            page.goto(f"{base}/sources", wait_until="networkidle")
            sources_text = page.locator("main").inner_text()
            sources_cf = sources_text.casefold()
            check("2 of 4 sources healthy" in sources_cf, "sources page summarises health")
            check(
                "healthy" in sources_cf and "error" in sources_cf,
                "sources page shows health states",
            )
            check("never run" in sources_cf, "sources page shows never-run state")
            check("connection reset by peer" in sources_text, "sources page shows run error detail")
            check("How impact is rated" in sources_text, "sources page shows rating legend")
            page.screenshot(path=str(SHOTS / "sources-desktop.png"), full_page=True)

            # 7. LLM settings: single Test connection action (auto-save on success only).
            page.goto(f"{base}/settings", wait_until="networkidle")
            check("LLM settings" in page.locator("main").inner_text(), "settings page renders")
            check(
                page.get_by_role("button", name="Save settings").count() == 0,
                "no separate Save settings button",
            )
            check(
                page.locator("form[data-settings-form]").get_attribute("action")
                == "/settings/test",
                "settings form posts to Test connection",
            )
            page.select_option("#llm-provider", "deepseek")
            check(
                page.input_value("#llm-base-url") == "https://api.deepseek.com/v1",
                "DeepSeek preset fills Base URL",
            )
            check(
                page.input_value("#llm-model") == "deepseek-flash",
                "DeepSeek preset fills default model",
            )

            # 7a. Missing key: test fails with a clear reason and nothing is saved.
            page.get_by_role("button", name="Test connection", exact=True).click()
            page.wait_for_load_state("networkidle")
            missing_key_text = page.locator("main").inner_text()
            check("Connection test failed" in missing_key_text, "missing key shows test failure")
            check(
                "API key is required to test the connection." in missing_key_text,
                "missing key failure explains the reason",
            )
            check(
                "Settings were not saved." in missing_key_text,
                "failed test says settings were not saved",
            )

            # 7b. Wrong key against the local OpenAI-compatible mock -> real SDK 401 mapping.
            page.select_option("#llm-provider", "custom")
            page.locator("#llm-base-url").fill(f"http://127.0.0.1:{mock_port}/v1")
            page.locator("#llm-model").fill("mock-model")
            wrong_key = "sk-e2e-wrong-key"
            page.locator("#llm-api-key").fill(wrong_key)
            page.get_by_role("button", name="Test connection", exact=True).click()
            page.wait_for_load_state("networkidle")
            failed_text = page.locator("main").inner_text()
            check("Connection test failed" in failed_text, "401 failure shows test failure")
            check(
                "Authentication failed" in failed_text and "401" in failed_text,
                "401 failure reason is shown",
            )
            check("Settings were not saved." in failed_text, "401 failure does not save")
            check(wrong_key not in page.content(), "failed key is not rendered back")

            # 7c. Correct key -> test passes and auto-saves encrypted settings.
            page.locator("#llm-api-key").fill(MOCK_LLM_KEY)
            page.get_by_role("button", name="Test connection", exact=True).click()
            page.wait_for_load_state("networkidle")
            settings_saved = page.locator("main").inner_text()
            settings_saved_cf = settings_saved.casefold()
            check("Connection test passed" in settings_saved, "successful test shows confirmation")
            check(
                "Settings saved (encrypted)" in settings_saved,
                "successful test auto-saves settings",
            )
            check(
                "llm analysis" in settings_saved_cf
                and "saved in app (encrypted)" in settings_saved_cf,
                "auto-saved settings switch app to LLM mode",
            )
            check("mock-model" in settings_saved, "saved model is shown in current configuration")
            check(MOCK_LLM_KEY not in page.content(), "saved API key is not rendered back")
            page.screenshot(path=str(SHOTS / "settings-saved-desktop.png"), full_page=True)

            # 7d. Remove saved settings -> back to heuristic mode.
            page.on("dialog", lambda dialog: dialog.accept())
            page.get_by_role("button", name="Remove saved settings", exact=True).click()
            page.wait_for_load_state("networkidle")
            check(
                "Saved LLM settings removed." in page.locator("main").inner_text(),
                "removing saved settings shows confirmation",
            )
            check(
                "heuristic mode" in page.locator("main").inner_text().casefold(),
                "removing saved settings restores heuristic mode",
            )

            # 8. Markdown digest matches current state and is downloadable.
            digest_response = context.request.get(f"{base}/digest.md")
            check(digest_response.ok, "digest.md endpoint returns 200")
            markdown = digest_response.text()
            check("GUM Regulatory Update Digest" in markdown, "markdown digest has subject")
            check("MPF conduct circular" in markdown, "markdown digest includes approved High card")
            check("Rejected insurance item" not in markdown, "markdown excludes rejected card")
            check("Ignored speech" not in markdown, "markdown excludes ignored item")
            check(
                "Macau notice needing review" not in markdown,
                "markdown excludes newly rejected card",
            )

            # 9. Mobile viewport: no horizontal overflow and key controls visible.
            mobile = browser.new_context(viewport={"width": 390, "height": 844})
            mpage = mobile.new_page()
            mpage.set_default_timeout(10_000)
            mpage.goto(f"{base}/", wait_until="networkidle")
            overflow = mpage.evaluate(
                "() => document.documentElement.scrollWidth > window.innerWidth + 1"
            )
            check(not overflow, "mobile digest has no horizontal overflow")
            check(
                mpage.get_by_role("button", name="Run collection").is_visible(),
                "mobile Run collection is visible",
            )
            mpage.screenshot(path=str(SHOTS / "digest-mobile.png"), full_page=False)
            mpage.goto(f"{base}/sources", wait_until="networkidle")
            overflow_sources = mpage.evaluate(
                "() => document.documentElement.scrollWidth > window.innerWidth + 1"
            )
            check(not overflow_sources, "mobile sources page has no horizontal overflow")
            mpage.screenshot(path=str(SHOTS / "sources-mobile.png"), full_page=False)
            mpage.goto(f"{base}/archive", wait_until="networkidle")
            overflow_archive = mpage.evaluate(
                "() => document.documentElement.scrollWidth > window.innerWidth + 1"
            )
            check(not overflow_archive, "mobile archive has no horizontal overflow")
            mpage.screenshot(path=str(SHOTS / "archive-mobile.png"), full_page=False)

            browser.close()
        print("\nE2E: PASS", flush=True)
        return 0
    except Exception as exc:
        print(f"\nE2E: FAIL — {type(exc).__name__}: {exc}", flush=True)
        if page is not None:
            try:
                page.screenshot(path=str(failure_shot), full_page=True)
                print(f"failure screenshot: {failure_shot}", flush=True)
            except Exception:
                pass
        try:
            log_file.flush()
            tail = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
            if tail:
                print("--- server log tail ---", flush=True)
                print("\n".join(tail), flush=True)
        except Exception:
            pass
        return 1
    finally:
        if mock_server is not None:
            mock_server.shutdown()
            mock_server.server_close()
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        log_file.close()
        tmp.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
