"""Render data/contributions.json into an animated 53-week SVG heatmap."""

from __future__ import annotations

import json
import os
from datetime import date, datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "contributions.json"
OUT_PATH = ROOT / "contrib-heatmap.svg"

# GitHub-inspired green ramp with a neon level-5 top end
PALETTE = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353", "#69f0a0"]

WIDTH = 860
PADDING_X = 24
PADDING_TOP = 38
LEFT_LABEL_W = 34
CELL_SIZE = 12
CELL_GAP = 3
STEP = CELL_SIZE + CELL_GAP  # 15px per column/row -> 53 * 15 = 795; 24 + 34 + 795 + 7 = 860
GRID_X = PADDING_X + LEFT_LABEL_W
GRID_Y = PADDING_TOP + 18

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAY_LABELS = {1: "Mon", 3: "Wed", 5: "Fri"}


def assign_level(day: dict, max_count: int) -> int:
    """Use GitHub's 0-4 level and promote top-tier days to neon level 5."""
    level = int(day.get("level", 0))
    count = int(day.get("count", 0))
    if count <= 0:
        return 0
    if level >= 4 and max_count >= 8 and count >= max(8, int(max_count * 0.75)):
        return 5
    return max(1, min(4, level))


def build_weeks(days: list[dict]) -> list[list[dict | None]]:
    """Group sorted daily records into Sunday-start weeks (7 rows per column)."""
    if not days:
        return []
    weeks: list[list[dict | None]] = []
    current_week: list[dict | None] = [None] * 7

    for idx, day in enumerate(days):
        dt = date.fromisoformat(day["date"])
        # Python weekday(): Mon=0..Sun=6 -> GitHub row: Sun=0..Sat=6
        row = (dt.weekday() + 1) % 7
        if row == 0 and idx > 0:
            weeks.append(current_week)
            current_week = [None] * 7
        current_week[row] = day

    if any(cell is not None for cell in current_week):
        weeks.append(current_week)

    # Keep at most the most recent 53 weeks so width stays fixed at 860px
    return weeks[-53:]


def render_svg(data: dict, static: bool = False) -> str:
    """Build the self-contained animated SVG string."""
    days = data["days"]
    weeks = build_weeks(days)
    max_count = max((d["count"] for d in days), default=0)

    grid_h = 7 * STEP - CELL_GAP
    footer_y = GRID_Y + grid_h + 28
    height = footer_y + 18

    # Month labels: place at the first week column where a new month appears
    month_labels: list[tuple[int, str]] = []
    last_month = None
    for col, week in enumerate(weeks):
        first_day = next((d for d in week if d is not None), None)
        if not first_day:
            continue
        m = int(first_day["date"][5:7])
        if m != last_month:
            # Avoid overlapping with previous label if too close
            if not month_labels or (col - month_labels[-1][0]) >= 3:
                month_labels.append((col, MONTH_NAMES[m - 1]))
            last_month = m

    rects_svg: list[str] = []
    for col, week in enumerate(weeks):
        for row, day in enumerate(week):
            if day is None:
                continue
            lvl = assign_level(day, max_count)
            fill = PALETTE[lvl]
            x = GRID_X + col * STEP
            y = GRID_Y + row * STEP
            # Diagonal reveal delay: sweeps top-left -> bottom-right
            delay = round((col * 0.022) + (row * 0.032), 3)
            tip = escape(f"{day['count']} contributions on {day['date']}")
            if static:
                rects_svg.append(
                    f'<rect x="{x}" y="{y}" width="{CELL_SIZE}" height="{CELL_SIZE}" '
                    f'rx="2.5" ry="2.5" fill="{fill}"><title>{tip}</title></rect>'
                )
            else:
                rects_svg.append(
                    f'<rect class="cell" x="{x}" y="{y}" width="{CELL_SIZE}" height="{CELL_SIZE}" '
                    f'rx="2.5" ry="2.5" fill="{fill}" style="animation-delay:{delay}s">'
                    f'<title>{tip}</title></rect>'
                )

    month_svg = "\n    ".join(
        f'<text x="{GRID_X + col * STEP}" y="{GRID_Y - 8}" class="label">{name}</text>'
        for col, name in month_labels
    )

    day_svg = "\n    ".join(
        f'<text x="{GRID_X - 8}" y="{GRID_Y + row * STEP + 9}" text-anchor="end" class="label">{label}</text>'
        for row, label in DAY_LABELS.items()
    )

    total = int(data.get("total_contributions", 0))
    cur_streak = int(data.get("current_streak", 0))
    long_streak = int(data.get("longest_streak", 0))
    best = data.get("best_day", {})
    best_count = int(best.get("count", 0))

    stats_text = (
        f"{total:,} contributions in the last year"
        f"  •  streak {cur_streak}d (max {long_streak}d)"
        f"  •  best {best_count}"
    )

    legend_x = WIDTH - PADDING_X - (len(PALETTE) * (CELL_SIZE + 3)) - 34
    legend_cells = "\n    ".join(
        f'<rect x="{legend_x + 30 + i * (CELL_SIZE + 3)}" y="{footer_y - 10}" '
        f'width="{CELL_SIZE}" height="{CELL_SIZE}" rx="2.5" ry="2.5" fill="{color}"/>'
        for i, color in enumerate(PALETTE)
    )

    style_block = ""
    if not static:
        style_block = """
  <style>
    @keyframes dropIn {
      0% {
        opacity: 0;
        transform: translateY(-6px) scale(0.82);
      }
      100% {
        opacity: 1;
        transform: translateY(0) scale(1);
      }
    }
    .cell {
      opacity: 0;
      transform-box: fill-box;
      transform-origin: center;
      animation: dropIn 0.28s cubic-bezier(0.2, 0.8, 0.2, 1) forwards;
    }
    .label {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 10px;
      fill: #8b949e;
    }
    .title {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12px;
      font-weight: 600;
      fill: #e6edf3;
    }
    .stats {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11px;
      fill: #8b949e;
    }
  </style>"""
    else:
        style_block = """
  <style>
    .label {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 10px;
      fill: #8b949e;
    }
    .title {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12px;
      font-weight: 600;
      fill: #e6edf3;
    }
    .stats {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11px;
      fill: #8b949e;
    }
  </style>"""

    username = escape(data.get("username", "user"))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" aria-label="GitHub contribution heatmap for {username}">
  {style_block}
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="10" ry="10" fill="#0d1117" stroke="#30363d"/>
  <text x="{PADDING_X}" y="24" class="title">@{username} — contribution calendar</text>
  <text x="{WIDTH - PADDING_X}" y="24" text-anchor="end" class="label">{escape(data.get("start_date", ""))} → {escape(data.get("end_date", ""))}</text>
  <g>
    {month_svg}
    {day_svg}
  </g>
  <g>
    {"".join(rects_svg)}
  </g>
  <text x="{PADDING_X}" y="{footer_y}" class="stats">{escape(stats_text)}</text>
  <g>
    <text x="{legend_x}" y="{footer_y}" class="label">Less</text>
    {legend_cells}
    <text x="{legend_x + 30 + len(PALETTE) * (CELL_SIZE + 3) + 4}" y="{footer_y}" class="label">More</text>
  </g>
</svg>
"""


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Missing {DATA_PATH}. Run fetch_contributions.py first.")
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    static = os.environ.get("STATIC", "0") == "1"
    svg = render_svg(data, static=static)
    OUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
