"""Assemble the DieLineDiff paper archive on the experiment data disk."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
import tarfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

K3 = Path("outputs/e02/step2/k3/runs/1a406cf88183")
PHASE0 = Path("outputs/e02/step2/phase0/runs/dffe369ea345")
ROUTE = Path("outputs/e02/route-b2/round-0")
METHODS = {
    "full": "DieLineDiff", "b2": "B2", "b2_post": "B2-post",
    "b2_regional": "B2-regional", "b2_regional_m": "B2-regional-M",
    "b3": "SyncMVD", "b4": "Paint3D",
} | {f"a{number}": f"A{number}" for number in range(1, 14)}
PHASE0_METHODS = {"b2", "b2_post", "b2_regional", "b3", "b4"}
ROUTE_METHODS = {
    "zero", "L1_c50_p30", "L1_r35_75_p40", "L1_r35_100_p50",
    "L1_r75_vonly", "L3_c50_e25", "L3_c50_e35", "L3_r75_e25",
    "L3_r75_e50", "L2_only_e50",
}
MANIFEST_COLUMNS = ("file", "size_bytes", "sha256")
IMAGE_COLUMNS = (
    "study", "cohort", "method", "brief_id", "seed", "variant", "volume",
    "file", "size_bytes", "sha256",
)


@dataclass(frozen=True)
class Slot:
    study: str
    cohort: str
    method: str
    brief: str
    seed: int
    raw: Path
    evaluation: Path
    raw_hash: str
    preflight_hash: str
    score_hash: str
    run_hash: str | None = None

    @property
    def stem(self):
        return f"{self.brief}-{self.seed}"

    @property
    def public_method(self):
        return METHODS[self.method] if self.study == "step2" else self.method

    @property
    def volume(self):
        if self.study == "task49":
            return "images-task49-step0.zip"
        if self.cohort == "test":
            return f"images-step2-test-{self.public_method.lower()}.zip"
        return f"images-step2-{self.cohort}.zip"


def checked_source(base, path):
    source = path.resolve(strict=True)
    relative = source.relative_to(base)
    if any(part.lower() in {"h2", "blind", "anonymous"} for part in relative.parts):
        raise ValueError(f"Excluded archive source: {relative}")
    return source


def archived_slots(base):
    inventory = json.loads((base / K3 / "atlas-inventory.json").read_text())
    slots = []
    for row in inventory:
        cohort, method = row["cohort"], row["method"]
        if cohort == "test" and method in PHASE0_METHODS:
            evaluation = base / PHASE0 / "evaluation" / method
        else:
            evaluation = base / K3 / cohort / "evaluation" / method
        slots.append(Slot(
            "step2", cohort, method, row["brief_id"], int(row["seed"]),
            Path(row["raw_path"]), evaluation, row["atlas_sha256"],
            row["preflight_sha256"], row["score_sha256"], row["run_sha256"],
        ))

    with (base / ROUTE / "route-b2-screen-quality.csv").open(
        newline="", encoding="utf-8",
    ) as stream:
        for row in csv.DictReader(stream):
            method, brief, seed = row["method"], row["brief_id"], int(row["seed"])
            site = base / ROUTE / "atlases" / method / "test"
            slots.append(Slot(
                "task49", "step0", method, brief, seed, site / f"{brief}-{seed}.png",
                site / "evaluation", row["atlas_sha256"], row["preflight_sha256"],
                row["score_sha256"],
            ))

    actual = Counter((slot.study, slot.cohort, slot.method) for slot in slots)
    expected = (
        {("step2", "test", method): 120 for method in METHODS}
        | {("step2", "dev", "full"): 30}
        | {("step2", "stress", method): 10 for method in (
            "full", "b2_post", "b2_regional", "b2_regional_m",
        )}
        | {("task49", "step0", method): 8 for method in ROUTE_METHODS}
    )
    if actual != expected:
        raise ValueError(f"Archive coverage differs from the release plan: {actual}")
    keys = {(s.study, s.cohort, s.method, s.brief, s.seed) for s in slots}
    if len(keys) != len(slots):
        raise ValueError("Duplicate archive slot")
    for slot in slots:
        valid_ids = {
            ("step2", "test"): ("E01", range(11, 51), {42, 1234, 2026}),
            ("step2", "dev"): ("E01", range(1, 11), {42, 1234, 2026}),
            ("step2", "stress"): ("S2", range(1, 11), {7777}),
            ("task49", "step0"): ("E01", range(11, 51), {42}),
        }
        prefix, ids, seeds = valid_ids[slot.study, slot.cohort]
        if slot.brief not in {f"{prefix}-{number:03}" for number in ids} or slot.seed not in seeds:
            raise ValueError(f"Unexpected brief or seed in {slot}")
    return sorted(slots, key=lambda s: (s.volume, s.method, s.brief, s.seed))


def csv_bytes(columns, rows):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(rows)
    return buffer.getvalue().encode()


def digest(content):
    return hashlib.sha256(content).hexdigest()


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_member(archive, name, content, compression=ZIP_DEFLATED):
    info = ZipInfo(name, date_time=(2026, 12, 8, 0, 0, 0))
    archive.writestr(info, content, compress_type=compression, compresslevel=6)
    return name, len(content), digest(content)


def verify_volume(path, expected_pngs=None):
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names):
            raise ValueError(f"Duplicate ZIP member: {path.name}")
        manifest = list(csv.DictReader(archive.read("MANIFEST.csv").decode().splitlines()))
        if len({row["file"] for row in manifest}) != len(manifest):
            raise ValueError(f"Duplicate manifest row: {path.name}")
        if set(names) != {"MANIFEST.csv"} | {row["file"] for row in manifest}:
            raise ValueError(f"Manifest coverage mismatch: {path.name}")
        if "README.md" not in names:
            raise ValueError(f"Missing README: {path.name}")
        pngs = {}
        for row in manifest:
            member = row["file"]
            relative = PurePosixPath(member)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(f"Unsafe archive member: {member}")
            with archive.open(member) as stream:
                member_hash = hashlib.file_digest(stream, "sha256").hexdigest()
            if archive.getinfo(member).file_size != int(row["size_bytes"]) or member_hash != row["sha256"]:
                raise ValueError(f"ZIP checksum or byte count mismatch: {path.name}/{member}")
            if member.endswith(".png"):
                pngs[member] = member_hash
        if expected_pngs is not None and pngs != expected_pngs:
            raise ValueError(f"Source PNG mismatch: {path.name}")
    return len(manifest)


def image_members(slots):
    for slot in slots:
        method = "" if slot.study == "step2" and slot.cohort == "test" else f"{slot.public_method}/"
        yield slot, "raw", f"{method}raw/{slot.stem}.png", slot.raw, slot.raw_hash
        yield (
            slot, "preflight", f"{method}preflight/{slot.stem}.png",
            slot.evaluation / f"{slot.stem}.preflight.png", slot.preflight_hash,
        )


def write_images(base, output, slots):
    volumes = defaultdict(list)
    for slot in slots:
        volumes[slot.volume].append(slot)
    index = []
    for volume, items in volumes.items():
        path = output / volume
        members = list(image_members(items))
        expected = {member: sha for _, _, member, _, sha in members}
        if len(expected) != len(members):
            raise ValueError(f"Duplicate image name in {volume}")
        if not path.exists():
            temporary = path.with_suffix(".zip.part")
            with ZipFile(temporary, "w") as archive:
                manifest = []
                for _, _, name, source, sha in members:
                    content = checked_source(base, source).read_bytes()
                    if not content.startswith(b"\x89PNG\r\n\x1a\n"):
                        raise ValueError(f"Invalid PNG: {source}")
                    manifest.append(write_member(archive, name, content, ZIP_STORED))
                    if manifest[-1][2] != sha:
                        raise ValueError(f"Frozen PNG checksum mismatch: {source}")
                labels = ", ".join(dict.fromkeys(slot.public_method for slot in items))
                readme = (
                    f"# DieLineDiff images — {items[0].study.upper()} {items[0].cohort.upper()}\n\n"
                    f"Methods or configurations: {labels}.\n\n"
                    f"Contains {len(items)} brief–seed pairs. The raw and preflight folders "
                    "retain the original PNG bytes for both variants. In the TEST volumes, "
                    "the method is identified by the volume title. In the other volumes, "
                    "the first path component identifies the method or configuration.\n\n"
                    "Each file name is the brief ID followed by its integer seed. "
                    "The companion manifest.csv joins each file to its study, cohort, "
                    "method or configuration, and variant. The records in "
                    "metrics-and-provenance.zip share those keys.\n\n"
                    "MANIFEST.csv lists the byte size and SHA-256 of every other member.\n"
                )
                manifest.append(write_member(archive, "README.md", readme.encode()))
                write_member(archive, "MANIFEST.csv", csv_bytes(MANIFEST_COLUMNS, manifest))
            verify_volume(temporary, expected)
            temporary.replace(path)
        else:
            verify_volume(path, expected)
        with ZipFile(path) as archive:
            for slot, variant, name, _, sha in members:
                index.append((
                    slot.study, slot.cohort, slot.public_method, slot.brief, slot.seed, variant,
                    volume, name, archive.getinfo(name).file_size, sha,
                ))
        print(f"Verified {path.name}: {len(members)} PNGs", flush=True)
    if len(index) != 5100:
        raise ValueError(f"Unexpected image manifest size: {len(index)}")
    (output / "manifest.csv").write_bytes(csv_bytes(IMAGE_COLUMNS, index))
    return [output / volume for volume in volumes]


def archive_members(repo, commit, paths):
    data = subprocess.check_output(
        ["git", "-C", str(repo), "archive", "--format=tar", commit, "--", *paths],
    )
    with tarfile.open(fileobj=io.BytesIO(data)) as source:
        for member in source:
            if member.isreg():
                yield member.name, source.extractfile(member).read()


CORE_TABLES = (
    "results-step2.csv", "results-step2-phase0.csv", "two-sided-test.csv",
    "route-b2-screen.csv", "route-b2-screen-quality.csv", "route-b2-screen-resources.csv",
    "paper-evidence/fold-dominance.csv", "paper-evidence/route-b2-band-decomposition.csv",
    "paper-evidence/two-sided-paired.csv", "paper-evidence/two-sided-summary.csv",
    "step2-stats.json", "step2-k3-proof.json", "step2-phase0-proof.json",
    "capfix-inpainting-model.json", "paper-evidence/README.md",
)
BRIEF_PATHS = (
    "data/briefs/E01_briefs.jsonl", "data/briefs/S2_stress_briefs.jsonl",
    "code/configs/E01.frozen.yaml", "code/configs/E01b.yaml", "code/configs/E02_metrics.yaml",
    "code/configs/E02_step2_sets.json", "code/configs/E02_step2_phase0.yaml",
    "code/configs/E02_step2_k3.yaml", "docs/DATASETS.md", "docs/STEP2_PREREG_K3.md",
    "docs/experiments/E02/STEP2-PHASE0-PREREG.md",
    "docs/experiments/E02/METRICS_FREEZE.md", "docs/ROUTE_B2_DISCUSSION.md",
)
CODE_DOCS = (
    "docs/METHOD_PLAN.md", "docs/STEP2_PREREG_K3.md",
    "docs/experiments/E02/METRICS_FREEZE.md", "docs/experiments/E02/STEP2.md",
    "docs/experiments/E02/ROUTE-B2.md", "paper/supporting-information.md",
)


def write_volume(path, members, readme):
    temporary = path.with_suffix(".zip.part")
    manifest = []
    with ZipFile(temporary, "w") as archive:
        for name, content in members:
            manifest.append(write_member(archive, name, content))
        manifest.append(write_member(archive, "README.md", readme.encode()))
        write_member(archive, "MANIFEST.csv", csv_bytes(MANIFEST_COLUMNS, manifest))
    verify_volume(temporary)
    temporary.replace(path)
    print(f"Verified {path.name}: {len(manifest) - 1} payload files", flush=True)


def code_members(repo, commit):
    paths = subprocess.check_output([
        "git", "-C", str(repo), "ls-tree", "-r", "--name-only", commit, "--", "code",
    ], text=True).splitlines()
    paths = [
        path for path in paths
        if not re.search(r"(^|[/_.-])h2([/_.-]|$)", path, re.IGNORECASE)
    ]
    if not paths or not all(
        PurePosixPath(path).suffix in {".py", ".sh", ".md", ".txt", ".yaml", ".json", ".csv"}
        for path in paths
    ):
        raise ValueError("Unexpected file type in the source commit code directory")
    yield from archive_members(repo, commit, (*paths, *CODE_DOCS))
    commit_record = {
        "source_commit": commit,
        "source_repository": "https://github.com/Casey-sketch-cyber/ai-design",
        "die_line_diff_implementation": "8f752f94d107a109872b5391d8dd34b76f704cf7",
        "metric_freeze_commit": "33fe37229119c47f7aafdb0b5ee5f3116a2a57d1",
    }
    yield "source-commit.json", json.dumps(commit_record, indent=2).encode() + b"\n"


def write_code(repo, commit, output):
    readme = f"""# DieLineDiff code snapshot

