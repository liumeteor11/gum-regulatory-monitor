"""Command-line entry points: collect, digest, serve."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.application.collect import CollectionSummary
from app.application.digest import render_markdown
from app.bootstrap import build_collect_service, build_digest_service
from app.config import Settings
from app.domain.models import Source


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
