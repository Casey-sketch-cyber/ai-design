"""Prepare, seal and reveal Task 24's anonymous native cap review."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageFont


SCHEMA = "task24-blind-cap-v1"
FACES = ("T", "Btm")
FLAGS = ("collage", "ghosting", "mirror_repeat")
CRITERIA = {
    "collage": "明显的独立画片截断周围图案，出现不合构图的直边或硬拼接。",
    "ghosting": "可辨认的同一图案在相近位置重叠错位，形成明显重影。",
    "mirror_repeat": "同一可辨认图形被明显翻转复制。自然对称或一般重复纹样可按实际画面判断。",
    "notes": "每张图分别填写三个真或假，并写一句具体理由。只依照这张原像素盖面判断。",
}


def _hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _json(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def _read(path):
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def _write_once(path, data, mode=0o600):
    """Publish a complete, immutable record even if two processes race to seal."""
    path = Path(path)
    with TemporaryDirectory(prefix=".proof-", dir=path.parent) as scratch:
        temporary = Path(scratch) / "payload"
        with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode), "wb") as stream:
            stream.write(_json(data))
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError:
            saved = _read(path)
            if saved != data:
                raise ValueError(f"A different immutable record already exists at {path}") from None


def _source_entries(samples):
    prepared = []
    identities = set()
    topologies = {}
    for sample in samples:
        atlas = getattr(sample, "atlas", sample)
        identity = atlas.method, atlas.seed, atlas.brief["id"]
        if identity in identities:
            raise ValueError("A method, seed and brief may only occur once in a review batch")
        identities.add(identity)
        geometry = Path(atlas.geometry) / "topology.json"
        if geometry not in topologies:
            topologies[geometry] = _read(geometry), _hash(geometry)
        topology, geometry_hash = topologies[geometry]
        source = Path(atlas.path).resolve()
        digest = _hash(source)
        score = getattr(sample, "score", None)
        score_hash = None
        if score is not None:
            score = Path(score)
            source_ref = _read(score)["input"]
            if source_ref["atlas_sha256"] != digest or source_ref["geometry_sha256"] != geometry_hash:
                raise ValueError(f"Frozen native source and evaluation differ for {source}")
            score_hash = _hash(score)
        image_size = [topology["image"]["width"], topology["image"]["height"]]
        with Image.open(source) as image:
            if list(image.size) != image_size:
                raise ValueError(f"Blind review needs the exact native topology for {source}")
        for face in FACES:
            rect = [int(point) for point in topology["faces"][face]["rect"]]
            x0, y0, x1, y1 = rect
            if not (0 <= x0 < x1 <= image_size[0] and 0 <= y0 < y1 <= image_size[1]):
                raise ValueError(f"Invalid native lid geometry for {source}")
            prepared.append({"method": atlas.method, "seed": atlas.seed, "brief_id": atlas.brief["id"],
                             "face": face, "raw_path": str(source), "raw_sha256": digest,
                             "geometry_sha256": geometry_hash, "score_sha256": score_hash,
                             "native_rect": rect, "native_size": [x1 - x0, y1 - y0]})
    if not prepared:
        raise ValueError("Review batch cannot be empty")
    return sorted(prepared, key=lambda item: (item["method"], item["seed"], item["brief_id"], item["face"]))


def _native_image(path, rect):
    with Image.open(path) as image:
        crop = image.crop(tuple(rect))
        if "A" in crop.getbands() or "transparency" in crop.info:
            paper = Image.new("RGBA", crop.size, "white")
            crop = Image.alpha_composite(paper, crop.convert("RGBA"))
        rgb = crop.convert("RGB")
        # Recreate the raster without atlas metadata, profiles or text chunks.
        return Image.frombytes("RGB", rgb.size, rgb.tobytes())


def _review_boards(section_dir, images, board_size, slot):
    """Lay out anonymous copies at native scale with separate ID labels."""
    board_dir = section_dir / "boards"
    board_dir.mkdir()
    cell_width, cell_height = slot
    gap, label = 12, 26
    sheets = []
    for start in range(0, len(images), board_size):
        group = images[start:start + board_size]
        rows = (len(group) + 1) // 2
        size = (2 * cell_width + 3 * gap, rows * (cell_height + label) + gap)
        canvas = Image.new("RGB", size, (237, 240, 243))
        draw = ImageDraw.Draw(canvas)
        font = ImageFont.load_default(size=15)
        placement = {}
        for i, item in enumerate(group):
            x = gap + (i % 2) * (cell_width + gap)
            y = gap + (i // 2) * (cell_height + label)
            draw.text((x, y), item["id"], fill=(28, 39, 54), font=font)
            with Image.open(section_dir / item["filename"]) as native:
                canvas.paste(native, (x, y + 18))
                placement[item["id"]] = [x, y + 18, x + native.width, y + 18 + native.height]
        filename = f"board-{1 + start // board_size:02d}.png"
        path = board_dir / filename
        canvas.save(path, optimize=True)
        sheets.append({"filename": f"boards/{filename}", "sha256": _hash(path),
                       "dimensions": list(size), "native_windows": placement})
    return sheets


def prepare_batch(samples, folder, *, shuffle_seed, section_size=40, board_size=6, excluded_reviewers=()):
    """Commit the private mapping and return only the anonymous public index."""
    folder = Path(folder)
    if folder.exists():
        raise FileExistsError(f"Blind review batch already exists at {folder}")
    if type(shuffle_seed) is not int or type(section_size) is not int or section_size < 1:
        raise ValueError("Supply a fixed integer shuffle seed and positive section size")
    if type(board_size) is not int or board_size not in (6, 8):
        raise ValueError("Use six or eight original-size images per two-column review board")
    blocked = sorted({name.strip().casefold() for name in excluded_reviewers if name.strip()})
    source = _source_entries(samples)
    slot = tuple(max(item["native_size"][axis] for item in source) for axis in range(2))
    rng = random.Random(shuffle_seed)
    rng.shuffle(source)
    folder.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".pending-blind-", dir=folder.parent) as scratch:
        pending = Path(scratch) / "batch"
        public, private = pending / "public", pending / "private"
        public.mkdir(parents=True)
        private.mkdir(mode=0o700)
        mapping = {}
        index = {}
        for order, start in enumerate(range(0, len(source), section_size), start=1):
            name = f"section-{order:02d}"
            section_dir = public / name
            section_dir.mkdir()
            images = []
            for entry in source[start:start + section_size]:
                identifier = f"{rng.randrange(10**16):016d}"
                if identifier in mapping:
                    raise RuntimeError("Unexpected anonymous identifier collision")
                filename = f"{identifier}.png"
                path = section_dir / filename
                native = _native_image(entry["raw_path"], entry["native_rect"])
                if _hash(entry["raw_path"]) != entry["raw_sha256"]:
                    raise ValueError("An original atlas changed while preparing its blind crop")
                native.save(path, optimize=True)
                digest = _hash(path)
                mapping[identifier] = {**entry, "section": name, "image_sha256": digest}
                images.append({"id": identifier, "filename": filename, "image_sha256": digest})
            request = {"schema": SCHEMA, "section": name, "criteria": CRITERIA, "images": images,
                       "boards": _review_boards(section_dir, images, board_size, slot)}
            request_file = section_dir / "request.json"
            request_file.write_bytes(_json(request))
            request_hash = _hash(request_file)
            skeleton = {item["id"]: {"image_sha256": item["image_sha256"],
                                     **dict.fromkeys(FLAGS), "notes": ""} for item in images}
            template = {"schema": SCHEMA, "section": name, "request_sha256": request_hash,
                        "reviewer": "", "samples": skeleton}
            (section_dir / "review-template.json").write_bytes(_json(template))
            index[name] = {"request_sha256": request_hash, "n": len(images)}
        private_file = private / "mapping.json"
        envelope = {"schema": SCHEMA, "shuffle_seed": shuffle_seed, "items": mapping}
        _write_once(private_file, envelope)
        commitment = hashlib.sha256(_json(envelope)).hexdigest()
        manifest = {"schema": SCHEMA, "n": len(mapping), "sections": index,
                    "mapping_commitment_sha256": commitment, "excluded_reviewers": blocked}
        (public / "request.json").write_bytes(_json(manifest))
        pending.rename(folder)
    return manifest


def _public_requests(folder):
    public = folder / "public"
    manifest_path = public / "request.json"
    manifest = _read(manifest_path)
    if manifest["schema"] != SCHEMA:
        raise ValueError("Unsupported anonymous review protocol")
    requests = {}
    used = set()
    for name, entry in manifest["sections"].items():
        directory = public / name
        path = directory / "request.json"
        if _hash(path) != entry["request_sha256"]:
            raise ValueError(f"Anonymous request has changed for {name}")
        request = _read(path)
        if request["section"] != name or request["schema"] != SCHEMA:
            raise ValueError(f"Malformed anonymous request for {name}")
        images = {}
        for item in request["images"]:
            identifier = item["id"]
            if (len(identifier) != 16 or not identifier.isascii() or not identifier.isdigit()
                    or identifier in used or item["filename"] != f"{identifier}.png"
                    or _hash(directory / item["filename"]) != item["image_sha256"]):
                raise ValueError(f"Anonymous crop has changed or repeated for {name}/{identifier}")
            used.add(identifier)
            images[identifier] = item["image_sha256"]
        if len(images) != entry["n"]:
            raise ValueError(f"Invalid anonymous request size at {name}")
        for board in request["boards"]:
            board_path = directory / board["filename"]
            if not board_path.resolve().is_relative_to(directory.resolve()) or _hash(board_path) != board["sha256"]:
                raise ValueError(f"Anonymous board has changed for {name}")
        requests[name] = images
    if len(used) != manifest["n"]:
        raise ValueError("Incomplete anonymous review manifest")
    return manifest, _hash(manifest_path), requests


def _validated_reviews(manifest, requests, reviews):
    result = {}
    for review in reviews:
        name = review.get("section")
        if name not in requests or name in result:
            raise ValueError("Each anonymous section needs exactly one review")
        assigned = review.get("reviewer")
        reviewer = assigned.strip() if isinstance(assigned, str) else ""
        if not reviewer or reviewer.casefold() in manifest["excluded_reviewers"]:
            raise ValueError("The preparer and sample generators may not serve as reviewers")
        if (review.get("schema") != SCHEMA
                or review.get("request_sha256") != manifest["sections"][name]["request_sha256"]
                or set(review.get("samples", {})) != set(requests[name])):
            raise ValueError(f"Review is unbound or incomplete for {name}")
        rows = {}
        for identifier, item in review["samples"].items():
            if (item.get("image_sha256") != requests[name][identifier]
                    or any(type(item.get(flag)) is not bool for flag in FLAGS)
                    or not isinstance(item.get("notes"), str) or not item["notes"].strip()):
                raise ValueError(f"Missing anonymous verdict, rationale or image hash for {identifier}")
            rows[identifier] = {"image_sha256": item["image_sha256"],
                                **{flag: item[flag] for flag in FLAGS}, "notes": item["notes"].strip()}
        result[name] = {"section": name, "reviewer": reviewer, "request_sha256": review["request_sha256"],
                        "samples": rows, "schema": SCHEMA}
    if set(result) != set(requests):
        raise ValueError("Complete all anonymous sections before sealing")
    return result


def seal_batch(folder, review_paths, *, archived=None):
    """Freeze every complete identity-bound review without opening the private mapping."""
    folder = Path(folder)
    manifest, request_hash, requests = _public_requests(folder)
    reviews = _validated_reviews(manifest, requests, (_read(path) for path in review_paths))
    seal = folder / "sealed-review.json"
    frozen = {"schema": SCHEMA, "request_sha256": request_hash, "reviews": reviews}
    if seal.exists():
        saved = _read(seal)
        if saved["record"] != frozen or saved["record_sha256"] != hashlib.sha256(_json(frozen)).hexdigest():
            raise ValueError("Anonymous ratings have already been sealed")
        return saved
    digest = hashlib.sha256(_json(frozen)).hexdigest()
    if archived is not None:
        if archived.get("record") != frozen or archived.get("record_sha256") != digest:
            raise ValueError("An archived seal must bind these exact anonymous ratings")
        stamp = datetime.fromisoformat(archived["sealed_at_utc"])
        if stamp.utcoffset() is None:
            raise ValueError("Archived seal needs a timezone-aware timestamp")
        payload = archived
    else:
        payload = {"record": frozen, "record_sha256": digest,
                   "sealed_at_utc": datetime.now(timezone.utc).isoformat()}
    _write_once(seal, payload)
    return payload


def _marked_boxes(mapping, rankings):
    boxes = {}
    faces = {}
    for identifier, source in mapping.items():
        record, reviewer = rankings[identifier]
        seed = str(source["seed"])
        box = boxes.setdefault(seed, {}).setdefault(source["method"], {}).setdefault(source["brief_id"], {})
        if source["face"] in box or source["face"] not in FACES:
            raise ValueError("Invalid two-lid aggregation in the private mapping")
        faith = {key: source[key] for key in ("method", "seed", "brief_id", "face", "raw_sha256",
                                              "geometry_sha256", "score_sha256", "native_rect", "native_size")}
        row = {"anonymous_id": identifier, "reviewer": reviewer, **faith, **record}
        faces[identifier] = row
        box[source["face"]] = row
    by_seed = {}
    summary = {}
    for seed, methods in boxes.items():
        by_seed[seed], summary[seed] = {}, {}
        for method, cohort in methods.items():
            assembled = {}
            for brief, sides in cohort.items():
                if set(sides) != set(FACES) or len({row["raw_sha256"] for row in sides.values()}) != 1:
                    raise ValueError(f"Blind aggregation requires paired original lids for {method}/{brief}")
                assembled[brief] = {**{flag: any(row[flag] for row in sides.values()) for flag in FLAGS},
                                    "raw_sha256": sides["T"]["raw_sha256"],
                                    "notes": "；".join(f"{face} {sides[face]['notes']}" for face in FACES)}
            by_seed[seed][method] = assembled
            marked = [brief for brief, row in assembled.items() if any(row[flag] for flag in FLAGS)]
            summary[seed][method] = {"boxes": len(assembled), "marked_boxes": len(marked),
                                     "marked_brief_ids": sorted(marked),
                                     "box_counts_by_type": {flag: sum(row[flag] for row in assembled.values())
                                                            for flag in FLAGS}}
    return by_seed, faces, summary


def reveal_batch(folder):
    """Validate the sealed anonymous records before opening the private mapping."""
    folder = Path(folder)
    seal = folder / "sealed-review.json"
    if not seal.is_file():
        raise ValueError("Seal all anonymous judgments before revealing source identities")
    manifest, request_hash, requests = _public_requests(folder)
    wrapper = _read(seal)
    record = wrapper["record"]
    if (record.get("schema") != SCHEMA or record.get("request_sha256") != request_hash
            or hashlib.sha256(_json(record)).hexdigest() != wrapper.get("record_sha256")):
        raise ValueError("The sealed anonymous review no longer matches its original request")
    reviews = _validated_reviews(manifest, requests, record["reviews"].values())
    private = folder / "private" / "mapping.json"
    # This is the first access to the private envelope during QC/seal/reveal.
    if _hash(private) != manifest["mapping_commitment_sha256"]:
        raise ValueError("The original private mapping has changed")
    envelope = _read(private)
    mapping = envelope["items"]
    rankings = {identifier: (entry, review["reviewer"]) for review in reviews.values()
                for identifier, entry in review["samples"].items()}
    if envelope["schema"] != SCHEMA or set(mapping) != set(rankings):
        raise ValueError("Revealed mapping does not correspond to the sealed image set")
    sources = {}
    for identifier, info in mapping.items():
        entry, _ = rankings[identifier]
        if (info["section"] not in requests or identifier not in requests[info["section"]]
                or info["image_sha256"] != entry["image_sha256"]):
            raise ValueError(f"Private mapping has the wrong rating binding at {identifier}")
        path = info["raw_path"]
        if path not in sources:
            sources[path] = _hash(path)
        if sources[path] != info["raw_sha256"]:
            raise ValueError("An original atlas has changed since the blinded batch was prepared")
    by_seed, faces, summary = _marked_boxes(mapping, rankings)
    revealed = {"schema": SCHEMA, "shuffle_seed": envelope["shuffle_seed"],
                "public_request_sha256": request_hash, "private_mapping_sha256": _hash(private),
                "sealed_review_sha256": _hash(seal), "sealed_at_utc": wrapper["sealed_at_utc"],
                "by_seed": by_seed, "faces": faces, "summary": summary}
    _write_once(folder / "revealed.json", revealed)
    return revealed


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="action", required=True)
    build = subcommands.add_parser("prepare")
    build.add_argument("--folder", type=Path, required=True)
    build.add_argument("--sources", type=Path, required=True)
    build.add_argument("--shuffle-seed", type=int, required=True)
    build.add_argument("--section-size", type=int, default=40)
    build.add_argument("--board-size", type=int, choices=(6, 8), default=6)
    build.add_argument("--exclude-reviewer", action="append", default=[])
    seal = subcommands.add_parser("seal")
    seal.add_argument("--folder", type=Path, required=True)
    seal.add_argument("reviews", nargs="+", type=Path)
    reveal = subcommands.add_parser("reveal")
    reveal.add_argument("--folder", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "prepare":
        samples = [SimpleNamespace(method=row["method"], seed=row["seed"], brief={"id": row["brief_id"]},
                                   path=Path(row["raw_path"]), geometry=Path(row["geometry"]))
                   for row in _read(args.sources)]
        result = prepare_batch(samples, args.folder, shuffle_seed=args.shuffle_seed,
                               section_size=args.section_size, board_size=args.board_size,
                               excluded_reviewers=args.exclude_reviewer)
        print(f"Prepared {result['n']} anonymous cap images in {len(result['sections'])} sections")
    elif args.action == "seal":
        result = seal_batch(args.folder, args.reviews)
        print(f"Sealed anonymous review {result['record_sha256']}")
    else:
        result = reveal_batch(args.folder)
        print(f"Revealed {len(result['faces'])} rated caps in {args.folder / 'revealed.json'}")


if __name__ == "__main__":
    main()
