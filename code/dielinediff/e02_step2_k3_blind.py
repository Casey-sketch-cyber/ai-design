"""Export and seal the two Task 34 original-pixel blind review packets."""

from contextlib import suppress
from errno import EEXIST, ENOTEMPTY
from hashlib import sha256
import hmac
from io import BytesIO
from itertools import product
from math import comb, sqrt
import os
from pathlib import Path
import secrets
from stat import S_IMODE
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile

from PIL import Image

from .e02_k2_lock_blind import _hash, _json, _native_image, _read, _write_once
from .e02_step2_blind import _hex_sha, _zip_file
from .metrics.physical import _edges_on_sheet


SCHEMA = "step2-blind-v1"
DOMAINS = ("caps", "folds")
REVIEWERS = ("claude", "gemini", "qwen")
BASELINES = ("b2_regional", "b2_regional_m", "b2_post")
METHODS = ("full", *BASELINES, "a9", "a12")
STRESS_METHODS = ("full", *BASELINES)
BRIEFS = tuple(f"E01-{number:03d}" for number in range(11, 51))
STRESS_BRIEFS = tuple(f"S2-{number:03d}" for number in range(1, 11))
SEEDS = (42, 1234, 2026)
STRESS_SEED = 7777
VIEWS = {"caps": ("T", "Btm"), "folds": ("F-T", "B-Btm")}
FLAGS = {"caps": ("collage", "ghosting", "mirror_repeat"), "folds": ("visible_artifact",)}
RUBRIC_VERSION = {"caps": "step2-rubric-v1", "folds": "step2-fold-rubric-v1"}
RUBRIC = Path("docs/VISUAL_RUBRIC.md")
FOLD_RUBRIC = Path("docs/STEP2_BLIND_FOLDS.md")
FOLD_RADIUS_MM = 15
SECTION_SIZE = 40
COMMITMENT = "step2-blind-commitment.json"

_EXPECTED = frozenset(
    (*product(("test",), METHODS, SEEDS, BRIEFS),
     *product(("stress",), STRESS_METHODS, (STRESS_SEED,), STRESS_BRIEFS))
)
_SOURCE_DIGESTS = ("atlas_sha256", "score_sha256", "run_sha256", "preflight_sha256")
_WILSON_Z = 1.959963984540054


def _blind_root(experiment):
    return Path(getattr(experiment, "output", experiment)).resolve() / "blind"


def _private_mode(path, mode, *, directory=False):
    valid_kind = path.is_dir() if directory else path.is_file()
    if (path.is_symlink() or not valid_kind or S_IMODE(path.stat().st_mode) != mode
            or (hasattr(os, "getuid") and path.stat().st_uid != os.getuid())):
        raise ValueError(f"Blind custody requires an owner-only local {'directory' if directory else 'file'}")


