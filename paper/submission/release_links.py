"""Check the independent DieLineDiff release and the actual links in the CMC submission files."""
from collections import Counter
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPOSITORY = "https://github.com/ZTL-SZPU/DieLineDiff"
COMMIT = "dfb9c56ad797296b6c8450854f4d4535002f21ba"
DETAILS_FILE = "docs/EXPERIMENT_DETAILS.md"
DETAILS_SHA256 = "7e1d4bee0374b4ef1657ec6a4d9f58baa7b27c11235cd17c6cff0ad67632a2ff"
SOURCE = f"{REPOSITORY}/tree/{COMMIT}"
DETAILS = f"{REPOSITORY}/blob/{COMMIT}/{DETAILS_FILE}"
DATA = "https://doi.org/10.5281/zenodo.25077557"


def check_sources():
    """Check offline, or compare to the published revision in a separate checkout when supplied."""
    if not re.fullmatch("[0-9a-f]{40}", COMMIT):
        raise ValueError("Set the full DieLineDiff release commit.")
    text = (ROOT / DETAILS_FILE).read_text(encoding="utf-8")
    if sha256(text.encode()).hexdigest() != DETAILS_SHA256:
        raise ValueError("The experiment details have changed. Update the public release and the link pin.")
    checkout = os.environ.get("DIELINEDIFF_RELEASE_REPO")
    if checkout:
        frozen = subprocess.check_output(["git", "-C", checkout, "show", f"{COMMIT}:{DETAILS_FILE}"])
        if frozen.decode().replace("\r\n", "\n") != text:
            raise ValueError("The public experiment details differ from the local copy.")
        subprocess.run(["git", "-C", checkout, "cat-file", "-e",
                        f"{COMMIT}:code/dielinediff/e02_step2_k3_generation.py"], check=True)
    main = (ROOT / "paper/latex/main.tex").read_text(encoding="utf-8")
    letter = (HERE / "cover-letter.md").read_text(encoding="utf-8")
    actual = re.findall(r"\\(?:url|href)\{(https://github\.com/[^}]+)\}", main)
    if Counter(actual) != Counter([DETAILS, SOURCE, DETAILS, REPOSITORY]):
        raise ValueError("The manuscript must cite the release, its experiment details twice and the repository.")
    if Counter(re.findall(r"\]\((https?://[^)]+)\)", letter)) != Counter([DATA, SOURCE, DETAILS, REPOSITORY]):
        raise ValueError("The cover letter must link to the data, release, experiment details and repository.")
    for filename in ("README.md", "CHECKLIST.md"):
        info = (HERE / filename).read_text(encoding="utf-8")
        links = re.findall(r"https://github\.com/[^\s)]+", info)
        if Counter(links) != Counter([REPOSITORY, SOURCE, DETAILS]) or DATA not in info:
            raise ValueError(f"Check the release and data links in {filename}.")
    if any("Casey-sketch-cyber/ai-design" in s or "PINNEDCOMMIT" in s for s in (main, letter)):
        raise ValueError("A source file contains a stale or placeholder link.")


def check_letter(path):
    """Check linked runs, not just the displayed text or unreferenced relationships."""
    with ZipFile(path) as z:
        document = ElementTree.fromstring(z.read("word/document.xml"))
        relationships = ElementTree.fromstring(z.read("word/_rels/document.xml.rels"))
    urls = {rel.attrib["Id"]: rel.attrib["Target"] for rel in relationships
            if rel.get("Type", "").endswith("/hyperlink") and rel.get("TargetMode") == "External"}
    rid = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    runs = [("".join(link.itertext()), urls[link.get(rid)]) for link in document.findall(".//{*}hyperlink")
            if link.get(rid)]
    expected = [(DATA, DATA), ("source code", SOURCE), ("experiment details", DETAILS), (REPOSITORY, REPOSITORY)]
    if runs != expected or set(urls.values()) != {target for _, target in expected}:
        raise ValueError(f"Unexpected Word hyperlinks in {path}.")


if __name__ == "__main__":
    check_sources()
    check_letter(HERE / "cover-letter.docx")
    print(f"Verified CMC sources and Word links for {SOURCE}")
