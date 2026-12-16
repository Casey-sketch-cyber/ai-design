"""Verify the frozen Task 58 archive, then upload and re-read a private Zenodo draft.

Requires Python 3.9+ and requests. See docs/DATA_RELEASE_PLAN.md for invocation.
"""
import argparse
import csv
import hashlib
import re
from html import unescape
import os
import sys
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

import requests


ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / "docs/zenodo-task58-volumes.csv"
REPO = "https://github.com/Casey-sketch-cyber/ai-design"
TITLE = ("DieLineDiff: Benchmark Data and Reproduction Code for Print-Constrained "
         "Diffusion for Seam and Bleed Continuity in Foldable Packaging")
DESCRIPTION = (
    "<p>This dataset accompanies the DieLineDiff study of print-constrained multi-face "
    "diffusion for foldable packaging design. It contains 60 structured packaging briefs, "
    "pinned evaluation settings, per-box and per-seed metrics, and raw and preflight atlases "
    "for the benchmark and a post-hoc v1 sensitivity sweep on eight held-out test briefs. "
    "The 5,100 atlas PNGs are split by cohort and method. A pinned source snapshot, "
    "model checksum pointers, a file index, and SHA-256 manifests accompany the image volumes.</p>"
    "<p>Author-created data, briefs and images are licensed under CC BY 4.0. "
    "Author-written code is licensed under MIT. Third-party models, software and "
    "dependencies retain their respective licenses.</p>"
)
META = {
    "title": TITLE, "upload_type": "dataset", "version": "1.0.0", "description": DESCRIPTION,
    "creators": [
        {"name": "Zhao, Tianhua", "affiliation": "College of Arts and Media, Shenyang Institute of Technology"},
        {"name": "Liang, Zhantu", "affiliation": "Shenzhen Institutes of Advanced Technology, Chinese Academy of Sciences; Institute of Ultrasonic Technology, Shenzhen Polytechnic University"},
    ],
    "keywords": ["foldable packaging", "print constraints", "diffusion models", "benchmark", "dieline"],
    "access_right": "open", "license": "cc-by-4.0", "prereserve_doi": True,
    "related_identifiers": [{"relation": "references", "identifier": REPO + suffix} for suffix in (
        "/tree/a62274c45e1225a3b532b4e77222d70b0aafb9ff", "/releases/tag/paper-supplement-v1",
        "/releases/tag/paper-figures-claude-v2", "/releases/tag/paper-figures-v4",
        "/releases/tag/paper-figures-v2", "/releases/tag/paper-figures-v3",
    )],
}
FIELDS = ("file", "size_bytes", "sha256", "md5", "zenodo_md5", "download_sha256", "status")
BLOCK = 8 * 1024 * 1024


def digests(blocks):
    sha, md5, size = hashlib.sha256(), hashlib.md5(usedforsecurity=False), 0
    for block in blocks:
        sha.update(block)
        md5.update(block)
        size += len(block)
    return size, sha.hexdigest(), md5.hexdigest()


