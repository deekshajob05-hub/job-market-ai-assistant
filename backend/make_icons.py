from pathlib import Path
from PIL import Image, ImageDraw

frontend = Path(__file__).parent.parent / "frontend"

for size in (192, 512):
    image = Image.new("RGB", (size, size), "white")
    draw = ImageDraw.Draw(image)

    margin = size // 8

    draw.rectangle(
        (margin, margin, size - margin, size - margin),
        outline="black",
        width=max(2, size // 40),
    )

    draw.text(
        (size // 2, size // 2),
        "AI",
        fill="black",
        anchor="mm",
    )

    image.save(frontend / f"icon-{size}.png")

print("Icons created successfully.")