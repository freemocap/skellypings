"""
Telemetry aggregation pipeline for the SkellyPings interactive dashboard.

Loads events from Firestore or exported Cloud Storage JSONL backups, filters out
internal/system noise (such as server-side rate-limit audit records), and
produces a privacy-safe aggregated JSON structure sliced by verification status
(all / verified / unverified) and app_name.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import statistics
import subprocess
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any

VERIFIED_COLLECTION = os.environ.get("FIRESTORE_COLLECTION", "telemetry_events")
UNVERIFIED_COLLECTION = os.environ.get("FIRESTORE_COLLECTION_UNVERIFIED", "telemetry_events_unverified")

MIN_GAP_DAYS = 7
HOURLY_DAYS = 7

SYSTEM_EVENT_TYPES = frozenset({"rate_limited"})
SYSTEM_USER_IDS = frozenset({"system"})
DEFAULT_EXCLUDED_APPS = frozenset({"test"})
DEFAULT_EXCLUDED_EVENT_TYPES = frozenset(
    {"test", "test_ping", "test_check", "runner_probe", "deploy_test", "review_smoke", "hello"}
)

# Leftovers from when builds formatted their version differently. Only the version charts skip them, so their sessions still count in every total.
EXCLUDED_VERSION_NAMES = frozenset({"v2024.09.1094", "2.0.0-alpha.25", "2.0.0-alpha.26", "2.0.0a25"})

COUNTRY_NAME_ALIASES: dict[str, str] = {
    "the netherlands": "Netherlands",
    "türkiye": "Turkey",
    "turkiye": "Turkey",
    "congo (drc)": "DR Congo",
    "democratic republic of the congo": "DR Congo",
    "congo, democratic republic of the": "DR Congo",
}


def normalize_country_name(name: object) -> str:
    """Normalize known GeoIP spelling variants across V1 and V2 datasets."""
    raw = str(name or "").strip()
    if not raw:
        return "Unknown"
    return COUNTRY_NAME_ALIASES.get(raw.lower(), raw)

WEEKDAY_NAMES = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)

USER_TIERS: tuple[tuple[str, str, int, int | None, str], ...] = (
    ("tried_once", "Tried Once (1×)", 1, 1, "#94a3b8"),
    ("came_back", "Came Back (2–3×)", 2, 3, "#10b981"),
    ("regular", "Regular (4–10×)", 4, 10, "#3b82f6"),
    ("power_user", "Power User (11–50×)", 11, 50, "#f59e0b"),
    ("super_user", "Super User (50+×)", 51, None, "#ef4444"),
)

LIFESPAN_BUCKETS: tuple[tuple[str, float, float | None], ...] = (
    ("Single session", 0.0, 0.0),
    ("< 1 day", 0.000001, 1.0),
    ("1–7 days", 1.0, 7.0),
    ("8–30 days", 7.0, 30.0),
    ("31–90 days", 30.0, 90.0),
    ("91–180 days", 90.0, 180.0),
    ("181–365 days", 180.0, 365.0),
    ("1+ year", 365.0, None),
)

RAM_BUCKETS: tuple[tuple[str, float, float | None], ...] = (
    ("< 8 GB", 0.0, 8.0),
    ("8–15 GB", 8.0, 16.0),
    ("16–31 GB", 16.0, 32.0),
    ("32–63 GB", 32.0, 64.0),
    ("64–127 GB", 64.0, 128.0),
    ("128+ GB", 128.0, None),
)


def load_events_from_firestore(
    verified_collection: str = VERIFIED_COLLECTION,
    unverified_collection: str = UNVERIFIED_COLLECTION,
    project: str | None = None,
) -> tuple[list[dict[str, Any]], str]:
    """Load verified and unverified events directly from Firestore."""
    from google.auth.exceptions import DefaultCredentialsError
    from google.cloud import firestore
    from google.oauth2.credentials import Credentials

    try:
        db = firestore.Client(project=project) if project else firestore.Client()
    except DefaultCredentialsError:
        gcloud = shutil.which("gcloud")
        if not gcloud:
            raise SystemExit("Sign in with Google Cloud to read telemetry data.")
        result = subprocess.run(
            [gcloud, "auth", "print-access-token"],
            stdout=subprocess.PIPE,
            text=True,
        )
        if result.returncode or not result.stdout.strip():
            raise SystemExit("Run `gcloud auth login`, then retry.")
        db = firestore.Client(
            project=project or os.environ.get("GOOGLE_CLOUD_PROJECT") or "freemocap-user-pings",
            credentials=Credentials(token=result.stdout.strip()),
        )

    events: list[dict[str, Any]] = []
    for collection_name, default_verified in (
        (verified_collection, True),
        (unverified_collection, False),
    ):
        for doc in db.collection(collection_name).stream():
            record = doc.to_dict() or {}
            record.setdefault("verified", default_verified)
            events.append(record)

    return events, str(db.project)


def load_events_from_jsonl(input_path: Path) -> list[dict[str, Any]]:
    """Load telemetry events from a single .jsonl file or directory of .jsonl files."""
    if input_path.is_file():
        files = [input_path]
    elif input_path.is_dir():
        files = sorted(input_path.rglob("*.jsonl"))
    else:
        raise FileNotFoundError(f"JSONL input path not found: {input_path}")

    events: list[dict[str, Any]] = []
    for file_path in files:
        inferred_verified = "unverified" not in file_path.name.lower()
        with file_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                stripped = line.strip()
                if not stripped:
                    continue
                record = json.loads(stripped)
                if isinstance(record, dict):
                    record.setdefault("verified", inferred_verified)
                    events.append(record)
    return events


def _coerce_timestamp(event: dict[str, Any]) -> float | None:
    """Return a valid UTC unix timestamp, preferring trusted server `ingested_at` over client clock."""
    for key in ("ingested_at", "timestamp"):
        value = event.get(key)
        if isinstance(value, (int, float)) and math.isfinite(value) and value > 0:
            return float(value)
    iso = event.get("timestamp_iso8601")
    if isinstance(iso, str) and iso:
        try:
            dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            ts = dt.timestamp()
            if ts > 0:
                return ts
        except ValueError:
            pass
    return None


def _normalize_os_family(os_platform: str, payload: dict[str, Any]) -> str:
    raw = str(payload.get("os") or os_platform or "").strip().lower()
    if raw.startswith("win"):
        return "Windows"
    if raw.startswith("darwin") or raw.startswith("mac"):
        return "macOS"
    if raw.startswith("linux"):
        return "Linux"
    if not raw or raw in ("unknown", "(unknown)"):
        return "Unknown"
    return raw.title()


def _normalize_arch(arch: Any) -> str | None:
    if not arch:
        return None
    raw = str(arch).strip().lower()
    if raw in ("amd64", "x86_64", "x64"):
        return "x86_64"
    if raw in ("arm64", "aarch64"):
        return "arm64"
    if raw in ("x86", "i386", "i686"):
        return "x86"
    return raw


def _normalize_python_version(version: Any) -> str | None:
    if not version:
        return None
    parts = str(version).strip().split(".")
    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
        return f"{parts[0]}.{parts[1]}"
    return str(version).strip()


def _distribution_sd(pings_distribution: list[dict[str, Any]], mean_val: float) -> float:
    total_users = sum(int(item["users"]) for item in pings_distribution)
    if total_users <= 1:
        return 0.0
    var = sum(int(item["users"]) * ((float(item["pings"]) - mean_val) ** 2) for item in pings_distribution) / total_users
    return round(math.sqrt(max(0.0, var)), 2)


def _windows_from_time_series(
    time_series: list[dict[str, Any]],
    total_pings: int,
    unique_users: int,
) -> dict[str, dict[str, int]]:
    specs = (("24h", 1), ("7d", 7), ("30d", 30), ("6m", 180), ("1y", 365))
    out: dict[str, dict[str, int]] = {}
    if not time_series:
        for key, _ in specs:
            out[key] = {"pings": 0, "new_users": 0, "active_users": 0}
        out["all"] = {"pings": total_pings, "new_users": unique_users, "active_users": unique_users}
        return out
    last_d = date.fromisoformat(time_series[-1]["date"])
    for key, days in specs:
        cutoff = (last_d - timedelta(days=days - 1)).isoformat()
        pings = 0
        new_users = 0
        active_users = 0
        for row in time_series:
            if row["date"] >= cutoff:
                pings += int(row.get("daily_pings") or 0)
                new_users += int(row.get("new_users") or 0)
                active_users += int(row.get("daily_users") or 0)
        out[key] = {"pings": pings, "new_users": new_users, "active_users": active_users}
    out["all"] = {"pings": total_pings, "new_users": unique_users, "active_users": unique_users}
    return out


def _recording_gaps(daily_pings: dict[date, int]) -> list[dict[str, str]]:
    """Find outages. A week or more without a single session is lost logging, not a week nobody opened the app."""
    active_days = sorted(day for day, pings in daily_pings.items() if pings)
    return [
        {"start": (before + timedelta(days=1)).isoformat(), "end": (after - timedelta(days=1)).isoformat()}
        for before, after in zip(active_days, active_days[1:])
        if (after - before).days > MIN_GAP_DAYS
    ]


def _lost_days(dates: list[date], gaps: list[dict[str, str]]) -> list[bool]:
    return [any(g["start"] <= d.isoformat() <= g["end"] for g in gaps) for d in dates]


def _rolling_mean_sd(
    values: list[int], window: int, lost: list[bool]
) -> tuple[list[float | None], list[float | None]]:
    """Trailing mean and SD that leave out days lost to an outage instead of counting them as zero."""
    means: list[float | None] = []
    sds: list[float | None] = []
    for idx in range(len(values)):
        days = range(max(0, idx - window + 1), idx + 1)
        chunk = [values[j] for j in days if not lost[j]]
        # Logging restarts partway through a day, so an average needs a full week back before it means anything.
        if len(chunk) < 7 and any(lost[j] for j in days):
            means.append(None)
            sds.append(None)
            continue
        mean_val = sum(chunk) / len(chunk)
        if len(chunk) > 1:
            variance = sum((x - mean_val) ** 2 for x in chunk) / len(chunk)
            sd_val = math.sqrt(variance)
        else:
            sd_val = 0.0
        means.append(round(mean_val, 3))
        sds.append(round(sd_val, 3))
    return means, sds


def filter_telemetry_events(
    raw_events: list[dict[str, Any]],
    include_test_apps: bool = False,
    allowed_apps: set[str] | frozenset[str] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Filter out server-side system events, invalid timestamps, non-target apps, and optional test apps."""
    cleaned: list[dict[str, Any]] = []
    excluded = {
        "system_events": 0,
        "test_app_events": 0,
        "other_app_events": 0,
        "missing_timestamp": 0,
    }
    allowed_lower = {a.lower() for a in allowed_apps} if allowed_apps is not None else None

    for event in raw_events:
        event_type = str(event.get("event_type") or "").strip()
        user_id = str(event.get("user_id") or "").strip()
        # Early V2 FreeMoCap builds omitted app_name; treat empty app_name as freemocap.
        app_name = str(event.get("app_name") or "").strip() or "freemocap"

        if event_type in SYSTEM_EVENT_TYPES or user_id in SYSTEM_USER_IDS:
            excluded["system_events"] += 1
            continue

        if not include_test_apps and (
            app_name.lower() in DEFAULT_EXCLUDED_APPS
            or event_type.lower() in DEFAULT_EXCLUDED_EVENT_TYPES
        ):
            excluded["test_app_events"] += 1
            continue

        if allowed_lower is not None and app_name.lower() not in allowed_lower:
            excluded["other_app_events"] += 1
            continue

        ts = _coerce_timestamp(event)
        if ts is None:
            excluded["missing_timestamp"] += 1
            continue

        payload = event.get("payload")
        geo = event.get("geo")
        cleaned.append(
            {
                "event_type": event_type or "(unknown)",
                "app_name": app_name or "(unknown)",
                "app_version": str(event.get("app_version") or "(unknown)").strip() or "(unknown)",
                "os_platform": str(event.get("os_platform") or "(unknown)").strip() or "(unknown)",
                "user_id": user_id or "(anonymous)",
                "timestamp": ts,
                "verified": bool(event.get("verified", False)),
                "payload": payload if isinstance(payload, dict) else {},
                "geo": geo if isinstance(geo, dict) else None,
            }
        )

    cleaned.sort(key=lambda item: item["timestamp"])
    return cleaned, excluded


