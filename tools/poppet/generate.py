#!/usr/bin/env python3
"""Generate Poppet scene images with Gemini, using existing scenes as style references.

Setup:   pip install google-genai pillow
         set GEMINI_API_KEY=...        (PowerShell: $env:GEMINI_API_KEY = "...")
Run:     python tools/poppet/generate.py                 # all scenes in scenes.json
         python tools/poppet/generate.py scene05         # only scenes whose file name contains this
         python tools/poppet/generate.py --add-to-index  # also add new cards to docs/poppet/index.html
Env:     GEMINI_IMAGE_MODEL overrides the model (default below; check the Gemini docs for current names).
"""
import argparse, json, os, sys
from pathlib import Path

from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "docs" / "poppet"
INDEX = OUT_DIR / "index.html"
MODEL = os.environ.get("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")


def add_card(file: str, title: str) -> None:
    html = INDEX.read_text(encoding="utf-8")
    if f'href="{file}"' in html:
        return
    card = (f'    <a class="card" href="{file}"><img loading="lazy" src="{file}" alt="">'
            f'<span>{title}</span></a>\n')
    marker = "  </div>\n</main>"
    if marker not in html:
        print("  ! could not find grid end in index.html; add the card manually")
        return
    INDEX.write_text(html.replace(marker, card + marker, 1), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("filter", nargs="?", default="", help="only scenes whose file name contains this")
    ap.add_argument("--add-to-index", action="store_true")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    if not os.environ.get("GEMINI_API_KEY"):
        sys.exit("Set GEMINI_API_KEY first.")

    cfg = json.loads((Path(__file__).parent / "scenes.json").read_text(encoding="utf-8"))
    refs = [types.Part.from_bytes(data=(ROOT / p).read_bytes(), mime_type="image/png")
            for p in cfg["references"]]
    client = genai.Client()
    config = types.GenerateContentConfig(
        response_modalities=["IMAGE"],
        image_config=types.ImageConfig(aspect_ratio="3:2"),
    )

    for scene in cfg["scenes"]:
        if args.filter not in scene["file"]:
            continue
        out = OUT_DIR / scene["file"]
        if out.exists() and not args.overwrite:
            print(f"skip {scene['file']} (exists; use --overwrite)")
            continue
        prompt = (f"Using the attached reference images for the people and the photographic style, "
                  f"create a new image.\n\nStyle: {cfg['style']}\n\nCharacters: {cfg['characters']}\n\n"
                  f"Scene: {scene['prompt']}")
        print(f"generating {scene['file']} ...")
        resp = client.models.generate_content(model=MODEL, contents=[*refs, prompt], config=config)
        data = next((p.inline_data.data for c in (resp.candidates or [])
                     for p in (c.content.parts or []) if p.inline_data), None)
        if not data:
            print("  ! no image returned (possibly blocked by safety filters):", resp.text)
            continue
        out.write_bytes(data)
        print("  saved", out.relative_to(ROOT))
        if args.add_to_index:
            add_card(scene["file"], scene["title"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
