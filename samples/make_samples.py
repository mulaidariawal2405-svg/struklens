#!/usr/bin/env python3
"""Generate the three RESULTS.md test images: clean, label, tricky/blurry."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pathlib import Path

OUT = Path(__file__).parent


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def receipt(path, lines, blur=0, rotate=0, crop_bottom=0):
    img = Image.new("RGB", (640, 80 + 42 * len(lines)), "white")
    d = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        d.text((40, 40 + 42 * i), line, fill="black", font=font(30))
    if rotate:
        img = img.rotate(rotate, expand=True, fillcolor="white")
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    if crop_bottom:
        img = img.crop((0, 0, img.width, img.height - crop_bottom))
    img.save(path)
    print(path, img.size)


receipt(OUT / "01-clean-receipt.png", [
    "TOKO MAKMUR", "2026-12-26", "----------------",
    "Beras 5kg        1 x 65000", "Telur 1kg        2 x 28000",
    "Susu UHT 1L      1 x 18500", "----------------", "TOTAL            139500",
])
receipt(OUT / "02-food-label.png", [
    "YOGURT PLAIN 500g", "EXP 2027-01-03", "Keep refrigerated",
    "Price Rp 32000", "Protein 12g",
])
# Tricky: blurred, rotated, total cut off, one price unreadable.
receipt(OUT / "03-blurry-receipt.png", [
    "WARUNG SEDERHANA", "Nasi bungkus     2 x 15000",
    "Es teh           2 x 5000", "Kerupuk          1 x ????",
    "TOTAL            4xxxx",
], blur=2.2, rotate=4, crop_bottom=30)
