"""Independent, resumable Qwen review of the two public Step 2 blind packets."""

import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
from time import perf_counter
from zipfile import ZipFile

from PIL import Image


MODEL = "Qwen/Qwen2.5-VL-7B-Instruct"
REVISION = "cc594898137f460bfe9f0759e9844b3ce807cfb5"
GENERATION = {"do_sample": False, "temperature": 0.0, "top_p": 1.0, "max_new_tokens": 256}
DOMAINS = {
    "caps": ("step2-rubric-v1", Path("docs/VISUAL_RUBRIC.md"), ("collage", "ghosting", "mirror_repeat")),
    "folds": ("step2-fold-rubric-v1", Path("docs/STEP2_BLIND_FOLDS.md"), ("visible_artifact",)),
}
REQUEST_SCHEMA = "step2-blind-v1"
HEX_ID = re.compile("[0-9a-f]{32}")
HEX_ID_ECHO = re.compile("[0-9a-f]{33}")
HEX_HASH = re.compile("[0-9a-f]{64}")
HAN = re.compile(r"[\u3400-\u9fff]")
_FENCE = chr(96) * 3
_MARKDOWN_JSON = re.compile(
    rf"{_FENCE}(?:json)?[ \t]*\r?\n(?P<body>.*?)\r?\n{_FENCE}", re.IGNORECASE | re.DOTALL,
)
FORMAT_AUDIT_PROTOCOL = "qwen-json-format-erratum-v1"


def _sha(raw):
    return sha256(raw).hexdigest()


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key {key!r}")
        result[key] = value
    return result


def _invalid_constant(token):
    raise ValueError(f"Invalid JSON constant {token}")


def _json(raw):
    return json.loads(raw, object_pairs_hook=_object, parse_constant=_invalid_constant)


def _repeated_id_echo(echo, identifier):
    if (not isinstance(echo, str) or not isinstance(identifier, str)
            or not HEX_ID_ECHO.fullmatch(echo) or not HEX_ID.fullmatch(identifier)):
        return False
    return any(
        echo[index] == echo[index - 1] and echo[:index] + echo[index + 1:] == identifier
        for index in range(1, len(echo))
    )


def _parsed_record(raw, identifier, flags):
    """Parse the exact anonymous label and record lossless formatting deviations."""
    text = raw.strip(" \t\r\n")
    notes = []
    wrapped = _MARKDOWN_JSON.fullmatch(text)
    if wrapped is not None:
        text = wrapped.group("body")
        notes.append("single_markdown_json_fence")
    record = _json(text)
    if (type(record) is not dict or set(record) != {"id", "reason", *flags}
            or any(type(record[flag]) is not bool for flag in flags)):
        raise ValueError("Invalid label object or Boolean fields")
    if record["id"] != identifier:
        if not _repeated_id_echo(record["id"], identifier):
            raise ValueError("Reply identifier does not match the anonymous request")
        notes.append("id_echo_repeated_hex_digit")
    reason = record["reason"]
    if type(reason) is not str:
        raise ValueError("The label needs one Chinese reason")
    reason = reason.strip()
    if not HAN.search(reason) or "\n" in reason or "\r" in reason:
        raise ValueError("The reason must be one non-empty line with Chinese text")
    if len(reason) < 15:
        notes.append("reason_below_recommended_length")
    elif len(reason) > 55:
        notes.append("reason_above_recommended_length")
    return {"id": identifier, **{flag: record[flag] for flag in flags}, "reason": reason}, notes


def parse_record(raw, identifier, flags):
    """Accept the registered label object, optionally in one Markdown JSON fence."""
    return _parsed_record(raw, identifier, flags)[0]


def _prompt_block(markdown, heading):
    # The cap rubric contains a literal backtick sequence in its output rules.
    fence = chr(96) * 3
    marker = f"### {heading}\n\n{fence}text\n"
    start, found, rest = markdown.partition(marker)
    if not found or not start:
        raise ValueError(f"Missing frozen prompt block {heading}")
    content, end, _ = rest.partition(f"\n{fence}\n")
    if not end or not content:
        raise ValueError(f"Unterminated frozen prompt block {heading}")
    return content


