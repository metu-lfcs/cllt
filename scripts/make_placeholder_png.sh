import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

out = Path(sys.argv[1])
label = sys.argv[2] if len(sys.argv) > 2 else "PLACEHOLDER"

out.parent.mkdir(parents=True, exist_ok=True)

W, H = 1200, 700
img = Image.new("RGB", (W, H), color=(245, 245, 245))
draw = ImageDraw.Draw(img)

# Use default font (portable). If you want nicer, point to a .ttf.
font = ImageFont.load_default()

text = f"UNDER CONSTRUCTION\n{label}"
draw.rectangle([(10, 10), (W - 10, H - 10)], outline=(0, 0, 0), width=6)

# crude centering with multiline
lines = text.split("\n")
y = H // 2 - 20 * len(lines)
for line in lines:
    bbox = draw.textbbox((0, 0), line, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((W - tw) / 2, y), line, fill=(0, 0, 0), font=font)
    y += th + 10

img.save(out)
