"""Phase-gated original-pixel cap export for the Task 26 holdout blind review."""

import argparse
import hashlib
import hmac
from io import BytesIO
from itertools import product
from pathlib import Path
import re
from stat import S_IMODE
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from zipfile import ZIP_STORED, ZipFile, ZipInfo


SCHEMA = "step2-blind-v1"
ARCHIVE = "step2-blind-caps.zip"
METHODS = ("full", "b2_regional", "b2_post", "a9")
BRIEFS = tuple(f"E01-{number:03d}" for number in range(11, 51))
SEEDS = (42, 1234, 2026)
FACES = ("T", "Btm")
REVIEWERS = ("claude", "gemini", "qwen")
FLAGS = ("collage", "ghosting", "mirror_repeat")
SECTION_SIZE = 40
_EXPECTED_SAMPLES = frozenset(product(METHODS, BRIEFS, SEEDS))


def plan():
    """Static protocol description. Phase 0 never reads a source, key or approval."""
    return {"phase": 0, "schema": SCHEMA, "export_enabled": False,
            "methods": list(METHODS), "first_brief": BRIEFS[0], "last_brief": BRIEFS[-1],
            "seeds": list(SEEDS), "faces": list(FACES), "n": len(_EXPECTED_SAMPLES) * len(FACES),
            "section_size": SECTION_SIZE, "full_config_sha256": None,
            "shuffle": "HMAC-SHA256 order and 128-bit IDs; committed offline 32-byte key"}


def _sha(value):
    return hashlib.sha256(value).hexdigest()


def _hex_sha(value, width=64):
    return isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{width}}}", value) is not None


def _by_identity(rows):
    """Check the exact holdout factorial structure without inspecting any path."""
    sources = {}
    for row in rows:
        identity = row["method"], row["brief_id"], row["seed"]
        if identity not in _EXPECTED_SAMPLES or identity in sources:
            raise ValueError(f"Unregistered or duplicate blind source {identity}")
        if any(not _hex_sha(row.get(key)) for key in ("raw_sha256", "geometry_sha256")):
            raise ValueError(f"Missing committed source hashes for {identity}")
        sources[identity] = row
    if set(sources) != _EXPECTED_SAMPLES:
        raise ValueError("Expected all 480 holdout boxes before blind export")
    return sources


def _anonymous_order(key):
    """Assign one anonymous ID and an independent sort digest to every preregistered view."""
    if len(key) != 32:
        raise ValueError("The offline shuffle key must be exactly 32 bytes")
    records = []
    for identity in product(METHODS, BRIEFS, SEEDS, FACES):
        message = "|".join(map(str, identity)).encode("ascii")
        tag = hmac.digest(key, b"step2-blind-v1/id|" + message, "sha256").hex()[:32]
        ordering = hmac.digest(key, b"step2-blind-v1/order|" + message, "sha256")
        records.append((ordering, tag, identity))
    records.sort()
    if len({tag for _, tag, _ in records}) != len(records):
        raise RuntimeError("Anonymous review ID collision")
    return [(tag, identity) for _, tag, identity in records]


def _approved(approval, full_config, rubric, key_file, private, output):
    from dielinediff.e02_k2_lock_blind import _hash, _read

    approval = _read(approval)
    if (approval.get("schema") != SCHEMA or approval.get("phase") != 1
            or approval.get("approved") is not True
            or not _hex_sha(approval.get("preregistration_commit"), 40)
            or any(not _hex_sha(approval.get(field)) for field in
                   ("full_config_sha256", "rubric_sha256", "shuffle_key_sha256"))):
        raise ValueError("A complete approved Phase 1 registration is required")
    if _hash(full_config) != approval["full_config_sha256"] or _hash(rubric) != approval["rubric_sha256"]:
        raise ValueError("Full configuration or rubric differs from preregistration")
    if private.is_relative_to(output) or output.is_relative_to(private) or key_file.is_relative_to(output):
        raise ValueError("Keep the offline key and private mapping separate from the release directory")
    if (not private.is_dir() or S_IMODE(private.stat().st_mode) != 0o700
            or not key_file.is_file() or S_IMODE(key_file.stat().st_mode) != 0o600):
        raise ValueError("Set mapping directory/key permissions to 0700/0600")
    key = key_file.read_bytes()
    if len(key) != 32 or not hmac.compare_digest(_sha(key), approval["shuffle_key_sha256"]):
        raise ValueError("The offline shuffle key differs from its preregistration commitment")
    return approval, key


def _native_sources(rows):
    from dielinediff.e02_k2_lock_blind import _source_entries

    samples = []
    for (method, brief, seed), record in rows.items():
        raw = Path(record["raw_path"])
        geometry = Path(record["geometry"])
        if not raw.is_absolute() or not geometry.is_absolute():
            raise ValueError("Use absolute raw image and geometry paths in the frozen source inventory")
        samples.append(SimpleNamespace(method=method, seed=seed, brief={"id": brief}, path=raw, geometry=geometry))
    views = {}
    for entry in _source_entries(samples):
        identity = entry["method"], entry["brief_id"], entry["seed"]
        source = rows[identity]
        if any(entry[field] != source[field] for field in ("raw_sha256", "geometry_sha256")):
            raise ValueError(f"Raw source or native topology changed at {identity}")
        views[(*identity, entry["face"])] = entry
    return views


