"""Prepare a portrait photo for ASCII conversion: remove background, apply CLAHE, composite on white."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from rembg import remove

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "source-prepped.png"


def prep_photo(input_path: Path, output_path: Path = DEFAULT_OUT) -> Path:
    """Isolate subject with rembg, enhance local contrast with CLAHE, and composite onto white."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input photo not found: {input_path}")

    raw_bytes = input_path.read_bytes()
    cutout_bytes = remove(raw_bytes)
    rgba = Image.open(io.BytesIO(cutout_bytes)).convert("RGBA")
    arr = np.array(rgba)

    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3].astype(np.float32) / 255.0

    # Auto-crop to subject bounding box with small padding
    ys, xs = np.where(alpha > 0.05)
    if len(ys) > 0 and len(xs) > 0:
        h, w = alpha.shape
        pad_y = int((ys.max() - ys.min()) * 0.06)
        pad_x = int((xs.max() - xs.min()) * 0.06)
        y0 = max(0, int(ys.min()) - pad_y)
        y1 = min(h, int(ys.max()) + pad_y)
        x0 = max(0, int(xs.min()) - pad_x)
        x1 = min(w, int(xs.max()) + pad_x)
        rgb = rgb[y0:y1, x0:x1]
        alpha = alpha[y0:y1, x0:x1]

    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray).astype(np.float32)

    # Composite onto pure white (255) so background maps to space in the ASCII ramp
    composited = enhanced * alpha + 255.0 * (1.0 - alpha)
    result = np.clip(composited, 0, 255).astype(np.uint8)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(result, mode="L").save(output_path)
    return output_path


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/prep_photo.py <input-photo> [output-path]")
        sys.exit(1)
    in_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUT
    saved = prep_photo(in_path, out_path)
    print(f"Saved prepped grayscale image -> {saved}")


if __name__ == "__main__":
    main()
