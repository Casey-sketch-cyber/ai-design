"""Prepare five figure previews from the release assets listed in the paper manifest."""

import argparse
import csv
import hashlib
import shutil
import urllib.request
from pathlib import Path

from PIL import Image


def prepare(output, source):
    manifest = Path(__file__).resolve().parents[1] / "figures" / "release-assets.csv"
    with manifest.open(encoding="utf-8-sig", newline="") as handle:
        assets = {row["asset"]: row for row in csv.DictReader(handle) if row["status"] == "current"}

    output.mkdir(parents=True, exist_ok=True)
    for number in range(1, 6):
        stem = f"Fig{number}"
        # The Claude release supplies TIFF and PPTX. The data-figure releases include PNG.
        name = stem + (".tif" if number <= 2 else ".png")
        row = assets[name]
        destination = output / name
        if source:
            local = source / name
            if not local.is_file():
                raise FileNotFoundError(f"Missing {name} in {source}; see {row['download_url']}")
            if local.resolve() != destination.resolve():
                shutil.copyfile(local, destination)
        else:
            request = urllib.request.Request(row["download_url"], headers={"User-Agent": "DieLineDiff-figures/1"})
            with urllib.request.urlopen(request, timeout=90) as download, destination.open("wb") as target:
                shutil.copyfileobj(download, target)

        if destination.stat().st_size != int(row["bytes"]) or hashlib.sha256(destination.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"Release size or SHA-256 differs for {name}")
        if name.endswith(".tif"):
            with Image.open(destination) as original:
                if original.mode != "RGB" or original.n_frames != 1:
                    raise ValueError(f"Expected one RGB image in {name}")
                original.save(output / f"{stem}.png", format="PNG", compress_level=9)
        print(f"{stem}: {name}, SHA-256 {row['sha256']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source", type=Path, help="Directory of downloaded original release files")
    args = parser.parse_args()
    prepare(args.output, args.source)
