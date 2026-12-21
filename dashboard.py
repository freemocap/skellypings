"""
Generate an interactive SkellyPings usage dashboard (HTML + aggregated JSON).

Examples:
    uv run dashboard.py
    uv run dashboard.py --source jsonl --input ./local-backups
    uv run dashboard.py --output-dir .test-artifacts/dashboard --open
"""

from __future__ import annotations

import argparse
import json
import webbrowser
from pathlib import Path

from dashboard_data import (
    VERIFIED_COLLECTION,
    UNVERIFIED_COLLECTION,
    build_dashboard_data,
    load_events_from_firestore,
    load_events_from_jsonl,
)
from dashboard_html import render_dashboard_html


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate interactive SkellyPings telemetry visualizations (Tab 1 Analytics + Tab 2 Growth Animation)."
    )
    parser.add_argument(
        "--source",
        choices=("firestore", "jsonl"),
        default="firestore",
        help="Where to read telemetry events from (default: firestore).",
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Path to a .jsonl file or directory of .jsonl backup files (required when --source jsonl).",
    )
    parser.add_argument(
        "--project",
        default=None,
        help="Optional GCP project ID override for Firestore.",
    )
    parser.add_argument(
        "--verified-collection",
        default=VERIFIED_COLLECTION,
        help=f"Firestore collection for verified events (default: {VERIFIED_COLLECTION}).",
    )
    parser.add_argument(
        "--unverified-collection",
        default=UNVERIFIED_COLLECTION,
        help=f"Firestore collection for unverified events (default: {UNVERIFIED_COLLECTION}).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("dist"),
        help="Directory to write skellypings_dashboard.html and skellypings_dashboard_data.json (default: dist).",
    )
    parser.add_argument(
        "--title",
        default="SkellyPings Data Dashboard",
        help="Title displayed in the generated HTML dashboard.",
    )
    parser.add_argument(
        "--include-test-apps",
        action="store_true",
        help="Include events with app_name='test' (excluded by default).",
    )
    parser.add_argument(
        "--all-apps",
        action="store_true",
        help="Include non-FreeMoCap apps (by default only FreeMoCap events are included).",
    )
    parser.add_argument(
        "--event-type",
        default="app_opened",
        help="Primary V2 event_type for ping/user/retention counts (default: app_opened; use 'all' for all event types).",
    )
    parser.add_argument(
        "--v1-json",
        type=Path,
        default=None,
        help="Path to legacy V1 freemocap_dashboard_data.json (auto-detected at data/v1_freemocap_dashboard_data.json if present).",
    )
    parser.add_argument(
        "--no-v1",
        action="store_true",
        help="Disable auto-loading legacy V1 data even if data/v1_freemocap_dashboard_data.json exists.",
    )
    parser.add_argument(
        "--geo-backfill",
        type=Path,
        default=None,
        help="Optional user_id -> geo JSON for historical events missing geo (auto-detected at data/recovered_user_geo.json if present).",
    )
    parser.add_argument(
        "--v1-v2-overlap",
        type=float,
        default=0.0079,
        help="Estimated share (0.0-1.0) of V2 users who also appeared in V1, discounted in Combined (Est.) mode (default: 0.0079 from exact IP-overlap check).",
    )
    parser.add_argument(
        "--no-embed",
        action="store_true",
        help="Do not inline JSON inside the HTML (fetch ./skellypings_dashboard_data.json at runtime; for web hosting).",
    )
    parser.add_argument(
        "--json-only",
        action="store_true",
        help="Only write skellypings_dashboard_data.json without generating HTML.",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        dest="open_browser",
        help="Open the generated HTML dashboard in the default browser.",
    )
    return parser.parse_args(argv)


_REPO_DIR = Path(__file__).resolve().parent
_DEFAULT_V1_JSON = _REPO_DIR / "data" / "v1_freemocap_dashboard_data.json"
_DEFAULT_GEO_BACKFILL = _REPO_DIR / "data" / "recovered_user_geo.json"


def _apply_geo_backfill(raw_events: list[dict[str, object]], backfill_path: Path) -> int:
    """Enrich events lacking `geo` using a local user_id -> geo lookup file."""
    user_geo: dict[str, dict[str, object]] = json.loads(backfill_path.read_text(encoding="utf-8"))
    enriched = 0
    for event in raw_events:
        if event.get("geo"):
            continue
        uid = str(event.get("user_id") or "")
        geo = user_geo.get(uid)
        if geo and geo.get("country"):
            event["geo"] = geo
            enriched += 1
    return enriched


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.source == "jsonl":
        if args.input is None:
            raise SystemExit("--input is required when --source jsonl is used.")
        raw_events = load_events_from_jsonl(args.input)
        source_label = f"jsonl ({args.input})"
    else:
        raw_events, project = load_events_from_firestore(
            verified_collection=args.verified_collection,
            unverified_collection=args.unverified_collection,
            project=args.project,
        )
        source_label = f"firestore ({project})"

    geo_backfill = args.geo_backfill
    if geo_backfill is None and _DEFAULT_GEO_BACKFILL.exists():
        geo_backfill = _DEFAULT_GEO_BACKFILL
    if geo_backfill is not None and geo_backfill.exists():
        _apply_geo_backfill(raw_events, geo_backfill)

    v1_json_path = None if args.no_v1 else args.v1_json
    if not args.no_v1 and v1_json_path is None and _DEFAULT_V1_JSON.exists():
        v1_json_path = _DEFAULT_V1_JSON

    primary_event_type = None if args.event_type.lower() == "all" else args.event_type

    allowed_apps = None if (args.all_apps or args.include_test_apps) else frozenset({"freemocap"})

    dashboard_data = build_dashboard_data(
        raw_events=raw_events,
        source_label=source_label,
        include_test_apps=args.include_test_apps,
        primary_event_type=primary_event_type,
        v1_json_path=v1_json_path,
        v1_v2_overlap_rate=args.v1_v2_overlap,
        allowed_apps=allowed_apps,
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.output_dir / "skellypings_dashboard_data.json"
    json_path.write_text(json.dumps(dashboard_data, indent=2), encoding="utf-8")

    all_stats = dashboard_data["slices"]["all::all"]["stats"]
    print(f"Wrote aggregated JSON: {json_path}")
    print(
        f"  V2 ({primary_event_type or 'all events'}): pings={all_stats['total_pings']:,} "
        f"(verified={all_stats['verified_pings']:,}, unverified={all_stats['unverified_pings']:,}) | "
        f"users={all_stats['unique_users']:,} | all_events={all_stats['total_all_events']:,} | apps={dashboard_data['apps']}"
    )
    if dashboard_data.get("has_v1"):
        comb = dashboard_data["combined_slices"]["all::all"]["stats"]
        print(
            f"  Combined (V1 + V2): pings={comb['total_pings']:,} | users={comb['unique_users']:,} | "
            f"countries={comb['countries']:,} | range={comb['first_date']} -> {comb['last_date']}"
        )

    if not args.json_only:
        html_content = render_dashboard_html(
            dashboard_data=dashboard_data,
            title=args.title,
            embed_data=not args.no_embed,
        )
        html_path = args.output_dir / "skellypings_dashboard.html"
        html_path.write_text(html_content, encoding="utf-8")
        print(f"Wrote interactive HTML: {html_path}")
        if args.open_browser:
            webbrowser.open(html_path.resolve().as_uri())

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
