"""Export one anonymous original-pixel review batch for each cap experiment."""

from errno import EEXIST, ENOTEMPTY
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import stat
from tempfile import TemporaryDirectory

from .e01b import stable_hash
from .e02_k2_lock_blind import FACES, _hash, _json, _native_image, _read, _source_entries, _write_once


METHODS = ("k2", "s1", "s2")
ROUTE_CANDIDATES = ("s3a", "s3b")
SEEDS = (42, 1234)
BRIEFS = tuple(f"E01-{number:03d}" for number in range(1, 11))
PROTOCOL = "e02-cap-seam-blind-v1"
ROUTE_BLIND_PROTOCOL = "e02-cap-route-blind-v1"
RUBRIC = Path("docs/VISUAL_RUBRIC.md")
KEY_BYTES = 32


def _dev_samples(experiment, groups_by_seed, methods=METHODS, *, task="Task 32"):
    """Check the full DEV roster before opening any source image."""
    if set(groups_by_seed) != set(SEEDS):
        raise ValueError(f"{task} blind review requires both registered DEV seeds")
    geometry = Path(experiment.geometry).resolve()
    samples = []
    for seed in SEEDS:
        for method in methods:
            jobs = groups_by_seed[seed].get(method, ())
            selected = {}
            for job, _ in jobs:
                atlas = job.atlas
                brief = atlas.brief["id"]
                if (atlas.method != method or atlas.seed != seed or brief not in BRIEFS or brief in selected
                        or Path(atlas.geometry).resolve() != geometry):
                    raise ValueError(f"Unregistered {task} blind review source: {method}/{seed}/{brief}")
                selected[brief] = job
            if set(selected) != set(BRIEFS):
                raise ValueError(f"{task} blind review needs ten DEV boxes for {method}/{seed}")
            samples.extend(selected[brief] for brief in BRIEFS)
    return samples


def _private_mode(path, mode, *, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or stat.S_IMODE(info.st_mode) != mode
            or (hasattr(os, "getuid") and info.st_uid != os.getuid())):
        raise ValueError(f"Blind review custody requires an owner-only local path ({mode:o}): {path}")


def _shuffle_key(private):
    path = private / "shuffle.key"
    if not path.exists():
        with TemporaryDirectory(prefix=".pending-key-", dir=private) as temporary:
            draft = Path(temporary) / "key"
            with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
                stream.write(secrets.token_bytes(KEY_BYTES))
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(draft, path)
            except FileExistsError:
                pass
    _private_mode(path, 0o600)
    key = path.read_bytes()
    if len(key) != KEY_BYTES:
        raise ValueError("Blind review shuffle key must contain exactly 32 bytes")
    return key


def _anonymous_order(entries, key, *, protocol=PROTOCOL):
    """Use separate HMAC domains for opaque IDs and the single global permutation."""
    if len(key) != KEY_BYTES:
        raise ValueError("Blind review shuffle key must contain exactly 32 bytes")
    namespace = protocol.encode("ascii")
    rows = []
    for entry in entries:
        fields = (entry["method"], entry["seed"], entry["brief_id"], entry["face"])
        identity = "|".join(map(str, fields)).encode("ascii")
        order = hmac.digest(key, namespace + b"/order|" + identity, "sha256")
        tag = hmac.digest(key, namespace + b"/id|" + identity, "sha256")
        identifier = f"blind_{int.from_bytes(tag, 'big') % 10**16:016d}"
        rows.append((order, identifier, entry))
    if len({identifier for _, identifier, _ in rows}) != len(rows):
        raise RuntimeError(f"Anonymous {protocol} identifier collision")
    return [(identifier, entry) for _, identifier, entry in sorted(rows)]


def _request(manifest, order):
    return {
        "protocol": manifest["protocol"], "rubric_sha256": manifest["rubric_sha256"],
        "manifest_sha256": stable_hash(manifest),
        "images": [{"id": identifier, "png_sha256": manifest["samples"][identifier]["png_sha256"],
                    "size_px": entry["native_size"]} for identifier, entry in order],
    }


