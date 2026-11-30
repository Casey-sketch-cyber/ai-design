from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile

from PIL import Image
import pytest

from dielinediff import e02_step2_k3_qwen as qwen


ID = "0123456789abcdef" * 2
FLAGS = ("visible_artifact",)
REASON = "中央折线两侧的浅绿色叶片延续，附近色调柔和过渡。"


def _raw(identifier=ID, **changes):
    return json.dumps({"id": identifier, "visible_artifact": False, "reason": REASON, **changes},
                      ensure_ascii=False)


@pytest.mark.parametrize("value", (
    _raw(identifier="f" * 32),
    _raw(visible_artifact=0),
    _raw(visible_artifact="false"),
    _raw(reason="无"),
    _raw(reason="Natural transitions and no visible artifact."),
    _raw(unexpected=False),
    "\u0060\u0060\u0060json\n" + _raw() + "\n\u0060\u0060\u0060",
    _raw()[:-1] + ', "visible_artifact": true}',
    _raw() + "\n再补充一句。",
))
def test_qwen_rejects_ambiguous_labels_and_malformed_objects(value):
    with pytest.raises(ValueError):
        qwen.parse_record(value, ID, FLAGS)


def test_qwen_accepts_an_exact_anonymous_record():
    assert qwen.parse_record("\n" + _raw() + "\n", ID, FLAGS) == {
        "id": ID, "visible_artifact": False, "reason": REASON,
    }
    flags = qwen.DOMAINS["caps"][2]
    caps = {"id": ID, **dict.fromkeys(flags, True), "reason": REASON}
    assert qwen.parse_record(json.dumps(caps), ID, flags) == caps


def _packet(tmp_path, monkeypatch, ids):
    public = tmp_path / "public"
    public.mkdir()
    rubric = tmp_path / "rubric.md"
    fence = chr(96) * 3
    rubric_bytes = (f"# Qwen rubric\n\n### System Prompt 全文\n\n{fence}text\n"
                    f"判读当前原像素图。\n{fence}\n\n### User Prompt 模板全文\n\n"
                    f"{fence}text\n仅判读编号 {{image_id}}。\n{fence}\n").encode("utf-8")
    rubric.write_bytes(rubric_bytes)
    monkeypatch.setitem(qwen.DOMAINS, "folds", ("step2-fold-rubric-v1", rubric, FLAGS))
    png = BytesIO()
    Image.new("RGB", (28, 56), "white").save(png, "PNG")
    payload = png.getvalue()
    request = {"schema": "step2-blind-v1", "domain": "folds", "rubric_version": "step2-fold-rubric-v1",
               "rubric_sha256": sha256(rubric_bytes).hexdigest(), "manifest_sha256": "a" * 64,
               "n": len(ids), "images": [
                   {"id": name, "filename": f"section-01/{name}.png",
                    "image_sha256": sha256(payload).hexdigest(), "size_px": [28, 56]} for name in ids]}
    raw = json.dumps(request).encode("utf-8")
    (public / "folds-request.json").write_bytes(raw)
    with ZipFile(public / "step2-blind-folds.zip", "w") as archive:
        archive.writestr("request.json", raw)
        for item in request["images"]:
            archive.writestr(item["filename"], payload)
    return public, request


def test_qwen_resumes_and_retains_raw_failed_attempts(tmp_path, monkeypatch):
    later = "a" * 32
    public, request = _packet(tmp_path, monkeypatch, [ID, later])
    receipts = tmp_path / "reviews"
    received = []

    def infer(image, system, user):
        assert image.size == (28, 56) and system == "判读当前原像素图。"
        identifier = ID if ID in user else later
        received.append(identifier)
        if identifier == ID and len(received) == 1:
            return "非法但原样保留的模型回复", [[1, 4, 2]]
        return _raw(identifier), [[1, 4, 2]]

    first = qwen._domain(public, receipts, "folds", infer, {"model": "fixture"})
    assert first == {"complete": False, "total": 2, "valid": 1, "unresolved": 1}
    assert received == [ID, later]
    assert not (receipts / "qwen-folds.json").exists()

    assert qwen._domain(public, receipts, "folds", infer, {"model": "fixture"}) == first
    assert received == [ID, later]

    second = qwen._domain(public, receipts, "folds", infer, {"model": "fixture"}, retry_failures=True)
    assert received == [ID, later, ID]
    assert second == {"complete": True, "total": 2, "valid": 2, "unresolved": 0}
    receipt = json.loads((receipts / "qwen-folds.json").read_bytes())
    assert receipt == {"reviewer": "qwen", "rubric_version": request["rubric_version"],
                       "manifest_sha256": request["manifest_sha256"],
                       "records": [json.loads(_raw(ID)), json.loads(_raw(later))]}
    failures = json.loads((receipts / "qwen-folds-failures.json").read_bytes())
    assert failures["unresolved"] == 0
    assert failures["failed_attempts"][0]["raw"] == "非法但原样保留的模型回复"

    with pytest.raises(ValueError, match="provenance differs"):
        qwen._domain(public, receipts, "folds", infer, {"model": "changed"})


def test_qwen_public_packet_cannot_redirect_to_another_path(tmp_path, monkeypatch):
    public, request = _packet(tmp_path, monkeypatch, [ID])
    request["images"][0]["filename"] = "../private/mapping.json"
    (public / "folds-request.json").write_text(json.dumps(request), encoding="utf-8")
    with pytest.raises(ValueError, match="frozen request"):
        qwen._packet(public, "folds")
