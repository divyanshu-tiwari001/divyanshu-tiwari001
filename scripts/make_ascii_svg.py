"""Convert source-prepped.png into a self-typing monochrome ASCII portrait SVG (SMIL)."""

from __future__ import annotations

import os
import sys
from html import escape
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_IN = ROOT / "source-prepped.png"
DEFAULT_OUT = ROOT / "divyanshu-ascii.svg"

# Bright (sparse) -> dark (dense). Leading space clears pure-white background to nothing.
RAMP = " .`:-=+*cs#%@"

SVG_WIDTH = 370
COLS = 96
FONT_SIZE = 5.6
LINE_HEIGHT = 6.6
CHAR_WIDTH = 3.45  # approx monospace advance at font-size 5.6
PAD_X = 16
PAD_Y = 20


def image_to_ascii_rows(image_path: Path, cols: int = COLS, max_rows: int = 54) -> list[str]:
    """Downsample grayscale image to a character grid and map brightness to ASCII glyphs."""
    if not image_path.exists():
        raise FileNotFoundError(
            f"Prepped image not found: {image_path}. Run scripts/prep_photo.py first."
        )

    img = Image.open(image_path).convert("L")
    w, h = img.size
    # Account for monospace character aspect ratio (~0.52 width/height)
    rows = max(1, min(max_rows, round(cols * (h / w) * 0.52)))
    resized = img.resize((cols, rows), Image.Resampling.LANCZOS)
    pixels = np.array(resized, dtype=np.float32)

    ramp_len = len(RAMP)
    lines: list[str] = []
    for row in pixels:
        chars = []
        for val in row:
            # 255 (white) -> 0 (' '), 0 (black) -> ramp_len - 1 ('@')
            idx = int((255.0 - val) / 255.0 * (ramp_len - 1) + 0.5)
            idx = max(0, min(ramp_len - 1, idx))
            chars.append(RAMP[idx])
        lines.append("".join(chars).rstrip())
    return lines


def render_ascii_svg(lines: list[str], static: bool = False) -> str:
    """Render ASCII rows into a self-typing SMIL-animated SVG."""
    num_rows = len(lines)
    content_w = COLS * CHAR_WIDTH
    svg_height = PAD_Y * 2 + num_rows * LINE_HEIGHT + 8

    row_dur = 0.24
    row_stagger = 0.055

    defs_parts: list[str] = []
    body_parts: list[str] = []

    for i, line in enumerate(lines):
        y_baseline = PAD_Y + (i + 1) * LINE_HEIGHT
        y_box = y_baseline - LINE_HEIGHT + 1.2
        escaped_line = escape(line)

        if static:
            body_parts.append(
                f'<text x="{PAD_X}" y="{y_baseline:.1f}" class="ascii" xml:space="preserve">{escaped_line}</text>'
            )
            continue

        begin = round(i * row_stagger, 3)
        end = round(begin + row_dur, 3)
        line_w = max(CHAR_WIDTH, len(line) * CHAR_WIDTH + 2)

        defs_parts.append(
            f'<clipPath id="r{i}">'
            f'<rect x="{PAD_X}" y="{y_box:.1f}" width="0" height="{LINE_HEIGHT + 1:.1f}">'
            f'<animate attributeName="width" from="0" to="{line_w:.1f}" '
            f'begin="{begin}s" dur="{row_dur}s" fill="freeze"/>'
            f"</rect></clipPath>"
        )

        body_parts.append(
            f'<text x="{PAD_X}" y="{y_baseline:.1f}" class="ascii" '
            f'clip-path="url(#r{i})" xml:space="preserve">{escaped_line}</text>'
        )

        # Small block cursor riding the wipe edge while the row prints
        if line.strip():
            body_parts.append(
                f'<rect x="{PAD_X}" y="{y_box + 1:.1f}" width="3.2" height="{LINE_HEIGHT - 1.2:.1f}" '
                f'fill="#58a6ff" opacity="0">'
                f'<animate attributeName="opacity" values="0;0.9;0.9;0" keyTimes="0;0.05;0.95;1" '
                f'begin="{begin}s" dur="{row_dur}s" fill="freeze"/>'
                f'<animate attributeName="x" from="{PAD_X}" to="{PAD_X + line_w:.1f}" '
                f'begin="{begin}s" dur="{row_dur}s" fill="freeze"/>'
                f"</rect>"
            )

    defs_block = f"<defs>{''.join(defs_parts)}</defs>" if defs_parts else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{SVG_WIDTH}" height="{svg_height:.0f}" viewBox="0 0 {SVG_WIDTH} {svg_height:.0f}" role="img" aria-label="ASCII portrait">
  <style>
    .ascii {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
      font-size: {FONT_SIZE}px;
      fill: #c9d1d9;
      letter-spacing: 0px;
    }}
  </style>
  {defs_block}
  <rect x="0.5" y="0.5" width="{SVG_WIDTH - 1}" height="{svg_height - 1:.0f}" rx="10" ry="10" fill="#0d1117" stroke="#30363d"/>
  {"".join(body_parts)}
</svg>
"""


def main() -> None:
    in_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_IN
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUT
    static = os.environ.get("STATIC", "0") == "1"

    lines = image_to_ascii_rows(in_path)
    svg = render_ascii_svg(lines, static=static)
    out_path.write_text(svg, encoding="utf-8")
    print(f"Wrote {out_path} ({len(lines)} rows, {len(svg)} bytes)")


if __name__ == "__main__":
    main()
