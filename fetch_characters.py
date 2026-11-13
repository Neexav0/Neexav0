"""
Downloads character portraits from the AniList API, crops them to 3:4,
rounds the corners, and saves them to assets/characters/.

Usage:
    pip install requests pillow
    python fetch_characters.py

Run it from the root of your Neexav0/Neexav0 repo, then commit the assets folder.
"""
import io
import re
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw

# (search name, optional anime hint used only to pick the right match)
CHARACTERS = [
    "Mikasa Ackerman",
    "Marin Kitagawa",
    "Zero Two",
    "Mai Sakurajima",
    "Miku Nakano",
    "Yor Forger",
    "Kaguya Shinomiya",
    "Rei Ayanami",
    "Nami",
    "Nico Robin",
    "Boa Hancock",
    "Hinata Hyuga",
    "Rukia Kuchiki",
    "Shinobu Kocho",
    "Mio Akiyama",
]

API = "https://graphql.anilist.co"
QUERY = """
query ($q: String) {
  Page(perPage: 1) {
    characters(search: $q, sort: FAVOURITES_DESC) {
      name { full }
      image { large }
    }
  }
}
"""
OUT = Path("assets/characters")
SIZE = (240, 320)  # 3:4 portrait
RADIUS = 40


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def round_corners(img: Image.Image) -> Image.Image:
    scale = 4  # draw the mask big, then shrink, for smooth edges
    mask = Image.new("L", (SIZE[0] * scale, SIZE[1] * scale), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, SIZE[0] * scale - 1, SIZE[1] * scale - 1), RADIUS * scale, fill=255
    )
    mask = mask.resize(SIZE, Image.LANCZOS)
    img = img.convert("RGBA")
    img.putalpha(mask)
    return img


def crop_top_3x4(img: Image.Image) -> Image.Image:
    w, h = img.size
    target_h = int(w * 4 / 3)
    if target_h < h:  # keep the top, where faces usually are
        img = img.crop((0, 0, w, target_h))
    else:
        target_w = int(h * 3 / 4)
        left = (w - target_w) // 2
        img = img.crop((left, 0, left + target_w, h))
    return img.resize(SIZE, Image.LANCZOS)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    headers = {"User-Agent": "readme-character-fetcher"}
    for name in CHARACTERS:
        try:
            r = requests.post(
                API, json={"query": QUERY, "variables": {"q": name}},
                headers=headers, timeout=20,
            )
            r.raise_for_status()
            chars = r.json()["data"]["Page"]["characters"]
            if not chars:
                print(f"[miss] {name}: no result")
                continue
            found = chars[0]
            img_bytes = requests.get(found["image"]["large"], headers=headers, timeout=20).content
            img = round_corners(crop_top_3x4(Image.open(io.BytesIO(img_bytes))))
            img.save(OUT / f"{slugify(name)}.png")
            print(f"[ok]   {name} -> matched '{found['name']['full']}'")
        except Exception as e:
            print(f"[fail] {name}: {e}")
        time.sleep(0.8)  # stay under AniList's rate limit


if __name__ == "__main__":
    main()