def _check_existing(public, private_file, base, order, *, task):
    _private_mode(private_file, 0o600)
    manifest = _read(private_file)
    if ({key: value for key, value in manifest.items() if key != "samples"} != base
            or set(manifest["samples"]) != {identifier for identifier, _ in order}):
        raise ValueError(f"Existing anonymous review does not match the current {task} registration")
    allowed = {"request.json", *(f"{identifier}.png" for identifier, _ in order)}
    if (public.is_symlink() or not public.is_dir() or (public / "request.json").is_symlink()
            or {path.name for path in public.iterdir()} != allowed):
        raise ValueError("Blind review directory must contain only the anonymous crops and request")
    for identifier, entry in order:
        source = manifest["samples"][identifier]
        png = public / f"{identifier}.png"
        if ({key: value for key, value in source.items() if key != "png_sha256"} != entry
                or png.is_symlink() or not png.is_file() or _hash(png) != source["png_sha256"]):
            raise ValueError(f"Source or anonymous crop changed after {task} review was prepared")
    request = _request(manifest, order)
    if _read(public / "request.json") != request:
        raise ValueError("The anonymous review request changed after export")
    return request


def export_blind(experiment, groups_by_seed, *, rubric=RUBRIC, protocol=PROTOCOL):
    """Seal source bindings and return only the anonymous public directory and request."""
    if protocol == ROUTE_BLIND_PROTOCOL:
        methods, task = ("k2", *ROUTE_CANDIDATES), "Task 33"
    elif protocol == PROTOCOL:
        methods, task = METHODS, "Task 32"
    else:
        raise ValueError(f"Unregistered cap review protocol: {protocol}")
    jobs = _dev_samples(experiment, groups_by_seed, methods, task=task)
    sources = _source_entries(jobs)
    if len(sources) != len(methods) * len(SEEDS) * len(BRIEFS) * len(FACES):
        raise ValueError(f"{task} blind review requires 120 cap images in one batch")

    folder = Path(experiment.output) / "blind-cap-review"
    folder.mkdir(parents=True, exist_ok=True)
    if folder.is_symlink():
        raise ValueError("Blind review requires a local output directory")
    private, public = folder / "private", folder / "public"
    private.mkdir(mode=0o700, exist_ok=True)
    _private_mode(private, 0o700, directory=True)
    private_file = private / "manifest.json"
    existing = public.exists() or public.is_symlink()
    if existing or private_file.exists() or private_file.is_symlink():
        _private_mode(private_file, 0o600)
        _private_mode(private / "shuffle.key", 0o600)
    key = _shuffle_key(private)
    order = _anonymous_order(sources, key, protocol=protocol)
    base = {"protocol": protocol, "rubric_sha256": _hash(rubric),
            "shuffle_key_sha256": hashlib.sha256(key).hexdigest()}
    if existing:
        return public, _check_existing(public, private_file, base, order, task=task)

    with TemporaryDirectory(prefix=".pending-blind-", dir=folder) as directory:
        staged = Path(directory) / "public"
        staged.mkdir()
        records = {}
        for identifier, entry in order:
            native = _native_image(entry["raw_path"], entry["native_rect"])
            if _hash(entry["raw_path"]) != entry["raw_sha256"] or list(native.size) != entry["native_size"]:
                raise ValueError(f"A {task} source changed during the original-pixel blind crop")
            path = staged / f"{identifier}.png"
            native.save(path, format="PNG", optimize=True)
            records[identifier] = {**entry, "png_sha256": _hash(path)}
        manifest = {**base, "samples": records}
        request = _request(manifest, order)
        _write_once(private_file, manifest)
        _private_mode(private_file, 0o600)
        (staged / "request.json").write_bytes(_json(request))
        try:
            staged.rename(public)
        except OSError as error:
            if error.errno not in (EEXIST, ENOTEMPTY):
                raise
            request = _check_existing(public, private_file, base, order, task=task)
    return public, request