def preflight(directory):
    with INVENTORY.open(encoding="utf-8-sig", newline="") as handle:
        inventory = list(csv.DictReader(handle))
    names = {row["file"] for row in inventory}
    entries = {p.name for p in directory.iterdir()}
    if len(inventory) != 30 or len(names) != 30 or entries != names:
        raise ValueError("Expected exactly the 30 frozen entries in the staging directory.")
    sums = {}
    for line in (directory / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, name = line.split(maxsplit=1)
        name = name.lstrip("*")
        if name in sums:
            raise ValueError("Duplicate checksum entry")
        sums[name] = digest
    if set(sums) != names - {"SHA256SUMS.txt"}:
        raise ValueError("The internal manifest must cover all 29 other entries.")
    rows = []
    for row in inventory:
        name = row["file"]
        with (directory / name).open("rb") as source:
            size, sha, md5 = digests(iter(lambda: source.read(BLOCK), b""))
        if size != int(row["size_bytes"]) or sha != row["sha256"] or sha != sums.get(name, sha):
            raise ValueError(f"Frozen archive mismatch: {name}")
        rows.append(dict(file=name, size_bytes=size, sha256=sha, md5=md5,
                         zenodo_md5="", download_sha256="", status="local-only"))
    return rows


def write_receipt(path, rows):
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def validate_draft(draft):
    meta = draft["metadata"]
    if draft.get("submitted") is not False:
        raise ValueError("Expected an unsubmitted draft.")
    for key in ("title", "version", "upload_type", "access_right"):
        if meta.get(key) != META[key]:
            raise ValueError(f"Draft metadata mismatch: {key}")
    affiliations = [(c.get("name"), c.get("affiliation")) for c in meta.get("creators", [])]
    if affiliations != [(c["name"], c["affiliation"]) for c in META["creators"]]:
        raise ValueError("Draft metadata mismatch: creators or affiliations")
    if meta.get("grants") or sorted(meta.get("keywords", [])) != sorted(META["keywords"]):
        raise ValueError("Draft metadata mismatch: grants or keywords")
    license_id = meta.get("license")
    if isinstance(license_id, dict):
        license_id = license_id.get("id")
    if license_id not in ("cc-by-4.0", "cc-by"):
        raise ValueError("Draft metadata mismatch: license")
    def plain(html):
        return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())
    if plain(meta.get("description", "")) != plain(META["description"]):
        raise ValueError("Draft metadata mismatch: description or mixed-license scope")
    def related(metadata):
        return {(r["relation"], r["identifier"]) for r in metadata.get("related_identifiers", [])}
    if not related(META).issubset(related(meta)):
        raise ValueError("Draft metadata mismatch: related records")
    reserved = meta.get("prereserve_doi")
    if not isinstance(reserved, dict) or not re.fullmatch(r"10\.\d{4,9}/zenodo\.\d+", reserved.get("doi", "")):
        raise ValueError("No reserved Zenodo DOI returned.")
    return reserved["doi"]


class BearerAuth(requests.auth.AuthBase):
    def __init__(self, token):
        self.token = token

    def __call__(self, request):
        request.headers["Authorization"] = "Bearer " + self.token
        return request


class DraftAPI:
    def __init__(self, sandbox, token):
        self.host = "sandbox.zenodo.org" if sandbox else "zenodo.org"
        self.root = f"https://{self.host}/api/deposit/depositions"
        self.session = requests.Session()
        self.session.auth = BearerAuth(token)
        self.session.headers["User-Agent"] = f"DieLineDiff-archive/1.0 (+{REPO})"

    def check_url(self, url):
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.netloc != self.host or not parsed.path.startswith("/api/")
                or parsed.query or parsed.fragment):
            raise ValueError("Unexpected API destination")
        return parsed

    def request(self, method, url, **kwargs):
        for _ in range(6):
            parsed = self.check_url(url)
            response = self.session.request(method, url, allow_redirects=False, timeout=(30, 600), **kwargs)
            if method != "GET" or not response.is_redirect:
                break
            url = urljoin(url, response.headers["Location"])
            response.close()
        else:
            raise ValueError("Too many redirects on draft readback.")
        if not 200 <= response.status_code < 300:
            response.close()
            raise ValueError(f"Zenodo returned HTTP {response.status_code} during {method} {parsed.path}.")
        return response

    def open_draft(self, draft_id, state_path):
        # A lost POST response must never lead to a second create during a retry.
        stored = state_path.read_text(encoding="ascii").strip() if state_path.exists() else ""
        if stored.isdigit():
            if draft_id is not None and draft_id != int(stored):
                raise ValueError("Selected draft differs from the saved local draft ID.")
            draft_id = int(stored)
        if draft_id is None:
            # Recover even if a successful create response was lost. Check exact title & version.
            hits = []
            page = 1
            while True:
                with self.request("GET", self.root, params={"q": f'title:"{TITLE}"', "page": page, "size": 100}) as res:
                    records = res.json()
                hits.extend(r for r in records if r.get("metadata", {}).get("title") == TITLE
                            and r["metadata"].get("version") == META["version"])
                if len(records) < 100:
                    break
                page += 1
            if len(hits) > 1:
                raise ValueError("Multiple matching records. Select the intended draft using --draft-id.")
            if hits:
                draft_id = int(hits[0]["id"])
            else:
                if state_path.exists():
                    raise ValueError("A previous create may have succeeded. Confirm its ID and use --draft-id.")
                with state_path.open("x", encoding="ascii") as handle:
                    handle.write("creating")
                with self.request("POST", self.root, json={"metadata": META}) as res:
                    draft_id = int(res.json()["id"])
        if draft_id <= 0:
            raise ValueError("Invalid draft ID")
        url = f"{self.root}/{draft_id}"
        with self.request("GET", url) as res:
            draft = res.json()
        doi = validate_draft(draft)
        state_path.write_text(str(draft_id), encoding="ascii")
        print(f"Draft {draft_id}; reserved DOI {doi}", flush=True)
        return url, draft["links"]["bucket"], doi

    def files(self, draft_url):
        with self.request("GET", draft_url + "/files") as res:
            entries = res.json()
        result = {entry["filename"]: entry for entry in entries}
        if len(result) != len(entries):
            raise ValueError("Duplicate remote filenames")
        return result


