"""Generate a neofetch-style animated SVG info card (info-card.svg)."""

from __future__ import annotations

import os
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "info-card.svg"

WIDTH = 490
PAD_X = 24
PAD_Y = 24

# Update these fields with your own details
PROFILE = {
    "user": "divyanshu@github",
    "subtitle": "neofetch --profile",
    "rows": [
        ("Now", [
            "Web Dev & Designer @ SkillStreet",
            "Building AI UIs & React/Next.js apps",
        ]),
        ("Prev", [
            "Product & Frontend @ OpaclyHQ",
            "Web & Growth @ Novaa Speed",
        ]),
        ("Stack", [
            "React, Next.js, TypeScript, Tailwind",
            "Python, Vite, GenAI / LLM APIs",
        ]),
        ("Highlights", [
            "Google for Startups: Prompt to Prototype",
            "Scaler Young Innovators Excellence",
            "divyanshu.is-a.dev • Bihar, India",
        ]),
    ],
    "palette": ["#58a6ff", "#3fb950", "#d29922", "#f85149", "#bc8cff", "#39c5cf"],
}


def render_info_card(profile: dict = PROFILE, static: bool = False) -> str:
    """Render the neofetch-style info card SVG with staggered line fade-in."""
    user = profile["user"]
    rows = profile["rows"]
    palette = profile["palette"]

    lines_svg: list[str] = []
    y = 66
    step_idx = 0

    def add_line(content: str, line_y: int) -> None:
        nonlocal step_idx
        delay = round(0.08 + step_idx * 0.11, 2)
        step_idx += 1
        if static:
            lines_svg.append(f'<g transform="translate(0,{line_y})">{content}</g>')
        else:
            lines_svg.append(
                f'<g class="row" style="animation-delay:{delay}s">'
                f'<g transform="translate(0,{line_y})">{content}</g></g>'
            )

    # Header: user@host + divider
    add_line(
        f'<text x="{PAD_X}" y="0" class="user">{escape(user)}</text>',
        y,
    )
    y += 16
    add_line(
        f'<text x="{PAD_X}" y="0" class="muted">{"─" * len(user)}</text>',
        y,
    )
    y += 24

    label_x = PAD_X
    val_x = PAD_X + 108

    for key, values in rows:
        for i, val in enumerate(values):
            key_text = f'<text x="{label_x}" y="0" class="key">{escape(key)}</text>' if i == 0 else ""
            sep_text = f'<text x="{val_x - 16}" y="0" class="muted">:</text>' if i == 0 else ""
            val_text = f'<text x="{val_x}" y="0" class="val">{escape(val)}</text>'
            add_line(f"{key_text}{sep_text}{val_text}", y)
            y += 22
        y += 8

    # Terminal color blocks at the bottom (classic neofetch touch)
    y += 6
    swatches = "".join(
        f'<rect x="{PAD_X + i * 28}" y="0" width="22" height="12" rx="2" fill="{c}"/>'
        for i, c in enumerate(palette)
    )
    add_line(swatches, y)
    height = y + 36

    anim_css = (
        ""
        if static
        else """
    @keyframes fadeSlide {
      0% { opacity: 0; transform: translateX(-8px); }
      100% { opacity: 1; transform: translateX(0); }
    }
    .row {
      opacity: 0;
      animation: fadeSlide 0.35s cubic-bezier(0.2, 0.8, 0.2, 1) forwards;
    }"""
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" aria-label="Neofetch profile card for {escape(user)}">
  <style>
    {anim_css}
    .titlebar {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11px;
      fill: #8b949e;
    }}
    .user {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 14px;
      font-weight: 700;
      fill: #58a6ff;
    }}
    .key {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12.5px;
      font-weight: 700;
      fill: #39d353;
    }}
    .val {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12.5px;
      fill: #e6edf3;
    }}
    .muted {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12.5px;
      fill: #6e7681;
    }}
  </style>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="10" ry="10" fill="#0d1117" stroke="#30363d"/>
  <!-- macOS-style terminal title bar -->
  <circle cx="20" cy="18" r="5" fill="#ff5f56"/>
  <circle cx="36" cy="18" r="5" fill="#ffbd2e"/>
  <circle cx="52" cy="18" r="5" fill="#27c93f"/>
  <text x="{WIDTH / 2}" y="22" text-anchor="middle" class="titlebar">{escape(profile["subtitle"])}</text>
  <line x1="1" y1="34" x2="{WIDTH - 1}" y2="34" stroke="#21262d"/>
  {"".join(lines_svg)}
</svg>
"""


def main() -> None:
    static = os.environ.get("STATIC", "0") == "1"
    svg = render_info_card(static=static)
    OUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
