"""Assemble only the English files for Electronics, keeping the private proof outside."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
STEM = "DieLineDiff-Electronics"
SUPPLEMENTS = ["Text_S1.docx", *(f"Table_S{i}.xlsx" for i in range(1, 5)),
               "Figure_S1.tif", "Figure_S2.pdf", "Figure_S3.tif", "Data_S1.zip"]


def package(compiled, supplements, output):
    sources = {STEM + ext: compiled / (STEM + ext) for ext in [".pdf", "-LaTeX.zip"]}
    sources["Cover-Letter.docx"] = HERE / "cover-letter.docx"
    sources.update({"Supplementary-Materials/" + name: supplements / name for name in SUPPLEMENTS})
    for name, path in sources.items():
        if path.stat().st_size == 0:
            raise ValueError(f"Empty file: {name}")
        if path.suffix in (".docx", ".xlsx", ".zip"):
            with ZipFile(path) as z:
                if z.testzip() is not None:
                    raise ValueError(f"Corrupt file: {name}")
                if name == STEM + "-LaTeX.zip":
                    if z.read("main.tex") != (HERE.parent / "latex/main.tex").read_bytes():
                        raise ValueError("The manuscript ZIP needs rebuilding.")
                    for i in range(1, 6):
                        z.getinfo(f"Fig{i}.png")
    if sum(p.stat().st_size for p in sources.values()) > 120_000_000:
        raise ValueError("The submission exceeds 120 MB.")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as td:
        temp = Path(td) / (STEM + ".zip")
        with ZipFile(temp, "w", compression=ZIP_DEFLATED) as z:
            for name, path in sources.items():
                z.write(path, name)
        with ZipFile(temp) as z:
            if z.namelist() != list(sources) or any(z.read(k) != v.read_bytes() for k, v in sources.items()):
                raise ValueError("Submission contents failed verification.")
        temp.replace(output / temp.name)
    proof = compiled / (STEM + "-ZH.pdf")
    if proof.is_file() and proof.resolve() != (output / proof.name).resolve():
        shutil.copyfile(proof, output / proof.name)
    print(f"Verified {len(sources)} submission files in {output / temp.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiled", type=Path, default=HERE.parent / "latex/output")
    parser.add_argument("--supplements", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    package(args.compiled, args.supplements, args.output)
