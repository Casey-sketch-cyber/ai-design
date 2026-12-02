from io import BytesIO
from itertools import product
from zipfile import ZipFile
import json

import pytest
from PIL import Image

from dielinediff import e02_step2_k3_blind as blind


def _topology():
    return {
        "image": {"width": 140, "height": 300, "pixels_per_mm": 2.0},
        "faces": {
            "F": {"rect": [15, 80, 68, 200]}, "T": {"rect": [15, 35, 68, 80]},
            "B": {"rect": [80, 80, 133, 200]}, "Btm": {"rect": [80, 200, 133, 245]},
        },
        "adjacencies": [
            {"a": {"face": "F", "edge": "top"}, "b": {"face": "T", "edge": "bottom"}},
            {"a": {"face": "Btm", "edge": "top"}, "b": {"face": "B", "edge": "bottom"}},
        ],
    }


def _receipt(reviewer, request, flags=None):
    return {
        "reviewer": reviewer, "rubric_version": request["rubric_version"],
        "manifest_sha256": request["manifest_sha256"],
        "records": [{"id": row["id"], "reason": "示例图未见独立暗带。",
                     **dict.fromkeys(blind.FLAGS[request["domain"]], False), **(flags or {})}
                    for row in request["images"]],
    }


def test_full_holdout_and_stress_blind_roster_and_domain_separation():
    inventory = [
        {"cohort": cohort, "method": method, "seed": seed, "brief_id": brief,
         "raw_path": str(blind.Path.cwd() / "fake.png"), "geometry": str(blind.Path.cwd()),
         **dict.fromkeys(blind._SOURCE_DIGESTS, "f" * 64)}
        for cohort, method, seed, brief in sorted(blind._EXPECTED)
    ]
    registered = blind._index_inventory(inventory)
    assert len([identity for identity in registered if identity[0] == "test"]) == 720
    assert len([identity for identity in registered if identity[0] == "stress"]) == 40
    with pytest.raises(ValueError, match="720 TEST and 40 stress boxes"):
        blind._index_inventory(inventory[:-1])
    with pytest.raises(ValueError, match="duplicate"):
        blind._index_inventory([*inventory, inventory[0]])
    key = bytes(range(32))
    caps = blind._anonymous_order(key, "caps")
    folds = blind._anonymous_order(key, "folds")
    assert len(caps) == len(folds) == 1520
    assert set(dict(caps)).isdisjoint(dict(folds))
    assert caps == blind._anonymous_order(key, "caps")
    assert caps != blind._anonymous_order(key[::-1], "caps")
    assert {identity for _, identity in caps} == {
        (*source, view) for source, view in product(registered, ("T", "Btm"))
    }


def test_original_pixel_folds_cover_exactly_15_mm_in_each_direction():
    topology = _topology()
    assert blind._fold_rect(topology, "F-T") == [15, 50, 68, 110]
    assert blind._fold_rect(topology, "B-Btm") == [80, 170, 133, 230]
    topology["faces"]["Btm"]["rect"][1] += 1
    with pytest.raises(ValueError, match="coincident"):
        blind._fold_rect(topology, "B-Btm")


def test_packet_has_native_png_and_only_anonymous_rows(monkeypatch):
    key = b"k" * 32
    order = blind._anonymous_order(key, "folds")[:3]
    digest = "a" * 64
    prepared = {
        identity[:-1]: {"atlas_sha256": digest, "raw_path": "/private/atlas.png",
                        "cuts": {"folds": {name: [10, 10, 20, 30] for name in blind.VIEWS["folds"]}}}
        for _, identity in order
    }
    expected = Image.new("RGB", (10, 20), "gray")
    monkeypatch.setattr(blind, "_native_image", lambda path, rect: expected)
    monkeypatch.setattr(blind, "_hash", lambda path: digest)
    target = BytesIO()
    request, mapping = blind._write_packet(target, "folds", prepared, order, {}, b"sample rubric")
    assert request["manifest_sha256"] == blind.sha256(blind._json(mapping)).hexdigest()
    with ZipFile(target) as packet:
        assert len(packet.namelist()) == 5
        data = json.loads(packet.read("request.json"))
        assert data == request
        public = blind._json(request)
        assert b"/private/atlas.png" not in public and b"brief_id" not in public
        for sample in data["images"]:
            png = packet.read(sample["filename"])
            assert blind.sha256(png).hexdigest() == sample["image_sha256"]
            with Image.open(BytesIO(png)) as image:
                assert image.size == (10, 20)
                assert image.tobytes() == expected.tobytes()