The source files were exported with git archive at commit {commit}.
The upstream repository and experiment implementation revisions are recorded
in source-commit.json. See code/requirements-e01.txt and code/scripts/ for
the pinned experimental dependencies and entry points. Source snapshots of
third-party tools and model weights come from their respective upstreams.
The companion models-sha256.tsv identifies the assets and their terms.

To recalculate the paper's quantitative outputs, extract code/ here and
merge the data/ and docs/ trees from briefs-and-settings.zip and the docs/
tree from metrics-and-provenance.zip. Use an environment with NumPy, SciPy,
Matplotlib, Pillow, XlsxWriter and Arial for publication matching. See the
top-level archive README for commands. The source repository contains the
provenance and all software notices for the selected paths. The public
record identifies the license applying to this code volume.

MANIFEST.csv lists every other file in this volume.
"""
    write_volume(output / "dielinediff-code.zip", code_members(repo, commit), readme)


def read_source_json(base, source, expected_hash=None):
    content = checked_source(base, source).read_bytes()
    source_hash = digest(content)
    if expected_hash and source_hash != expected_hash:
        raise ValueError(f"Frozen JSON checksum mismatch: {source}")
    return json.loads(content), source_hash, content


def clean_paths(value, base):
    if isinstance(value, dict):
        return {key: clean_paths(item, base) for key, item in value.items()}
    if isinstance(value, list):
        return [clean_paths(item, base) for item in value]
    if isinstance(value, str):
        if value.startswith(f"{base}/"):
            relative = value.removeprefix(f"{base}/")
            if re.search(r"(^|/)h2(/|[_.-]|$)", relative, re.IGNORECASE):
                raise ValueError("Unexpected excluded source in a provenance path")
            return relative
        if re.match(r"(/(?:root|home|tmp|mnt|var)/|[a-zA-Z]:[\\/])", value):
            return "[local path omitted]"
    return value


def public_json(base, source, expected_hash=None):
    data, source_hash, original = read_source_json(base, source, expected_hash)
    public_data = clean_paths(data, base)
    content = original if data == public_data else json.dumps(
        public_data, ensure_ascii=False, indent=2,
    ).encode() + b"\n"
    return content, source_hash


def briefs_members(base, repo, commit):
    yield from archive_members(repo, commit, BRIEF_PATHS)
    for label, geometry in (("e01b", "outputs/e01b/geometry"), ("e01", "outputs/geometry")):
        for name in ("topology.json", "region_labels.json", "dieline.svg"):
            source = checked_source(base, base / geometry / name)
            yield f"data/geometry/{label}/{name}", source.read_bytes()
    for path, name in (
        (K3 / "inputs.json", "step2-k3"),
        (PHASE0 / "inputs.json", "step2-phase0"),
        (ROUTE / "inputs.json", "task49-step0"),
    ):
        yield f"data/settings/{name}.json", public_json(base, base / path)[0]
    labels = [(method, display) for method, display in sorted(METHODS.items())]
    yield "data/settings/methods.csv", csv_bytes(("archive_method", "paper_method"), labels)


def metrics_members(base, repo, commit, output, slots):
    git_paths = tuple(f"docs/experiments/E02/{relative}" for relative in CORE_TABLES)
    yield from archive_members(repo, commit, git_paths)
    for source, member in (
        (K3 / "results-identity.json", "provenance/step2/results-identity.json"),
        (ROUTE / "step0.json", "provenance/task49/step0.json"),
    ):
        yield member, public_json(base, base / source)[0]

    file_index = []
    for slot in slots:
        directory = f"records/{slot.study}/{slot.cohort}/{slot.public_method}/{slot.stem}"
        records = [
            ("metrics.json", slot.evaluation / f"{slot.stem}.metrics.json", slot.score_hash),
            ("run.json", slot.raw.with_suffix(".run.json"), slot.run_hash),
        ]
        if slot.study == "step2":
            supplement = base / K3 / "supplement" / slot.cohort / slot.method / f"{slot.stem}.json"
            records.append(("metrics.supplement.json", supplement, None))
        else:
            ladder = slot.evaluation / f"{slot.stem}.metrics.ladder.json"
            records.append(("metrics.ladder.json", ladder, None))
        for name, source, expected_hash in records:
            member = f"{directory}/{name}"
            content, original_hash = public_json(base, source, expected_hash)
            yield member, content
            file_index.append((
                slot.study, slot.cohort, slot.public_method, slot.brief, slot.seed,
                name, member, original_hash, digest(content),
            ))
    yield "provenance/records.csv", csv_bytes((
        "study", "cohort", "method", "brief_id", "seed", "record_type", "file",
        "source_sha256", "sha256",
    ), file_index)
    yield "provenance/images.csv", (output / "manifest.csv").read_bytes()
    source = json.loads((base / K3 / "atlas-inventory.json").read_text())
    inventory = []
    for row in source:
        public = {key: value for key, value in row.items() if key not in {"raw_path", "geometry"}}
        geometry = "e01b" if "/e01b/" in row["geometry"] else "e01"
        public["geometry"] = f"data/geometry/{geometry}/topology.json"
        public["method"] = METHODS[row["method"]]
        inventory.append(public)
    yield "provenance/step2/atlas-inventory.json", json.dumps(
        inventory, ensure_ascii=False, indent=2,
    ).encode() + b"\n"


BRIEFS_README = """# DieLineDiff briefs and settings