def transfer(api, directory, rows, receipt, draft_id):
    state_path = receipt.with_name(receipt.name + "." + api.host + ".draft-id")
    draft_url, bucket, doi = api.open_draft(draft_id, state_path)
    files = api.files(draft_url)
    expected = {row["file"] for row in rows}
    if files.keys() - expected:
        raise ValueError("Draft contains files outside the frozen manifest.")
    for row in rows:
        name = row["file"]
        file_url = bucket.rstrip("/") + "/" + quote(name, safe="")
        if name not in files:
            with (directory / name).open("rb") as data, api.request("PUT", file_url, data=data) as res:
                md5 = res.json()["checksum"]
        else:
            md5 = files[name]["checksum"]
        md5 = md5.removeprefix("md5:").lower()
        if md5 != row["md5"]:
            raise ValueError(f"Zenodo MD5 mismatch: {name}")
        with api.request("GET", file_url, stream=True) as download:
            size, sha, remote_md5 = digests(download.iter_content(BLOCK))
        if (size, sha, remote_md5) != (row["size_bytes"], row["sha256"], md5):
            raise ValueError(f"Downloaded bytes do not match: {name}")
        row.update(zenodo_md5=md5, download_sha256=sha, status="verified-draft")
        write_receipt(receipt, rows)
        print(f"Verified {name}", flush=True)
    final = api.files(draft_url)
    if set(final) != expected or any(final[r["file"]]["checksum"].removeprefix("md5:").lower() != r["md5"] for r in rows):
        raise ValueError("Final draft inventory differs from the receipts.")
    with api.request("GET", draft_url) as res:
        if validate_draft(res.json()) != doi:
            raise ValueError("Final reserved DOI differs from the original draft.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Task 58 staging directory")
    parser.add_argument("--receipt", type=Path, required=True, help="CSV outside the staging directory")
    parser.add_argument("--sandbox", action="store_true")
    parser.add_argument("--check-only", action="store_true", help="Offline inventory and hash verification")
    parser.add_argument("--draft-id", type=int, help="Resume this specific existing draft")
    args = parser.parse_args()
    env = "ZENODO_SANDBOX_TOKEN" if args.sandbox else "ZENODO_TOKEN"
    credential = os.environ.get(env) if not args.check_only else None
    if not args.check_only and not credential:
        parser.exit(2, f"Missing environment variable {env}. No Zenodo request was sent.\n")
    directory, receipt = args.directory.resolve(), args.receipt.resolve()
    if directory == receipt or directory in receipt.parents:
        parser.error("--receipt must be outside the staging directory")
    rows = preflight(directory)
    if args.check_only:
        write_receipt(receipt, rows)
        print(f"Verified {len(rows)} local files ({sum(r['size_bytes'] for r in rows)} bytes).")
        return
    api = DraftAPI(args.sandbox, credential)
    try:
        transfer(api, directory, rows, receipt, args.draft_id)
    finally:
        api.session.close()


if __name__ == "__main__":
    try:
        main()
    except requests.RequestException as exc:
        sys.exit(f"Network operation failed ({type(exc).__name__}). Re-run to resume the draft.")
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(str(exc))
