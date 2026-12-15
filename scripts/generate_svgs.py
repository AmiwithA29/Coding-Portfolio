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
MONO_STACK = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"

# 24x28 Pixel Art Moon Knight sprite (each char maps to a hex color; '.' is transparent)
MOONKNIGHT_PALETTE = {
    "W": "#FFFFFF",
    "L": "#E2E8F0",
    "S": "#94A3B8",
    "D": "#475569",
    "K": "#090D16",
    "E": "#38BDF8",
    "C": "#BAE6FD",
    "G": "#1E293B",
}

MOONKNIGHT_SPRITE = [
    "...........WW...........",
    "..........WLLW..........",
    ".........WLLLLW.........",
    "........WLLSSLLW........",
    ".......WLLKKKKLLW.......",
    "......WLKKKKKKKKLW......",
    ".....WLKKKKEEKKEKLW.....",
    ".....WLKKKECCKECCLW.....",
    ".....WLKKKKKKKKKKLW.....",
    "......WLSSLLLLSSLW......",
    ".......WSSLLLLSSW.......",
    ".....WWLLLLCCLLLLWW.....",
    "....WLLLSSCEECSSLLLW....",
    "...WLLLSSLCLLCLLSSLLW...",
    "..WLLSS.LLCCCCLL.SSLLW..",
    "..WLSS..LLLLLLLL..SSLW..",
    ".WLLS...LLSSSSLL...SLLW.",
    ".WLS....LGGGGGGLL...SLW.",
    ".WS.....LGGSSGGL.....SW.",
    "........LLSSSSLL........",
    "........LLL..LLL........",
    ".......LLLL..LLLL.......",
    ".......LLLS..SLLL.......",
    ".......LLD....DLL.......",
    ".......SSD....DSS.......",
    "......SSDD....DDSS......",
]

CRESCENT_DART_SPRITE = [
    "..CC..",
    ".CEEC.",
    "CE..EC",
    "CE....",
    "CE..EC",
    ".CEEC.",
    "..CC..",
]


def _render_pixel_grid(
    grid: list[str],
    palette: dict[str, str],
    ox: float,
    oy: float,
    px: float,
) -> str:
    rects: list[str] = []
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            color = palette.get(ch)
            if not color:
                continue
            x = ox + c * px
            y = oy + r * px
            rects.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{px:.1f}" height="{px:.1f}" fill="{color}" />'
            )
    return "\n    ".join(rects)