def test_all_six_complete_receipts_are_required_before_revealing(tmp_path, monkeypatch):
    public = tmp_path / "blind/public"
    public.mkdir(parents=True)
    requests = {
        domain: {"domain": domain, "rubric_version": blind.RUBRIC_VERSION[domain],
                 "manifest_sha256": "a" * 64, "images": [{"id": domain, "image_sha256": "b" * 64}]}
        for domain in blind.DOMAINS
    }
    monkeypatch.setattr(blind, "_public_requests", lambda path: ({"packets": {}}, requests))
    forbidden = lambda *args: pytest.fail("Reading source identities before all anonymous reviews are ready")
    monkeypatch.setattr(blind, "_read_mapping", forbidden)
    receipts = {
        reviewer: {domain: _receipt(reviewer, request) for domain, request in requests.items()}
        for reviewer in blind.REVIEWERS
    }
    del receipts["gemini"]["folds"]
    waiting = blind.aggregate(tmp_path, receipts)
    assert waiting["status"] == "pending_review"
    assert waiting["missing_reviewers"] == ["gemini"]
    assert waiting["missing_by_reviewer"] == {"gemini": ["folds"]}
    assert not (tmp_path / "blind/private").exists()
    short = _receipt("gemini", requests["folds"])
    short["records"] = []
    receipts["gemini"]["folds"] = short
    with pytest.raises(ValueError, match="one valid record"):
        blind.aggregate(tmp_path, receipts)

    receipts["gemini"]["folds"] = _receipt("gemini", requests["folds"])
    private = tmp_path / "blind/private"
    private.mkdir()
    monkeypatch.setattr(blind, "_private_mode", lambda *args, **kwargs: None)
    sealed = {}
    monkeypatch.setattr(blind, "_write_once", lambda path, value: sealed.update({path: value}))
    monkeypatch.setattr(blind, "_hash", lambda path: "c" * 64)

    def after_seal(path, domain, request):
        assert (private / "sealed-labels.json") in sealed
        return domain

    monkeypatch.setattr(blind, "_read_mapping", after_seal)
    monkeypatch.setattr(blind, "_domain_summary", lambda domain, reviews, mapping: mapping)
    ready = blind.aggregate(tmp_path, receipts)
    assert ready["status"] == "complete"
    assert ready["domains"] == {"caps": "caps", "folds": "folds"}


def test_summary_uses_paired_box_units_single_seed_and_explicit_consensus():
    mapping = {
        alias: dict(zip(("cohort", "method", "seed", "brief_id", "view"), identity, strict=True))
        for alias, identity in blind._anonymous_order(b"k" * 32, "caps")
    }
    reviews = {
        name: {alias: dict.fromkeys(blind.FLAGS["caps"], False) for alias in mapping}
        for name in blind.REVIEWERS
    }
    by_identity = {tuple(item.values()): alias for alias, item in mapping.items()}
    first = by_identity["test", "full", 42, "E01-011", "T"]
    reviews["claude"][first]["collage"] = True
    second = by_identity["test", "full", 1234, "E01-011", "Btm"]
    for reviewer in ("gemini", "qwen"):
        reviews[reviewer][second]["collage"] = True
    results = blind._domain_summary("caps", reviews, mapping)
    assert results["modes"]["union"]["test"]["pooled"]["rates"]["full"]["marked"] == 1
    assert results["modes"]["adjudicated"]["test"]["by_seed"]["42"]["rates"]["full"]["marked"] == 0
    balanced = results["modes"]["adjudicated"]["test"]["pooled"]["mcnemar_full_vs_baseline"]["b2_post"]
    assert balanced["n_pairs"] == 40 and balanced["full_only"] == 1
    assert "mcnemar_full_vs_baseline" not in results["modes"]["union"]["stress"]
    assert results["agreement"]["stress"]["claude/gemini"]["collage"]["cohen_kappa"] is None
    synthetic = {"status": "complete", "domains": {"caps": results}}
    box_flags = blind.blind_flags(synthetic)
    assert box_flags["full", 42, "E01-011"] is False and box_flags["full", 1234, "E01-011"] is True
    assert len(box_flags) == 720
    assert len(results["report_rows"]) == 56 and len(results["mcnemar_rows"]) == 24
    assert len(results["agreement_rows"]) == 6