def _packet(public, domain):
    version, rubric_path, flags = DOMAINS[domain]
    request_raw = (public / f"{domain}-request.json").read_bytes()
    request = _json(request_raw)
    rubric = rubric_path.read_bytes()
    if (type(request) is not dict or set(request) != {
            "schema", "domain", "rubric_version", "rubric_sha256", "manifest_sha256", "n", "images"}
            or request["schema"] != REQUEST_SCHEMA or request["domain"] != domain
            or request["rubric_version"] != version or request["rubric_sha256"] != _sha(rubric)
            or not isinstance(request["manifest_sha256"], str) or not HEX_HASH.fullmatch(request["manifest_sha256"])
            or type(request["n"]) is not int or request["n"] < 1
            or type(request["images"]) is not list or len(request["images"]) != request["n"]):
        raise ValueError(f"The public {domain} request differs from the frozen review schema")
    seen = set()
    for item in request["images"]:
        if type(item) is not dict or set(item) != {"id", "filename", "image_sha256", "size_px"}:
            raise ValueError("An anonymous image needs only ID, PNG path, hash and native size")
        identifier, filename, image_hash, dimensions = (item[field] for field in
                                                         ("id", "filename", "image_sha256", "size_px"))
        if (not isinstance(identifier, str) or not HEX_ID.fullmatch(identifier) or identifier in seen
                or not isinstance(filename, str)
                or not re.fullmatch(rf"section-[0-9]{{2}}/{identifier}\.png", filename)
                or not isinstance(image_hash, str) or not HEX_HASH.fullmatch(image_hash)
                or type(dimensions) is not list or len(dimensions) != 2
                or any(type(value) is not int or value < 1 for value in dimensions)):
            raise ValueError("An anonymous image is duplicated or differs from the frozen request")
        seen.add(identifier)
    markdown = rubric.decode("utf-8")
    system = _prompt_block(markdown, "System Prompt 全文")
    user = _prompt_block(markdown, "User Prompt 模板全文")
    if "{image_id}" not in user:
        raise ValueError("The user template needs an anonymous identifier")
    return request, request_raw, flags, system, user


def _image(archive, members, item):
    name = item["filename"]
    if members[name] != 1:
        raise ValueError(f"The public ZIP needs exactly one copy of {item['id']}")
    png = archive.read(name)
    if _sha(png) != item["image_sha256"]:
        raise ValueError(f"The anonymous PNG hash changed for {item['id']}")
    with Image.open(BytesIO(png)) as source:
        if source.format != "PNG" or list(source.size) != item["size_px"]:
            raise ValueError(f"The anonymous original-pixel PNG changed for {item['id']}")
        return source.convert("RGB")


def _atomic(path, value):
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with temp.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def _bind(path, value):
    if path.exists():
        if _json(path.read_bytes()) != value:
            raise ValueError(f"Existing independent review provenance differs at {path.name}")
    else:
        _atomic(path, value)


def _prior(path, item, flags):
    identity = {"id": item["id"], "image_sha256": item["image_sha256"]}
    if not path.exists():
        return {**identity, "attempts": []}
    row = _json(path.read_bytes())
    if (type(row) is not dict or set(row) != {*identity, "attempts"}
            or any(row[key] != value for key, value in identity.items())
            or type(row["attempts"]) is not list or not row["attempts"]):
        raise ValueError(f"Invalid independent review checkpoint for {item['id']}")
    for attempt in row["attempts"]:
        if type(attempt) is not dict or "raw" not in attempt or type(attempt["raw"]) is not str:
            raise ValueError("Checkpoint lacks the actual Qwen response")
        if "reparsed_checkpoint" in attempt and (
                attempt["reparsed_checkpoint"] is not True or not attempt.get("error") or "record" not in attempt):
            raise ValueError("A recovered checkpoint must retain the original parsing error and parsed label")
        if "record" in attempt:
            record, notes = _parsed_record(attempt["raw"], item["id"], flags)
            if record != attempt["record"] or notes != attempt.get("format_notes", []):
                raise ValueError(f"Stored Qwen label or audit differs from original response for {item['id']}")
        elif not attempt.get("error"):
            raise ValueError("A failed Qwen response needs its parsing error")
    return row