def _zip_file(package, name, payload):
    info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    package.writestr(info, payload, compress_type=ZIP_STORED)


def _review_template(section, request_sha256, rows):
    return {"schema": SCHEMA, "section": section, "request_sha256": request_sha256, "reviewer": "",
            "samples": {item["id"]: {"image_sha256": item["image_sha256"], **dict.fromkeys(FLAGS),
                                    "notes": "", "locations_px": []} for item in rows}}


def _write_archive(path, views, order, approval):
    from dielinediff.e02_k2_lock_blind import _hash, _json, _native_image

    items, sections = {}, {}
    with ZipFile(path, "x", compression=ZIP_STORED) as package:
        for start in range(0, len(order), SECTION_SIZE):
            section = f"section-{1 + start // SECTION_SIZE:02d}"
            rows = []
            for identifier, identity in order[start:start + SECTION_SIZE]:
                source = views[identity]
                native = _native_image(source["raw_path"], source["native_rect"])
                if _hash(source["raw_path"]) != source["raw_sha256"]:
                    raise ValueError("A raw source changed during the blind export")
                stream = BytesIO()
                native.save(stream, format="PNG")
                payload = stream.getvalue()
                digest = _sha(payload)
                filename = f"{identifier}.png"
                _zip_file(package, f"{section}/{filename}", payload)
                rows.append({"id": identifier, "filename": filename, "image_sha256": digest})
                items[identifier] = {**source, "section": section, "image_sha256": digest}
            request = {"schema": SCHEMA, "section": section, "rubric_sha256": approval["rubric_sha256"],
                       "flags": list(FLAGS), "images": rows}
            request_bytes = _json(request)
            request_sha256 = _sha(request_bytes)
            _zip_file(package, f"{section}/request.json", request_bytes)
            _zip_file(package, f"{section}/review-template.json", _json(_review_template(section, request_sha256, rows)))
            sections[section] = {"n": len(rows), "request_sha256": request_sha256}

        mapping = {"schema": SCHEMA, "preregistration_commit": approval["preregistration_commit"],
                   "full_config_sha256": approval["full_config_sha256"],
                   "shuffle_key_sha256": approval["shuffle_key_sha256"], "items": items}
        public = {"schema": SCHEMA, "n": len(items), "sections": sections,
                  "rubric_sha256": approval["rubric_sha256"], "reviewers": list(REVIEWERS),
                  "mapping_sha256": _sha(_json(mapping))}
        _zip_file(package, "request.json", _json(public))
    return mapping, public


def export(*, phase, approval, inventory, full_config, rubric, key_file, private_dir, output):
    """Run only when Phase 1 has explicitly been enabled. Performs no network operation."""
    if type(phase) is not int or phase != 1:
        raise ValueError("Blind export is disabled in Phase 0")
    from dielinediff.e02_k2_lock_blind import _hash, _read, _write_once

    private, output, key_file = (Path(value).resolve() for value in (private_dir, output, key_file))
    if output.exists():
        raise FileExistsError(f"Public blind package directory already exists: {output}")
    approved, key = _approved(approval, full_config, rubric, key_file, private, output)
    mapping_file = private / "step2-blind-mapping.json"
    if mapping_file.is_symlink() or (mapping_file.exists() and S_IMODE(mapping_file.stat().st_mode) != 0o600):
        raise ValueError("Private blind mapping must be a local owner-only file")
    rows = _by_identity(_read(inventory))
    views = _native_sources(rows)

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".step2-blind-", dir=output.parent) as directory:
        staged = Path(directory) / "release"
        staged.mkdir()
        package = staged / ARCHIVE
        mapping, public = _write_archive(package, views, _anonymous_order(key), approved)
        _write_once(mapping_file, mapping, mode=0o600)
        if _hash(mapping_file) != public["mapping_sha256"]:
            raise ValueError("The private mapping does not match its public commitment")
        commitment = {"schema": SCHEMA, "archive": ARCHIVE, "archive_sha256": _hash(package),
                      "mapping_sha256": public["mapping_sha256"], "n": public["n"]}
        _write_once(staged / "step2-blind-commitment.json", commitment, mode=0o644)
        staged.rename(output)
    return commitment


def main(argv=None):
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=("plan", "export"), default="plan")
    parser.add_argument("--phase", type=int, choices=(0, 1), default=0)
    flags = ("approval", "inventory", "full-config", "rubric", "key-file", "private-dir", "output")
    for flag in flags:
        parser.add_argument(f"--{flag}", type=Path)
    args = parser.parse_args(argv)
    if args.action == "plan":
        print(json.dumps(plan(), indent=2))
        return
    if args.phase != 1:
        parser.error("Blind export is disabled in Phase 0")
    inputs = {flag.replace("-", "_"): getattr(args, flag.replace("-", "_")) for flag in flags}
    if any(path is None for path in inputs.values()):
        parser.error("Phase 1 export requires approved input, custody and output paths")
    result = export(phase=args.phase, **inputs)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