E01_briefs.jsonl contains 50 development and held-out package briefs.
S2_stress_briefs.jsonl contains 10 stress briefs. Briefs include the product,
theme, palette and design prompts used in the experiment. The STEP2 set
file describes splits and seeds. There are two geometry layouts in
data/geometry; topology.json defines the face placements and folds.
Protocol receipts and the method lookup are in data/settings.

Keep the code/, data/ and docs/ paths when merging this volume with the
source code and metric volumes for reproduction. MANIFEST.csv lists the
byte sizes and SHA-256 hashes of all other files in this volume.
"""
METRICS_README = """# DieLineDiff metrics and provenance

docs/experiments/E02/ retains the committed paper CSV and JSON input
paths, including STEP2 and Phase 0 metrics, paired statistical results,
Task 49 quick-screen tables, fold-side measurements and derived evidence.
See the companion data dictionary in the paper's S1 Data ZIP for metric
definitions and units. The machine-readable reports in this volume keep
the frozen archived values.

records/ contains the run receipt, metric receipt, and supplementary or
ladder metrics for each brief–seed slot. Join by study, cohort, method,
brief_id and seed. The raw and preflight metric results share a slot.
Task 49 supplies archived screen-quality values for preflight and frozen
per-variant metrics in its JSON receipts.