def _recover_checkpoint(entry, flags):
    attempts = entry["attempts"]
    if not attempts or "record" in attempts[-1]:
        return False
    last = attempts[-1]
    try:
        record, notes = _parsed_record(last["raw"], entry["id"], flags)
    except ValueError:
        return False
    last.update(record=record, format_notes=notes, reparsed_checkpoint=True)
    return True


def _domain(public, receipts, domain, infer, runtime, *, retry_failures=False):
    request, request_raw, flags, system, user = _packet(public, domain)
    items = receipts / f"qwen-{domain}-items"
    items.mkdir(parents=True, exist_ok=True)
    _bind(receipts / f"qwen-{domain}-inference.json", {
        **runtime, "request_sha256": _sha(request_raw), "manifest_sha256": request["manifest_sha256"],
        "rubric_sha256": request["rubric_sha256"], "system_sha256": _sha(system.encode("utf-8")),
        "user_template_sha256": _sha(user.encode("utf-8")), "n": request["n"], "shots": 0,
    })
    records, errors, format_rows = [], [], []
    with ZipFile(public / f"step2-blind-{domain}.zip") as archive:
        members = Counter(archive.namelist())
        if members["request.json"] != 1 or archive.read("request.json") != request_raw:
            raise ValueError("The public ZIP and adjacent request disagree")
        for index, item in enumerate(request["images"], 1):
            identifier = item["id"]
            path = items / f"{identifier}.json"
            entry = _prior(path, item, flags)
            attempts = entry["attempts"]
            if _recover_checkpoint(entry, flags):
                _atomic(path, entry)
            if not attempts or ("record" not in attempts[-1] and retry_failures):
                started = perf_counter()
                raw, grid = infer(_image(archive, members, item), system, user.replace("{image_id}", identifier))
                attempt = {"raw": raw, "elapsed_seconds": perf_counter() - started, "image_grid_thw": grid}
                try:
                    record, notes = _parsed_record(raw, identifier, flags)
                    attempt["record"] = record
                    if notes:
                        attempt["format_notes"] = notes
                except ValueError as error:
                    attempt["error"] = str(error)
                attempts.append(attempt)
                _atomic(path, entry)
            last = attempts[-1]
            if "record" in last:
                records.append(last["record"])
                if last.get("format_notes") or last.get("reparsed_checkpoint"):
                    format_rows.append({"id": identifier, "format_notes": last.get("format_notes", []),
                                        "reparsed_checkpoint": last.get("reparsed_checkpoint", False),
                                        "original_error": last.get("error")})
            errors.extend({"id": identifier, "image_sha256": item["image_sha256"], "attempt": number,
                           "raw": attempt["raw"], "error": attempt["error"],
                           "elapsed_seconds": attempt["elapsed_seconds"], "image_grid_thw": attempt["image_grid_thw"]}
                          for number, attempt in enumerate(attempts, 1) if "error" in attempt)
            if index % 25 == 0 or index == request["n"]:
                print(f"Qwen {domain}: {index}/{request['n']} processed, {len(records)} valid", flush=True)
    unresolved = request["n"] - len(records)
    counts = Counter(note for row in format_rows for note in row["format_notes"])
    _atomic(receipts / f"qwen-{domain}-parse-audit.json", {
        "protocol": FORMAT_AUDIT_PROTOCOL, "manifest_sha256": request["manifest_sha256"],
        "request_sha256": _sha(request_raw), "total": request["n"], "valid": len(records),
        "unresolved": unresolved, "validated_with_format_notes": len(format_rows),
        "reparsed_checkpoints": sum(row["reparsed_checkpoint"] for row in format_rows),
        "format_note_counts": dict(sorted(counts.items())), "images": format_rows,
    })
    _atomic(receipts / f"qwen-{domain}-failures.json", {"manifest_sha256": request["manifest_sha256"],
             "unresolved": unresolved, "failed_attempts": errors})
    if unresolved == 0:
        _bind(receipts / f"qwen-{domain}.json", {
            "reviewer": "qwen", "rubric_version": request["rubric_version"],
            "manifest_sha256": request["manifest_sha256"], "records": records,
        })
    return {"total": request["n"], "valid": len(records), "unresolved": unresolved, "complete": unresolved == 0}


