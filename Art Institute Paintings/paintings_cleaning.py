"""Build paintings.csv from the Art Institute of Chicago public API.

Selects public-domain paintings with an image in the department
"Painting and Sculpture of Europe", downloads each image once through the
museum's IIIF server, and computes simple color and texture summaries. Also
counts the entries in each painting's exhibition and publication histories.

Usage:
    python paintings_cleaning.py --cache images/ --out paintings.csv

Images are cached in --cache, so a rerun downloads only new ones. Requests are
single-threaded and throttled to at most one per second, as the API docs ask.
"""

import argparse
import json
import os
import re
import time
import urllib.request

import numpy as np
import pandas as pd
from PIL import Image

API = "https://api.artic.edu/api/v1/artworks/search"
IIIF = "https://www.artic.edu/iiif/2/{}/full/843,/0/default.jpg"
HEADERS = {"User-Agent": "course-dataset-builder", "Content-Type": "application/json"}
FIELDS = ["id", "title", "artist_title", "date_start", "place_of_origin",
          "department_title", "style_title", "medium_display", "dimensions",
          "dimensions_detail", "image_id", "exhibition_history",
          "publication_history"]
# The search endpoint returns at most 1,000 results per query, so split by date.
DATE_RANGES = [{"lt": 1600}, {"gte": 1600, "lt": 1800}, {"gte": 1800, "lt": 1880},
               {"gte": 1880}]
WIDTH = 200  # features are computed on images resized to this width


def wait():
    time.sleep(1.1)


def search(date_range, page):
    body = {
        "query": {"bool": {"must": [
            {"term": {"artwork_type_id": 1}},  # Painting
            {"term": {"is_public_domain": True}},
            {"term": {"department_title.keyword": "Painting and Sculpture of Europe"}},
            {"exists": {"field": "image_id"}},
            {"range": {"date_start": date_range}},
        ]}},
        "limit": 100, "page": page, "fields": FIELDS,
    }
    req = urllib.request.Request(API, data=json.dumps(body).encode(), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def fetch_metadata():
    rows = []
    for date_range in DATE_RANGES:
        page = 1
        while True:
            result = search(date_range, page)
            wait()
            rows.extend(result["data"])
            if page >= result["pagination"]["total_pages"]:
                break
            page += 1
    return rows


SIZE = re.compile(r"(\d+(?:\.\d+)?)\s*×\s*(\d+(?:\.\d+)?)(?:\s*×\s*\d+(?:\.\d+)?)?\s*cm")


def unframed_size(text, details):
    """Width and height in cm of the unframed work.

    The text field lists height first and keeps one decimal place, so use the
    first "H × W cm" match in a part not labeled as framed (parts are separated
    by ";", e.g. "Panel: 37.6 × 72.4 cm; Framed: 43.2 × 78.7 cm"). When the
    text has only framed sizes, the size is missing. The structured field
    truncates to whole cm, so it is only a fallback when the text has no size.
    """
    parts = (text or "").split(";")
    found = False
    for part in parts:
        m = SIZE.search(part)
        if not m:
            continue
        found = True
        label = part[:m.start()].lower()
        if "framed" not in label and "each frame" not in label:
            return float(m.group(2)), float(m.group(1))
    if found:
        return None, None
    for d in details or []:
        if not d.get("clarification"):
            return d.get("width"), d.get("height")
    return None, None


def count_entries(text):
    """Number of entries in an exhibition or publication history.

    Entries are on separate lines, sometimes with blank lines between them. A
    line that ends in a letter or a comma is a wrapped entry, so it is joined
    to the next line instead of counted on its own.
    """
    count = 0
    joining = False
    for line in (text or "").split("\n"):
        line = line.strip()
        if not line:
            continue
        if not joining:
            count += 1
        joining = re.search(r"[A-Za-zÀ-ÿ,:;–—-]$", line) is not None
    return count


def download(image_id, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return True
    req = urllib.request.Request(IIIF.format(image_id), headers={"User-Agent": HEADERS["User-Agent"]})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
    except Exception as err:
        print(f"skip {image_id}: {err}")
        wait()
        return False
    with open(path, "wb") as f:
        f.write(data)
    wait()
    return True


def features(path):
    im = Image.open(path).convert("RGB")
    im = im.resize((WIDTH, max(1, round(im.height * WIDTH / im.width))), Image.LANCZOS)
    rgb = np.asarray(im, dtype=float) / 255
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    gray = 0.299 * r + 0.587 * g + 0.114 * b
    hsv = np.asarray(im.convert("HSV"), dtype=float) / 255
    rg = r - g
    yb = 0.5 * (r + g) - b
    # Hasler and Suesstrunk (2003) colorfulness
    colorful = np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2)
    edges = (np.abs(np.diff(gray, axis=1)).mean() + np.abs(np.diff(gray, axis=0)).mean()) / 2
    return {
        "brightness": 100 * gray.mean(),
        "contrast": 100 * gray.std(),
        "saturation": 100 * hsv[..., 1].mean(),
        "colorfulness": 100 * colorful,
        "warmth": 100 * (r - b).mean(),
        "edges": 100 * edges,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", default="images")
    parser.add_argument("--out", default="paintings.csv")
    args = parser.parse_args()
    os.makedirs(args.cache, exist_ok=True)

    records = {r["id"]: r for r in fetch_metadata()}
    print(f"{len(records)} paintings")
    rows = []
    for r in records.values():
        path = os.path.join(args.cache, f"{r['id']}.jpg")
        if not download(r["image_id"], path):
            continue
        width, height = unframed_size(r.get("dimensions"), r.get("dimensions_detail"))
        rows.append({
            "id": r["id"],
            "title": r["title"],
            "artist": r["artist_title"],
            "year": r["date_start"],
            "place": r["place_of_origin"],
            "art_style": r["style_title"],
            "medium": r["medium_display"],
            "dimensions": r["dimensions"],
            "width_cm": width,
            "height_cm": height,
            "exhibitions": count_entries(r.get("exhibition_history")),
            "publications": count_entries(r.get("publication_history")),
            "image_url": IIIF.format(r["image_id"]),
            **features(path),
        })
    out = pd.DataFrame(rows).sort_values("id")
    feature_cols = ["brightness", "contrast", "saturation", "colorfulness", "warmth", "edges"]
    out[feature_cols] = out[feature_cols].round(2)
    out.to_csv(args.out, index=False)
    print(f"wrote {len(out)} rows to {args.out}")


if __name__ == "__main__":
    main()