provenance/images.csv gives each image's release-volume member, byte
size and original SHA-256. The public STEP2 inventory removes machine
paths and links to the matching topology in briefs-and-settings.zip.
Provenance paths anchored to the original project disk become relative
references to the source study layout. Other local paths are omitted.
provenance/records.csv preserves both the source and released hashes for
each run and scoring receipt. MANIFEST.csv lists every other ZIP member.
"""


def write_metadata(base, repo, commit, output, slots):
    write_volume(output / "briefs-and-settings.zip", briefs_members(base, repo, commit), BRIEFS_README)
    write_volume(output / "metrics-and-provenance.zip", metrics_members(
        base, repo, commit, output, slots,
    ), METRICS_README)


TOP_README = """# DieLineDiff reproducibility archive

This is the staged data and code supporting *DieLineDiff: Print-Constrained
Multi-Face Diffusion for Foldable Packaging Design*.

- dielinediff-code.zip holds the pinned source code and reproduction documentation.
- briefs-and-settings.zip holds 60 briefs, splits, configurations and two die-line geometries.
- metrics-and-provenance.zip holds committed paper data, score receipts and a public slot index.
- 20 images-step2-test-*.zip volumes hold 4,800 TEST PNGs, one volume per method.
- images-step2-dev.zip and images-step2-stress.zip hold 60 and 80 PNGs, respectively.
- images-task49-step0.zip holds 160 PNGs for the eight-box quick screen.
- manifest.csv indexes all 5,100 PNGs by study, cohort, method or configuration,
  brief ID, seed and variant. file is the path within volume. size_bytes and
  sha256 identify original PNG bytes. Every ZIP also has an internal file manifest.