def generate_moonknight_banner_svg(snapshot: dict[str, Any], out_path: Path) -> None:
    """Create an animated Pixel Art Moon Knight hero banner SVG."""
    width = 820
    height = 224
    total_solved = int(snapshot.get("total_solved", 0))
    total_contests = int(snapshot.get("total_contests", 0))
    active_days = int(snapshot.get("active_days", 0))
    current_streak = int(snapshot.get("current_streak", 0))

    knight_pixels = _render_pixel_grid(MOONKNIGHT_SPRITE, MOONKNIGHT_PALETTE, 56, 36, 5.5)
    dart_pixels = _render_pixel_grid(CRESCENT_DART_SPRITE, MOONKNIGHT_PALETTE, 198, 92, 4.0)

    stars = [
        (32, 28, 3, 0.0),
        (216, 34, 4, 0.5),
        (246, 72, 3, 1.1),
        (26, 134, 3, 0.8),
        (238, 166, 4, 0.3),
        (776, 30, 3, 0.7),
        (742, 184, 3, 1.3),
    ]
    star_elems = "\n  ".join(
        f'<rect x="{sx}" y="{sy}" width="{sz}" height="{sz}" fill="#BAE6FD" '
        f'style="animation: twinkle 2.4s ease-in-out {sd}s infinite;" />'
        for sx, sy, sz, sd in stars
    )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Moon Knight Pixel Art Coding Portfolio Banner">
  <defs>
    <linearGradient id="mkSky" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#050814" />
      <stop offset="55%" stop-color="#0b1222" />
      <stop offset="100%" stop-color="#0d1117" />
    </linearGradient>
    <linearGradient id="mkAccent" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38BDF8" />
      <stop offset="50%" stop-color="#E2E8F0" />
      <stop offset="100%" stop-color="#38BDF8" />
    </linearGradient>
    <radialGradient id="moonGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.32" />
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0" />
    </radialGradient>
  </defs>

  <style>
    @keyframes floatKnight {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-4px); }}
    }}
    @keyframes floatDart {{
      0%, 100% {{ transform: translate(0px, 0px); }}
      50% {{ transform: translate(3px, -5px); }}
    }}
    @keyframes twinkle {{
      0%, 100% {{ opacity: 0.9; }}
      50% {{ opacity: 0.2; }}
    }}
    @keyframes moonPulse {{
      0%, 100% {{ opacity: 0.85; }}
      50% {{ opacity: 1; }}
    }}
  </style>

  <!-- Night Sky Card -->
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="url(#mkSky)" stroke="#1e293b" />
  <rect x="1" y="1" width="{width - 2}" height="3.5" rx="2" fill="url(#mkAccent)" />

  <!-- Glowing Crescent Moon Backdrop -->
  <circle cx="122" cy="106" r="84" fill="url(#moonGlow)" />
  <g style="animation: moonPulse 3.5s ease-in-out infinite;">
    <circle cx="122" cy="94" r="52" fill="#E2E8F0" />
    <circle cx="139" cy="84" r="46" fill="#080e1c" />
  </g>

  <!-- Pixel Stars -->
  {star_elems}

  <!-- Ground Shadow -->
  <ellipse cx="122" cy="186" rx="46" ry="7" fill="#020617" opacity="0.8" />

  <!-- Pixel Art Moon Knight -->
  <g shape-rendering="crispEdges" style="animation: floatKnight 3s ease-in-out infinite;">
    {knight_pixels}
  </g>

  <!-- Floating Crescent Dart -->
  <g shape-rendering="crispEdges" style="animation: floatDart 2.2s ease-in-out infinite;">
    {dart_pixels}
  </g>

  <!-- Right Side Hero Typography & Live HUD -->
  <rect x="278" y="30" width="228" height="22" rx="6" fill="#0f172a" stroke="#1e3a5f" />
  <text x="290" y="45" fill="#38BDF8" font-size="10.5" font-weight="700" letter-spacing="1.1" font-family="{MONO_STACK}">FIST OF KHONSHU · CODOLIO</text>

  <text x="278" y="88" fill="#F8FAFC" font-size="30" font-weight="800" letter-spacing="0.5" font-family="{FONT_STACK}">Sneha Kumari</text>
  <text x="278" y="112" fill="#94A3B8" font-size="13.5" font-family="{FONT_STACK}">Competitive Programming &amp; DSA Portfolio · Rising every night</text>

  <!-- 4 Pixel-HUD Stat Pills -->
  <g font-family="{FONT_STACK}">
    <rect x="278" y="136" width="122" height="54" rx="10" fill="#0f172a" stroke="#1e293b" />
    <text x="292" y="156" fill="#94A3B8" font-size="10" font-weight="600">SOLVED</text>
    <text x="292" y="178" fill="#38BDF8" font-size="20" font-weight="800">{total_solved}</text>

    <rect x="410" y="136" width="122" height="54" rx="10" fill="#0f172a" stroke="#1e293b" />
    <text x="424" y="156" fill="#94A3B8" font-size="10" font-weight="600">CONTESTS</text>
    <text x="424" y="178" fill="#C084FC" font-size="20" font-weight="800">{total_contests}</text>

    <rect x="542" y="136" width="122" height="54" rx="10" fill="#0f172a" stroke="#1e293b" />
    <text x="556" y="156" fill="#94A3B8" font-size="10" font-weight="600">ACTIVE DAYS</text>
    <text x="556" y="178" fill="#4ADE80" font-size="20" font-weight="800">{active_days}</text>

    <rect x="674" y="136" width="122" height="54" rx="10" fill="#0f172a" stroke="#1e293b" />
    <text x="688" y="156" fill="#94A3B8" font-size="10" font-weight="600">STREAK</text>
    <text x="688" y="178" fill="#FBBF24" font-size="20" font-weight="800">{current_streak}d</text>
  </g>
