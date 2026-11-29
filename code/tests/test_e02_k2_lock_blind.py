"""Synthetic tests for immutable and source-bound Task 24 blind review."""

import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageChops
import pytest

from dielinediff.e02_k2_lock_blind import FLAGS, prepare_batch, reveal_batch, seal_batch


def _save(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _sample(root, name, seed, *, size, color, brief="E01-001"):
    base = root / name
    base.mkdir(exist_ok=True)
    width, height = size
    path = base / f"{brief}-{seed}.png"
    Image.new("RGB", (2 * width, height), color).save(path)
    _save(base / "topology.json", {
        "image": {"width": 2 * width, "height": height},
        "faces": {"T": {"rect": [0, 0, width, height]},
                  "Btm": {"rect": [width, 0, 2 * width, height]}},
    })
    return SimpleNamespace(method=name, seed=seed, brief={"id": brief},
                           path=path, geometry=base)


def _fixture(tmp_path):
    return (
        _sample(tmp_path, "legacy", 42, size=(30, 18), color=(20, 40, 55)),
        _sample(tmp_path, "modern", 1234, size=(45, 29), color=(130, 160, 180)),
    )


def _reviews(folder):
    outcomes = []
    for section in sorted((folder / "public").glob("section-*")):
        entries = _load(section / "review-template.json")
        entries["reviewer"] = "independent reviewer"
        for item, result in entries["samples"].items():
            with Image.open(section / f"{item}.png") as img:
                is_blue = img.getpixel((0, 0)) == (20, 40, 55)
            result.update({key: key == "collage" and is_blue for key in FLAGS},
                          notes="Rated the visible native crop.")
        path = folder.parent / f"{folder.name}-{section.name}-ratings.json"
        _save(path, entries)
        outcomes.append(path)
    return outcomes


def test_deterministic_anonymous_mixed_resolution_boards(tmp_path):
    samples = _fixture(tmp_path)
    folder = tmp_path / "blind"
    alternate = tmp_path / "blind-again"
    info = prepare_batch(samples, folder, shuffle_seed=24042, section_size=3, board_size=6)
    other = prepare_batch(reversed(samples), alternate, shuffle_seed=24042, section_size=3, board_size=6)
    assert info == other and info["n"] == 4
    for section in sorted((folder / "public").glob("section-*")):
        request = _load(section / "request.json")
        exposed = (section / "request.json").read_text(encoding="utf-8")
        assert all(value not in exposed for value in ("legacy", "modern", "E01-001", "raw_path", "shuffle_seed"))
        for board in request["boards"]:
            with Image.open(section / board["filename"]) as sheet:
                for identifier, rect in board["native_windows"].items():
                    assert len(identifier) == 16 and identifier.isdigit()
                    with Image.open(section / f"{identifier}.png") as native:
                        assert ImageChops.difference(native, sheet.crop(rect)).getbbox() is None


def test_every_anonymous_rating_is_required_before_opening_map(tmp_path, monkeypatch):
    folder = tmp_path / "blind"
    prepare_batch(_fixture(tmp_path), folder, shuffle_seed=24042, section_size=2,
                  excluded_reviewers=("preparer",))
    ratings = _reviews(folder)
    opened = []
    original_open = Path.open

    def watch(path, *args, **kwargs):
        if path.name == "mapping.json" and "private" in path.parts:
            opened.append(path)
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", watch)
    with pytest.raises(ValueError, match="before revealing"):
        reveal_batch(folder)
    with pytest.raises(ValueError, match="all anonymous sections"):
        seal_batch(folder, ratings[:-1])
    form = _load(ratings[0])
    form["reviewer"] = "PREPARER"
    _save(ratings[0], form)
    with pytest.raises(ValueError, match="may not serve"):
        seal_batch(folder, ratings)
    ratings = _reviews(folder)
    sealed = seal_batch(folder, ratings)
    assert sealed == seal_batch(folder, ratings)
    assert opened == []
    revealed = reveal_batch(folder)
    assert opened and revealed["summary"]["42"]["legacy"]["marked_boxes"] == 1
    assert revealed["summary"]["1234"]["modern"]["marked_boxes"] == 0
    assert revealed["by_seed"]["42"]["legacy"]["E01-001"]["raw_sha256"]
    assert len(revealed["faces"]) == 4


def test_crop_and_ratings_tampering_cannot_be_revealed(tmp_path):
    folder = tmp_path / "blind"
    prepare_batch(_fixture(tmp_path), folder, shuffle_seed=24042, section_size=4)
    ratings = _reviews(folder)
    entry = _load(ratings[0])
    row = next(iter(entry["samples"].values()))
    row["notes"] = ""
    _save(ratings[0], entry)
    with pytest.raises(ValueError, match="rationale"):
        seal_batch(folder, ratings)
    ratings = _reviews(folder)
    seal_batch(folder, ratings)
    form = _load(ratings[0])
    next(iter(form["samples"].values()))["ghosting"] = True
    _save(ratings[0], form)
    with pytest.raises(ValueError, match="already been sealed"):
        seal_batch(folder, ratings)
    image = next((folder / "public" / "section-01").glob("*.png"))
    image.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="crop has changed"):
        reveal_batch(folder)


def test_replaying_published_seal_preserves_provenance(tmp_path):
    samples = _fixture(tmp_path)
    completed = tmp_path / "first"
    replay = tmp_path / "replay"
    for directory in (completed, replay):
        prepare_batch(samples, directory, shuffle_seed=24042, section_size=3)
    original = seal_batch(completed, _reviews(completed))
    published = reveal_batch(completed)
    ratings = _reviews(replay)
    bad = {**original, "record_sha256": "wrong"}
    with pytest.raises(ValueError, match="exact anonymous ratings"):
        seal_batch(replay, ratings, archived=bad)
    assert seal_batch(replay, ratings, archived=original) == original
    assert reveal_batch(replay) == published
