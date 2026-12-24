"""Unit tests for the SkellyPings dashboard aggregation, CLI, and HTML renderer."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import dashboard
from dashboard_data import build_dashboard_data, filter_telemetry_events, load_events_from_jsonl
from dashboard_html import render_dashboard_html


def _ts(iso_date: str) -> float:
    return datetime.fromisoformat(iso_date).replace(tzinfo=timezone.utc).timestamp()


def _sample_events() -> list[dict[str, object]]:
    return [
        {
            "event_type": "app_opened",
            "app_name": "freemocap",
            "app_version": "2.0.0",
            "os_platform": "Windows 11",
            "user_id": "secret-uid-alice",
            "timestamp": _ts("2026-01-01T10:00:00"),
            "verified": True,
            "payload": {
                "os": "Windows",
                "architecture": "AMD64",
                "python_version": "3.12.4",
                "cpu_count_physical": 8,
                "cpu_count_logical": 16,
                "ram_total_gb": 32.0,
            },
            "geo": {
                "country": "United States",
                "country_code": "US",
                "region": "Florida",
                "city": "Gainesville",
                "lat": 29.6516,
                "lon": -82.3248,
                "isp": "University of Florida",
            },
        },
        {
            "event_type": "app_opened",
            "app_name": "freemocap",
            "app_version": "2.1.0",
            "os_platform": "Windows 11",
            "user_id": "secret-uid-alice",
            "timestamp": _ts("2026-01-04T15:30:00"),
            "verified": True,
            "payload": {
                "os": "Windows",
                "architecture": "AMD64",
                "python_version": "3.12.4",
                "cpu_count_physical": 8,
                "cpu_count_logical": 16,
                "ram_total_gb": 32.0,
            },
            "geo": {
                "country": "United States",
                "country_code": "US",
                "region": "Florida",
                "city": "Gainesville",
                "lat": 29.6516,
                "lon": -82.3248,
                "isp": "University of Florida",
            },
        },
        {
            "event_type": "recording_saved",
            "app_name": "freemocap",
            "app_version": "2.1.0",
            "os_platform": "Windows 11",
            "user_id": "secret-uid-alice",
            "timestamp": _ts("2026-01-04T16:00:00"),
            "verified": True,
            "payload": {},
        },
        {
            "event_type": "app_opened",
            "app_name": "freemocap",
            "app_version": "2.1.0",
            "os_platform": "Darwin 24.0.0",
            "user_id": "secret-uid-bob",
            "timestamp": _ts("2026-01-02T08:00:00"),
            "verified": False,
            "payload": {
                "os": "Darwin",
                "architecture": "arm64",
                "python_version": "3.11.9",
                "cpu_count_physical": 10,
                "cpu_count_logical": 10,
                "ram_total_gb": 16.0,
            },
        },
        {
            "event_type": "app_opened",
            "app_name": "skellycam",
            "app_version": "0.5.0",
            "os_platform": "Linux 6.8",
            "user_id": "secret-uid-carol",
            "timestamp": _ts("2026-01-03T20:00:00"),
            "verified": True,
            "payload": {
                "os": "Linux",
                "architecture": "x86_64",
                "python_version": "3.12.1",
                "cpu_count_physical": 6,
                "cpu_count_logical": 12,
                "ram_total_gb": 64.0,
            },
        },
        # Server-side rate limit audit record — must be excluded.
        {
            "event_type": "rate_limited",
            "app_name": "",
            "app_version": "server",
            "os_platform": "cloud_run",
            "user_id": "system",
            "timestamp": _ts("2026-01-03T21:00:00"),
            "verified": True,
            "payload": {"blocked_count": 12},
        },
        # Smoke test ping — excluded by default.
        {
            "event_type": "test_ping",
            "app_name": "test",
            "app_version": "0.0.1",
            "os_platform": "windows",
            "user_id": "dev-test-1",
            "timestamp": _ts("2026-01-03T22:00:00"),
            "verified": True,
            "payload": {},
        },
    ]


def _v1_export(ping_days: dict[int, list[str]]) -> dict[str, object]:
    """V1 export in which each user pings once on each of their listed days."""
    all_days = sorted(day for user_days in ping_days.values() for day in user_days)
    pings_per_user = [len(user_days) for user_days in ping_days.values()]
    return {
        "stats": {
            "total_records": len(all_days),
            "unique_users": len(ping_days),
            "median_per_user": 1,
            "max_per_user": max(pings_per_user),
        },
        "time_series": [
            {
                "date": day,
                "daily_records": all_days.count(day),
                "daily_users": all_days.count(day),
                "new_users": sum(user_days[0] == day for user_days in ping_days.values()),
            }
            for day in sorted(set(all_days))
        ],
        "map_data": [
            {"lat": 35.68, "lon": 139.69, "city": "Tokyo", "country": "Japan", "country_code": "JP", "user_index": user, "count": len(user_days)}
            for user, user_days in ping_days.items()
        ],
        "lifespan_data": [
            {
                "user_index": user,
                "first_ping": f"{user_days[0]}T08:00:00+00:00",
                "last_ping": f"{user_days[-1]}T08:00:00+00:00",
                "lifespan_days": float((date.fromisoformat(user_days[-1]) - date.fromisoformat(user_days[0])).days),
                "ping_count": len(user_days),
            }
            for user, user_days in ping_days.items()
        ],
        "hourly_data": [{"hour": 8, "count": len(all_days)}],
        "pings_distribution": [
            {"pings": pings, "users": pings_per_user.count(pings)} for pings in sorted(set(pings_per_user))
        ],
    }


def _days(first: str, last: str) -> list[str]:
    start = date.fromisoformat(first)
    return [(start + timedelta(days=i)).isoformat() for i in range((date.fromisoformat(last) - start).days + 1)]


def _opened(user_id: str, day: str, verified: bool = True) -> dict[str, object]:
    return {**_sample_events()[0], "user_id": user_id, "timestamp": _ts(f"{day}T10:00:00"), "verified": verified}


class DashboardDataTests(unittest.TestCase):
    def _build_with_v1(
        self,
        v1_ping_days: dict[int, list[str]],
        events: list[dict[str, object]] | None = None,
        v1_v2_overlap_rate: float = 0.0,
    ) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as tmpdir:
            v1_path = Path(tmpdir) / "v1.json"
            v1_path.write_text(json.dumps(_v1_export(v1_ping_days)), encoding="utf-8")
            return build_dashboard_data(
                events or _sample_events(), v1_json_path=v1_path, v1_v2_overlap_rate=v1_v2_overlap_rate
            )

    def _combined_active_users(self, v1_ping_days: dict[int, list[str]], v1_v2_overlap_rate: float = 0.0) -> dict[str, int]:
        data = self._build_with_v1(v1_ping_days, v1_v2_overlap_rate=v1_v2_overlap_rate)
        windows = data["combined_slices"]["all::all"]["windows"]
        return {key: window["active_users"] for key, window in windows.items()}

    def test_filters_system_and_test_events(self) -> None:
        cleaned, excluded = filter_telemetry_events(_sample_events(), include_test_apps=False)
        self.assertEqual(len(cleaned), 5)
        self.assertEqual(excluded["system_events"], 1)
        self.assertEqual(excluded["test_app_events"], 1)

        cleaned_with_test, excluded_with_test = filter_telemetry_events(
            _sample_events(), include_test_apps=True
        )
        self.assertEqual(len(cleaned_with_test), 6)
        self.assertEqual(excluded_with_test["test_app_events"], 0)

    def test_multi_slice_aggregation_and_privacy(self) -> None:
        data = build_dashboard_data(_sample_events(), source_label="unit-test")

        self.assertEqual(data["apps"], ["freemocap", "skellycam"])
        self.assertIn("all::all", data["slices"])
        self.assertIn("verified::all", data["slices"])
        self.assertIn("unverified::all", data["slices"])
        self.assertIn("verified::freemocap", data["slices"])
        self.assertIn("unverified::skellycam", data["slices"])

        all_slice = data["slices"]["all::all"]
        st = all_slice["stats"]
        # Default primary_event_type='app_opened' excludes recording_saved from ping counts
        # so V2 stays apples-to-apples with V1, while total_all_events & by_event_type keep it.
        self.assertEqual(st["total_pings"], 4)
        self.assertEqual(st["total_all_events"], 5)
        self.assertEqual(st["verified_pings"], 3)
        self.assertEqual(st["unverified_pings"], 1)
        self.assertEqual(st["unique_users"], 3)
        self.assertEqual(st["repeat_users"], 1)
        self.assertEqual(st["repeat_rate"], 33.3)
        self.assertEqual(st["sd_per_user"], 0.47)
        self.assertEqual(st["first_date"], "2026-01-01")
        self.assertEqual(st["last_date"], "2026-01-04")
        self.assertEqual(all_slice["windows"]["all"]["pings"], 4)
        self.assertEqual(all_slice["windows"]["all"]["active_users"], 3)
        self.assertEqual(all_slice["windows"]["24h"]["pings"], 2)
        self.assertEqual(all_slice["windows"]["24h"]["active_users"], 2)

        event_types = {e["event_type"]: e["pings"] for e in all_slice["by_event_type"]}
        self.assertEqual(event_types["app_opened"], 4)
        self.assertEqual(event_types["recording_saved"], 1)

        # Continuous 4-day series with cumulative totals
        ts = all_slice["time_series"]
        self.assertEqual([d["date"] for d in ts], ["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"])
        self.assertEqual(ts[-1]["cumulative_users"], 3)
        self.assertEqual(ts[-1]["cumulative_pings"], 4)

        # Hardware deduplicated per unique user (3 users, not 5 pings)
        hw = all_slice["hardware"]
        self.assertEqual(hw["users_with_specs"], 3)
        ram_by_label = {b["label"]: b["users"] for b in hw["ram_buckets"]}
        self.assertEqual(ram_by_label["16–31 GB"], 1)
        self.assertEqual(ram_by_label["32–63 GB"], 1)
        self.assertEqual(ram_by_label["64–127 GB"], 1)

        # Geo aggregation (1 geolocated user in United States, no raw user_id in map_data)
        self.assertEqual(st["countries"], 1)
        self.assertEqual(st["users_with_geo"], 1)
        self.assertEqual(all_slice["by_country"], [{"country": "United States", "users": 1}])
        self.assertEqual(len(all_slice["map_data"]), 1)
        self.assertEqual(all_slice["map_data"][0]["city"], "Gainesville")
        self.assertNotIn("user_id", all_slice["map_data"][0])

        # Unverified skellycam slice should be empty and well-formed
        empty_slice = data["slices"]["unverified::skellycam"]
        self.assertEqual(empty_slice["stats"]["total_pings"], 0)
        self.assertEqual(empty_slice["time_series"], [])

        # Privacy check: raw user_ids must never leak into exported JSON
        serialized = json.dumps(data)
        for uid in ("secret-uid-alice", "secret-uid-bob", "secret-uid-carol"):
            self.assertNotIn(uid, serialized)

    def test_jsonl_loading_and_cli_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            backup_dir = tmp / "backups"
            backup_dir.mkdir()

            verified_events = [e for e in _sample_events() if e["verified"]]
            unverified_events = [e for e in _sample_events() if not e["verified"]]

            # Strip explicit `verified` to verify filename-based inference
            for e in verified_events:
                e_copy = dict(e)
                e_copy.pop("verified", None)
                with (backup_dir / "2026-01-05_telemetry_events.jsonl").open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(e_copy) + "\n")

            for e in unverified_events:
                e_copy = dict(e)
                e_copy.pop("verified", None)
                with (backup_dir / "2026-01-05_telemetry_events_unverified.jsonl").open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(e_copy) + "\n")

            loaded = load_events_from_jsonl(backup_dir)
            self.assertEqual(len(loaded), len(_sample_events()))

            out_dir = tmp / "out"
            rc = dashboard.main(
                ["--source", "jsonl", "--input", str(backup_dir), "--output-dir", str(out_dir), "--no-v1"]
            )
            self.assertEqual(rc, 0)

            json_file = out_dir / "skellypings_dashboard_data.json"
            html_file = out_dir / "skellypings_dashboard.html"
            self.assertTrue(json_file.exists())
            self.assertTrue(html_file.exists())

            html = html_file.read_text(encoding="utf-8")
            self.assertIn('id="verification-toggle"', html)
            self.assertIn('id="timeline"', html)
            self.assertIn('id="bar-size"', html)
            self.assertIn('id="country-sort"', html)
            self.assertIn('id="window-strip"', html)
            self.assertIn('id="stat-mean-val"', html)
            self.assertIn('id="stat-sd-val"', html)
            self.assertNotIn('class="hero-grid"', html)
            self.assertIn('id="skellypings-data"', html)
            self.assertNotIn("secret-uid-alice", html)

    def test_html_escapes_closing_script_tags(self) -> None:
        events = _sample_events()
        events[0]["app_version"] = "2.0.0</script><script>alert(1)</script>"
        data = build_dashboard_data(events)
        html = render_dashboard_html(data, embed_data=True)
        self.assertNotIn("</script><script>alert(1)", html)
        self.assertIn("<\\/script>", html)

    def test_v1_integration_merges_timelines_countries_and_map_dates(self) -> None:
        v1_fixture = {
            "stats": {
                "total_records": 10,
                "unique_users": 4,
                "countries": 2,
                "repeat_rate": 50.0,
                "mean_per_user": 2.5,
                "median_per_user": 2,
                "max_per_user": 5,
            },
            "time_series": [
                {"date": "2025-12-30", "daily_records": 4, "daily_users": 2, "new_users": 2},
                {"date": "2025-12-31", "daily_records": 6, "daily_users": 2, "new_users": 2},
            ],
            "map_data": [
                {"lat": 35.68, "lon": 139.69, "city": "Tokyo", "country": "Japan", "country_code": "JP", "user_index": 1, "count": 5},
                {"lat": 40.71, "lon": -74.0, "city": "New York", "country": "United States", "country_code": "US", "user_index": 2, "count": 1},
            ],
            "lifespan_data": [
                {"user_index": 1, "first_ping": "2025-12-30T08:00:00+00:00", "last_ping": "2025-12-31T08:00:00+00:00", "lifespan_days": 1.0, "ping_count": 5},
                {"user_index": 2, "first_ping": "2025-12-31T09:00:00+00:00", "last_ping": "2025-12-31T09:00:00+00:00", "lifespan_days": 0.0, "ping_count": 1},
            ],
            "hourly_data": [{"hour": h, "count": 1 if h < 10 else 0} for h in range(24)],
            "pings_distribution": [{"pings": 1, "users": 2}, {"pings": 3, "users": 1}, {"pings": 5, "users": 1}],
            "lifespan_stats": {"mean_lifespan_days": 1.0, "median_lifespan_days": 1.0, "max_lifespan_days": 1.0, "users_multi_session": 2},
            "lifespan_histogram": [{"label": "Single ping", "count": 2}],
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            v1_path = Path(tmpdir) / "v1.json"
            v1_path.write_text(json.dumps(v1_fixture), encoding="utf-8")
            data = build_dashboard_data(_sample_events(), v1_json_path=v1_path)

            self.assertTrue(data["has_v1"])
            self.assertEqual(data["v1_slice"]["map_data"][0]["first_date"], "2025-12-30")
            comb = data["combined_slices"]["all::all"]
            self.assertEqual(comb["stats"]["total_pings"], 14)
            self.assertEqual(comb["stats"]["unique_users"], 7)
            self.assertEqual(comb["stats"]["countries"], 2)
            self.assertEqual(comb["stats"]["first_date"], "2025-12-30")
            self.assertEqual(comb["stats"]["last_date"], "2026-01-04")
            countries = {c["country"]: c["users"] for c in comb["by_country"]}
            self.assertEqual(countries["United States"], 2)
            self.assertEqual(countries["Japan"], 1)

            # With overlap discount (1/3 of V2's 3 users = 1 discounted -> 4 V1 + 2 net new V2 = 6)
            est = build_dashboard_data(_sample_events(), v1_json_path=v1_path, v1_v2_overlap_rate=0.3334)
            est_comb = est["combined_slices"]["all::all"]
            self.assertEqual(est_comb["stats"]["unique_users"], 6)
            self.assertEqual(est_comb["stats"]["v2_users_discounted"], 1)
            self.assertEqual(est_comb["stats"]["total_pings"], 14)
            self.assertEqual(est_comb["time_series"][-1]["cumulative_users"], 6)
            self.assertEqual(est["slices"]["all::all"]["stats"]["unique_users"], 3)

    # In the V2 sample, Alice opens the app on Jan 1 and Jan 4, Bob on Jan 2 and Carol on Jan 3.
    def test_combined_windows_count_each_active_user_once(self) -> None:
        active = self._combined_active_users(
            {1: ["2025-12-30", "2025-12-31"], 2: ["2025-12-31"], 3: ["2025-12-10"]}
        )
        self.assertEqual(active, {"24h": 2, "7d": 5, "30d": 6, "6m": 6, "1y": 6, "all": 6})

    def test_combined_windows_end_on_the_newest_day_when_v1_is_newer(self) -> None:
        active = self._combined_active_users({1: ["2026-01-08", "2026-01-10"]})
        self.assertEqual(active, {"24h": 1, "7d": 2, "30d": 4, "6m": 4, "1y": 4, "all": 4})

    def test_combined_active_users_apply_the_overlap_discount(self) -> None:
        active = self._combined_active_users(
            {1: ["2025-12-30", "2025-12-31"], 2: ["2025-12-31"], 3: ["2025-12-10"]},
            v1_v2_overlap_rate=0.3334,
        )
        self.assertEqual(active, {"24h": 2, "7d": 4, "30d": 5, "6m": 5, "1y": 5, "all": 5})

    def test_outages_are_marked_and_left_out_of_the_averages(self) -> None:
        pinged = _days("2025-11-01", "2025-11-10") + _days("2025-11-21", "2025-11-30")
        v1 = self._build_with_v1({1: pinged})["v1_slice"]
        self.assertEqual(v1["gaps"], [{"start": "2025-11-11", "end": "2025-11-20"}])
        average = {row["date"]: row["avg_7d_pings"] for row in v1["time_series"]}
        self.assertEqual(average["2025-11-10"], 1.0)
        self.assertIsNone(average["2025-11-20"])
        # The first days back do not make a week yet.
        self.assertIsNone(average["2025-11-26"])
        self.assertEqual(average["2025-11-27"], 1.0)

    def test_a_few_quiet_days_are_not_an_outage(self) -> None:
        pinged = _days("2025-11-01", "2025-11-10") + _days("2025-11-17", "2025-11-20")
        v1 = self._build_with_v1({1: pinged})["v1_slice"]
        self.assertEqual(v1["gaps"], [])
        average = {row["date"]: row["avg_7d_pings"] for row in v1["time_series"]}
        self.assertEqual(average["2025-11-16"], round(1 / 7, 3))

    def test_a_quiet_spell_in_one_filter_is_not_an_outage(self) -> None:
        events = [_opened("everyday", day, verified=False) for day in _days("2026-01-01", "2026-01-31")]
        events += [_opened("signed", day) for day in ("2026-01-01", "2026-01-31")]
        slices = build_dashboard_data(events)["slices"]
        self.assertEqual(slices["verified::all"]["gaps"], [])
        self.assertEqual(slices["all::all"]["gaps"], [])

    def test_combined_view_marks_only_the_days_neither_version_recorded(self) -> None:
        v1_days = _days("2025-11-01", "2025-11-10") + _days("2025-11-21", "2025-12-01") + _days("2025-12-15", "2025-12-20")
        events = [_opened("v2-user", day) for day in _days("2025-12-01", "2025-12-31")]
        data = self._build_with_v1({1: v1_days}, events)
        outages = [{"start": "2025-11-11", "end": "2025-11-20"}, {"start": "2025-12-02", "end": "2025-12-14"}]
        self.assertEqual(data["v1_slice"]["gaps"], outages)
        combined = data["combined_slices"]["all::all"]
        self.assertEqual(combined["gaps"], outages[:1])
        # V2 kept recording through V1's second outage, but half the traffic was missing, so those days are not averaged.
        average = {row["date"]: row["avg_7d_pings"] for row in combined["time_series"]}
        self.assertIsNone(average["2025-12-14"])

    def test_hourly_series_covers_the_last_week_and_matches_the_daily_totals(self) -> None:
        everything = build_dashboard_data(_sample_events())["slices"]["all::all"]
        hours = everything["hourly_series"]
        self.assertEqual((hours[0]["hour"], hours[-1]["hour"]), ("2025-12-29T00:00Z", "2026-01-04T15:00Z"))
        self.assertEqual(sum(h["pings"] for h in hours), everything["stats"]["total_pings"])
        self.assertEqual(sum(h["new_users"] for h in hours), everything["stats"]["unique_users"])
        self.assertEqual([h["hour"] for h in hours if h["new_users"]], ["2026-01-01T10:00Z", "2026-01-02T08:00Z", "2026-01-03T20:00Z"])

    def test_map_points_give_days_but_never_the_hour_someone_was_active(self) -> None:
        # This file is public and each point is one person's city, so nothing finer than a day may go with it.
        point = build_dashboard_data([_opened("someone", "2026-01-04")])["slices"]["all::all"]["map_data"][0]
        self.assertEqual(
            set(point), {"lat", "lon", "city", "region", "country", "country_code", "count", "first_date", "last_date"}
        )
        self.assertEqual((point["first_date"], point["last_date"]), ("2026-01-04", "2026-01-04"))

    def test_combined_hourly_series_needs_v1_to_have_ended(self) -> None:
        # V1 only has daily totals, so hours that overlap it would be missing its sessions.
        ended = self._build_with_v1({1: ["2025-12-10"]})
        self.assertEqual(
            ended["combined_slices"]["all::all"]["hourly_series"], ended["slices"]["all::all"]["hourly_series"]
        )
        still_running = self._build_with_v1({1: ["2025-12-10", "2026-01-02"]})
        self.assertEqual(still_running["combined_slices"]["all::all"]["hourly_series"], [])

    def test_version_chart_shows_only_the_busiest_versions(self) -> None:
        events = [
            {**_sample_events()[0], "app_version": f"v2.0.0-alpha.{n}", "timestamp": _ts("2026-01-01T10:00:00") + i}
            for n in range(1, 11)
            for i in range(n)
        ]
        chart = build_dashboard_data(events)["slices"]["all::all"]["version_time_series"]
        busiest_eight = [f"v2.0.0-alpha.{n}" for n in range(10, 2, -1)]
        self.assertEqual(chart["versions"], busiest_eight)
        self.assertEqual(list(chart["series"]), busiest_eight)

    def test_excluded_version_names_leave_the_charts_but_their_sessions_still_count(self) -> None:
        events = _sample_events()
        events[0]["app_version"] = "v2024.09.1094"
        events[1]["app_version"] = "2.0.0a25"
        everything = build_dashboard_data(events)["slices"]["all::all"]
        self.assertEqual(everything["stats"]["total_pings"], 4)
        self.assertEqual({v["version"] for v in everything["by_version"]}, {"2.1.0", "0.5.0"})
        self.assertEqual(set(everything["version_time_series"]["versions"]), {"2.1.0", "0.5.0"})

    def test_normalizes_country_aliases_and_filters_probe_events(self) -> None:
        from dashboard_data import normalize_country_name

        self.assertEqual(normalize_country_name("The Netherlands"), "Netherlands")
        self.assertEqual(normalize_country_name("Türkiye"), "Turkey")
        self.assertEqual(normalize_country_name("Congo (DRC)"), "DR Congo")
        self.assertEqual(normalize_country_name("Democratic Republic of the Congo"), "DR Congo")

        events = _sample_events() + [
            {
                "event_type": "runner_probe",
                "app_name": "freemocap",
                "app_version": "2.0.0",
                "os_platform": "Linux 6.1",
                "user_id": "probe-bot",
                "timestamp": 1767600000.0,
                "verified": True,
                "payload": {},
            }
        ]
        cleaned, excluded = filter_telemetry_events(events)
        self.assertEqual(excluded["test_app_events"], 2)
        self.assertNotIn("runner_probe", {e["event_type"] for e in cleaned})


if __name__ == "__main__":
    unittest.main()
