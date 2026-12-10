#!/usr/bin/env python3
"""One-off: edit the Twiggy/Bowie photo so Pete replaces the woman on the left.

    pip install google-genai
    $env:GEMINI_API_KEY = "..."
    python tools/poppet/pinups_swap.py [--variants 3]

Output goes to ScratchPad/poppet (outside the published docs/ folder).
"""
import argparse, os, sys
from pathlib import Path
from google import genai
from google.genai import types

POPPET = Path(__file__).resolve().parents[3] / "ScratchPad" / "poppet"
SRC = POPPET / "reference_david" / "twiggy_bowie.width-2880_XpF2VyUEF4OgnB9N.jpg"
PETE = sorted((POPPET / "reference_pete").glob("*.jp*g"))[:4]
MODEL = os.environ.get("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")

PROMPT = (
    "Edit image 1. Keep the man on the right (his face, hair, shoulders, pose, expression) and the plain "
    "pale blue-grey studio backdrop exactly as they are. Replace the woman on the left, whose head is tilted "
    "and resting against his shoulder, with Pete, the man shown in the other attached photos. Pete must be "
    "instantly recognisable from those photos: same face, bone structure, beard and hair. Keep the original "
    "composition: Pete's head tilted at the same angle and resting on the same shoulder, bare shoulders, same "
    "crop, same soft frontal studio lighting, same 1970s colour film grain and saturated pastel palette. Match "
    "skin tone and light direction so they look photographed together. Do not alter the man on the right, add "
    "no text, and do not beautify or de-age anyone."
)

def part(p: Path):
    return types.Part.from_bytes(data=p.read_bytes(), mime_type="image/jpeg")

ap = argparse.ArgumentParser()
ap.add_argument("--variants", type=int, default=1)
n = ap.parse_args().variants
if not os.environ.get("GEMINI_API_KEY"):
    sys.exit("Set GEMINI_API_KEY first.")
if not SRC.exists() or not PETE:
    sys.exit(f"Missing source or Pete references under {POPPET}")

client = genai.Client()
cfg = types.GenerateContentConfig(response_modalities=["IMAGE"])
for i in range(1, n + 1):
    resp = client.models.generate_content(model=MODEL, contents=[part(SRC), *map(part, PETE), PROMPT], config=cfg)
    data = next((p.inline_data.data for c in (resp.candidates or []) for p in (c.content.parts or [])
                 if p.inline_data), None)
    if not data:
        print(f"variant {i}: no image returned:", resp.text)
        continue
    out = POPPET / f"pinups_pete_v{i}.png"
    out.write_bytes(data)
    print("saved", out)
