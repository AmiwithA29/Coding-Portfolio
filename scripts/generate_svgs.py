#!/usr/bin/env python3
"""Generate animated, GitHub-README-compatible SVG report cards for Codolio stats."""

from __future__ import annotations

import html
import math
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

PLATFORM_COLORS = {
    "leetcode": "#FFA116",
    "codechef": "#F59E0B",
    "geeksforgeeks": "#2F8D46",
    "codeforces": "#3B82F6",
    "hackerrank": "#00EA64",
    "interviewbit": "#38BDF8",
    "atcoder": "#A855F7",
    "spoj": "#EC4899",
    "codingninjas": "#F97316",
}

FALLBACK_COLORS = ["#06B6D4", "#8B5CF6", "#EC4899", "#10B981", "#F43F5E"]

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

FONT_STACK = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"


def _esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def _platform_color(key: str, idx: int) -> str:
    return PLATFORM_COLORS.get(key, FALLBACK_COLORS[idx % len(FALLBACK_COLORS)])


def _platform_label(key: str) -> str:
    return PLATFORM_LABELS.get(key, key.capitalize())


def generate_overview_svg(snapshot: dict[str, Any], out_path: Path) -> None:
    """Create an animated circular donut & platform breakdown SVG card."""
    platforms: dict[str, dict[str, Any]] = snapshot.get("platforms") or {}
    total_solved = int(snapshot.get("total_solved", 0))
    active_days = int(snapshot.get("active_days", 0))
    current_streak = int(snapshot.get("current_streak", 0))
    longest_streak = int(snapshot.get("longest_streak", 0))
    last_synced = _esc(snapshot.get("last_synced_ist", "—"))

    sorted_platforms = sorted(
        platforms.items(),
        key=lambda item: int(item[1].get("total_solved", 0)),
        reverse=True,
    )

    # Aggregate difficulty counts across platforms that expose them.
    total_easy = sum(int(p.get("easy") or 0) for p in platforms.values())
    total_medium = sum(int(p.get("medium") or 0) for p in platforms.values())
    total_hard = sum(int(p.get("hard") or 0) for p in platforms.values())

    # Card height adapts if there are more than 4 platforms.
    extra_rows = max(0, len(sorted_platforms) - 4)
    width = 820
    height = 350 + extra_rows * 36

    # Donut geometry
    cx, cy, radius = 155, 195, 74
    circumference = 2 * math.pi * radius

    donut_segments: list[str] = []
    donut_keyframes: list[str] = []
    accumulated = 0.0

    if total_solved > 0:
        for idx, (key, info) in enumerate(sorted_platforms):
            count = int(info.get("total_solved", 0))
            if count <= 0:
                continue
            seg_len = (count / total_solved) * circumference
            gap = 3.0 if len(sorted_platforms) > 1 and seg_len > 6 else 0.0
            visible_len = max(0.0, seg_len - gap)
            color = _platform_color(key, idx)
            # Rotate so segments start at 12 o'clock (-90 deg) and flow clockwise.
            angle = -90.0 + (accumulated / circumference) * 360.0
            anim_name = f"arc_{idx}"
            delay = round(idx * 0.12, 2)

            donut_keyframes.append(
                f"@keyframes {anim_name} {{ "
                f"from {{ stroke-dasharray: 0 {circumference:.2f}; }} "
                f"to {{ stroke-dasharray: {visible_len:.2f} {circumference:.2f}; }} "
                f"}}"
            )
            donut_segments.append(
                f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" '
                f'stroke="{color}" stroke-width="18" stroke-linecap="round" '
                f'transform="rotate({angle:.2f} {cx} {cy})" '
                f'style="stroke-dasharray: 0 {circumference:.2f}; '
                f'animation: {anim_name} 0.9s cubic-bezier(0.22, 1, 0.36, 1) {delay}s forwards;" />'
            )
            accumulated += seg_len

    # Platform progress bars on the right
    bar_rows: list[str] = []
    bar_keyframes: list[str] = []
    max_bar_width = 390
    start_x = 340
    start_y = 148

    for idx, (key, info) in enumerate(sorted_platforms):
        count = int(info.get("total_solved", 0))
        pct = (count / total_solved * 100.0) if total_solved > 0 else 0.0
        target_w = max(4.0, (count / total_solved) * max_bar_width) if (total_solved > 0 and count > 0) else 0.0
        color = _platform_color(key, idx)
        label = _esc(_platform_label(key))
        handle = _esc(info.get("handle") or "")
        y = start_y + idx * 38
        delay = round(0.15 + idx * 0.1, 2)
        anim_name = f"bar_{idx}"

        bar_keyframes.append(
            f"@keyframes {anim_name} {{ from {{ width: 0px; }} to {{ width: {target_w:.1f}px; }} }}"
        )

        handle_tag = f' <tspan fill="#8b949e" font-size="11">@{handle}</tspan>' if handle else ""
        bar_rows.append(
            f'<g style="opacity: 0; animation: fadeIn 0.5s ease {delay}s forwards;">'
            f'  <circle cx="{start_x + 5}" cy="{y}" r="4.5" fill="{color}" />'
            f'  <text x="{start_x + 17}" y="{y + 4}" fill="#e6edf3" font-size="13" font-weight="600" font-family="{FONT_STACK}">{label}{handle_tag}</text>'
            f'  <text x="{start_x + max_bar_width}" y="{y + 4}" text-anchor="end" fill="#e6edf3" font-size="13" font-weight="700" font-family="{FONT_STACK}">{count} <tspan fill="#8b949e" font-weight="400" font-size="11">({pct:.1f}%)</tspan></text>'
            f'  <rect x="{start_x}" y="{y + 11}" width="{max_bar_width}" height="7" rx="3.5" fill="#21262d" />'
            f'  <rect x="{start_x}" y="{y + 11}" width="0" height="7" rx="3.5" fill="{color}" style="animation: {anim_name} 0.85s cubic-bezier(0.22, 1, 0.36, 1) {delay}s forwards;" />'
            f'</g>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Codolio Coding Report">
  <defs>
    <linearGradient id="topAccent" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FF6B00" />
      <stop offset="50%" stop-color="#FFA116" />
      <stop offset="100%" stop-color="#00B8A3" />
    </linearGradient>
    <linearGradient id="bgGlow" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#161b22" />
      <stop offset="100%" stop-color="#0d1117" />
    </linearGradient>
  </defs>

  <style>
    @keyframes fadeIn {{
      from {{ opacity: 0; transform: translateY(4px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.4; transform: scale(0.85); }}
    }}
    {chr(10).join("    " + k for k in donut_keyframes)}
    {chr(10).join("    " + k for k in bar_keyframes)}
  </style>

  <!-- Outer Card -->
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="url(#bgGlow)" stroke="#30363d" />
  <rect x="1" y="1" width="{width - 2}" height="4" rx="2" fill="url(#topAccent)" />

  <!-- Header -->
  <text x="28" y="38" fill="#f0f6fc" font-size="18" font-weight="700" font-family="{FONT_STACK}">Codolio Coding Report</text>
  <text x="28" y="57" fill="#8b949e" font-size="12" font-family="{FONT_STACK}">Unified progress across all linked coding platforms (count-only)</text>

  <!-- Live Badge -->
  <rect x="615" y="20" width="177" height="28" rx="14" fill="#161b22" stroke="#30363d" />
  <circle cx="631" cy="34" r="4" fill="#2ea043" style="transform-origin: 631px 34px; animation: pulseDot 2s ease-in-out infinite;" />
  <text x="641" y="38" fill="#c9d1d9" font-size="11" font-weight="600" font-family="{FONT_STACK}">LIVE · {last_synced}</text>

  <!-- Left Donut Panel -->
  <rect x="24" y="76" width="268" height="{height - 100}" rx="12" fill="#0d1117" stroke="#21262d" />
  <circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="#21262d" stroke-width="18" />
  {chr(10).join("  " + s for s in donut_segments)}
  <text x="{cx}" y="{cy + 4}" text-anchor="middle" fill="#f0f6fc" font-size="34" font-weight="800" font-family="{FONT_STACK}">{total_solved}</text>
  <text x="{cx}" y="{cy + 24}" text-anchor="middle" fill="#8b949e" font-size="10.5" font-weight="600" letter-spacing="1.2" font-family="{FONT_STACK}">TOTAL SOLVED</text>

  <!-- Difficulty Pill under Donut -->
  <rect x="40" y="{height - 62}" width="236" height="26" rx="8" fill="#161b22" stroke="#21262d" />
  <text x="{cx}" y="{height - 45}" text-anchor="middle" font-size="11.5" font-weight="600" font-family="{FONT_STACK}">
    <tspan fill="#00b8a3">Easy {total_easy}</tspan>
    <tspan fill="#484f58">  ·  </tspan>
    <tspan fill="#ffc01e">Med {total_medium}</tspan>
    <tspan fill="#484f58">  ·  </tspan>
    <tspan fill="#ff375f">Hard {total_hard}</tspan>
  </text>

  <!-- Top Metric Pills (Right) -->
  <g font-family="{FONT_STACK}">
    <rect x="340" y="76" width="122" height="48" rx="10" fill="#0d1117" stroke="#21262d" />
    <text x="354" y="96" fill="#8b949e" font-size="10.5" font-weight="600">ACTIVE DAYS</text>
    <text x="354" y="115" fill="#58a6ff" font-size="17" font-weight="700">{active_days}</text>

    <rect x="474" y="76" width="122" height="48" rx="10" fill="#0d1117" stroke="#21262d" />
    <text x="488" y="96" fill="#8b949e" font-size="10.5" font-weight="600">CURRENT STREAK</text>
    <text x="488" y="115" fill="#3fb950" font-size="17" font-weight="700">{current_streak}d</text>

    <rect x="608" y="76" width="122" height="48" rx="10" fill="#0d1117" stroke="#21262d" />
    <text x="622" y="96" fill="#8b949e" font-size="10.5" font-weight="600">LONGEST STREAK</text>
    <text x="622" y="115" fill="#ffa116" font-size="17" font-weight="700">{longest_streak}d</text>
  </g>

  <!-- Platform Bars -->
  {chr(10).join("  " + r for r in bar_rows)}
</svg>
'''
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8")


def generate_daily_activity_svg(
    daily_log: dict[str, dict[str, Any]],
    today_str: str,
    out_path: Path,
) -> None:
    """Create an animated 14-day bar chart SVG of daily question counts."""
    width = 820
    height = 230
    days = 14

    end_date = datetime.strptime(today_str, "%Y-%m-%d").date()
    date_window = [(end_date - timedelta(days=days - 1 - i)) for i in range(days)]

    counts = [
        int((daily_log.get(d.strftime("%Y-%m-%d")) or {}).get("solved_today", 0))
        for d in date_window
    ]
    max_count = max(counts) if any(counts) else 1
    window_total = sum(counts)

    chart_left = 46
    chart_right = 786
    chart_top = 74
    chart_bottom = 182
    chart_height = chart_bottom - chart_top
    slot_w = (chart_right - chart_left) / days
    bar_w = 24

    bars: list[str] = []
    bar_keyframes: list[str] = []

    for i, (d, cnt) in enumerate(zip(date_window, counts)):
        cx = chart_left + i * slot_w + slot_w / 2
        bx = cx - bar_w / 2
        label = d.strftime("%d %b")
        delay = round(i * 0.04, 2)

        if cnt > 0:
            bar_h = max(10.0, (cnt / max_count) * chart_height)
            by = chart_bottom - bar_h
            anim = f"grow_{i}"
            bar_keyframes.append(
                f"@keyframes {anim} {{ "
                f"from {{ y: {chart_bottom}px; height: 0px; }} "
                f"to {{ y: {by:.1f}px; height: {bar_h:.1f}px; }} "
                f"}}"
            )
            bars.append(
                f'<rect x="{bx:.1f}" y="{chart_bottom}" width="{bar_w}" height="0" rx="5" '
                f'fill="url(#barGrad)" style="animation: {anim} 0.7s cubic-bezier(0.22, 1, 0.36, 1) {delay}s forwards;" />'
                f'<text x="{cx:.1f}" y="{by - 6:.1f}" text-anchor="middle" fill="#58a6ff" font-size="11" font-weight="700" font-family="{FONT_STACK}">+{cnt}</text>'
            )
        else:
            bars.append(
                f'<rect x="{bx:.1f}" y="{chart_bottom - 3}" width="{bar_w}" height="3" rx="1.5" fill="#21262d" />'
            )

        bars.append(
            f'<text x="{cx:.1f}" y="{chart_bottom + 18}" text-anchor="middle" fill="#8b949e" font-size="10" font-family="{FONT_STACK}">{label}</text>'
        )

    empty_notice = ""
    if window_total == 0:
        empty_notice = (
            f'<rect x="210" y="106" width="400" height="36" rx="18" fill="#161b22" stroke="#30363d" />'
            f'<text x="410" y="128" text-anchor="middle" fill="#8b949e" font-size="12" font-family="{FONT_STACK}">'
            f'Baseline captured — daily bars will grow as you solve problems!</text>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="14-Day Coding Activity">
  <defs>
    <linearGradient id="barGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#39d353" />
      <stop offset="100%" stop-color="#0e4429" />
    </linearGradient>
    <linearGradient id="cardBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#161b22" />
      <stop offset="100%" stop-color="#0d1117" />
    </linearGradient>
  </defs>

  <style>
    {chr(10).join("    " + k for k in bar_keyframes)}
  </style>

  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="url(#cardBg)" stroke="#30363d" />

  <text x="28" y="36" fill="#f0f6fc" font-size="16" font-weight="700" font-family="{FONT_STACK}">Daily Activity Graph (Last 14 Days)</text>
  <text x="792" y="36" text-anchor="end" fill="#3fb950" font-size="12" font-weight="600" font-family="{FONT_STACK}">+{window_total} solved in window</text>

  <!-- Subtle Grid Lines -->
  <line x1="{chart_left}" y1="{chart_top}" x2="{chart_right}" y2="{chart_top}" stroke="#21262d" stroke-dasharray="4 4" />
  <line x1="{chart_left}" y1="{(chart_top + chart_bottom) / 2:.1f}" x2="{chart_right}" y2="{(chart_top + chart_bottom) / 2:.1f}" stroke="#21262d" stroke-dasharray="4 4" />
  <line x1="{chart_left}" y1="{chart_bottom}" x2="{chart_right}" y2="{chart_bottom}" stroke="#30363d" />

  {chr(10).join("  " + b for b in bars)}
  {empty_notice}
</svg>
'''
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8")