</svg>
'''
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8")


def _esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def _platform_color(key: str, idx: int) -> str:
    return PLATFORM_COLORS.get(key, FALLBACK_COLORS[idx % len(FALLBACK_COLORS)])


def _platform_label(key: str) -> str:
    return PLATFORM_LABELS.get(key, key.capitalize())


def generate_overview_svg(snapshot: dict[str, Any], out_path: Path) -> None:
    """Create the hero animated circular donut & platform breakdown SVG card."""
    platforms: dict[str, dict[str, Any]] = snapshot.get("platforms") or {}
    total_solved = int(snapshot.get("total_solved", 0))
    active_days = int(snapshot.get("active_days", 0))
    current_streak = int(snapshot.get("current_streak", 0))
    longest_streak = int(snapshot.get("longest_streak", 0))
    total_contests = int(snapshot.get("total_contests", 0))
    last_synced = _esc(snapshot.get("last_synced_ist", "—"))

    sorted_platforms = sorted(
        platforms.items(),
        key=lambda item: int(item[1].get("total_solved", 0)),
        reverse=True,
    )

    total_easy = sum(int(p.get("easy") or 0) for p in platforms.values())
    total_medium = sum(int(p.get("medium") or 0) for p in platforms.values())
    total_hard = sum(int(p.get("hard") or 0) for p in platforms.values())

    extra_rows = max(0, len(sorted_platforms) - 4)
    width = 820
    height = 356 + extra_rows * 38

    cx, cy, radius = 154, 198, 74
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

    bar_rows: list[str] = []
    bar_keyframes: list[str] = []
    max_bar_width = 458
    start_x = 326
    start_y = 152

    for idx, (key, info) in enumerate(sorted_platforms):
        count = int(info.get("total_solved", 0))
        pct = (count / total_solved * 100.0) if total_solved > 0 else 0.0
        target_w = (
            max(4.0, (count / total_solved) * max_bar_width)
            if (total_solved > 0 and count > 0)
            else 0.0
        )
        color = _platform_color(key, idx)
        label = _esc(_platform_label(key))
        handle = _esc(info.get("handle") or "")
        y = start_y + idx * 39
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

  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="url(#bgGlow)" stroke="#30363d" />
  <rect x="1" y="1" width="{width - 2}" height="4" rx="2" fill="url(#topAccent)" />

  <text x="28" y="38" fill="#f0f6fc" font-size="18" font-weight="700" font-family="{FONT_STACK}">Codolio Coding Report</text>
  <text x="28" y="57" fill="#8b949e" font-size="12" font-family="{FONT_STACK}">All-time progress across linked platforms (count-only, daily auto-sync)</text>

  <rect x="615" y="20" width="177" height="28" rx="14" fill="#161b22" stroke="#30363d" />
  <circle cx="631" cy="34" r="4" fill="#2ea043" style="transform-origin: 631px 34px; animation: pulseDot 2s ease-in-out infinite;" />
  <text x="641" y="38" fill="#c9d1d9" font-size="11" font-weight="600" font-family="{FONT_STACK}">LIVE · {last_synced}</text>

  <!-- Left Donut Panel -->
  <rect x="24" y="76" width="268" height="{height - 100}" rx="12" fill="#0d1117" stroke="#21262d" />
  <circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="#21262d" stroke-width="18" />
  {chr(10).join("  " + s for s in donut_segments)}
  <text x="{cx}" y="{cy + 4}" text-anchor="middle" fill="#f0f6fc" font-size="34" font-weight="800" font-family="{FONT_STACK}">{total_solved}</text>
  <text x="{cx}" y="{cy + 24}" text-anchor="middle" fill="#8b949e" font-size="10.5" font-weight="600" letter-spacing="1.2" font-family="{FONT_STACK}">TOTAL SOLVED</text>

  <rect x="40" y="{height - 62}" width="236" height="26" rx="8" fill="#161b22" stroke="#21262d" />
  <text x="{cx}" y="{height - 45}" text-anchor="middle" font-size="11.5" font-weight="600" font-family="{FONT_STACK}">
    <tspan fill="#00b8a3">Easy {total_easy}</tspan>
    <tspan fill="#484f58">  ·  </tspan>
    <tspan fill="#ffc01e">Med {total_medium}</tspan>
    <tspan fill="#484f58">  ·  </tspan>
    <tspan fill="#ff375f">Hard {total_hard}</tspan>
  </text>

  <!-- Top 4 KPI Pills -->
  <g font-family="{FONT_STACK}">
    <rect x="326" y="76" width="107" height="48" rx="10" fill="#0d1117" stroke="#21262d" />
    <text x="338" y="95" fill="#8b949e" font-size="10" font-weight="600">ACTIVE DAYS</text>
    <text x="338" y="115" fill="#58a6ff" font-size="17" font-weight="700">{active_days}</text>

    <rect x="443" y="76" width="107" height="48" rx="10" fill="#0d1117" stroke="#21262d" />
    <text x="455" y="95" fill="#8b949e" font-size="10" font-weight="600">STREAK</text>
    <text x="455" y="115" fill="#3fb950" font-size="17" font-weight="700">{current_streak}d</text>

    <rect x="560" y="76" width="107" height="48" rx="10" fill="#0d1117" stroke="#21262d" />
    <text x="572" y="95" fill="#8b949e" font-size="10" font-weight="600">BEST STREAK</text>
    <text x="572" y="115" fill="#ffa116" font-size="17" font-weight="700">{longest_streak}d</text>

    <rect x="677" y="76" width="107" height="48" rx="10" fill="#0d1117" stroke="#21262d" />
    <text x="689" y="95" fill="#8b949e" font-size="10" font-weight="600">CONTESTS</text>
    <text x="689" y="115" fill="#bc8cff" font-size="17" font-weight="700">{total_contests}</text>
  </g>

  {chr(10).join("  " + r for r in bar_rows)}
</svg>
'''
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8")


