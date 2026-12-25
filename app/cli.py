"""Command-line entry points: collect, digest, serve."""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.application.backtest import (
    evaluate_backtest,
    load_golden_set_file,
    render_backtest_markdown,
    row_issues,
)
from app.application.collect import CollectionSummary
from app.application.digest import render_markdown
from app.bootstrap import build_collect_service, build_digest_service, build_repository
from app.config import Settings
from app.domain.models import Source
from app.domain.timeutil import ensure_utc
from app.infrastructure.http import HttpClient
from app.infrastructure.sources.websearch import (
    DISCOVERY_QUERIES,
    DiscoveryCandidate,
    GoogleNewsRSSDiscovery,
    render_discovery_markdown,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description="GUM Regulatory Update Monitor — Part 3 prototype",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    collect = sub.add_parser("collect", help="Fetch, deduplicate, analyse and store announcements")
    collect.add_argument("--days", type=int, default=None, help="Lookback window (default: env)")
    collect.add_argument("--limit", type=int, default=None, help="Items per source (default: env)")
    collect.add_argument(
        "--source",
        action="append",
        choices=[source.value for source in Source],
        help="Limit to one source; repeat to select several (default: all)",
    )
    collect.add_argument(
        "--reanalyze", action="store_true", help="Append a fresh analysis for every fetched item"
    )

    backtest = sub.add_parser(
        "backtest", help="Score stored analyses against a manual golden-set JSON file"
    )
    backtest.add_argument(
        "--days", type=int, default=90, help="Backtest window in days (default: 90)"
    )
    backtest.add_argument(
        "--as-of",
        default=None,
        help="Window end as ISO datetime (or YYYY-MM-DD = 23:59 HKT); default now UTC",
    )
    backtest.add_argument("--labels", type=Path, required=True, help="Golden-set JSON file")
    backtest.add_argument("--out", type=Path, default=None, help="Write Markdown report to file")
    backtest.add_argument(
        "--json-out", type=Path, default=None, help="Write machine-readable summary JSON"
    )
    backtest.add_argument("--title", default=None, help="Report title override")

    discover = sub.add_parser(
        "discover",
        help="Web-search discovery fallback (Google News RSS; discovery-only, not full text)",
    )
    discover.add_argument(
        "--source",
        choices=["IA", "MPFA", "SFC", "AMCM"],
        default="IA",
        help="Source preset",
    )
    discover.add_argument("--query", default=None, help="Override the search query")
    discover.add_argument("--days", type=int, default=90, help="Lookback window in days")
    discover.add_argument("--limit", type=int, default=30, help="Max candidates (default 30)")
    discover.add_argument("--out", type=Path, default=None, help="Write Markdown candidates")
    discover.add_argument("--json-out", type=Path, default=None, help="Write JSON candidates")

    digest = sub.add_parser("digest", help="Print or write the Markdown alert digest")
    digest.add_argument("--days", type=int, default=30, help="Digest window in days (default: 30)")
    digest.add_argument("--out", type=Path, default=None, help="Write to a file instead of stdout")

    serve = sub.add_parser("serve", help="Run the local web app")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    return parser


def _print_summary(summary: CollectionSummary) -> None:
    print(
        f"Collection summary: {summary.healthy_count}/{len(summary.outcomes)} healthy · "
        f"{summary.total_new} new · {summary.total_analyzed} analysed ({summary.status})"
    )
    for outcome in summary.outcomes:
        status = "OK" if outcome.healthy else "ERROR"
        line = (
            f"  {outcome.source.value:<5} {status:<5} fetched={outcome.fetched_count} "
            f"new={outcome.new_count} updated={outcome.updated_count} "
            f"analysed={outcome.analyzed_count} {outcome.duration_ms / 1000:.1f}s"
        )
        if outcome.error:
            line += f" — {outcome.error}"
        print(line)


def _parse_as_of(value: str | None) -> datetime:
    if value is None or not value.strip():
        return ensure_utc(datetime.now(UTC))
    raw = value.strip()
    parsed = (
        datetime.fromisoformat(raw + "T23:59:59+08:00")
        if len(raw) == 10
        else datetime.fromisoformat(raw)
    )
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return ensure_utc(parsed)


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    settings = Settings.from_env()

    if args.command == "collect":
        days = args.days if args.days is not None else settings.collect_days
        limit = args.limit if args.limit is not None else settings.collect_limit
        sources = [Source(value) for value in args.source] if args.source else None
        collect_service = build_collect_service(settings)
        summary = collect_service.run(
            sources=sources,
            days=days,
            limit=limit,
            reanalyze=args.reanalyze,
        )
        _print_summary(summary)
        return 0 if summary.status != "error" else 1

    if args.command == "backtest":
        end = _parse_as_of(args.as_of)
        start = end - timedelta(days=args.days)
        labels = load_golden_set_file(args.labels)
        repo = build_repository(settings)
        result = evaluate_backtest(
            repo.list_cards(),
            labels,
            start=start,
            end=end,
            generated_at=ensure_utc(datetime.now(UTC)),
        )
        title = args.title or f"Part 4 Backtest — last {args.days} days"
        markdown = render_backtest_markdown(result, title=title)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(markdown, encoding="utf-8")
            metrics = result.metrics
            print(
                f"Backtest written to {args.out}: labelled={metrics.labelled} "
                f"collected={metrics.collected} recall={metrics.recall} "
                f"precision={metrics.precision} rating={metrics.rating_agreement}"
            )
        else:
            print(markdown)
        if args.json_out is not None:
            payload = {
                "window_start": result.window_start.isoformat(),
                "window_end": result.window_end.isoformat(),
                "generated_at": result.generated_at.isoformat(),
                "metrics": asdict(result.metrics),
                "rows": [
                    {
                        "source": row.golden.source.value,
                        "external_id": row.golden.external_id,
                        "title": row.card.announcement.title,
                        "published_at": (
                            row.card.announcement.published_at
                            or row.card.announcement.first_seen_at
                        ).isoformat(),
                        "manual_relevant": row.golden.relevant,
                        "manual_impact": row.golden.impact.value,
                        "manual_business_lines": list(row.golden.business_lines),
                        "manual_regulators": list(row.golden.regulators),
                        "manual_rationale": row.golden.rationale,
                        "system_relevant": row.system_relevant,
                        "system_impact": row.system_impact.value if row.system_impact else None,
                        "system_tags": list(row.system_tags),
                        "system_method": row.system_method,
                        "system_prompt_version": (
                            row.analysis.prompt_version if row.analysis else None
                        ),
                        "issues": row_issues(row),
                    }
                    for row in result.rows
                ],
                "missing": [item.key for item in result.missing],
                "unlabelled": [
                    f"{card.announcement.source.value}:{card.announcement.external_id}"
                    for card in result.unlabelled
                ],
                "duplicates": [
                    [
                        f"{card.announcement.source.value}:{card.announcement.external_id}"
                        for card in group
                    ]
                    for group in result.duplicates
                ],
            }
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        return 0

    if args.command == "discover":
        source = args.source.upper()
        queries = (args.query,) if args.query else DISCOVERY_QUERIES[source]
        discovery = GoogleNewsRSSDiscovery(
            HttpClient(GoogleNewsRSSDiscovery.allowed_hosts, follow_redirects=True)
        )
        candidates_by_id: dict[str, DiscoveryCandidate] = {}
        errors = []
        for index, query in enumerate(queries):
            if index:
                time.sleep(1.5)
            try:
                found = discovery.search(
                    source=source,
                    query=query,
                    days=args.days,
                    limit=args.limit,
                )
            except Exception as exc:
                errors.append(f"{query}: {type(exc).__name__}: {exc}")
                continue
            for candidate in found:
                candidates_by_id.setdefault(candidate.external_id, candidate)
        if errors and not candidates_by_id:
            print("Discovery failed: " + "; ".join(errors), file=sys.stderr)
            return 1
        candidates = sorted(
            candidates_by_id.values(), key=lambda item: item.published_at, reverse=True
        )[: args.limit]
        if errors:
            print("Discovery partial: " + "; ".join(errors), file=sys.stderr)
        markdown = render_discovery_markdown(
            candidates,
            title=f"Discovery candidates — {source} (last {args.days} days)",
        )
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(markdown, encoding="utf-8")
            print(f"Discovery written to {args.out}: {len(candidates)} candidate(s)")
        else:
            print(markdown)
        if args.json_out is not None:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(
                json.dumps(
                    [candidate.as_dict() for candidate in candidates], ensure_ascii=False, indent=2
                )
                + "\n",
                encoding="utf-8",
            )
        return 0

    if args.command == "digest":
        digest_service = build_digest_service(settings)
        view = digest_service.build_view(days=args.days)
        text = render_markdown(view)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
            print(f"Digest written to {args.out}")
        else:
            print(text)
        return 0

    if args.command == "serve":
        import uvicorn

        uvicorn.run("app.main:app", host=args.host, port=args.port, log_level="info")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
