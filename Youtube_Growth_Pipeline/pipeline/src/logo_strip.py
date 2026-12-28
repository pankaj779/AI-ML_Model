"""Cover the small Pollinations mark that the free image API stamps on backgrounds."""

from __future__ import annotations

from PIL import Image, ImageDraw, ImageFilter

# Bump this when the cover changes, so finished scene clips are rendered again.
LOGO_STRIP_VERSION = "corner-cover-v1"


def strip_corner_logo(image: Image.Image) -> Image.Image:
    """Paint over the bottom-right corner where the free API writes its logo."""
    image = image.convert("RGB")
    width, height = image.size
    logo_w = max(150, round(width * 0.24))
    logo_h = max(34, round(height * 0.11))
    left, top = width - logo_w, height - logo_h
    donor = image.crop((left, max(0, top - logo_h - 4), width, top))
    donor = donor.resize((logo_w, logo_h), Image.Resampling.BICUBIC)
    donor = donor.filter(ImageFilter.GaussianBlur(0.8))

    mask = Image.new("L", (logo_w, logo_h), 0)
    feather = 10
    ImageDraw.Draw(mask).rectangle((feather, feather, logo_w - 1, logo_h - 1), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(feather / 2))

    cleaned = image.copy()
    cleaned.paste(donor, (left, top), mask)
    return cleaned