def generate_weekly_and_contests_svg(
    snapshot: dict[str, Any],
    calendar: dict[str, int],
    today_str: str,
    out_path: Path,
) -> None:
    """Create a 2-panel SVG: Last 7 Days (1 Week) Activity Graph + Contests Breakdown."""
    width = 820
    height = 250

    end_date = datetime.strptime(today_str, "%Y-%m-%d").date()
    week_dates = [end_date - timedelta(days=6 - i) for i in range(7)]
    counts = [int(calendar.get(d.strftime("%Y-%m-%d"), 0)) for d in week_dates]
    max_cnt = max(counts) if any(counts) else 1
    week_total = sum(counts)

    chart_left = 44
    chart_right = 434
    chart_top = 82
    chart_bottom = 196
    chart_h = chart_bottom - chart_top
    slot_w = (chart_right - chart_left) / 7
    bar_w = 28

    bars: list[str] = []
    bar_keyframes: list[str] = []

    for i, (d, cnt) in enumerate(zip(week_dates, counts)):
        cx = chart_left + i * slot_w + slot_w / 2
        bx = cx - bar_w / 2
        day_lbl = d.strftime("%a")
        date_lbl = d.strftime("%d %b")
        delay = round(i * 0.06, 2)

        if cnt > 0:
            bar_h = max(10.0, (cnt / max_cnt) * chart_h)
            by = chart_bottom - bar_h
            anim = f"wgrow_{i}"
            bar_keyframes.append(
                f"@keyframes {anim} {{ "
                f"from {{ y: {chart_bottom}px; height: 0px; }} "
                f"to {{ y: {by:.1f}px; height: {bar_h:.1f}px; }} "
                f"}}"
            )
            bars.append(
                f'<rect x="{bx:.1f}" y="{chart_bottom}" width="{bar_w}" height="0" rx="6" '
                f'fill="url(#weekGrad)" style="animation: {anim} 0.75s cubic-bezier(0.22, 1, 0.36, 1) {delay}s forwards;" />'
                f'<text x="{cx:.1f}" y="{by - 6:.1f}" text-anchor="middle" fill="#3fb950" font-size="11" font-weight="700" font-family="{FONT_STACK}">{cnt}</text>'
            )
        else:
            bars.append(
                f'<rect x="{bx:.1f}" y="{chart_bottom - 3}" width="{bar_w}" height="3" rx="1.5" fill="#21262d" />'
            )

        bars.append(
            f'<text x="{cx:.1f}" y="{chart_bottom + 15}" text-anchor="middle" fill="#c9d1d9" font-size="10.5" font-weight="600" font-family="{FONT_STACK}">{day_lbl}</text>'
            f'<text x="{cx:.1f}" y="{chart_bottom + 28}" text-anchor="middle" fill="#8b949e" font-size="9.5" font-family="{FONT_STACK}">{date_lbl}</text>'
        )

    contests: dict[str, dict[str, Any]] = snapshot.get("contests") or {}
    total_contests = int(snapshot.get("total_contests", 0))
    platforms: dict[str, dict[str, Any]] = snapshot.get("platforms") or {}

    contest_rows: list[str] = []
    ordered_c = sorted(
        contests.items(),
        key=lambda item: int(item[1].get("count", 0)),
        reverse=True,
    )

    row_y = 104
    for idx, (pkey, cinfo) in enumerate(ordered_c[:4]):
        cnt = int(cinfo.get("count", 0))
        color = _platform_color(pkey, idx)
        label = _esc(_platform_label(pkey))
        p_stats = platforms.get(pkey) or {}
        rating = p_stats.get("current_rating") or p_stats.get("max_rating")
        stars = p_stats.get("stars")
        rating_txt = f"Rating {rating}" + (f" ({stars}★)" if stars else "") if rating else "Unrated"
        latest = cinfo.get("latest_contest") or {}
        latest_name = _esc(latest.get("name") or "")
        if len(latest_name) > 22:
            latest_name = latest_name[:20] + "…"

        sub_txt = f"{rating_txt}" + (f" · {latest_name}" if latest_name else "")
        badge_bg = "#1f2937" if cnt > 0 else "#161b22"
        badge_fg = "#f0f6fc" if cnt > 0 else "#8b949e"

        contest_rows.append(
            f'<g style="opacity: 0; animation: fadeC 0.5s ease {0.1 + idx * 0.1}s forwards;">'
            f'  <rect x="476" y="{row_y}" width="318" height="32" rx="8" fill="#0d1117" stroke="#21262d" />'
            f'  <circle cx="491" cy="{row_y + 16}" r="4" fill="{color}" />'
            f'  <text x="502" y="{row_y + 14}" fill="#e6edf3" font-size="12" font-weight="600" font-family="{FONT_STACK}">{label}</text>'
            f'  <text x="502" y="{row_y + 26}" fill="#8b949e" font-size="9.5" font-family="{FONT_STACK}">{sub_txt}</text>'
            f'  <rect x="730" y="{row_y + 6}" width="54" height="20" rx="10" fill="{badge_bg}" stroke="#30363d" />'
            f'  <text x="757" y="{row_y + 19}" text-anchor="middle" fill="{badge_fg}" font-size="11" font-weight="700" font-family="{FONT_STACK}">{cnt}</text>'
            f'</g>'
        )
        row_y += 36

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="1-Week Activity and Contests">
  <defs>
    <linearGradient id="weekGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#39d353" />
      <stop offset="100%" stop-color="#0e4429" />
    </linearGradient>
    <linearGradient id="panelBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#161b22" />
      <stop offset="100%" stop-color="#0d1117" />
    </linearGradient>
  </defs>

  <style>
    @keyframes fadeC {{
      from {{ opacity: 0; transform: translateX(4px); }}
      to {{ opacity: 1; transform: translateX(0); }}
    }}
    {chr(10).join("    " + k for k in bar_keyframes)}
  </style>

  <!-- Left Card: 7-Day Activity -->
  <rect x="0.5" y="0.5" width="448" height="{height - 1}" rx="14" fill="url(#panelBg)" stroke="#30363d" />
  <text x="24" y="34" fill="#f0f6fc" font-size="16" font-weight="700" font-family="{FONT_STACK}">Last 7 Days Activity</text>
  <text x="24" y="52" fill="#8b949e" font-size="11.5" font-family="{FONT_STACK}">Daily submissions across all platforms</text>
  <rect x="316" y="20" width="114" height="24" rx="12" fill="#0d1117" stroke="#238636" />
  <text x="373" y="36" text-anchor="middle" fill="#3fb950" font-size="11" font-weight="700" font-family="{FONT_STACK}">{week_total} this week</text>

  <line x1="{chart_left}" y1="{chart_top}" x2="{chart_right}" y2="{chart_top}" stroke="#21262d" stroke-dasharray="4 4" />
  <line x1="{chart_left}" y1="{(chart_top + chart_bottom) / 2:.1f}" x2="{chart_right}" y2="{(chart_top + chart_bottom) / 2:.1f}" stroke="#21262d" stroke-dasharray="4 4" />
  <line x1="{chart_left}" y1="{chart_bottom}" x2="{chart_right}" y2="{chart_bottom}" stroke="#30363d" />
  {chr(10).join("  " + b for b in bars)}

  <!-- Right Card: Contests Participated -->
  <rect x="460.5" y="0.5" width="359" height="{height - 1}" rx="14" fill="url(#panelBg)" stroke="#30363d" />
  <text x="478" y="34" fill="#f0f6fc" font-size="16" font-weight="700" font-family="{FONT_STACK}">Contests Participated</text>
  <text x="478" y="52" fill="#8b949e" font-size="11.5" font-family="{FONT_STACK}">Auto-synced ratings &amp; contest count</text>

  <rect x="476" y="64" width="318" height="30" rx="8" fill="#1c2128" stroke="#30363d" />
  <text x="490" y="83" fill="#c9d1d9" font-size="12" font-weight="600" font-family="{FONT_STACK}">Total Contests Given</text>
  <text x="780" y="84" text-anchor="end" fill="#bc8cff" font-size="15" font-weight="800" font-family="{FONT_STACK}">{total_contests}</text>

  {chr(10).join("  " + r for r in contest_rows)}
