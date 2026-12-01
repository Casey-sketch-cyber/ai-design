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
    _raw(identifier=ID[:10] + "b" + ID[11:]),
    _raw(identifier=ID[:10] + "e" + ID[10:]),
    _raw(identifier="A" + ID),
    _raw(identifier=ID[:10] + ID[10] * 2 + ID[10:]),
    _raw(identifier=ID[:10] + ID[10] + ID[11] + ID[10:]),
    _raw(visible_artifact=0),
    _raw(visible_artifact="false"),
    _raw(reason=" "),
    _raw(reason="Natural transitions and no visible artifact."),
    _raw(reason="折线中央\n两侧纹样自然延续"),
    _raw(unexpected=False),
    chr(96) * 3 + "python\n" + _raw() + "\n" + chr(96) * 3,
    "以下是结果\n" + chr(96) * 3 + "json\n" + _raw() + "\n" + chr(96) * 3,
    chr(96) * 3 + "json\n" + _raw() + "\n" + chr(96) * 3 + "\n结果如上。",
    chr(96) * 3 + "json\n" + _raw() + "\n" + chr(96) * 3 + "\n"
    + chr(96) * 3 + "\n" + _raw() + "\n" + chr(96) * 3,
    chr(96) * 3 + "json\n" + _raw(identifier="f" * 32) + "\n" + chr(96) * 3,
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


@pytest.mark.parametrize("index", (0, 10, 31))
def test_qwen_recovers_one_adjacent_repeated_id_digit_only(index):
    echo = ID[:index] + ID[index] + ID[index:]
    for flags in (FLAGS, qwen.DOMAINS["caps"][2]):
        response = {"id": echo, **dict.fromkeys(flags, False), "reason": REASON}
        response[flags[0]] = True
        result, notes = qwen._parsed_record(json.dumps(response), ID, flags)
        assert result == {**response, "id": ID}
        assert notes == ["id_echo_repeated_hex_digit"]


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

def test_qwen_records_length_and_fence_without_changing_valid_labels():
    fence = chr(96) * 3
    short, long = "中心色调自然衔接。", "折" * 56
    for language in ("", "json", "JSON"):
        wrapped = f"  {fence}{language}\r\n{_raw(reason=short, visible_artifact=True)}\r\n{fence}\n"
        result, notes = qwen._parsed_record(wrapped, ID, FLAGS)
        assert result == {"id": ID, "visible_artifact": True, "reason": short}
        assert notes == ["single_markdown_json_fence", "reason_below_recommended_length"]
    result, notes = qwen._parsed_record(_raw(reason=long), ID, FLAGS)
    assert result["reason"] == long
    assert notes == ["reason_above_recommended_length"]


def test_qwen_reparses_original_checkpoint_without_running_inference(tmp_path, monkeypatch):
    repaired_short, repaired_fence, unresolved = ("a" * 32, "b" * 32, "c" * 32)
    repaired_echo = "76543210fedcba98" * 2
    public, request = _packet(tmp_path, monkeypatch, [ID, repaired_short, repaired_fence, repaired_echo, unresolved])
    receipts = tmp_path / "reviews"
    items = receipts / "qwen-folds-items"
    items.mkdir(parents=True)
    fence = chr(96) * 3
    raw_by_id = {
        ID: _raw(),
        repaired_short: _raw(repaired_short, reason="中央颜色平滑过渡。", visible_artifact=True),
        repaired_fence: f"{fence}json\n{_raw(repaired_fence)}\n{fence}",
        repaired_echo: _raw(repaired_echo + repaired_echo[-1], visible_artifact=True),
        unresolved: _raw(unresolved, visible_artifact="false"),
    }
    legacy_errors = {
        repaired_short: "The reason must be a single line of 15 to 55 characters with Chinese text",
        repaired_fence: "Expecting value: line 1 column 1 (char 0)",
        repaired_echo: "Invalid label object, identifier or Boolean fields",
        unresolved: "Invalid label object, identifier or Boolean fields",
    }
    for item in request["images"]:
        identifier = item["id"]
        raw = raw_by_id[identifier]
        attempt = {"raw": raw, "elapsed_seconds": 0.5, "image_grid_thw": [[1, 4, 2]]}
        if identifier == ID:
            attempt["record"] = json.loads(raw)
        else:
            attempt["error"] = legacy_errors[identifier]
        value = {"id": identifier, "image_sha256": item["image_sha256"], "attempts": [attempt]}
        (items / f"{identifier}.json").write_text(json.dumps(value), encoding="utf-8")
    valid_path = items / f"{ID}.json"
    valid_before = valid_path.read_bytes()

    def no_inference(*args, **kwargs):
        pytest.fail("Reparsing a stored reply should not request the model again")

    status = qwen._domain(public, receipts, "folds", no_inference, {"model": "fixture"})
    assert status == {"complete": False, "total": 5, "valid": 4, "unresolved": 1}
    assert valid_path.read_bytes() == valid_before
    assert not (receipts / "qwen-folds.json").exists()
    for identifier in (repaired_short, repaired_fence, repaired_echo):
        entry = json.loads((items / f"{identifier}.json").read_bytes())
        assert set(entry) == {"id", "image_sha256", "attempts"}
        assert len(entry["attempts"]) == 1
        attempt = entry["attempts"][0]
        assert attempt["raw"] == raw_by_id[identifier] and attempt["error"] == legacy_errors[identifier]
        assert attempt["reparsed_checkpoint"] is True and attempt["record"]["id"] == identifier
    remaining = json.loads((items / f"{unresolved}.json").read_bytes())["attempts"][0]
    assert "record" not in remaining and "reparsed_checkpoint" not in remaining
    failures = json.loads((receipts / "qwen-folds-failures.json").read_bytes())
    assert failures["unresolved"] == 1
    assert [n["raw"] for n in failures["failed_attempts"]] == list(raw_by_id.values())[1:]
    inference = receipts / "qwen-folds-inference.json"
    before = inference.read_bytes()
    assert set(json.loads(before)) == {
        "model", "request_sha256", "manifest_sha256", "rubric_sha256",
        "system_sha256", "user_template_sha256", "n", "shots",
    }
    audit_file = receipts / "qwen-folds-parse-audit.json"
    audit = json.loads(audit_file.read_bytes())
    assert audit["format_note_counts"] == {
        "id_echo_repeated_hex_digit": 1, "reason_below_recommended_length": 1, "single_markdown_json_fence": 1,
    }
    assert audit["reparsed_checkpoints"] == audit["validated_with_format_notes"] == 3
    assert [row["id"] for row in audit["images"]] == [repaired_short, repaired_fence, repaired_echo]
    assert all(set(row) == {"id", "format_notes", "reparsed_checkpoint", "original_error"} for row in audit["images"])
    assert qwen._domain(public, receipts, "folds", no_inference, {"model": "fixture"}) == status
    assert json.loads(audit_file.read_bytes()) == audit
    assert inference.read_bytes() == before
