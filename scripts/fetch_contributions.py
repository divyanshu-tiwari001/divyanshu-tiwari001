"""Fetch public GitHub contribution calendar HTML and save structured stats to JSON."""

from __future__ import annotations

import json
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

DEFAULT_USERNAME = "divyanshu-tiwari001"
ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "contributions.json"

COUNT_RE = re.compile(r"^(\d+)\s+contribution")


def parse_count(tooltip_text: str) -> int:
    """Extract numeric contribution count from a GitHub calendar tooltip."""
    text = tooltip_text.strip()
    if text.lower().startswith("no contributions"):
        return 0
    match = COUNT_RE.match(text)
    if match:
        return int(match.group(1))
    return 0


def compute_stats(days: list[dict]) -> dict:
    """Compute streaks, best day, total, and monthly totals from sorted day records."""
    total = sum(d["count"] for d in days)
    best_day = max(days, key=lambda d: (d["count"], d["date"]), default={"date": None, "count": 0})

    longest_streak = 0
    running = 0
    for d in days:
        if d["count"] > 0:
            running += 1
            if running > longest_streak:
                longest_streak = running
        else:
            running = 0

    # Current streak: count backwards from the most recent day (allow today to be 0 if yesterday > 0)
    current_streak = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["count"] > 0:
        current_streak += 1
        idx -= 1

    monthly_totals: dict[str, int] = defaultdict(int)
    for d in days:
        monthly_totals[d["date"][:7]] += d["count"]

    return {
        "total_contributions": total,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "best_day": {"date": best_day["date"], "count": best_day["count"]},
        "monthly_totals": dict(sorted(monthly_totals.items())),
    }


def fetch_contributions(username: str) -> dict:
    """Fetch and parse the public GitHub contributions fragment for `username`."""
    url = f"https://github.com/users/{username}/contributions"
    resp = requests.get(
        url,
        headers={"User-Agent": "github-profile-readme-svg/1.0"},
        timeout=20,
    )
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    tooltips: dict[str, str] = {}
    for tip in soup.select("tool-tip[for]"):
        for_id = tip.get("for")
        if for_id:
            tooltips[for_id] = tip.get_text(" ", strip=True)

    days: list[dict] = []
    for cell in soup.select("td.ContributionCalendar-day[data-date]"):
        day_date = cell.get("data-date")
        if not day_date:
            continue
        cell_id = cell.get("id", "")
        level = int(cell.get("data-level", "0") or 0)
        count = parse_count(tooltips.get(cell_id, ""))
        if count == 0 and level > 0:
            # Fallback if tooltip was missing
            count = level
        days.append({"date": day_date, "count": count, "level": level})

    days.sort(key=lambda d: d["date"])
    if not days:
        raise RuntimeError(f"No contribution cells found for user '{username}'.")

    stats = compute_stats(days)
    return {
        "username": username,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "start_date": days[0]["date"],
        "end_date": days[-1]["date"],
        **stats,
        "days": days,
    }


def main() -> None:
    username = (
        sys.argv[1]
        if len(sys.argv) > 1
        else os.environ.get("GITHUB_USERNAME", DEFAULT_USERNAME)
    )
    data = fetch_contributions(username)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(
        f"Saved {len(data['days'])} days for {username}: "
        f"{data['total_contributions']} contributions, "
        f"current streak {data['current_streak']}d, "
        f"longest streak {data['longest_streak']}d -> {OUT_PATH}"
    )


if __name__ == "__main__":
    main()