def _key(root):
    private = root / "private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    _private_mode(private, 0o700, directory=True)
    path = private / "shuffle.key"
    if not path.exists():
        with TemporaryDirectory(prefix=".blind-key-", dir=private) as scratch:
            staged = Path(scratch) / "key"
            with os.fdopen(os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
                stream.write(secrets.token_bytes(32))
                stream.flush()
                os.fsync(stream.fileno())
            with suppress(FileExistsError):
                os.link(staged, path)
    _private_mode(path, 0o600)
    key = path.read_bytes()
    if len(key) != 32:
        raise ValueError("The Step 2 offline shuffle key must contain 32 bytes")
    return key


def initialize_custody(experiment):
    """Prepare a private shuffle key and return only its public commitment."""
    return sha256(_key(_blind_root(experiment))).hexdigest()


def _index_inventory(inventory):
    sources = {}
    for row in inventory:
        cohort = str(row["cohort"]).lower()
        method = row["method"]
        if cohort not in ("test", "stress") or method not in METHODS:
            continue
        if not isinstance(row["seed"], int) or isinstance(row["seed"], bool):
            raise ValueError("Blind inventory seeds must be integers")
        identity = (cohort, method, row["seed"], row["brief_id"])
        if identity not in _EXPECTED or identity in sources:
            raise ValueError(f"Unregistered or duplicate blind source {identity}")
        if any(not _hex_sha(row.get(name)) for name in _SOURCE_DIGESTS):
            raise ValueError(f"Blind source lacks a frozen atlas, score, run or preflight SHA-256 at {identity}")
        raw, geometry = Path(row["raw_path"]), Path(row["geometry"])
        if not raw.is_absolute() or not geometry.is_absolute():
            raise ValueError("Blind export needs absolute raw image and geometry paths")
        sources[identity] = row
    if set(sources) != _EXPECTED:
        counts = {cohort: sum(key[0] == cohort for key in sources) for cohort in ("test", "stress")}
        raise ValueError(f"Blind export requires 720 TEST and 40 stress boxes, found {counts}")
    return sources


def _anonymous_order(key, domain):
    if domain not in DOMAINS or len(key) != 32:
        raise ValueError("Blind ordering requires a registered domain and 32-byte key")
    namespace = f"step2-k3/{domain}".encode("ascii")
    ordered = []
    for source, view in product(sorted(_EXPECTED), VIEWS[domain]):
        identity = (*source, view)
        message = "|".join(map(str, identity)).encode("ascii")
        digest = hmac.digest(key, namespace + b"/order|" + message, "sha256")
        alias = hmac.digest(key, namespace + b"/id|" + message, "sha256").hex()[:32]
        ordered.append((digest, alias, identity))
    if len({alias for _, alias, _ in ordered}) != len(ordered):
        raise RuntimeError("Anonymous Step 2 alias collision")
    return [(alias, identity) for _, alias, identity in sorted(ordered)]


def _fold_rect(topology, name):
    faces = topology["faces"]
    pair = frozenset(name.split("-"))
    seams = [item for item in topology["adjacencies"] if frozenset(
        (item["a"]["face"], item["b"]["face"])) == pair]
    if len(seams) != 1:
        raise ValueError(f"Expected one physical seam for {name}")
    seam = seams[0]
    first, second = (seam[end] for end in ("a", "b"))
    rect_a, rect_b = (faces[end["face"]]["rect"] for end in (first, second))
    line_a = _edges_on_sheet(rect_a, first["edge"])
    line_b = _edges_on_sheet(rect_b, second["edge"])
    (x0, y0), (x1, y1) = line_a
    if frozenset(line_a) != frozenset(line_b) or y0 != y1 or x0 >= x1:
        raise ValueError(f"{name} must be a coincident native horizontal fold at full pixel scale")
    ppm = float(topology["image"]["pixels_per_mm"])
    radius = round(FOLD_RADIUS_MM * ppm)
    if radius <= 0:
        raise ValueError("Fold crops require a positive native pixel scale")
    upper, lower = sorted((rect_a, rect_b), key=lambda rect: rect[1])
    if upper[3] != y0 or lower[1] != y0 or not upper[1] <= y0 - radius < y0 < y0 + radius <= lower[3]:
        raise ValueError(f"{name} lacks a complete 15 mm band on each side")
    return [x0, y0 - radius, x1, y0 + radius]


def _register_geometry(directory):
    path = directory if directory.name == "topology.json" else directory / "topology.json"
    topology = _read(path)
    size = (int(topology["image"]["width"]), int(topology["image"]["height"]))
    cuts = {
        "caps": {face: list(topology["faces"][face]["rect"]) for face in VIEWS["caps"]},
        "folds": {fold: _fold_rect(topology, fold) for fold in VIEWS["folds"]},
    }
    for views in cuts.values():
        for rect in views.values():
            if len(rect) != 4 or any(type(value) is not int for value in rect):
                raise ValueError("Original-pixel cuts need integer native rectangles")
            x0, y0, x1, y1 = rect
            if not (0 <= x0 < x1 <= size[0] and 0 <= y0 < y1 <= size[1]):
                raise ValueError("Blind crop falls outside the original native image")
    return size, cuts, _hash(path)


def _prepare_sources(rows):
    geometries, prepared = {}, {}
    for identity, record in sorted(rows.items()):
        raw = Path(record["raw_path"]).resolve(strict=True)
        geometry = Path(record["geometry"]).resolve(strict=True)
        if geometry not in geometries:
            geometries[geometry] = _register_geometry(geometry)
        size, cuts, geometry_digest = geometries[geometry]
        if record.get("geometry_sha256", geometry_digest) != geometry_digest:
            raise ValueError(f"Blind geometry differs from the source inventory at {identity}")
        if _hash(raw) != record["atlas_sha256"]:
            raise ValueError(f"Raw image differs from the frozen source at {identity}")
        with Image.open(raw) as picture:
            if picture.size != size:
                raise ValueError(f"Blind sources must match their native atlas size at {identity}")
        prepared[identity] = {
            "raw_path": str(raw), "geometry_sha256": geometry_digest,
            **{name: record[name] for name in _SOURCE_DIGESTS}, "cuts": cuts,
        }
    return prepared


def _write_packet(path, domain, prepared, ordered, registration, rubric):
    images, items = [], {}
    with ZipFile(path, "x", compression=ZIP_STORED) as archive:
        for index, (identifier, identity) in enumerate(ordered):
            cohort, method, seed, brief, view = identity
            source = prepared[identity[:-1]]
            rect = source["cuts"][domain][view]
            original = _native_image(source["raw_path"], rect)
            if _hash(source["raw_path"]) != source["atlas_sha256"]:
                raise ValueError(f"Blind source changed during original-pixel crop at {identity}")
            stream = BytesIO()
            original.save(stream, format="PNG")
            png = stream.getvalue()
            filename = f"section-{1 + index // SECTION_SIZE:02d}/{identifier}.png"
            digest = sha256(png).hexdigest()
            row = {"id": identifier, "filename": filename, "image_sha256": digest, "size_px": list(original.size)}
            images.append(row)
            _zip_file(archive, filename, png)
            items[identifier] = {
                "cohort": cohort, "method": method, "seed": seed, "brief_id": brief,
                "view": view, "native_rect": rect, "image_sha256": digest,
                **{key: value for key, value in source.items() if key != "cuts"},
            }
        mapping = {"schema": SCHEMA, "domain": domain, "registration": registration, "items": items}
        request = {
            "schema": SCHEMA, "domain": domain,
            "rubric_version": RUBRIC_VERSION[domain], "rubric_sha256": sha256(rubric).hexdigest(),
            "manifest_sha256": sha256(_json(mapping)).hexdigest(), "n": len(images), "images": images,
        }
        _zip_file(archive, "rubric.md", rubric)
        _zip_file(archive, "request.json", _json(request))
    return request, mapping


def _public_requests(public, *, verify_archives=False):
    commitment = _read(public / COMMITMENT)
    if commitment.get("schema") != SCHEMA or set(commitment.get("packets", {})) != set(DOMAINS):
        raise ValueError("Incomplete Step 2 public commitment")
    result = {}
    for domain, packet in commitment["packets"].items():
        name = f"{domain}-request.json"
        archive = f"step2-blind-{domain}.zip"
        if packet["request"] != name or packet["archive"] != archive:
            raise ValueError("Unexpected Step 2 packet filename")
        path = public / name
        request = _read(path)
        if (_hash(path) != packet["request_sha256"] or request.get("domain") != domain
                or request.get("schema") != SCHEMA or request.get("manifest_sha256") != packet["manifest_sha256"]
                or request.get("rubric_version") != RUBRIC_VERSION[domain]
                or request.get("rubric_sha256") != packet["rubric_sha256"]
                or request.get("n") != len(request["images"]) or request["n"] != len(_EXPECTED) * len(VIEWS[domain])
                or len({row["id"] for row in request["images"]}) != request["n"]):
            raise ValueError("Public blind request has changed since export")
        if verify_archives and _hash(public / archive) != packet["archive_sha256"]:
            raise ValueError("Published blind archive hash differs from the local commit")
        result[domain] = request
    return commitment, result


def export(experiment, inventory, *, preregistration_commit, full_config_sha256, rubric=RUBRIC,
           folds_rubric=FOLD_RUBRIC, shuffle_key_sha256=None):
    """Bind both exact image cohorts to private mappings and publish the anonymous packets locally."""
    if not _hex_sha(preregistration_commit, 40) or not _hex_sha(full_config_sha256):
        raise ValueError("Blind export requires the frozen preregistration and K3 configuration hashes")
    root = _blind_root(experiment)
    public = root / "public"
    if public.is_symlink():
        raise ValueError("Blind release data requires a local public directory")
    rows = _index_inventory(inventory)
    key = _key(root)
    key_digest = sha256(key).hexdigest()
    if shuffle_key_sha256 is not None and not hmac.compare_digest(shuffle_key_sha256, key_digest):
        raise ValueError("Private blind key differs from its preregistered commitment")
    rubrics = {"caps": Path(rubric).read_bytes(), "folds": Path(folds_rubric).read_bytes()}
    prepared = _prepare_sources(rows)
    evidence = [{"cohort": identity[0], "method": identity[1], "seed": identity[2], "brief_id": identity[3],
                 **{name: row[name] for name in (*_SOURCE_DIGESTS, "geometry_sha256")}}
                for identity, row in prepared.items()]
    registration = {
        "preregistration_commit": preregistration_commit, "full_config_sha256": full_config_sha256,
        "shuffle_key_sha256": key_digest, "sources_sha256": sha256(_json(evidence)).hexdigest(),
        "rubric_sha256": {domain: sha256(text).hexdigest() for domain, text in rubrics.items()},
    }
    registration_digest = sha256(_json(registration)).hexdigest()
    if public.is_dir():
        commitment, _ = _public_requests(public, verify_archives=True)
        if commitment.get("registration_sha256") != registration_digest:
            raise ValueError("Cannot change an existing Step 2 blind registration")
        return commitment

    private = root / "private"
    with TemporaryDirectory(prefix=".step2-blind-", dir=root) as scratch:
        staged = Path(scratch) / "release"
        staged.mkdir()
        packets = {}
        for domain in DOMAINS:
            archive = f"step2-blind-{domain}.zip"
            request_path = f"{domain}-request.json"
            request, mapping = _write_packet(staged / archive, domain, prepared,
                                             _anonymous_order(key, domain), registration, rubrics[domain])
            mapped = private / f"{domain}-mapping.json"
            if mapped.exists() or mapped.is_symlink():
                _private_mode(mapped, 0o600)
            _write_once(mapped, mapping)
            if _hash(mapped) != request["manifest_sha256"]:
                raise ValueError("Private blind manifest differs from its public commitment")
            _write_once(staged / request_path, request, mode=0o644)
            packets[domain] = {
                "archive": archive, "archive_sha256": _hash(staged / archive),
                "request": request_path, "request_sha256": _hash(staged / request_path),
                "manifest_sha256": request["manifest_sha256"], "mapping_sha256": request["manifest_sha256"],
                "rubric_sha256": request["rubric_sha256"],
                "n": request["n"],
            }
        commitment = {"schema": SCHEMA, "registration_sha256": registration_digest, "packets": packets}
        _write_once(staged / COMMITMENT, commitment, mode=0o644)
        try:
            staged.rename(public)
        except OSError as error:
            if error.errno not in (EEXIST, ENOTEMPTY):
                raise
            raced, _ = _public_requests(public, verify_archives=True)
            if raced != commitment:
                raise ValueError("Concurrent blind export had different inputs") from None
    return commitment


def _validate_receipt(value, reviewer, request):
    if value is None:
        return None
    if not isinstance(value, dict):
        if not Path(value).is_file():
            return None
        value = _read(value)
    fields = {"reviewer", "rubric_version", "manifest_sha256", "records"}
    if (set(value) != fields or value["reviewer"] != reviewer
            or value["rubric_version"] != request["rubric_version"]
            or value["manifest_sha256"] != request["manifest_sha256"]
            or not isinstance(value["records"], list)):
        raise ValueError(f"{reviewer} receipt does not match the complete {request['domain']} request")
    expected = {row["id"]: row["image_sha256"] for row in request["images"]}
    flags = FLAGS[request["domain"]]
    accepted = {}
    required = {"id", "reason", *flags}
    for row in value["records"]:
        if (not isinstance(row, dict) or set(row) not in (required, required | {"image_sha256"})
                or not isinstance(row["id"], str) or row["id"] not in expected or row["id"] in accepted
                or row.get("image_sha256", expected[row["id"]]) != expected[row["id"]]
                or not isinstance(row["reason"], str) or not row["reason"].strip()
                or any(type(row[flag]) is not bool for flag in flags)):
            raise ValueError(f"Invalid or duplicate {reviewer} review record for {request['domain']}")
        accepted[row["id"]] = {key: row[key] for key in ("reason", *flags)}
    if set(accepted) != set(expected):
        raise ValueError(f"{reviewer} needs one valid record per {request['domain']} image")
    return accepted


def _read_mapping(private, domain, request):
    path = private / f"{domain}-mapping.json"
    _private_mode(path, 0o600)
    if _hash(path) != request["manifest_sha256"]:
        raise ValueError("Private blind mapping changed after commitment")
    envelope = _read(path)
    mapping = envelope["items"]
    images = {image["id"]: image["image_sha256"] for image in request["images"]}
    if (envelope["schema"] != SCHEMA or envelope["domain"] != domain or set(mapping) != set(images)
            or {alias: item["image_sha256"] for alias, item in mapping.items()} != images):
        raise ValueError("Sealed blind requests and private mapping do not match")
    identities = [tuple(row[key] for key in ("cohort", "method", "seed", "brief_id", "view"))
                  for row in mapping.values()]
    expected = {(*identity, view) for identity, view in product(_EXPECTED, VIEWS[domain])}
    if len(identities) != len(expected) or set(identities) != expected:
        raise ValueError("Private blind mapping no longer covers the registered case roster")
    return mapping


def _wilson(marked, count):
    p = marked / count
    squared = _WILSON_Z**2
    scale = 1 + squared / count
    center = (p + squared / (2 * count)) / scale
    radius = _WILSON_Z * sqrt(p * (1 - p) / count + squared / (4 * count**2)) / scale
    return {"marked": marked, "n": count, "rate": p,
            "wilson_95_ci": [max(0.0, center - radius), min(1.0, center + radius)]}


def _mcnemar(full, baseline, ids):
    pairs = [(full[brief], baseline[brief]) for brief in ids]
    a = pairs.count((True, True))
    b = pairs.count((True, False))
    c = pairs.count((False, True))
    d = pairs.count((False, False))
    discordant = b + c
    exact = 2 * sum(comb(discordant, i) for i in range(min(b, c) + 1)) / 2**discordant
    return {"n_pairs": len(pairs), "both_marked": a, "full_only": b, "baseline_only": c,
            "neither_marked": d, "p_exact_two_sided": min(1.0, exact)}


def _agreement(first, second):
    pairs = list(zip(first, second, strict=True))
    a = pairs.count((True, True))
    b = pairs.count((True, False))
    c = pairs.count((False, True))
    d = pairs.count((False, False))
    n = len(pairs)
    observed = (a + d) / n
    left, right = (a + b) / n, (a + c) / n
    expected = left * right + (1 - left) * (1 - right)
    prevalence = (left + right) / 2
    chance = 2 * prevalence * (1 - prevalence)
    return {
        "n_images": n, "both_positive": a, "first_only_positive": b, "second_only_positive": c,
        "both_negative": d, "observed_agreement": observed,
        "cohen_kappa": (observed - expected) / (1 - expected) if expected < 1 else None,
        "gwet_ac1": (observed - chance) / (1 - chance),
        "positive_agreement": 2 * a / (2 * a + b + c) if 2 * a + b + c else None,
        "negative_agreement": 2 * d / (2 * d + b + c) if 2 * d + b + c else None,
    }


def _agreement_by_scope(reviews, mapping, flags):
    pairs = (("claude", "gemini"), ("claude", "qwen"), ("gemini", "qwen"))
    columns = (*flags, "any_artifact")
    result = {}
    for name in ("test", "stress"):
        aliases = [alias for alias, row in mapping.items() if row["cohort"] == name]
        readings = {
            reviewer: {column: [row[alias][column] if column != "any_artifact"
                                else any(row[alias][kind] for kind in flags) for alias in aliases]
                       for column in columns}
            for reviewer, row in reviews.items()
        }
        result[name] = {
            f"{first}/{second}": {column: _agreement(readings[first][column], readings[second][column])
                                  for column in columns}
            for first, second in pairs
        }
    return result


def _box_flags(reviews, mapping, flags):
    union, adjudicated = {}, {}
    for alias, row in mapping.items():
        identity = tuple(row[key] for key in ("cohort", "method", "seed", "brief_id"))
        combined = union.setdefault(identity, dict.fromkeys(flags, False))
        settled = adjudicated.setdefault(identity, dict.fromkeys(flags, False))
        for flag in flags:
            claude, gemini, qwen = (reviews[name][alias][flag] for name in REVIEWERS)
            combined[flag] |= claude or gemini
            settled[flag] |= sum((claude, gemini, qwen)) >= 2
    return {"union": union, "adjudicated": adjudicated}


def _summarize(box_cases, cohort, methods, briefs, seeds, columns):
    grouped = {method: {} for method in methods}
    for method in methods:
        for brief in briefs:
            cases = [box_cases[cohort, method, seed, brief] for seed in seeds]
            marks = {name: any(row[name] for row in cases) for name in columns}
            grouped[method][brief] = {**marks, "any_artifact": any(marks.values())}
    flags = {method: {brief: grouped[method][brief]["any_artifact"] for brief in briefs} for method in methods}
    rates = {method: _wilson(sum(by_brief.values()), len(briefs)) for method, by_brief in flags.items()}
    result = {"rates": rates, "rates_by_flag": {
        column: {method: _wilson(sum(row[column] for row in grouped[method].values()), len(briefs))
                 for method in methods}
        for column in columns
    }}
    if cohort == "test":
        result["mcnemar_full_vs_baseline"] = {
            method: _mcnemar(flags["full"], flags[method], briefs) for method in BASELINES
        }
    return result


def _report_tables(modes, agreement):
    rates, mcnemar, reviewers = [], [], []
    for mode, summary in modes.items():
        test = summary["test"]
        scopes = [("test", None, test["pooled"]),
                  *(("test", seed, test["by_seed"][str(seed)]) for seed in SEEDS),
                  ("stress", STRESS_SEED, summary["stress"])]
        for cohort, seed, scope in scopes:
            for method, row in scope["rates"].items():
                low, high = row["wilson_95_ci"]
                rates.append({"cohort": cohort, "seed": seed, "counting": mode, "method": method,
                              "n": row["n"], "marked": row["marked"], "wilson_95": {"low": low, "high": high}})
            for baseline, row in scope.get("mcnemar_full_vs_baseline", {}).items():
                mcnemar.append({"seed": seed, "counting": mode, "reference": baseline,
                                "n": row["n_pairs"], "full_only": row["full_only"],
                                "reference_only": row["baseline_only"], "p_exact": row["p_exact_two_sided"]})
    for scope, pairs in agreement.items():
        for pair, flags in pairs.items():
            row = flags["any_artifact"]
            reviewers.append({"scope": scope, "pair": pair, "n": row["n_images"],
                              "raw_agreement": row["observed_agreement"], "kappa": row["cohen_kappa"],
                              "gwet_ac1": row["gwet_ac1"], "positive_agreement": row["positive_agreement"],
                              "negative_agreement": row["negative_agreement"]})
    return {"report_rows": rates, "mcnemar_rows": mcnemar, "agreement_rows": reviewers}


def _domain_summary(domain, reviews, mapping):
    columns = FLAGS[domain]
    modes = {}
    for mode, box_cases in _box_flags(reviews, mapping, columns).items():
        per_seed = [{"cohort": cohort, "method": method, "seed": seed, "brief_id": brief,
                     **flags, "any_artifact": any(flags.values())}
                    for (cohort, method, seed, brief), flags in sorted(box_cases.items())]
        modes[mode] = {
            "test": {
                "pooled": _summarize(box_cases, "test", METHODS, BRIEFS, SEEDS, columns),
                "by_seed": {str(seed): _summarize(box_cases, "test", METHODS, BRIEFS, (seed,), columns)
                            for seed in SEEDS},
            },
            "stress": _summarize(box_cases, "stress", STRESS_METHODS, STRESS_BRIEFS, (STRESS_SEED,), columns),
            "per_seed_flags": per_seed,
        }
    agreement = _agreement_by_scope(reviews, mapping, columns)
    return {
        "n_images": len(mapping), "rubric_version": RUBRIC_VERSION[domain],
        "agreement": agreement, "modes": modes, **_report_tables(modes, agreement),
    }


def aggregate(experiment, reviews=None, *, release_url=None):
    """Require every anonymous receipt, seal them, then summarize the two label domains."""
    root = _blind_root(experiment)
    public = root / "public"
    result = {"status": "pending_export", "release_url": release_url, "packets": {},
              "missing_reviewers": list(REVIEWERS), "domains": {}}
    if not public.is_dir():
        return result
    commitment, requests = _public_requests(public)
    result.update(status="pending_review", packets=commitment["packets"])
    reviews = {} if reviews is None else reviews
    if set(reviews) - set(REVIEWERS) or any(set(paths) - set(DOMAINS) for paths in reviews.values()):
        raise ValueError("Blind review keys must be the registered reviewers and domains")
    missing = {reviewer: [] for reviewer in REVIEWERS}
    validated = {}
    for domain, request in requests.items():
        validated[domain] = {}
        for reviewer in REVIEWERS:
            record = _validate_receipt(reviews.get(reviewer, {}).get(domain), reviewer, request)
            if record is None:
                missing[reviewer].append(domain)
            else:
                validated[domain][reviewer] = record
    result["missing_reviewers"] = [reviewer for reviewer in REVIEWERS if missing[reviewer]]
    if result["missing_reviewers"]:
        result["missing_by_reviewer"] = {key: rows for key, rows in missing.items() if rows}
        return result

    private = root / "private"
    _private_mode(private, 0o700, directory=True)
    seal = private / "sealed-labels.json"
    if seal.exists() or seal.is_symlink():
        _private_mode(seal, 0o600)
    sealed = {"schema": SCHEMA,
              "manifest_sha256": {domain: request["manifest_sha256"] for domain, request in requests.items()},
              "reviews": validated}
    _write_once(seal, sealed)
    result["status"] = "complete"
    result["sealed_labels_sha256"] = _hash(seal)
    result["domains"] = {
        domain: _domain_summary(domain, validated[domain], _read_mapping(private, domain, request))
        for domain, request in requests.items()
    }
    return result


def blind_flags(result, *, domain="caps", flag="collage", mode="adjudicated"):
    """Expose sealed TEST per-box labels for the registered ablation and subgroup tables."""
    if domain not in DOMAINS or flag not in (*FLAGS[domain], "any_artifact"):
        raise ValueError("Unknown blind flag domain or metric")
    if mode not in ("union", "adjudicated"):
        raise ValueError("Unknown blind pooling rule")
    if result.get("status") != "complete":
        return {}
    cases = result["domains"][domain]["modes"][mode]["per_seed_flags"]
    return {(row["method"], row["seed"], row["brief_id"]): row[flag]
            for row in cases if row["cohort"] == "test"}
