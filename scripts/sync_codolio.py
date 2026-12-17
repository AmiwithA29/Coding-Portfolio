#!/usr/bin/env python3
"""Sync Codolio profile statistics, contests, and historical activity into the repo.

Fetches public profile data from Codolio for all linked platforms, records
count-only daily activity and contest participation (never problem titles),
and generates animated SVG reports + README updates.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from generate_svgs import (
    generate_heatmap_svg,
    generate_moonknight_banner_svg,
    generate_overview_svg,
    generate_weekly_and_contests_svg,
)

IST = timezone(timedelta(hours=5, minutes=30))
DEFAULT_USER_KEY = "bBOlLnvI"
API_URL_TEMPLATE = "https://api.codolio.com/profile?userKey={user_key}"
USER_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
MAX_RESPONSE_BYTES = 5 * 1024 * 1024  # 5 MB safety cap
MAX_SINGLE_SYNC_DELTA = 50  # Guard against transient Codolio scraper spikes

ROOT_DIR = Path(__file__).resolve().parent.parent
STATS_DIR = ROOT_DIR / "stats"
SNAPSHOT_PATH = STATS_DIR / "codolio_stats.json"
DAILY_LOG_PATH = STATS_DIR / "daily_log.json"
HISTORY_CALENDAR_PATH = STATS_DIR / "history_calendar.json"
BANNER_SVG_PATH = STATS_DIR / "moonknight-banner.svg"
OVERVIEW_SVG_PATH = STATS_DIR / "codolio-overview.svg"
ACTIVITY_SVG_PATH = STATS_DIR / "codolio-activity.svg"
HEATMAP_SVG_PATH = STATS_DIR / "codolio-heatmap.svg"
README_PATH = ROOT_DIR / "README.md"

START_MARKER = "<!-- CODOLIO-STATS:START -->"
END_MARKER = "<!-- CODOLIO-STATS:END -->"

PLATFORM_LABELS = {
    "leetcode": "LeetCode",
    "codechef": "CodeChef",
    "geeksforgeeks": "GeeksforGeeks",
    "codeforces": "Codeforces",
    "hackerrank": "HackerRank",
    "interviewbit": "InterviewBit",
    "atcoder": "AtCoder",
    "spoj": "SPOJ",
    "codingninjas": "Coding Ninjas",
}


def fetch_codolio_profile(user_key: str) -> dict[str, Any]:
    """Fetch public Codolio profile JSON for the given userKey."""
    if not USER_KEY_PATTERN.fullmatch(user_key):
        raise ValueError(f"Invalid Codolio userKey format: {user_key!r}")

    url = API_URL_TEMPLATE.format(user_key=user_key)
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "Coding-Portfolio-Sync/2.1",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise RuntimeError("Codolio API response exceeded 5 MB safety limit.")
            payload = json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Codolio API returned HTTP {exc.code}: {exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to reach Codolio API: {exc.reason}") from exc

    status = payload.get("status") or {}
    if not status.get("success"):
        raise RuntimeError(f"Codolio API error: {status.get('message') or payload}")
    return payload["data"]


def load_json(path: Path, default: Any) -> Any:
    """Load JSON from disk if present, otherwise return default."""
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: Any) -> None:
    """Write formatted JSON to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def parse_platforms(
    raw_profiles: list[dict[str, Any]],
    prev_platforms: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Normalize all Codolio platform entries into a count-only dictionary."""
    parsed: dict[str, dict[str, Any]] = {}
    for entry in raw_profiles:
        platform = str(entry.get("platform") or "").strip().lower()
        if not platform:
            continue

        user_stats = entry.get("userStats") or {}
        q_stats = entry.get("totalQuestionStats") or {}
        prev = prev_platforms.get(platform, {})

        raw_total = q_stats.get("totalQuestionCounts")
        if raw_total is None and prev:
            total_solved = int(prev.get("total_solved", 0))
            easy = prev.get("easy")
            medium = prev.get("medium")
            hard = prev.get("hard")
        else:
            total_solved = int(raw_total or 0)
            easy = q_stats.get("easyQuestionCounts")
            medium = q_stats.get("mediumQuestionCounts")
            hard = q_stats.get("hardQuestionCounts")

        parsed[platform] = {
            "handle": user_stats.get("handle") or prev.get("handle"),
            "total_solved": total_solved,
            "easy": easy,
            "medium": medium,
            "hard": hard,
            "current_rating": user_stats.get("currentRating"),
            "max_rating": user_stats.get("maxRating"),
            "stars": user_stats.get("stars"),
        }
    return parsed


def parse_contests(raw_profiles: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Extract contest counts and latest contest metadata per platform."""
    contests: dict[str, dict[str, Any]] = {}
    for entry in raw_profiles:
        platform = str(entry.get("platform") or "").strip().lower()
        if not platform:
            continue

        c_stats = entry.get("contestActivityStats") or {}
        c_list = c_stats.get("contestActivityList")
        if c_list is None:
            continue

        sorted_list = sorted(
            c_list,
            key=lambda c: int(c.get("contestDate") or 0),
            reverse=True,
        )
        latest_item = sorted_list[0] if sorted_list else None
        latest_contest = None
        if latest_item:
            ts = int(latest_item.get("contestDate") or 0)
            date_str = (
                datetime.fromtimestamp(ts, tz=IST).strftime("%Y-%m-%d") if ts > 0 else None
            )
            latest_contest = {
                "name": latest_item.get("contestName"),
                "rating": latest_item.get("rating"),
                "rank": latest_item.get("rank"),
                "date": date_str,
            }

        contests[platform] = {
            "count": len(sorted_list),
            "latest_contest": latest_contest,
        }
    return contests


def extract_api_calendar(raw_profiles: list[dict[str, Any]]) -> dict[str, int]:
    """Aggregate historical submissionCalendar timestamps across all platforms."""
    merged: dict[str, int] = {}
    for entry in raw_profiles:
        resp = entry.get("dailyActivityStatsResponse") or {}
        cal = resp.get("submissionCalendar") or {}
        for ts_str, cnt in cal.items():
            try:
                ts = int(ts_str)
                val = int(cnt)
            except (TypeError, ValueError):
                continue
            if val <= 0:
                continue
            date_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
            merged[date_str] = merged.get(date_str, 0) + val
    return merged


def merge_calendars(
    existing: dict[str, int],
    api_cal: dict[str, int],
    daily_log: dict[str, dict[str, Any]],
) -> dict[str, int]:
    """Merge historical calendar, authoritative API calendar, and tracked daily solves."""
    merged = {k: int(v) for k, v in existing.items() if int(v) > 0}
    # Trust Codolio's submissionCalendar for all dates it covers (self-heals past glitches)
    for d_str, cnt in api_cal.items():
        merged[d_str] = cnt
    # For today or dates where daily_log has tracked solves not yet in submissionCalendar
    for d_str, info in daily_log.items():
        solved = int(info.get("solved_today", 0))
        if solved > 0 and d_str not in api_cal:
            merged[d_str] = max(merged.get(d_str, 0), solved)
    return dict(sorted(merged.items()))


def compute_streaks(calendar: dict[str, int], today_str: str) -> tuple[int, int]:
    """Return (current_streak, longest_streak) across dates with activity > 0."""
    active_dates = sorted(d for d, cnt in calendar.items() if int(cnt) > 0)
    if not active_dates:
        return 0, 0

    date_objs = [datetime.strptime(d, "%Y-%m-%d").date() for d in active_dates]

    longest = 1
    run = 1
    for i in range(1, len(date_objs)):
        if (date_objs[i] - date_objs[i - 1]).days == 1:
            run += 1
            longest = max(longest, run)
        else:
            run = 1

    today_date = datetime.strptime(today_str, "%Y-%m-%d").date()
    latest_active = date_objs[-1]
    if (today_date - latest_active).days > 1:
        current = 0
    else:
        current = 1
        for i in range(len(date_objs) - 1, 0, -1):
            if (date_objs[i] - date_objs[i - 1]).days == 1:
                current += 1
            else:
                break

    return current, longest


def format_platform_name(key: str) -> str:
    return PLATFORM_LABELS.get(key, key.capitalize())


def build_readme_section(
    snapshot: dict[str, Any],
    daily_log: dict[str, dict[str, Any]],
) -> str:
    """Render the visual SVG dashboard + collapsible Markdown tables for README.md."""
    platforms: dict[str, dict[str, Any]] = snapshot["platforms"]
    contests: dict[str, dict[str, Any]] = snapshot.get("contests") or {}
    total_solved = snapshot["total_solved"]
    total_contests = snapshot.get("total_contests", 0)
    active_days = snapshot["active_days"]
    current_streak = snapshot["current_streak"]
    longest_streak = snapshot["longest_streak"]
    last_synced = snapshot["last_synced_ist"]
    cache_bust = re.sub(r"[^0-9]", "", last_synced) or "1"

    lines: list[str] = [
        START_MARKER,
        '<div align="center">',
        "",
        f'<img src="./stats/moonknight-banner.svg?v={cache_bust}" alt="Moon Knight Pixel Art Portfolio Banner" width="100%" />',
        "",
        "### 📊 Live Codolio Activity & Contest Report",
        "",
        f"![Total Solved](https://img.shields.io/badge/Total%20Solved-{total_solved}-FF6B00?style=for-the-badge&logo=codolio&logoColor=white) "
        f"![Active Days](https://img.shields.io/badge/Active%20Days-{active_days}-2EA043?style=for-the-badge&logo=github&logoColor=white) "
        f"![Current Streak](https://img.shields.io/badge/Streak-{current_streak}%20days-3B82F6?style=for-the-badge&logo=flame&logoColor=white) "
        f"![Contests](https://img.shields.io/badge/Contests-{total_contests}-8B5CF6?style=for-the-badge&logo=trophy&logoColor=white)",
        "",
        f'<img src="./stats/codolio-overview.svg?v={cache_bust}" alt="Codolio Circular Report & Platform Breakdown" width="100%" />',
        "",
        f'<img src="./stats/codolio-activity.svg?v={cache_bust}" alt="Last 7 Days Activity & Contests" width="100%" />',
        "",
        f'<img src="./stats/codolio-heatmap.svg?v={cache_bust}" alt="All-Time 52-Week Coding Heatmap" width="100%" />',
        "",
        "</div>",
        "",
        "<details>",
        "<summary><b>📋 View Detailed Platform, Contest & Daily Log</b></summary>",
        "",
        f"> Last synced: `{last_synced}` · Longest Streak: `{longest_streak} day(s)` · Count-only tracker (no problem titles exposed)",
        "",
        "#### 🧩 Platform Breakdown",
        "",
        "| Platform | Handle | Solved | Contests | Details |",
        "| :--- | :--- | :---: | :---: | :--- |",
    ]

    for key, info in sorted(
        platforms.items(), key=lambda item: item[1]["total_solved"], reverse=True
    ):
        name = format_platform_name(key)
        handle = f"`{info['handle']}`" if info.get("handle") else "—"
        solved = info["total_solved"]
        c_count = (contests.get(key) or {}).get("count", 0)
        details_parts: list[str] = []
        if info.get("easy") is not None or info.get("medium") is not None or info.get("hard") is not None:
            e = info.get("easy") or 0
            m = info.get("medium") or 0
            h = info.get("hard") or 0
            details_parts.append(f"E: {e} · M: {m} · H: {h}")
        if info.get("current_rating") is not None:
            rating_str = f"Rating: {info['current_rating']}"
            if info.get("stars"):
                rating_str += f" ({info['stars']}★)"
            details_parts.append(rating_str)
        elif info.get("max_rating") is not None:
            details_parts.append(f"Max Rating: {info['max_rating']}")

        details = " | ".join(details_parts) if details_parts else "—"
        lines.append(f"| **{name}** | {handle} | **{solved}** | `{c_count}` | {details} |")

    active_entries = [
        (date_str, info)
        for date_str, info in sorted(daily_log.items(), reverse=True)
        if int(info.get("solved_today", 0)) > 0
    ][:7]

    if active_entries:
        lines.extend(
            [
                "",
                "#### 📅 Recent Daily Solves (Tracked)",
                "",
                "| Date (IST) | Solved Today | Platform Delta | Cumulative Total |",
                "| :--- | :---: | :--- | :---: |",
            ]
        )
        for date_str, info in active_entries:
            solved_today = info["solved_today"]
            p_deltas = info.get("platforms") or {}
            delta_str = ", ".join(
                f"{format_platform_name(p)} +{d['delta']}"
                for p, d in p_deltas.items()
                if d.get("delta", 0) > 0
            ) or "—"
            lines.append(
                f"| `{date_str}` | **+{solved_today}** | {delta_str} | `{info['total_solved']}` |"
            )

    lines.extend(["", "</details>", END_MARKER])
    return "\n".join(lines)


def update_readme(section_md: str) -> bool:
    """Insert or replace the Codolio stats block in README.md. Returns True if changed."""
    existing = README_PATH.read_text(encoding="utf-8") if README_PATH.exists() else ""
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if pattern.search(existing):
        updated = pattern.sub(section_md, existing, count=1)
    else:
        separator = "\n\n---\n\n" if existing.strip() else ""
        updated = existing.rstrip() + separator + section_md + "\n"

    if updated == existing:
        return False
    README_PATH.write_text(updated, encoding="utf-8")
    return True


def render_all_visuals(
    snapshot: dict[str, Any],
    daily_log: dict[str, dict[str, Any]],
    history_calendar: dict[str, int],
    today_str: str,
) -> None:
    """Regenerate all 4 SVG cards and update README.md."""
    generate_moonknight_banner_svg(snapshot, BANNER_SVG_PATH)
    generate_overview_svg(snapshot, OVERVIEW_SVG_PATH)
    generate_weekly_and_contests_svg(snapshot, history_calendar, today_str, ACTIVITY_SVG_PATH)
    generate_heatmap_svg(snapshot, history_calendar, today_str, HEATMAP_SVG_PATH)
    update_readme(build_readme_section(snapshot, daily_log))


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync Codolio stats to repo.")
    parser.add_argument(
        "--user-key",
        default=os.environ.get("CODOLIO_USER_KEY", DEFAULT_USER_KEY),
        help="Codolio profile userKey (default: %(default)s)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch and compute diff without modifying files.",
    )
    parser.add_argument(
        "--render-only",
        action="store_true",
        help="Regenerate SVGs and README from existing local snapshot without fetching.",
    )
    args = parser.parse_args()

    now_ist = datetime.now(IST)
    today_str = now_ist.strftime("%Y-%m-%d")

    if args.render_only:
        snapshot = load_json(SNAPSHOT_PATH, None)
        if not snapshot:
            raise RuntimeError("No existing snapshot found for --render-only.")
        daily_log = load_json(DAILY_LOG_PATH, {})
        history_calendar = load_json(HISTORY_CALENDAR_PATH, {})
        render_all_visuals(snapshot, daily_log, history_calendar, today_str)
        print("Rendered SVGs and README from existing snapshot.")
        return 0

    data = fetch_codolio_profile(args.user_key)
    raw_profiles = (data.get("platformProfiles") or {}).get("platformProfiles") or []

    prev_snapshot = load_json(SNAPSHOT_PATH, None)
    prev_platforms: dict[str, dict[str, Any]] = (
        prev_snapshot.get("platforms", {}) if prev_snapshot else {}
    )
    prev_contests: dict[str, dict[str, Any]] = (
        prev_snapshot.get("contests", {}) if prev_snapshot else {}
    )
    daily_log: dict[str, dict[str, Any]] = load_json(DAILY_LOG_PATH, {})
    prev_calendar: dict[str, int] = load_json(HISTORY_CALENDAR_PATH, {})

    platforms = parse_platforms(raw_profiles, prev_platforms)
    contests = parse_contests(raw_profiles)
    api_calendar = extract_api_calendar(raw_profiles)

    total_solved = sum(p["total_solved"] for p in platforms.values())
    total_contests = sum(c["count"] for c in contests.values())
    now_label = now_ist.strftime("%Y-%m-%d %H:%M IST")

    is_initial = prev_snapshot is None
    platform_deltas: dict[str, int] = {}
    delta_total = 0

    if not is_initial:
        for key, info in platforms.items():
            prev_count = int(prev_platforms.get(key, {}).get("total_solved", 0))
            diff = info["total_solved"] - prev_count
            if diff > MAX_SINGLE_SYNC_DELTA and api_calendar.get(today_str, 0) < diff:
                print(
                    f"Warning: Ignoring anomalous spike on {key} (+{diff}). Preserving {prev_count}.",
                    file=sys.stderr,
                )
                info["total_solved"] = prev_count
                continue
            if diff > 0:
                platform_deltas[key] = diff
                delta_total += diff

    if delta_total > 0:
        day_entry = daily_log.get(
            today_str,
            {"total_solved": total_solved, "solved_today": 0, "platforms": {}},
        )
        day_entry["solved_today"] = int(day_entry.get("solved_today", 0)) + delta_total
        day_entry["total_solved"] = total_solved
        day_platforms = day_entry.setdefault("platforms", {})
        for p_key, p_diff in platform_deltas.items():
            prev_p_delta = int((day_platforms.get(p_key) or {}).get("delta", 0))
            day_platforms[p_key] = {
                "total": platforms[p_key]["total_solved"],
                "delta": prev_p_delta + p_diff,
            }
        daily_log[today_str] = day_entry

    history_calendar = merge_calendars(prev_calendar, api_calendar, daily_log)

    metadata_changed = (
        is_initial
        or (platforms != prev_platforms)
        or (contests != prev_contests)
        or (history_calendar != prev_calendar)
    )

    if not is_initial and delta_total == 0 and not metadata_changed:
        print(f"No new Codolio activity detected (Total: {total_solved}). Skipping commit.")
        return 0

    active_days = sum(1 for cnt in history_calendar.values() if int(cnt) > 0)
    current_streak, longest_streak = compute_streaks(history_calendar, today_str)

    snapshot = {
        "user_key": args.user_key,
        "profile_url": f"https://codolio.com/profile/{args.user_key}",
        "total_solved": total_solved,
        "total_contests": total_contests,
        "active_days": active_days,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "last_synced_ist": now_label,
        "platforms": platforms,
        "contests": contests,
    }

    delta_summary = ", ".join(f"{k} +{v}" for k, v in platform_deltas.items())
    if is_initial:
        commit_msg = f"chore(stats): initialize Codolio tracker | Total: {total_solved}"
    elif delta_total > 0:
        commit_msg = f"chore(stats): +{delta_total} solved ({delta_summary}) | Total: {total_solved}"
    elif contests != prev_contests:
        commit_msg = f"chore(stats): update contests ({total_contests} total) | Total: {total_solved}"
    else:
        commit_msg = f"chore(stats): sync Codolio activity | Total: {total_solved}"

    print(commit_msg)

    if args.dry_run:
        return 0

    save_json(SNAPSHOT_PATH, snapshot)
    save_json(DAILY_LOG_PATH, daily_log)
    save_json(HISTORY_CALENDAR_PATH, history_calendar)
    render_all_visuals(snapshot, daily_log, history_calendar, today_str)

    safe_commit_msg = re.sub(r"[^A-Za-z0-9_.,:+\-()| ]", "", commit_msg).strip()
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as fh:
            fh.write(f"commit_message={safe_commit_msg}\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