- models-sha256.tsv lists upstream model, evaluation and color assets by revision,
  URL, size and checksum. It includes references to upstream terms.
- SHA256SUMS.txt covers every other top-level archive file.

## Recompute the paper outputs

Verify downloads first with sha256sum -c SHA256SUMS.txt. In a common
workspace, extract code/ from the code volume, data/ and docs/ from the
briefs volume, and docs/ from the metrics volume. The original relative
CSV and JSON paths are thereby restored. The commands below assume
Python and the scientific libraries listed in the code-volume README.

    PYTHONPATH=code python -m dielinediff.paper_evidence
    python code/dielinediff/paper_supplement.py --output reproduced/supplement
    PYTHONPATH=code python -m dielinediff.paper_figures --output reproduced/figures

The archive index allows selective extraction of the source comparison
atlases. The archived figure-selection rules are in
code/dielinediff/paper_native_figures.py. Check archived pixels by matching
the file path and SHA-256 for the given method, brief and seed.

## Attribution and licenses

Cite the linked paper and the version-specific DOI of the public record.
The public record identifies the rights and licenses for each file.
Consult the upstream references for separate model and color asset terms.
"""


def finalize(output, slots):
    expected_volumes = {slot.volume for slot in slots} | {
        "dielinediff-code.zip", "briefs-and-settings.zip", "metrics-and-provenance.zip",
    }
    expected_images = defaultdict(dict)
    for slot, _, name, _, sha in image_members(slots):
        expected_images[slot.volume][name] = sha
    for volume in sorted(expected_volumes):
        count = verify_volume(output / volume, expected_images.get(volume))
        print(f"Verified {volume}: {count} manifest entries", flush=True)
    with (output / "manifest.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    actual_images = {(r["volume"], r["file"], r["sha256"]) for r in rows}
    expected_keys = {
        (volume, name, sha) for volume, group in expected_images.items() for name, sha in group.items()
    }
    if len(rows) != 5100 or actual_images != expected_keys:
        raise ValueError("Public image manifest does not match the frozen PNGs")
    (output / "README.md").write_text(TOP_README, encoding="utf-8")
    filenames = sorted(expected_volumes | {"README.md", "manifest.csv", "models-sha256.tsv"})
    hashes = {name: file_digest(output / name) for name in filenames}
    (output / "SHA256SUMS.txt").write_text(
        "".join(f"{sha}  {name}\n" for name, sha in hashes.items()), encoding="utf-8",
    )
    files = filenames + ["SHA256SUMS.txt"]
    extras = {item.name for item in output.iterdir()} - set(files)
    if extras:
        raise ValueError(f"Unexpected extra staging files: {sorted(extras)}")
    size = sum((output / name).stat().st_size for name in files)
    print(f"Verified {len(files)} files, {size} bytes, {len(rows)} archived PNGs", flush=True)


def model_assets(base):
    """Return an upstream pointer for each checked dependency file."""
    def direct(purpose, upstream, revision, name, path, address, terms):
        local = checked_source(base, base / path)
        return (purpose, upstream, revision, name, local.stat().st_size,
                file_digest(local), address, terms)

    def hf(purpose, upstream, revision, directory, names):
        url = f"https://huggingface.co/{upstream}"
        for name in names:
            yield direct(
                purpose, upstream, revision, name, directory / name,
                f"{url}/resolve/{revision}/{name}", f"{url}/tree/{revision}",
            )

    core_models = (
        ("SDXL 1.0 base", "stabilityai/stable-diffusion-xl-base-1.0",
         "462165984030d82259a11f4367a4eed129e94a7b", "sdxl", (
             "unet/diffusion_pytorch_model.fp16.safetensors",
             "text_encoder/model.fp16.safetensors", "text_encoder_2/model.fp16.safetensors",
         )),
        ("SDXL inpainting", "diffusers/stable-diffusion-xl-1.0-inpainting-0.1",
         "115134f363124c53c7d878647567d04daf26e41e", "sdxl-inpaint", (
             "unet/diffusion_pytorch_model.fp16.safetensors", "unet/config.json",
         )),
        ("SDXL fp16 VAE", "madebyollin/sdxl-vae-fp16-fix",
         "207b116dae70ace3637169f1ddd2434b91b3a8cd", "vae", (
             "diffusion_pytorch_model.safetensors", "config.json",
         )),
        ("SDXL Canny ControlNet", "diffusers/controlnet-canny-sdxl-1.0",
         "eb115a19a10d14909256db740ed109532ab1483c", "controlnet", (
             "diffusion_pytorch_model.fp16.safetensors", "config.json",
         )),
        ("DINOv2 repetition metric", "facebook/dinov2-small",
         "ed25f3a31f01632728cabb09d1542f84ab7b0056", "dinov2-small", (
             "model.safetensors", "config.json", "preprocessor_config.json",
         )),
    )
    for purpose, upstream, revision, local_directory, names in core_models:
        yield from hf(purpose, upstream, revision, Path("cache/models") / local_directory, names)

    yield from hf("HPS v2 preference metric", "xswu/HPSv2",
                  "697403c78157020a1ae59d23f111aa58ced35b0a", Path(
                      "cache/hf/hub/models--xswu--HPSv2/snapshots/697403c78157020a1ae59d23f111aa58ced35b0a",
                  ), ("HPS_v2_compressed.pt",))
    yield from hf("ImageReward metric", "zai-org/ImageReward", "5736be0",
                  Path("cache/image-reward"), ("ImageReward.pt", "med_config.json"))
    yield from hf("ImageReward tokenizer", "google-bert/bert-base-uncased",
                  "86b5e0934494bd15c9632b12f734a8a67f723594",
                  Path("cache/image-reward/bert-base-uncased"), ("vocab.txt", "tokenizer_config.json"))
    for name, revision in (
        ("PP-OCRv5_mobile_det", "0d63e78"),
        ("PP-OCRv5_mobile_rec", "682f205"),
        ("PP-LCNet_x1_0_textline_ori", "cd237a4"),
    ):
        yield from hf("PaddleOCR auxiliary score", f"PaddlePaddle/{name}", revision,
                      Path("cache/paddle/official_models") / name,
                      ("inference.json", "inference.pdiparams", "inference.yml"))

    clip_hash = "40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af"
    yield direct("CLIP score and uprightness", "openai/CLIP", clip_hash, "ViT-B-32.pt",
                 "cache/clip/ViT-B-32.pt",
                 f"https://openaipublic.azureedge.net/clip/models/{clip_hash}/ViT-B-32.pt",
                 "https://github.com/openai/CLIP/blob/d05afc436d78f1c48dc0dbf8e5980a9d471f35f6/LICENSE")
    yield direct("LPIPS AlexNet backbone", "pytorch/vision", "IMAGENET1K_V1",
                 "alexnet-owt-7be5be79.pth", "cache/torch/hub/checkpoints/alexnet-owt-7be5be79.pth",
                 "https://download.pytorch.org/models/alexnet-owt-7be5be79.pth",
                 "https://github.com/pytorch/vision/blob/main/LICENSE")
    yield direct("LPIPS AlexNet calibration", "richzhang/PerceptualSimilarity", "0.1.4",
                 "weights/v0.1/alex.pth", "envs/e01/lib/python3.12/site-packages/lpips/weights/v0.1/alex.pth",
                 "https://pypi.org/project/lpips/0.1.4/",
                 "https://github.com/richzhang/PerceptualSimilarity/blob/master/LICENSE")
    icc_sources = "https://sources.debian.org/data/non-free/i/icc-profiles/2.1-2"
    yield direct("Print ICC profile", "European Color Initiative", "ISOcoated_v2_eci",
                 "ISOcoated_v2_eci.icc", "cache/icc/ISOcoated_v2_eci.icc",
                 f"{icc_sources}/ISOcoated_v2_eci.icc", f"{icc_sources}/debian/copyright")
    color_source = (
        "https://github.com/Casey-sketch-cyber/ai-design/blob/"
        "33fe37229119c47f7aafdb0b5ee5f3116a2a57d1/code/dielinediff/color/__init__.py"
    )
    for name in ("iso-coated-v2-lut.npy", "iso-coated-v2-lut.json"):
        yield direct("Generated print LUT", "DieLineDiff", "33-point ISO Coated v2",
                     name, Path("cache/icc") / name, color_source, f"{icc_sources}/debian/copyright")

    for purpose, upstream, revision in (
        ("SyncMVD and Paint3D SD 1.5", "stable-diffusion-v1-5/stable-diffusion-v1-5",
         "451f4fe16113bff5a5d2269ed5ad43b0592e9a14"),
        ("SyncMVD and Paint3D depth ControlNet", "lllyasviel/control_v11f1p_sd15_depth",
         "539f99181d33db39cf1af2e517cd8056785f0a87"),
        ("Paint3D inpainting ControlNet", "lllyasviel/control_v11p_sd15_inpaint",
         "c96e03a807e64135568ba8aecb66b3a306ec73bd"),
        ("Paint3D UV position ControlNet", "GeorgeQi/Paint3d_UVPos_Control",
         "1d904225f9b4ff1cd2ff414082b9b211e4df6be5"),
        ("Paint3D UV refinement", "GeorgeQi/realisticVisionV13_v13",
         "e33f3418cbc91b3de3dd8705b3b6e07e956343aa"),
        ("Paint3D tile ControlNet", "lllyasviel/control_v11f1e_sd15_tile",
         "3f877705c37010b7221c3d10743307d6b5b6efac"),
    ):
        directory = Path("cache/huggingface/hub") / (
            f"models--{upstream.replace('/', '--')}/snapshots/{revision}"
        )
        names = sorted(
            path.relative_to(base / directory).as_posix()
            for path in (base / directory).rglob("*")
            if path.is_file() and path.suffix in {".bin", ".safetensors", ".json", ".txt"}
            and not {"safety_checker", "feature_extractor"}.intersection(path.parts)
        )
        if not names:
            raise FileNotFoundError(base / directory)
        yield from hf(purpose, upstream, revision, directory, names)

    for method, upstream, revision in (
        ("SyncMVD", "LIU-Yuxin/SyncMVD", "faa95621d220d7327847a994cd380608c04af5ab"),
        ("Paint3D", "OpenTexture/Paint3D", "d5545d38db6aaf78efc563269f70177688a4218e"),
    ):
        # Hash the tracked upstream checkout tree as reproducible git archive bytes.
        payload = subprocess.check_output([
            "git", "-C", str(base / "third_party" / method), "archive", "--format=tar", revision,
        ])
        yield (f"{method} baseline code", upstream, revision, "git-archive.tar",
               len(payload), digest(payload), f"https://github.com/{upstream}/tree/{revision}",
               f"https://github.com/{upstream}/tree/{revision}")


def write_models(base, output):
    fields = ("purpose", "upstream_id", "revision", "file", "size_bytes", "sha256",
              "upstream_url", "license_source")
    rows = list(model_assets(base))
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, delimiter="\t", lineterminator="\n")
    writer.writerow(fields)
    writer.writerows(rows)
    (output / "models-sha256.tsv").write_text(buffer.getvalue(), encoding="utf-8")
    print(f"Recorded {len(rows)} upstream dependency fingerprints", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--phase", choices=("images", "metadata", "models", "code", "verify", "all"), default="all")
    parser.add_argument("--repository", type=Path)
    parser.add_argument("--commit")
    args = parser.parse_args()
    base, output = args.data_root.resolve(), args.output.resolve()
    output.relative_to(base)
    output.mkdir(parents=True, exist_ok=True)
    if args.phase in {"metadata", "code", "all"}:
        if args.repository is None or not args.commit or not re.fullmatch(r"[a-f0-9]{40}", args.commit):
            parser.error("--repository and a full --commit hash are required for source volumes")
        repo = args.repository.resolve(strict=True)
        commit = args.commit
    if args.phase in {"images", "metadata", "verify", "all"}:
        slots = archived_slots(base)
    if args.phase in {"images", "all"}:
        write_images(base, output, slots)
    if args.phase in {"metadata", "all"}:
        write_metadata(base, repo, commit, output, slots)
    if args.phase in {"models", "all"}:
        write_models(base, output)
    if args.phase in {"code", "all"}:
        write_code(repo, commit, output)
    if args.phase in {"verify", "all"}:
        finalize(output, slots)


if __name__ == "__main__":
    main()