def _build_slice(
    events: list[dict[str, Any]],
    top_versions_limit: int = 8,
    primary_event_type: str | None = "app_opened",
    gaps: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Build a complete aggregated analytics slice for a subset of events.

    When `primary_event_type` is set (default: "app_opened"), all user/ping/
    retention/time-series/geo/version counts are keyed to that event type so
    multi-event V2 telemetry stays comparable to V1's single-ping-per-open
    telemetry, while `by_event_type` still reports every instrumented event.

    `gaps` are the outages found across all traffic. A subset cannot tell an
    outage from a spell when nobody ran, say, a signed build.
    """
    gaps = gaps or []
    all_event_type_pings: Counter[str] = Counter()
    all_event_type_users: dict[str, set[str]] = defaultdict(set)
    for ev in events:
        et = ev["event_type"]
        all_event_type_pings[et] += 1
        all_event_type_users[et].add(ev["user_id"])

    if primary_event_type:
        primary_events = [e for e in events if e["event_type"] == primary_event_type]
    else:
        primary_events = events

    total_pings = len(primary_events)
    if total_pings == 0:
        return {
            "stats": {
                "total_pings": 0,
                "total_all_events": len(events),
                "unique_users": 0,
                "repeat_users": 0,
                "repeat_rate": 0.0,
                "mean_per_user": 0.0,
                "median_per_user": 0.0,
                "sd_per_user": 0.0,
                "max_per_user": 0,
                "verified_pings": 0,
                "unverified_pings": 0,
                "verified_pct": 0.0,
                "app_count": 0,
                "version_count": 0,
                "event_type_count": len(all_event_type_pings),
                "countries": 0,
                "users_with_geo": 0,
                "first_date": None,
                "last_date": None,
                "active_days": 0,
            },
            "time_series": [],
            "hourly_series": [],
            "gaps": gaps,
            "windows": _windows_from_time_series([], 0, 0),
            "version_time_series": {"dates": [], "versions": [], "series": {}},
            "map_data": [],
            "by_country": [],
            "users_by_last_date": {},
            "pings_distribution": [],
            "user_tiers": [
                {"key": key, "label": label, "users": 0, "pct": 0.0, "color": color}
                for key, label, _, _, color in USER_TIERS
            ],
            "lifespan_stats": {
                "mean_days": 0.0,
                "median_days": 0.0,
                "max_days": 0.0,
                "multi_session_users": 0,
                "histogram": [{"label": label, "count": 0} for label, _, _ in LIFESPAN_BUCKETS],
            },
            "hourly_data": [{"hour": h, "count": 0} for h in range(24)],
            "weekday_data": [{"day": day, "count": 0} for day in WEEKDAY_NAMES],
            "by_app": [],
            "by_version": [],
            "by_event_type": [
                {"event_type": et, "pings": pings, "users": len(all_event_type_users[et])}
                for et, pings in all_event_type_pings.most_common(25)
            ],
            "by_os": [],
            "by_os_platform": [],
            "by_arch": [],
            "by_python_version": [],
            "hardware": {
                "users_with_specs": 0,
                "ram_buckets": [{"label": label, "users": 0} for label, _, _ in RAM_BUCKETS],
                "cpu_physical": [],
                "cpu_logical": [],
            },
        }

    verified_pings = sum(1 for e in primary_events if e["verified"])
    unverified_pings = total_pings - verified_pings

    user_ping_counts: Counter[str] = Counter()
    user_first_ts: dict[str, float] = {}
    user_last_ts: dict[str, float] = {}
    user_first_date: dict[str, date] = {}
    user_last_date: dict[str, date] = {}
    user_latest_specs: dict[str, dict[str, Any]] = {}
    user_latest_geo: dict[str, dict[str, Any]] = {}
    user_os_family: dict[str, str] = {}
    user_os_platform: dict[str, str] = {}

    daily_pings: Counter[date] = Counter()
    daily_users_sets: dict[date, set[str]] = defaultdict(set)
    daily_version_pings: dict[date, Counter[str]] = defaultdict(Counter)
    hourly_counts: Counter[int] = Counter()
    weekday_counts: Counter[int] = Counter()

    app_pings: Counter[str] = Counter()
    app_users: dict[str, set[str]] = defaultdict(set)
    version_pings: Counter[str] = Counter()
    version_users: dict[str, set[str]] = defaultdict(set)
    event_type_pings: Counter[str] = Counter()
    event_type_users: dict[str, set[str]] = defaultdict(set)
    os_family_pings: Counter[str] = Counter()
    os_platform_pings: Counter[str] = Counter()

    for event in primary_events:
        uid = event["user_id"]
        ts = event["timestamp"]
        dt = datetime.fromtimestamp(ts, tz=timezone.utc)
        d = dt.date()
        payload = event["payload"]

        user_ping_counts[uid] += 1
        if uid not in user_first_ts or ts < user_first_ts[uid]:
            user_first_ts[uid] = ts
            user_first_date[uid] = d
        if uid not in user_last_ts or ts > user_last_ts[uid]:
            user_last_ts[uid] = ts
            user_last_date[uid] = d

        daily_pings[d] += 1
        daily_users_sets[d].add(uid)
        hourly_counts[dt.hour] += 1
        weekday_counts[dt.weekday()] += 1

        app_name = event["app_name"]
        app_version = event["app_version"]
        event_type = event["event_type"]
        os_family = _normalize_os_family(event["os_platform"], payload)

        app_pings[app_name] += 1
        app_users[app_name].add(uid)
        if app_version not in EXCLUDED_VERSION_NAMES:
            daily_version_pings[d][app_version] += 1
            version_pings[app_version] += 1
            version_users[app_version].add(uid)
        event_type_pings[event_type] += 1
        event_type_users[event_type].add(uid)
        os_family_pings[os_family] += 1
        os_platform_pings[event["os_platform"]] += 1

        user_os_family[uid] = os_family
        user_os_platform[uid] = event["os_platform"]

        if any(
            key in payload
            for key in ("ram_total_gb", "cpu_count_physical", "cpu_count_logical", "architecture", "python_version")
        ):
            user_latest_specs[uid] = payload

        geo = event.get("geo")
        if isinstance(geo, dict) and geo.get("country") and geo.get("lat") is not None and geo.get("lon") is not None:
            user_latest_geo[uid] = geo

    unique_users = len(user_ping_counts)
    counts_list = list(user_ping_counts.values())
    repeat_users = sum(1 for c in counts_list if c > 1)
    repeat_rate = round((repeat_users / unique_users) * 100.0, 1) if unique_users else 0.0
    mean_per_user = round(total_pings / unique_users, 2) if unique_users else 0.0
    median_per_user = round(float(statistics.median(counts_list)), 2) if counts_list else 0.0
    max_per_user = max(counts_list) if counts_list else 0

    new_users_by_date: Counter[date] = Counter(user_first_date.values())
    first_day = min(daily_pings.keys())
    last_day = max(daily_pings.keys())
    total_days = (last_day - first_day).days + 1
    all_dates = [first_day + timedelta(days=offset) for offset in range(total_days)]

    daily_pings_seq = [daily_pings.get(d, 0) for d in all_dates]
    new_users_seq = [new_users_by_date.get(d, 0) for d in all_dates]

    lost = _lost_days(all_dates, gaps)
    avg_7d_new, sd_7d_new = _rolling_mean_sd(new_users_seq, 7, lost)
    avg_30d_new, sd_30d_new = _rolling_mean_sd(new_users_seq, 30, lost)
    avg_7d_pings, sd_7d_pings = _rolling_mean_sd(daily_pings_seq, 7, lost)
    avg_30d_pings, sd_30d_pings = _rolling_mean_sd(daily_pings_seq, 30, lost)

    time_series: list[dict[str, Any]] = []
    cum_users = 0
    cum_pings = 0
    for idx, d in enumerate(all_dates):
        cum_users += new_users_seq[idx]
        cum_pings += daily_pings_seq[idx]
        time_series.append(
            {
                "date": d.isoformat(),
                "daily_pings": daily_pings_seq[idx],
                "daily_users": len(daily_users_sets.get(d, ())),
                "new_users": new_users_seq[idx],
                "cumulative_users": cum_users,
                "cumulative_pings": cum_pings,
                "avg_7d_new_users": avg_7d_new[idx],
                "sd_7d_new_users": sd_7d_new[idx],
                "avg_30d_new_users": avg_30d_new[idx],
                "sd_30d_new_users": sd_30d_new[idx],
                "avg_7d_pings": avg_7d_pings[idx],
                "sd_7d_pings": sd_7d_pings[idx],
                "avg_30d_pings": avg_30d_pings[idx],
                "sd_30d_pings": sd_30d_pings[idx],
            }
        )

    top_versions = [ver for ver, _ in version_pings.most_common(top_versions_limit)]
    version_series: dict[str, list[int]] = {ver: [] for ver in top_versions}
    for d in all_dates:
        day_versions = daily_version_pings.get(d)
        for ver in top_versions:
            version_series[ver].append(day_versions.get(ver, 0) if day_versions else 0)

    pings_dist_counter = Counter(counts_list)
    pings_distribution = [
        {"pings": ping_count, "users": user_count}
        for ping_count, user_count in sorted(pings_dist_counter.items())
    ]
    sd_per_user = _distribution_sd(pings_distribution, mean_per_user)

    last_ts = max(e["timestamp"] for e in primary_events)
    first_hour = int(datetime.combine(last_day, time.min, timezone.utc).timestamp()) // 3600 - 24 * (HOURLY_DAYS - 1)
    hour_pings = Counter(int(e["timestamp"] // 3600) for e in primary_events)
    hour_new_users = Counter(int(ts // 3600) for ts in user_first_ts.values())
    hourly_series = [
        {
            "hour": datetime.fromtimestamp(hour * 3600, timezone.utc).strftime("%Y-%m-%dT%H:00Z"),
            "pings": hour_pings.get(hour, 0),
            "new_users": hour_new_users.get(hour, 0),
        }
        for hour in range(first_hour, int(last_ts // 3600) + 1)
    ]
    windows: dict[str, dict[str, int]] = {}
    for wkey, wdays in (("24h", 1), ("7d", 7), ("30d", 30), ("6m", 180), ("1y", 365)):
        cutoff_ts = last_ts - (wdays * 86400.0)
        w_pings = 0
        w_active: set[str] = set()
        for ev in primary_events:
            if ev["timestamp"] >= cutoff_ts:
                w_pings += 1
                w_active.add(ev["user_id"])
        w_new = sum(1 for uid, fts in user_first_ts.items() if fts >= cutoff_ts)
        windows[wkey] = {"pings": w_pings, "new_users": w_new, "active_users": len(w_active)}
    windows["all"] = {"pings": total_pings, "new_users": unique_users, "active_users": unique_users}

    user_tiers: list[dict[str, Any]] = []
    for key, label, low, high, color in USER_TIERS:
        tier_users = sum(
            1 for c in counts_list if c >= low and (high is None or c <= high)
        )
        user_tiers.append(
            {
                "key": key,
                "label": label,
                "users": tier_users,
                "pct": round((tier_users / unique_users) * 100.0, 1) if unique_users else 0.0,
                "color": color,
            }
        )

    lifespans_days = [
        max(0.0, (user_last_ts[uid] - user_first_ts[uid]) / 86400.0)
        for uid in user_ping_counts
    ]
    multi_lifespans = [
        max(0.0, (user_last_ts[uid] - user_first_ts[uid]) / 86400.0)
        for uid, cnt in user_ping_counts.items()
        if cnt > 1
    ]
    lifespan_hist: list[dict[str, Any]] = []
    for label, low, high in LIFESPAN_BUCKETS:
        if low == 0.0 and high == 0.0:
            count = sum(1 for uid, cnt in user_ping_counts.items() if cnt == 1)
        else:
            count = sum(
                1
                for uid, cnt in user_ping_counts.items()
                if cnt > 1
                and (
                    (low <= max(0.0, (user_last_ts[uid] - user_first_ts[uid]) / 86400.0))
                    and (high is None or max(0.0, (user_last_ts[uid] - user_first_ts[uid]) / 86400.0) < high)
                )
            )
            if low == 0.000001:
                # Include multi-ping users whose pings all landed within the same second.
                count += sum(
                    1
                    for uid, cnt in user_ping_counts.items()
                    if cnt > 1 and (user_last_ts[uid] - user_first_ts[uid]) == 0.0
                )
        lifespan_hist.append({"label": label, "count": count})

    lifespan_stats = {
        "mean_days": round(sum(multi_lifespans) / len(multi_lifespans), 1) if multi_lifespans else 0.0,
        "median_days": round(float(statistics.median(multi_lifespans)), 1) if multi_lifespans else 0.0,
        "max_days": round(max(lifespans_days), 1) if lifespans_days else 0.0,
        "multi_session_users": len(multi_lifespans),
        "histogram": lifespan_hist,
    }

    os_family_users: Counter[str] = Counter(user_os_family.values())
    os_platform_users: Counter[str] = Counter(user_os_platform.values())
    arch_users: Counter[str] = Counter()
    py_ver_users: Counter[str] = Counter()
    ram_values: list[float] = []
    cpu_phys_users: Counter[int] = Counter()
    cpu_log_users: Counter[int] = Counter()

    for specs in user_latest_specs.values():
        arch = _normalize_arch(specs.get("architecture"))
        if arch:
            arch_users[arch] += 1
        py_ver = _normalize_python_version(specs.get("python_version"))
        if py_ver:
            py_ver_users[py_ver] += 1
        ram = specs.get("ram_total_gb")
        if isinstance(ram, (int, float)) and math.isfinite(ram) and ram > 0:
            ram_values.append(float(ram))
        cpu_p = specs.get("cpu_count_physical")
        if isinstance(cpu_p, int) and cpu_p > 0:
            cpu_phys_users[cpu_p] += 1
        cpu_l = specs.get("cpu_count_logical")
        if isinstance(cpu_l, int) and cpu_l > 0:
            cpu_log_users[cpu_l] += 1

    ram_buckets: list[dict[str, Any]] = []
    for label, low, high in RAM_BUCKETS:
        cnt = sum(1 for r in ram_values if r >= low and (high is None or r < high))
        ram_buckets.append({"label": label, "users": cnt})

    country_users: Counter[str] = Counter()
    map_data: list[dict[str, Any]] = []
    for uid, geo in user_latest_geo.items():
        country = normalize_country_name(geo.get("country"))
        country_users[country] += 1
        try:
            lat_f = round(float(geo["lat"]), 4)
            lon_f = round(float(geo["lon"]), 4)
        except (TypeError, ValueError):
            continue
        map_data.append(
            {
                "lat": lat_f,
                "lon": lon_f,
                "city": str(geo.get("city") or ""),
                "region": str(geo.get("region") or ""),
                "country": country,
                "country_code": str(geo.get("country_code") or ""),
                "count": user_ping_counts[uid],
                "first_date": user_first_date[uid].isoformat(),
                "last_date": user_last_date[uid].isoformat(),
            }
        )
    map_data.sort(key=lambda pt: pt["first_date"])

    return {
        "stats": {
            "total_pings": total_pings,
            "total_all_events": len(events),
            "unique_users": unique_users,
            "repeat_users": repeat_users,
            "repeat_rate": repeat_rate,
            "mean_per_user": mean_per_user,
            "median_per_user": median_per_user,
            "sd_per_user": sd_per_user,
            "max_per_user": max_per_user,
            "verified_pings": verified_pings,
            "unverified_pings": unverified_pings,
            "verified_pct": round((verified_pings / total_pings) * 100.0, 1),
            "app_count": len(app_pings),
            "version_count": len(version_pings),
            "event_type_count": len(all_event_type_pings),
            "countries": len(country_users),
            "users_with_geo": len(user_latest_geo),
            "first_date": first_day.isoformat(),
            "last_date": last_day.isoformat(),
            "active_days": len(daily_pings),
        },
        "time_series": time_series,
        "hourly_series": hourly_series,
        "gaps": gaps,
        "windows": windows,
        "version_time_series": {
            "dates": [d.isoformat() for d in all_dates],
            "versions": top_versions,
            "series": version_series,
        },
        "map_data": map_data,
        "by_country": [
            {"country": country, "users": users}
            for country, users in country_users.most_common()
        ],
        "users_by_last_date": dict(Counter(d.isoformat() for d in user_last_date.values())),
        "pings_distribution": pings_distribution,
        "user_tiers": user_tiers,
        "lifespan_stats": lifespan_stats,
        "hourly_data": [{"hour": h, "count": hourly_counts.get(h, 0)} for h in range(24)],
        "weekday_data": [
            {"day": day_name, "count": weekday_counts.get(idx, 0)}
            for idx, day_name in enumerate(WEEKDAY_NAMES)
        ],
        "by_app": [
            {"name": name, "pings": pings, "users": len(app_users[name])}
            for name, pings in app_pings.most_common()
        ],
        "by_version": [
            {"version": ver, "pings": pings, "users": len(version_users[ver])}
            for ver, pings in version_pings.most_common(25)
        ],
        "by_event_type": [
            {"event_type": et, "pings": pings, "users": len(all_event_type_users[et])}
            for et, pings in all_event_type_pings.most_common(25)
        ],
        "by_os": [
            {"os": os_name, "users": users, "pings": os_family_pings.get(os_name, 0)}
            for os_name, users in os_family_users.most_common()
        ],
        "by_os_platform": [
            {"platform": plat, "users": users, "pings": os_platform_pings.get(plat, 0)}
            for plat, users in os_platform_users.most_common(15)
        ],
        "by_arch": [
            {"arch": arch, "users": users}
            for arch, users in arch_users.most_common()
        ],
        "by_python_version": [
            {"version": ver, "users": users}
            for ver, users in py_ver_users.most_common(12)
        ],
        "hardware": {
            "users_with_specs": len(user_latest_specs),
            "ram_buckets": ram_buckets,
            "cpu_physical": [
                {"cores": cores, "users": users}
                for cores, users in sorted(cpu_phys_users.items())
            ],
            "cpu_logical": [
                {"cores": cores, "users": users}
                for cores, users in sorted(cpu_log_users.items())
            ],
        },
    }


def load_v1_dashboard_data(v1_json_path: Path) -> dict[str, Any]:
    """Load and normalize legacy V1 freemocap_dashboard_data.json into a dashboard slice."""
    raw = json.loads(v1_json_path.read_text(encoding="utf-8"))
    v1_stats = raw.get("stats") or {}
    raw_ts = raw.get("time_series") or []

    dates_parsed: list[date] = []
    daily_pings_by_date: dict[date, int] = {}
    new_users_by_date: dict[date, int] = {}
    daily_users_by_date: dict[date, int] = {}
    weekday_counts: Counter[int] = Counter()

    for row in raw_ts:
        d_str = str(row.get("date") or "")
        if not d_str:
            continue
        d = date.fromisoformat(d_str[:10])
        dates_parsed.append(d)
        recs = int(row.get("daily_records") or 0)
        daily_pings_by_date[d] = recs
        new_users_by_date[d] = int(row.get("new_users") or 0)
        daily_users_by_date[d] = int(row.get("daily_users") or 0)
        weekday_counts[d.weekday()] += recs

    if dates_parsed:
        first_day = min(dates_parsed)
        last_day = max(dates_parsed)
        all_dates = [first_day + timedelta(days=i) for i in range((last_day - first_day).days + 1)]
    else:
        first_day = last_day = None
        all_dates = []

    daily_pings_seq = [daily_pings_by_date.get(d, 0) for d in all_dates]
    new_users_seq = [new_users_by_date.get(d, 0) for d in all_dates]
    gaps = _recording_gaps(daily_pings_by_date)
    lost = _lost_days(all_dates, gaps)
    avg_7d_new, sd_7d_new = _rolling_mean_sd(new_users_seq, 7, lost)
    avg_30d_new, sd_30d_new = _rolling_mean_sd(new_users_seq, 30, lost)
    avg_7d_pings, sd_7d_pings = _rolling_mean_sd(daily_pings_seq, 7, lost)
    avg_30d_pings, sd_30d_pings = _rolling_mean_sd(daily_pings_seq, 30, lost)

    time_series: list[dict[str, Any]] = []
    cum_users = 0
    cum_pings = 0
    for idx, d in enumerate(all_dates):
        cum_users += new_users_seq[idx]
        cum_pings += daily_pings_seq[idx]
        time_series.append(
            {
                "date": d.isoformat(),
                "daily_pings": daily_pings_seq[idx],
                "daily_users": daily_users_by_date.get(d, 0),
                "new_users": new_users_seq[idx],
                "cumulative_users": cum_users,
                "cumulative_pings": cum_pings,
                "avg_7d_new_users": avg_7d_new[idx],
                "sd_7d_new_users": sd_7d_new[idx],
                "avg_30d_new_users": avg_30d_new[idx],
                "sd_30d_new_users": sd_30d_new[idx],
                "avg_7d_pings": avg_7d_pings[idx],
                "sd_7d_pings": sd_7d_pings[idx],
                "avg_30d_pings": avg_30d_pings[idx],
                "sd_30d_pings": sd_30d_pings[idx],
            }
        )

    # Join V1 lifespan_data (first_ping / last_ping) with map_data via user_index for animated map & window filtering.
    first_date_by_uidx: dict[int, str] = {}
    last_date_by_uidx: dict[int, str] = {}
    for ls_item in raw.get("lifespan_data") or []:
        uidx = ls_item.get("user_index")
        fp = str(ls_item.get("first_ping") or "")
        lp = str(ls_item.get("last_ping") or "")
        if uidx is not None and len(fp) >= 10:
            first_date_by_uidx[int(uidx)] = fp[:10]
        if uidx is not None and len(lp) >= 10:
            last_date_by_uidx[int(uidx)] = lp[:10]

    fallback_first = first_day.isoformat() if first_day else ""
    map_data: list[dict[str, Any]] = []
    country_users: Counter[str] = Counter()
    for pt in raw.get("map_data") or []:
        if pt.get("lat") is None or pt.get("lon") is None:
            continue
        country = normalize_country_name(pt.get("country"))
        country_users[country] += 1
        uidx = pt.get("user_index")
        fdate = first_date_by_uidx.get(int(uidx), fallback_first) if uidx is not None else fallback_first
        ldate = last_date_by_uidx.get(int(uidx), fdate) if uidx is not None else fdate
        map_data.append(
            {
                "lat": round(float(pt["lat"]), 4),
                "lon": round(float(pt["lon"]), 4),
                "city": str(pt.get("city") or ""),
                "region": "",
                "country": country,
                "country_code": str(pt.get("country_code") or ""),
                "count": int(pt.get("count") or 1),
                "first_date": fdate,
                "last_date": ldate,
            }
        )
    map_data.sort(key=lambda item: item["first_date"])

    pings_dist = [
        {"pings": int(item["pings"]), "users": int(item["users"])}
        for item in (raw.get("pings_distribution") or [])
        if int(item.get("users") or 0) > 0
    ]
    unique_users = int(v1_stats.get("unique_users") or sum(d["users"] for d in pings_dist))
    total_pings = int(v1_stats.get("total_records") or cum_pings)
    repeat_users = sum(d["users"] for d in pings_dist if d["pings"] > 1)
    repeat_rate = round((repeat_users / unique_users) * 100.0, 1) if unique_users else 0.0

    user_tiers: list[dict[str, Any]] = []
    for key, label, low, high, color in USER_TIERS:
        tier_users = sum(
            d["users"] for d in pings_dist if d["pings"] >= low and (high is None or d["pings"] <= high)
        )
        user_tiers.append(
            {
                "key": key,
                "label": label,
                "users": tier_users,
                "pct": round((tier_users / unique_users) * 100.0, 1) if unique_users else 0.0,
                "color": color,
            }
        )

    ls_raw = raw.get("lifespan_stats") or {}
    ls_data = raw.get("lifespan_data") or []
    if ls_data:
        multi_lifespans = [
            max(0.0, float(item.get("lifespan_days") or 0.0))
            for item in ls_data
            if int(item.get("ping_count") or 0) > 1
        ]
        all_lifespans = [max(0.0, float(item.get("lifespan_days") or 0.0)) for item in ls_data]
        ls_hist: list[dict[str, Any]] = []
        for label, low, high in LIFESPAN_BUCKETS:
            if low == 0.0 and high == 0.0:
                count = sum(1 for item in ls_data if int(item.get("ping_count") or 0) == 1)
            else:
                count = sum(
                    1
                    for item in ls_data
                    if int(item.get("ping_count") or 0) > 1
                    and (
                        low <= max(0.0, float(item.get("lifespan_days") or 0.0))
                        and (high is None or max(0.0, float(item.get("lifespan_days") or 0.0)) < high)
                    )
                )
                if low == 0.000001:
                    count += sum(
                        1
                        for item in ls_data
                        if int(item.get("ping_count") or 0) > 1
                        and max(0.0, float(item.get("lifespan_days") or 0.0)) == 0.0
                    )
            ls_hist.append({"label": label, "count": count})
        lifespan_stats = {
            "mean_days": round(sum(multi_lifespans) / len(multi_lifespans), 1) if multi_lifespans else 0.0,
            "median_days": round(float(statistics.median(multi_lifespans)), 1) if multi_lifespans else 0.0,
            "max_days": round(max(all_lifespans), 1) if all_lifespans else 0.0,
            "multi_session_users": len(multi_lifespans),
            "histogram": ls_hist,
        }
    else:
        ls_hist_raw = raw.get("lifespan_histogram") or []
        lifespan_stats = {
            "mean_days": round(float(ls_raw.get("mean_lifespan_days") or 0.0), 1),
            "median_days": round(float(ls_raw.get("median_lifespan_days") or 0.0), 1),
            "max_days": round(float(ls_raw.get("max_lifespan_days") or 0.0), 1),
            "multi_session_users": int(ls_raw.get("users_multi_session") or repeat_users),
            "histogram": [
                {"label": str(item.get("label") or ""), "count": int(item.get("count") or 0)}
                for item in ls_hist_raw
            ],
        }

    hourly_map = {int(h["hour"]): int(h["count"]) for h in (raw.get("hourly_data") or [])}
    hourly_data = [{"hour": h, "count": hourly_map.get(h, 0)} for h in range(24)]
    mean_per_user = round(total_pings / unique_users, 2) if unique_users else 0.0
    sd_per_user = _distribution_sd(pings_dist, mean_per_user)
    windows = _windows_from_time_series(time_series, total_pings, unique_users)
    if ls_data and last_day:
        for wkey, wdays in (("24h", 1), ("7d", 7), ("30d", 30), ("6m", 180), ("1y", 365)):
            cutoff = (last_day - timedelta(days=wdays - 1)).isoformat()
            w_active = sum(
                1 for item in ls_data
                if str(item.get("last_ping") or item.get("first_ping") or "")[:10] >= cutoff
            )
            windows[wkey]["active_users"] = max(windows[wkey]["new_users"], w_active)

    return {
        "stats": {
            "total_pings": total_pings,
            "total_all_events": total_pings,
            "unique_users": unique_users,
            "repeat_users": repeat_users,
            "repeat_rate": repeat_rate,
            "mean_per_user": mean_per_user,
            "median_per_user": float(v1_stats.get("median_per_user") or 1),
            "sd_per_user": sd_per_user,
            "max_per_user": int(v1_stats.get("max_per_user") or 0),
            "verified_pings": total_pings,
            "unverified_pings": 0,
            "verified_pct": 100.0,
            "app_count": 1,
            "version_count": 1,
            "event_type_count": 1,
            "countries": len(country_users),
            "users_with_geo": len(map_data),
            "first_date": first_day.isoformat() if first_day else None,
            "last_date": last_day.isoformat() if last_day else None,
            "active_days": sum(1 for v in daily_pings_seq if v > 0),
        },
        "time_series": time_series,
        "hourly_series": [],
        "gaps": gaps,
        "windows": windows,
        "version_time_series": {
            "dates": [d.isoformat() for d in all_dates],
            "versions": ["v1.*"],
            "series": {"v1.*": daily_pings_seq},
        },
        "map_data": map_data,
        "by_country": [
            {"country": country, "users": users}
            for country, users in country_users.most_common()
        ],
        "users_by_last_date": dict(Counter(last_date_by_uidx.values())),
        "pings_distribution": pings_dist,
        "user_tiers": user_tiers,
        "lifespan_stats": lifespan_stats,
        "hourly_data": hourly_data,
        "weekday_data": [
            {"day": day_name, "count": weekday_counts.get(idx, 0)}
            for idx, day_name in enumerate(WEEKDAY_NAMES)
        ],
        "by_app": [{"name": "freemocap (v1.*)", "pings": total_pings, "users": unique_users}],
        "by_version": [{"version": "v1.*", "pings": total_pings, "users": unique_users}],
        "by_event_type": [{"event_type": "app_opened (v1.*)", "pings": total_pings, "users": unique_users}],
        "by_os": [],
        "by_os_platform": [],
        "by_arch": [],
        "by_python_version": [],
        "hardware": {
            "users_with_specs": 0,
            "ram_buckets": [{"label": label, "users": 0} for label, _, _ in RAM_BUCKETS],
            "cpu_physical": [],
            "cpu_logical": [],
        },
    }


def _active_users_since(slice_data: dict[str, Any], cutoff: str) -> int:
    """Count each user active on or after `cutoff` once, using the date of their last ping."""
    return sum(
        users for last_date, users in slice_data["users_by_last_date"].items() if last_date >= cutoff
    )


def _merge_v1_and_v2_slice(
    v1_slice: dict[str, Any],
    v2_slice: dict[str, Any],
    v1_v2_overlap_rate: float = 0.0,
) -> dict[str, Any]:
    """Merge legacy V1 slice and SkellyPings V2 slice into a combined timeline slice.

    Discounts V2 unique/new users by `v1_v2_overlap_rate` (the estimated share of V2
    users who already appeared in V1) while summing total pings directly (each ping is
    a separate app launch). Omits duplicating V1's 15k map_data points into every
    combined slice; the UI combines `v1_slice.map_data` with `v2_slice.map_data` on
    the fly.
    """
    st1 = v1_slice["stats"]
    st2 = v2_slice["stats"]

    overlap = max(0.0, min(1.0, float(v1_v2_overlap_rate)))
    retain = 1.0 - overlap
    v2_net_new_users = round(st2["unique_users"] * retain)
    v2_users_discounted = st2["unique_users"] - v2_net_new_users

    total_pings = st1["total_pings"] + st2["total_pings"]
    total_all_events = st1["total_all_events"] + st2["total_all_events"]
    unique_users = st1["unique_users"] + v2_net_new_users
    repeat_users = st1["repeat_users"] + round(st2["repeat_users"] * retain)
    repeat_rate = round((repeat_users / unique_users) * 100.0, 1) if unique_users else 0.0

    # Merge pings_distribution to compute combined median & tiers accurately.
    dist_counter: Counter[int] = Counter()
    for item in v1_slice["pings_distribution"]:
        dist_counter[int(item["pings"])] += int(item["users"])
    for item in v2_slice["pings_distribution"]:
        dist_counter[int(item["pings"])] += int(item["users"])
    pings_distribution = [{"pings": p, "users": u} for p, u in sorted(dist_counter.items())]

    median_per_user = 0.0
    if unique_users > 0 and pings_distribution:
        mid = (unique_users + 1) / 2.0
        running = 0
        for item in pings_distribution:
            running += item["users"]
            if running >= mid:
                median_per_user = float(item["pings"])
                break

    user_tiers: list[dict[str, Any]] = []
    for key, label, low, high, color in USER_TIERS:
        tier_users = sum(
            u for p, u in dist_counter.items() if p >= low and (high is None or p <= high)
        )
        user_tiers.append(
            {
                "key": key,
                "label": label,
                "users": tier_users,
                "pct": round((tier_users / unique_users) * 100.0, 1) if unique_users else 0.0,
                "color": color,
            }
        )

    # Merge daily time series across full date span.
    # Scale V2 daily new_users by `retain` with fractional carry-over so cumulative_users
    # lands cleanly on the overlap-discounted combined user total.
    daily_pings_map: Counter[date] = Counter()
    daily_users_map: Counter[date] = Counter()
    v1_new_users_map: Counter[date] = Counter()
    v2_new_users_map: Counter[date] = Counter()
    for row in v1_slice["time_series"]:
        d = date.fromisoformat(row["date"])
        daily_pings_map[d] += int(row["daily_pings"])
        daily_users_map[d] += int(row["daily_users"])
        v1_new_users_map[d] += int(row["new_users"])
    for row in v2_slice["time_series"]:
        d = date.fromisoformat(row["date"])
        daily_pings_map[d] += int(row["daily_pings"])
        daily_users_map[d] += int(row["daily_users"])
        v2_new_users_map[d] += int(row["new_users"])

    if daily_pings_map:
        first_day = min(daily_pings_map.keys())
        last_day = max(daily_pings_map.keys())
        all_dates = [first_day + timedelta(days=i) for i in range((last_day - first_day).days + 1)]
    else:
        first_day = last_day = None
        all_dates = []

    daily_pings_seq = [daily_pings_map.get(d, 0) for d in all_dates]
    new_users_seq: list[int] = []
    v2_frac_accum = 0.0
    v2_emitted = 0
    for d in all_dates:
        v1_nu = v1_new_users_map.get(d, 0)
        v2_raw = v2_new_users_map.get(d, 0)
        v2_frac_accum += v2_raw * retain
        v2_target = min(v2_net_new_users, round(v2_frac_accum))
        v2_nu = max(0, v2_target - v2_emitted)
        v2_emitted += v2_nu
        new_users_seq.append(v1_nu + v2_nu)
    outages = v1_slice["gaps"] + v2_slice["gaps"]
    # With one version down and the other still recording, the day is half counted: worth no average, but not blank.
    gaps = [
        gap for gap in outages
        if not any(pings for d, pings in daily_pings_map.items() if gap["start"] <= d.isoformat() <= gap["end"])
    ]
    lost = _lost_days(all_dates, outages)
    avg_7d_new, sd_7d_new = _rolling_mean_sd(new_users_seq, 7, lost)
    avg_30d_new, sd_30d_new = _rolling_mean_sd(new_users_seq, 30, lost)
    avg_7d_pings, sd_7d_pings = _rolling_mean_sd(daily_pings_seq, 7, lost)
    avg_30d_pings, sd_30d_pings = _rolling_mean_sd(daily_pings_seq, 30, lost)

    time_series: list[dict[str, Any]] = []
    cum_users = 0
    cum_pings = 0
    for idx, d in enumerate(all_dates):
        cum_users += new_users_seq[idx]
        cum_pings += daily_pings_seq[idx]
        time_series.append(
            {
                "date": d.isoformat(),
                "daily_pings": daily_pings_seq[idx],
                "daily_users": daily_users_map.get(d, 0),
                "new_users": new_users_seq[idx],
                "cumulative_users": cum_users,
                "cumulative_pings": cum_pings,
                "avg_7d_new_users": avg_7d_new[idx],
                "sd_7d_new_users": sd_7d_new[idx],
                "avg_30d_new_users": avg_30d_new[idx],
                "sd_30d_new_users": sd_30d_new[idx],
                "avg_7d_pings": avg_7d_pings[idx],
                "sd_7d_pings": sd_7d_pings[idx],
                "avg_30d_pings": avg_30d_pings[idx],
                "sd_30d_pings": sd_30d_pings[idx],
            }
        )

    # V1 only has daily totals, so an hourly view would be missing sessions anywhere the two overlap.
    v2_hours = v2_slice["hourly_series"]
    hourly_series = (
        [{**row, "new_users": round(row["new_users"] * retain)} for row in v2_hours]
        if v2_hours and (st1.get("last_date") or "") < v2_hours[0]["hour"][:10]
        else []
    )

    # Combined version_time_series: V1 legacy + V2 versions aligned onto all_dates.
    v1_daily_by_iso = {row["date"]: int(row["daily_pings"]) for row in v1_slice["time_series"]}
    v2_vts = v2_slice["version_time_series"]
    v2_date_idx = {d_str: idx for idx, d_str in enumerate(v2_vts["dates"])}
    combined_versions = ["v1.*"] + list(v2_vts["versions"])
    combined_series: dict[str, list[int]] = {
        "v1.*": [v1_daily_by_iso.get(d.isoformat(), 0) for d in all_dates]
    }
    for ver in v2_vts["versions"]:
        src = v2_vts["series"].get(ver, [])
        combined_series[ver] = [
            src[v2_date_idx[d.isoformat()]] if d.isoformat() in v2_date_idx else 0
            for d in all_dates
        ]

    # Merge countries, hourly, weekday
    country_counter: Counter[str] = Counter()
    for c in v1_slice["by_country"]:
        country_counter[c["country"]] += int(c["users"])
    for c in v2_slice["by_country"]:
        country_counter[c["country"]] += int(c["users"])

    hourly_data = [
        {
            "hour": h,
            "count": int(v1_slice["hourly_data"][h]["count"]) + int(v2_slice["hourly_data"][h]["count"]),
        }
        for h in range(24)
    ]
    weekday_data = [
        {
            "day": WEEKDAY_NAMES[i],
            "count": int(v1_slice["weekday_data"][i]["count"]) + int(v2_slice["weekday_data"][i]["count"]),
        }
        for i in range(7)
    ]

    verified_pings = st1["verified_pings"] + st2["verified_pings"]
    unverified_pings = st1["unverified_pings"] + st2["unverified_pings"]
    mean_per_user = round(total_pings / unique_users, 2) if unique_users else 0.0
    sd_per_user = _distribution_sd(pings_distribution, mean_per_user)
    windows = _windows_from_time_series(time_series, total_pings, unique_users)
    # Prefer exact V2 deduplicated active_users when a recent window falls strictly after V1 ended.
    v1_last = st1.get("last_date") or ""
    v2_windows = v2_slice.get("windows") or {}
    if time_series and v2_windows:
        last_d = date.fromisoformat(time_series[-1]["date"])
        for wkey, wdays in (("24h", 1), ("7d", 7), ("30d", 30), ("6m", 180), ("1y", 365)):
            cutoff = (last_d - timedelta(days=wdays - 1)).isoformat()
            if v1_last and cutoff > v1_last and wkey in v2_windows:
                windows[wkey] = dict(v2_windows[wkey])
            else:
                # Summing daily users would count someone once per day they were active.
                windows[wkey]["active_users"] = _active_users_since(v1_slice, cutoff) + round(
                    _active_users_since(v2_slice, cutoff) * retain
                )

    ls1 = v1_slice.get("lifespan_stats") or {}
    ls2 = v2_slice.get("lifespan_stats") or {}
    ls1_map = {b["label"]: int(b["count"]) for b in (ls1.get("histogram") or [])}
    ls2_map = {b["label"]: int(b["count"]) for b in (ls2.get("histogram") or [])}
    merged_ls_hist = [
        {"label": label, "count": ls1_map.get(label, 0) + ls2_map.get(label, 0)}
        for label, _, _ in LIFESPAN_BUCKETS
    ]
    m1 = int(ls1.get("multi_session_users") or 0)
    m2 = int(ls2.get("multi_session_users") or 0)
    m_tot = m1 + m2
    merged_ls_mean = (
        round((m1 * float(ls1.get("mean_days") or 0.0) + m2 * float(ls2.get("mean_days") or 0.0)) / m_tot, 1)
        if m_tot > 0
        else 0.0
    )
    merged_lifespan_stats = {
        "mean_days": merged_ls_mean,
        "median_days": round(float(ls2.get("median_days") or 0.0), 1) if m1 == 0 else round(
            (m1 * float(ls1.get("median_days") or 0.0) + m2 * float(ls2.get("median_days") or 0.0)) / m_tot, 1
        ) if m_tot > 0 else 0.0,
        "max_days": round(max(float(ls1.get("max_days") or 0.0), float(ls2.get("max_days") or 0.0)), 1),
        "multi_session_users": m_tot,
        "histogram": merged_ls_hist,
    }

    return {
        "stats": {
            "total_pings": total_pings,
            "total_all_events": total_all_events,
            "unique_users": unique_users,
            "repeat_users": repeat_users,
            "repeat_rate": repeat_rate,
            "mean_per_user": mean_per_user,
            "median_per_user": median_per_user,
            "sd_per_user": sd_per_user,
            "max_per_user": max(st1["max_per_user"], st2["max_per_user"]),
            "verified_pings": verified_pings,
            "unverified_pings": unverified_pings,
            "verified_pct": round((verified_pings / total_pings) * 100.0, 1) if total_pings else 0.0,
            "app_count": st2["app_count"] + (1 if st2["app_count"] == 0 else 0),
            "version_count": st2["version_count"] + 1,
            "event_type_count": st2["event_type_count"],
            "countries": len(country_counter),
            "users_with_geo": st1["users_with_geo"] + st2["users_with_geo"],
            "first_date": first_day.isoformat() if first_day else None,
            "last_date": last_day.isoformat() if last_day else None,
            "active_days": sum(1 for v in daily_pings_seq if v > 0),
            "v1_v2_overlap_rate": round(overlap, 4),
            "v1_users": st1["unique_users"],
            "v2_users": st2["unique_users"],
            "v2_users_discounted": v2_users_discounted,
        },
        "time_series": time_series,
        "hourly_series": hourly_series,
        "gaps": gaps,
        "windows": windows,
        "version_time_series": {
            "dates": [d.isoformat() for d in all_dates],
            "versions": combined_versions,
            "series": combined_series,
        },
        "map_data_ref": "v1_plus_v2",
        "by_country": [
            {"country": country, "users": users}
            for country, users in country_counter.most_common()
        ],
        "pings_distribution": pings_distribution,
        "user_tiers": user_tiers,
        "lifespan_stats": merged_lifespan_stats,
        "hourly_data": hourly_data,
        "weekday_data": weekday_data,
        "by_app": v1_slice["by_app"] + v2_slice["by_app"],
        "by_version": v1_slice["by_version"] + v2_slice["by_version"],
        "by_event_type": v2_slice["by_event_type"],
        "by_os": v2_slice["by_os"],
        "by_os_platform": v2_slice["by_os_platform"],
        "by_arch": v2_slice["by_arch"],
        "by_python_version": v2_slice["by_python_version"],
        "hardware": v2_slice["hardware"],
    }


def build_dashboard_data(
    raw_events: list[dict[str, Any]],
    source_label: str = "firestore",
    include_test_apps: bool = False,
    primary_event_type: str | None = "app_opened",
    v1_json_path: Path | None = None,
    v1_v2_overlap_rate: float = 0.0,
    allowed_apps: set[str] | frozenset[str] | None = None,
) -> dict[str, Any]:
    """Aggregate raw telemetry events into the full multi-slice dashboard dataset."""
    cleaned, excluded = filter_telemetry_events(
        raw_events=raw_events,
        include_test_apps=include_test_apps,
        allowed_apps=allowed_apps,
    )

    app_counts = Counter(
        e["app_name"] for e in cleaned if not primary_event_type or e["event_type"] == primary_event_type
    )
    apps = [app for app, _ in app_counts.most_common()]

    verification_filters: dict[str, list[dict[str, Any]]] = {
        "all": cleaned,
        "verified": [e for e in cleaned if e["verified"]],
        "unverified": [e for e in cleaned if not e["verified"]],
    }

    gaps = _recording_gaps(
        Counter(
            datetime.fromtimestamp(e["timestamp"], tz=timezone.utc).date()
            for e in cleaned
            if not primary_event_type or e["event_type"] == primary_event_type
        )
    )

    slices: dict[str, dict[str, Any]] = {}
    for ver_key, ver_events in verification_filters.items():
        slices[f"{ver_key}::all"] = _build_slice(ver_events, primary_event_type=primary_event_type, gaps=gaps)
        for app in apps:
            app_events = [e for e in ver_events if e["app_name"] == app]
            slices[f"{ver_key}::{app}"] = _build_slice(app_events, primary_event_type=primary_event_type, gaps=gaps)

    v1_slice: dict[str, Any] | None = None
    combined_slices: dict[str, dict[str, Any]] = {}
    if v1_json_path is not None:
        v1_slice = load_v1_dashboard_data(v1_json_path)
        for slice_key, v2_slice in slices.items():
            combined_slices[slice_key] = _merge_v1_and_v2_slice(
                v1_slice, v2_slice, v1_v2_overlap_rate=v1_v2_overlap_rate
            )

    return {
        "schema_version": "skellypings-dashboard-v2",
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
        "source": source_label,
        "primary_event_type": primary_event_type,
        "has_v1": v1_slice is not None,
        "v1_v2_overlap_rate": round(max(0.0, min(1.0, float(v1_v2_overlap_rate))), 4),
        "excluded": excluded,
        "apps": apps,
        "verification_modes": ["all", "verified", "unverified"],
        "slices": slices,
        "v1_slice": v1_slice,
        "combined_slices": combined_slices,
    }