</svg>
'''
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8")


def _heat_color(count: int) -> str:
    if count <= 0:
        return "#161b22"
    if count <= 2:
        return "#0e4429"
    if count <= 5:
        return "#006d32"
    if count <= 10:
        return "#26a641"
    return "#39d353"


def generate_heatmap_svg(
    snapshot: dict[str, Any],
    calendar: dict[str, int],
    today_str: str,
    out_path: Path,
) -> None:
    """Create a 52-week GitHub-style historical coding heatmap SVG."""
    width = 820
    height = 198

    end_date = datetime.strptime(today_str, "%Y-%m-%d").date()
    days_since_sunday = (end_date.weekday() + 1) % 7
    current_week_sunday = end_date - timedelta(days=days_since_sunday)
    start_sunday = current_week_sunday - timedelta(weeks=52)

    cell_size = 11.5
    cell_gap = 2.6
    step = cell_size + cell_gap
    grid_x = 46
    grid_y = 66

    cells: list[str] = []
    month_labels: list[str] = []
    seen_months: set[tuple[int, int]] = set()

    total_year_submissions = 0
    active_year_days = 0

    for col in range(53):
        col_date = start_sunday + timedelta(days=col * 7)
        if (col_date.year, col_date.month) not in seen_months and col < 52:
            seen_months.add((col_date.year, col_date.month))
            mx = grid_x + col * step
            month_labels.append(
                f'<text x="{mx:.1f}" y="{grid_y - 8}" fill="#8b949e" font-size="10" font-family="{FONT_STACK}">{col_date.strftime("%b")}</text>'
            )

        for row in range(7):
            d = col_date + timedelta(days=row)
            if d > end_date:
                continue
            d_str = d.strftime("%Y-%m-%d")
            cnt = int(calendar.get(d_str, 0))
            if cnt > 0:
                total_year_submissions += cnt
                active_year_days += 1

            cx = grid_x + col * step
            cy = grid_y + row * step
            fill = _heat_color(cnt)
            stroke = "#21262d" if cnt == 0 else fill
            delay = round((col % 18) * 0.02, 2)
            cells.append(
                f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell_size}" height="{cell_size}" rx="2.5" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="0.5" '
                f'style="opacity: 0; animation: cellFade 0.4s ease {delay}s forwards;">'
                f'<title>{d_str}: {cnt} activity</title></rect>'
            )

    day_labels = [
        (1, "Mon"),
        (3, "Wed"),
        (5, "Fri"),
    ]
    day_label_elems = [
        f'<text x="{grid_x - 8}" y="{grid_y + r * step + 9:.1f}" text-anchor="end" fill="#8b949e" font-size="9.5" font-family="{FONT_STACK}">{lbl}</text>'
        for r, lbl in day_labels
    ]

    legend_colors = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
    legend_elems = [
        f'<rect x="{688 + i * 15}" y="172" width="11" height="11" rx="2" fill="{c}" stroke="#21262d" stroke-width="0.5" />'
        for i, c in enumerate(legend_colors)
    ]

    total_all_time_days = int(snapshot.get("active_days", active_year_days))

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Historical Coding Activity Heatmap">
  <defs>
    <linearGradient id="hmBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#161b22" />
      <stop offset="100%" stop-color="#0d1117" />
    </linearGradient>
  </defs>

  <style>
    @keyframes cellFade {{
      from {{ opacity: 0; transform: scale(0.85); }}
      to {{ opacity: 1; transform: scale(1); }}
    }}
  </style>

  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="url(#hmBg)" stroke="#30363d" />

  <text x="24" y="32" fill="#f0f6fc" font-size="15.5" font-weight="700" font-family="{FONT_STACK}">All-Time Coding Heatmap (Past 52 Weeks + Historical)</text>
  <text x="794" y="32" text-anchor="end" fill="#8b949e" font-size="11.5" font-weight="600" font-family="{FONT_STACK}">
    <tspan fill="#3fb950">{total_all_time_days} active days</tspan> · {total_year_submissions} submissions in past year
  </text>

  {chr(10).join("  " + m for m in month_labels)}
  {chr(10).join("  " + d for d in day_label_elems)}
  {chr(10).join("  " + c for c in cells)}

  <text x="680" y="181" text-anchor="end" fill="#8b949e" font-size="10" font-family="{FONT_STACK}">Less</text>
  {chr(10).join("  " + l for l in legend_elems)}
  <text x="768" y="181" fill="#8b949e" font-size="10" font-family="{FONT_STACK}">More</text>
</svg>
'''
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8")