class _Inference:
    """Load the local pinned weights once and start a fresh chat for each PNG."""

    def __init__(self, cache, device):
        import torch
        import transformers

        self.cache = cache
        self.device = torch.device(device)
        if self.device.type != "cuda" or not torch.cuda.is_available():
            raise ValueError("The registered Qwen review runs on the AutoDL CUDA device")
        self.runtime = {
            "model": MODEL, "revision": REVISION, "settings": GENERATION, "dtype": "bfloat16",
            "attention": "sdpa", "processor": "pinned AutoProcessor, use_fast=True",
            "torch": torch.__version__, "transformers": transformers.__version__,
            "cuda": torch.version.cuda, "gpu": torch.cuda.get_device_name(self.device),
        }
        self.model = self.processor = None

    def _load(self):
        from huggingface_hub import snapshot_download
        import torch
        from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration

        snapshot = Path(snapshot_download(MODEL, revision=REVISION, cache_dir=self.cache, local_files_only=True))
        if snapshot.name != REVISION:
            raise ValueError("Qwen inference requires the exact pinned local snapshot")
        self.processor = AutoProcessor.from_pretrained(snapshot, local_files_only=True, use_fast=True)
        self.model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            snapshot, local_files_only=True, use_safetensors=True, dtype=torch.bfloat16, attn_implementation="sdpa",
        ).to(self.device).eval()

    def __call__(self, image, system, user):
        import torch

        if self.model is None:
            self._load()
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": [{"type": "image"}, {"type": "text", "text": user}]}]
        prompt = self.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        tensors = self.processor(text=[prompt], images=[image], return_tensors="pt")
        grid = tensors["image_grid_thw"].tolist()
        inputs = tensors.to(self.device)
        length = inputs["input_ids"].shape[1]
        with torch.inference_mode():
            output = self.model.generate(**inputs, **GENERATION)
        decoded = self.processor.batch_decode(output[:, length:], skip_special_tokens=True,
                                              clean_up_tokenization_spaces=False)
        if len(decoded) != 1:
            raise RuntimeError("Independent Qwen review needs one response to one anonymous image")
        return decoded[0], grid


def review(blind_dir, model_cache, device, *, kinds=("caps", "folds"), retry_failures=False):
    """Read just the selected public ZIP/request pairs and write independent Qwen receipts."""
    import fcntl

    if not kinds or set(kinds) - DOMAINS.keys() or len(set(kinds)) != len(kinds):
        raise ValueError("Select each registered blind domain at most once")
    directory = Path(blind_dir)
    public = directory / "public"
    receipts = directory / "reviews"
    missing = [kind for kind in kinds if not ((public / f"{kind}-request.json").is_file()
                                             and (public / f"step2-blind-{kind}.zip").is_file())]
    if missing:
        raise FileNotFoundError(f"The selected public review packets are not ready: {missing}")
    receipts.mkdir(parents=True, exist_ok=True)
    with (receipts / ".qwen.lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        inference = _Inference(Path(model_cache), device)
        return {kind: _domain(public, receipts, kind, inference, inference.runtime, retry_failures=retry_failures)
                for kind in kinds}


def run(exp, device, *, kinds=("caps", "folds"), retry_failures=False):
    registered = exp.config["blind"]
    if (registered["model"] != MODEL or registered["revision"] != REVISION
            or any(registered[key] != value for key, value in GENERATION.items())):
        raise ValueError("Qwen runtime differs from the frozen Step 2 registration")
    return review(exp.output / "blind", exp.root / "cache/huggingface/hub", device,
                  kinds=kinds, retry_failures=retry_failures)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blind-dir", required=True, type=Path)
    parser.add_argument("--model-cache", required=True, type=Path)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--domain", action="append", choices=DOMAINS)
    parser.add_argument("--retry-failures", action="store_true")
    args = parser.parse_args(argv)
    result = review(args.blind_dir, args.model_cache, args.device, kinds=tuple(args.domain or DOMAINS),
                    retry_failures=args.retry_failures)
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return 0 if all(value["complete"] for value in result.values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
