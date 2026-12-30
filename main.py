import argparse
import logging
import sys

from api.cricbuzz_client import DataError
from config.agents_config import OBJECTIVES
from config.settings import Settings
from core.matchmind_engine import MatchMindEngine
from services.report_service import markdown


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="MatchMind cricket analysis")
    parser.add_argument("match_id", type=int, nargs="?")
    parser.add_argument("--mode", choices=["demo", "local", "live"])
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--objective", choices=list(OBJECTIVES), default="Full match")
    selection.add_argument("--question")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        settings = Settings.load()
        if args.mode:
            settings.mode = args.mode
        logging.basicConfig(level=settings.log_level)
        if settings.mode == "live" and args.match_id is None:
            parser.error("Live mode requires a match ID.")
        report = MatchMindEngine(settings).process_match(
            101 if args.match_id is None else args.match_id,
            objective="Custom" if args.question else args.objective,
            question=args.question or "",
        )
        print(report.model_dump_json(indent=2) if args.json else markdown(report))
        return 0 if report.status == "complete" else 1
    except (ValueError, DataError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
