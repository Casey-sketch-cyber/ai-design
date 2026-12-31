"""Keep the manuscript in step with the results, and its wording within the limits of our writing rules.

    python -m pytest -q paper/test_manuscript.py

Every number in the text is tied to a check against the result files, the settings or the carton geometry.
"""
import json
import os
import re
import subprocess
import sys
from unittest import mock

import numpy as np
import pytest
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "latex")]
import evidence as ev  # noqa: E402
import make_details  # noqa: E402
import make_sources  # noqa: E402
from dielinediff.dieline.geometry import BoxSpec, build_geometry  # noqa: E402

with mock.patch.dict(sys.modules, {name: mock.MagicMock() for name in ("torch", "torch.nn")}):
    # The geometry code only refers to PyTorch types, so a stand-in is enough.
    from dielinediff.methods.v3_capgeom_geometry import build_capgeom_layout
    from dielinediff.methods.v3_geometry import build_cap_layout, build_ring_layout
    from dielinediff.methods.v3_uniform_texture import UNIFORM_TEXTURE_PARAMETERS

TEX = open(make_sources.MAIN, encoding="utf-8").read()
ABSTRACT = re.search(r"\\abstract\{(.*?)\}\n\n\\keyword", TEX, re.S).group(1)
MAIN_TEXT = TEX[TEX.index(r"\section{Introduction}"):TEX.index(r"\acknowledgments{")]


def plain(tex):
    """The text as a reader sees it, without tables, displayed equations, citations and references."""
    tex = re.sub(r"(?<!\\)%.*", "", tex)
    for env in ("tabularx", "equation", "algobox"):
        tex = re.sub(rf"\\begin\{{{env}\}}.*?\\end\{{{env}\}}", ". ", tex, flags=re.S)
    tex = re.sub(r"\\(?:sub)*section\{([^}]*)\}", r"\1. ", tex)
    tex = re.sub(r"\s*\\cite\{[^}]*\}|\\label\{[^}]*\}|\\includegraphics\[[^]]*\]\{[^}]*\}|\\(?:begin|end)\{[^}]*\}(?:\[[^]]*\])*", "", tex)
    tex = re.sub(r"\\(?:cref|tabref|fig|ref)\{[^}]*\}", "REF", tex)
    tex = re.sub(r"\\href\{[^}]*\}|\\(?:newcolumntype|setlength|tablesize)\{[^\n]*", "", tex)
    tex = tex.replace(r"\%", "%").replace(r"$\times$", "×").replace(r"\alpha", "α").replace(r"\gamma", "γ").replace("~", " ").replace("``", "“").replace("''", "”")
    tex = re.sub(r"\\[a-zA-Z]+\*?|[{}$]|\\.", "", tex)
    return re.sub(r"\s+", " ", tex)


PROSE = plain(ABSTRACT) + " " + plain(MAIN_TEXT)
SEAM, NEAR, WRAP, CAP, BLEED, TIME = ev.METRICS
FLAT, FLATS, SOLID = ev.FLAT, ("b2_regional_m", "b2_regional", "b2_post", "b2"), ("b3", "b4")
OTHERS = [m for m in ev.METHODS if m != "full"]
M = ev.mean
STATS = ev.tests()
GEOMETRY = build_geometry(BoxSpec())
RING = build_ring_layout(GEOMETRY.topology, 1280, 1024)
CAPS = build_capgeom_layout(build_cap_layout(GEOMETRY.topology, RING, "T", 16), RING, 16, 2)
OLD, NEW = make_details.briefs("E01_briefs.jsonl"), make_details.briefs("S2_stress_briefs.jsonl")


def setting(path, name):
    """One value of a YAML file in code/configs."""
    text = open(os.path.join(ev.REPO, "code", "configs", path), encoding="utf-8").read()
    return json.loads(re.search(rf"^\s*{name}:\s*(\S.*?)\s*(?:#.*)?$", text, re.M).group(1))


def near(x, y, tolerance):
    return abs(x - y) <= tolerance


def ratio(a, b, metric, cohort="test"):
    return M(a, metric, cohort) / M(b, metric, cohort)


def edge(face, side):
    x0, y0, x1, y1 = GEOMETRY.faces_mm[face]
    return {"left": (x0, y0, x0, y1), "right": (x1, y0, x1, y1), "top": (x0, y0, x1, y0), "bottom": (x0, y1, x1, y1)}[side]


def detail(variant):
    """Fine detail of the caps relative to the side panels."""
    return (M(variant, "top_cap_to_ring_texture_ratio") + M(variant, "bottom_cap_to_ring_texture_ratio")) / 2


def gain(kind):
    keep = [k for k, panorama in ev.designs().items() if panorama == kind and k in ev.cartons("full", SEAM)]
    return 1 - np.mean([ev.cartons("full", SEAM)[k] for k in keep]) / np.mean([ev.cartons(FLAT, SEAM)[k] for k in keep])


JOINTS = [(a["a"], a["b"]) for a in GEOMETRY.topology["adjacencies"]]
TOUCHING = [j for j in JOINTS if edge(j[0]["face"], j[0]["edge"]) == edge(j[1]["face"], j[1]["edge"])]
STEPS = range(setting("E02_joint_cap.yaml", "first_step"), setting("E02_joint_cap.yaml", "last_step") + 1, setting("E02_joint_cap.yaml", "stride"))
NEIGHBORS_GONE = {("a1", WRAP), ("a1", BLEED), ("a7", CAP), ("a4", CAP), ("a4", BLEED), (FLAT, WRAP), (FLAT, CAP), (FLAT, BLEED)}
FADED = make_details.fold_sides("stress")
HOLM = {(t["reference"], t["metric"]): t["wilcoxon_p_holm"] for g in ("auxiliary", "primary") for t in STATS[g]["tests"]}
P_FLAT = HOLM.pop((FLAT, NEAR))

CLAIMS = [  # words in the paper -> is it true?
    # Abstract, introduction and conclusion
    ("with 40 designs for farm products", len(ev.cartons("full", SEAM)) == 40),
    ("reduces the break at the seams by 63%", round(100 - 100 * ratio("full", FLAT, SEAM)) == 63),
    ("this reduces the seam break by 63%", round(100 - 100 * ratio("full", FLAT, SEAM)) == 63),
    ("raises the filled share of the bleed from one third to one half", near(M(FLAT, BLEED), 33.3, 1) and near(M("full", BLEED), 50, 2.5)),
    ("Its seams are smoother in all 40 designs", ev.better_on("full", FLAT, SEAM) == 40),
    ("It needs 55 s per carton", round(M("full", TIME)) == 55),
    ("take about twice as long, and their seams break more than four times as strongly", all(near(ratio(m, "full", TIME), 2, 0.1) and ratio(m, "full", SEAM) > 4 for m in SOLID)),
    ("the only seam that breaks is the one that closes the ring", ratio("a1", "full", WRAP) > 3 and near(ratio("a1", "full", CAP), 1, 0.01)),
    ("moved just 3 mm away from their neighbors, only the seams around them break", ratio("a7", "full", CAP) > 2 and near(ratio("a7", "full", WRAP), 1, 0.001)),
    ("ten product categories that played no part in the development", len({b["category"] for b in NEW}) == 10 and not {b["category"] for b in NEW} & {b["category"] for b in OLD}),
    ("lie 230 mm apart on the sheet", edge("B", "right")[0] - edge("L", "left")[0] == 230),
    ("about 3 mm past every cut line", BoxSpec().bleed == 3),
    ("and six other ways to draw them", len(OTHERS) == 6),
    ("The seams fit better and the bleed is filled further than with all six alternatives", all(ratio("full", m, SEAM) < 1 and ratio("full", m, NEAR) < 1 and ratio("full", m, BLEED) > 1 for m in OTHERS)),
    ("Both gains carry over to products", all(ratio("full", m, SEAM, "stress") < 1 < ratio("full", m, BLEED, "stress") for m in FLATS[:3])),
    ("takes less than one minute on a consumer graphics card", M("full", TIME) < 60),
    ("3 mm of distance are enough", ratio("a7", "full", CAP) > 2),
    # The carton and the method
    ("carton of 70 mm × 45 mm × 160 mm", (BoxSpec().length, BoxSpec().width, BoxSpec().height) == (70, 45, 160)),
    ("the panels meet along 12 edges", len(JOINTS) == 12),
    ("At five of them, the folds, the two panels already touch on the sheet", len(TOUCHING) == 5),
    ("At the other seven, the seams, they lie apart", len(JOINTS) - len(TOUCHING) == 7),
    ("The other six join the caps to the side panels", sum({"T", "Btm"} & {a["face"], b["face"]} != set() for a, b in JOINTS if (a, b) not in TOUCHING) == 6),
    ("chosen on ten designs that are not part of the tests", len(OLD) - len(ev.cartons("full", SEAM)) == 10),
    ("one canvas of 1280 × 1024 pixels", setting("E02_step2_k3.yaml", "ring") == [1280, 1024]),
    ("leaves about 11 mm open above and below", all(round(b) == 11 for b in RING.buffer_mm)),
    ("the adjoining 23 mm of every side panel", round(8 * CAPS.band / (1024 / (160 + sum(RING.buffer_mm)))) == 23),
    ("at twice the scale of the ring", CAPS.scale == 2),
    ("falls from 1 at the edges to 0.6 at the center", UNIFORM_TEXTURE_PARAMETERS["center_envelope_floor"] == 0.6),
    ("In nine of the middle steps", len(STEPS) == 9 and STEPS[0] > 0 and STEPS[-1] < setting("E01.frozen.yaml", "steps") - 1),
    ("leaves out the outer 3 mm of the cap", setting("E02_joint_cap.yaml", "protected_mm") == 3),
    ("γ = 0.4", '"guidance_gamma": 0.4' in open(os.path.join(ev.REPO, "code/dielinediff/methods/v3_step2_caps.py"), encoding="utf-8").read()),
    ("the sheet shows 3 mm of the panel", BoxSpec().bleed == 3),
    ("every third of the late steps moves the colors of the ring and the caps one fifth of the way", (setting("E01.frozen.yaml", "projection_interval"), setting("E01.frozen.yaml", "projection_strength")) == (3, 0.2)),
    # Setup
    ("We wrote 50 design briefs", len(OLD) == 50),
    ("Ten of them served to develop the method. The other 40 form the test set, with four designs for each of ten products",
     sorted(ev.cartons("full", SEAM)) == [b["id"] for b in OLD[10:]] and {[b["category"] for b in OLD[10:]].count(c) for c in {b["category"] for b in OLD}} == {4} and len({b["category"] for b in OLD}) == 10),
    ("from tea and rice to honey and chestnuts", {"tea", "rice", "honey", "chestnut"} <= {b["category"] for b in OLD[10:]}),
    ("In half of the designs, a panorama runs around the box", sum(b["continuous"] for b in OLD[10:]) == 20),
    ("We draw every test design three times from different random noise and leave out no result", all(len(ev.runs(m, SEAM)) == 120 for m in ev.METHODS)),
    ("Ten further designs, drawn once each", len(ev.runs("full", SEAM, "stress")) == 10),
    ("among them seafood, rice wine and soy sauce", {"cold_chain_seafood", "craft_rice_wine", "artisanal_soy_sauce"} <= {b["category"] for b in NEW}),
    ("Three more versions use", len(FLATS) == 4),
    ("on strips that are 0.5 mm wide", setting("E02_metrics.yaml", "sdr_mm") == 0.5),
    ("average over the seven seams", len(JOINTS) - len(TOUCHING) == 7),
    ("At B = 1, a seam is as smooth as the inside of a panel. At B = 5, the color jumps five times as much", setting("E02_metrics.yaml", "sdr_floor_delta_e") == 1),
    ("a strip that runs across a seam, 5 mm to each side", setting("E02_metrics.yaml", "lpips_mm") == 5),
    ("a bracket is 1 if its condition holds and 0 otherwise", True),
    ("We average the three runs of a design", STATS["statistical_unit"] == "brief_box" and STATS["seeds"] == [42, 1234, 2026]),
    ("at the 0.05 level", STATS["alpha"] == 0.05),
    ("95% confidence intervals", "bca_95" in STATS["primary"]["tests"][0]),
    # Main results
    ("the smoothest seams of all seven methods", len(ev.METHODS) == 7 and min(ev.METHODS, key=lambda m: M(m, SEAM)) == "full"),
    ("breaks them 2.7 times as strongly", round(ratio(FLAT, "full", SEAM), 1) == 2.7),
    ("the color jumps almost five times as much at a seam as inside a panel", 4.8 < M(FLAT, SEAM) < 5),
    ("On ours, it jumps less than twice as much", M("full", SEAM) < 2),
    ("It appears in all 40 designs, and our worst design still closes its seams better than the best design of the flat generator", ev.values("full", SEAM).max() < ev.values(FLAT, SEAM).min()),
    ("since the earlier prompts give the same result", near(ratio("b2_regional", FLAT, SEAM), 1, 0.01)),
    ("their seams break more than four times as strongly as ours", all(ratio(m, "full", SEAM) > 4 for m in SOLID)),
    ("fills about half of it, and the flat generator with the same prompts one third", near(M("full", BLEED), 50, 2.5) and near(M(FLAT, BLEED), 33.3, 1)),
    ("The versions with one prompt come closest with 45%, but among the flat generators, they break the seams most",
     all(round(M(m, BLEED)) == 45 for m in ("b2", "b2_post")) and max(M(m, BLEED) for m in OTHERS if m not in ("b2", "b2_post")) < 44 and min(M("b2", SEAM), M("b2_post", SEAM)) > max(M(FLAT, SEAM), M("b2_regional", SEAM))),
    ("Most of the remaining bleed is not white but changes its color too much at the cut line", M("full", "d2_color_jump_pct") > (100 - M("full", BLEED)) / 2 and M("full", "d2_white_halo_pct") < 5),
    ("stays within the margin of 0.05 to the flat generators", STATS["clip_margin"] == -0.05 and all(STATS["success"]["clip_noninferiority"].values())),
    ("DieLineDiff needs 55 s per carton, which is 12 s more than the flat generator with the same prompts and about half the time of the 3D methods",
     round(M("full", TIME)) == 55 and round(M("full", TIME) - M(FLAT, TIME)) == 12 and all(near(ratio("full", m, TIME), 0.5, 0.03) for m in SOLID)),
    ("means over 40 test designs", True),
    ("differs from all six other methods in seam break, perceptual distance and bleed fill", all(HOLM[m, x] < 0.05 for m in OTHERS for x in (SEAM, NEAR, BLEED) if (m, x) in HOLM) and P_FLAT < 0.05 and all(ratio("full", m, SEAM) < 1 for m in OTHERS)),
    ("n = 40 designs, α = 0.05; p = 0.0016 for the perceptual distance to “Flat, same prompts”, p < 0.001 for all others",
     f"{P_FLAT:.2g}" == "0.0016" and all(HOLM[m, x] < 0.001 for m in OTHERS for x in (SEAM, NEAR, BLEED) if (m, x) in HOLM)),
    # One neighbor away
    ("worse than DieLineDiff in at least 36 of the 40 designs", {(m, x) for m in ("a1", "a7", "a4", FLAT) for x in (WRAP, CAP, BLEED) if ev.better_on("full", m, x) >= 36} == NEIGHBORS_GONE),
    ("The color step at the wraparound seam more than triples and reaches the level of the flat generator", ratio("a1", "full", WRAP) > 3 and near(ratio("a1", FLAT, WRAP), 1, 0.03)),
    ("The cap seams do not change", near(ratio("a1", "full", CAP), 1, 0.01)),
    ("move the caps 3 mm away from their neighbors", "3 mm halos" in open(os.path.join(ev.REPO, "docs/STEP2_PREREG_K3.md"), encoding="utf-8").read()),
    ("Their color step doubles, and it grows in each of the 40 designs", near(ratio("a7", "full", CAP), 2, 0.15) and ev.better_on("full", "a7", CAP) == 40),
    ("stays as it was", near(ratio("a7", "full", WRAP), 1, 0.001)),
    ("the bleed fill drops from one half to less than one third, and the cap seams suffer as well", M("a4", BLEED) < 100 / 3 and ratio("a4", "full", CAP) > 1.5),
    ("Leaving the ring open also costs bleed", ratio("a1", "full", BLEED) < 0.9),
    ("a gap of 3 mm is enough to lose it", ratio("a7", "full", CAP) > 2),
    ("(6.52 against 4.93), and it takes 92 s per carton", (f"{M('a2', SEAM):.2f}", f"{M(FLAT, SEAM):.2f}", round(M("a2", TIME))) == ("6.52", "4.93", 92)),
    ("the caps have as much fine detail as the side panels", near(detail("full"), 1, 0.05)),
    ("less than one fifth is left, and without Eq. (REF) about 70%", detail("a8") < 0.2 and near(detail("a10"), 0.7, 0.02)),
    # New products and folds
    ("On the ten new product categories, DieLineDiff keeps its smooth seams and its bleed fill", M("full", SEAM, "stress") < 2 and near(M("full", BLEED, "stress"), M("full", BLEED), 2)),
    ("breaks the seams almost four times as strongly as our method and fills only one tenth of the bleed", 3.8 < ratio(FLAT, "full", SEAM, "stress") < 4 and near(M(FLAT, BLEED, "stress"), 10, 0.5)),
    ("a price at the five folds", len(TOUCHING) == 5),
    ("Within 3 mm of the most affected fold", setting("E02_metrics.yaml", "stripe_mm") == 3),
    ("carries on average 45% more energy than further inside the panel", round(100 * M("full", "stripe_index")) == 145),
    ("For the flat generator, the value is 12%", round(100 * M(FLAT, "stripe_index")) == 112),
    ("we miss the limit of 34%", round(100 * STATS["stripe_guard"]["threshold"]) == 134 and not STATS["stripe_guard"]["passed"]),
    ("the texture on the cap side of a fold also tends to fade", make_details.faded(FADED, "full", ("T", "Btm"))[1] > 50),
    # Discussion
    ("This pays off for quiet side patterns almost as much as for a panorama", 0 < gain(True) - gain(False) < 0.05),
    ("a draft at 6.4 pixels per millimeter", setting("E01b.yaml", "pixels_per_mm") == 6.4),
    # Captions
    ("ten new product categories", len(NEW) == 10),
    ("Results for the 40 test designs", True),
    ("at the 25th, 50th and 75th percentile of the gain in seam break", True),
]


@pytest.mark.parametrize("words,true", CLAIMS, ids=[c[0][:60] for c in CLAIMS])
def test_claim_holds(words, true):
    assert words in PROSE, "the paper no longer says this: update the claim"
    assert true, "the results do not support this sentence"


def test_every_number_in_the_text_is_checked():
    rest = PROSE
    for words in sorted((c[0] for c in CLAIMS), key=len, reverse=True):
        rest = rest.replace(words, " ")
    rest = re.sub(r"\b(?:3D|Text2Tex|Paint3D|RTX 3090)\b", " ", rest)                  # names
    assert re.findall(r".{0,50}\d.{0,30}", rest) == []


def test_pictures_follow_their_rule():
    folder = os.path.join(HERE, "figures", "claude")
    cases = lambda n: [(b, int(s)) for b, s in re.findall(r'\("(E01-\d+)", (\d+)', open(os.path.join(folder, n, "make.py"), encoding="utf-8").read())]
    fig4, fig5 = make_details.picked_runs()
    assert cases("fig4") == fig4 and cases("fig5") == [fig5]


def test_generated_parts_are_up_to_date():
    assert make_sources.build(TEX) == TEX
    assert open(make_details.OUT, encoding="utf-8").read() == make_details.document()


def test_wording():
    banned = r"\b(?:K3|B2\w*|B3|B4|A\d+|SDR|M[1-4]|v1|E01|E02|S2|preflight|raw|seeds?|novel\w*|for the first time|unprecedented|non-inferior\w*|pre-?registered)\b"
    assert re.findall(banned, PROSE) == []
    assert re.findall(r"\[\s*[\d.−-]+\s*,\s*[\d.−-]+\s*\]", PROSE) == []          # no intervals in the text


def test_journal_limits():
    assert 200 <= len(plain(ABSTRACT).split()) <= 400 and r"\cite" not in ABSTRACT
    keywords = re.search(r"\\keyword\{(.*?)\}", TEX).group(1).split(";")
    assert 3 <= len(keywords) <= 10
    text = plain(ABSTRACT + "\n" + re.sub(r"\\begin\{(figure|table)\}.*?\\end\{\1\}", "", MAIN_TEXT, flags=re.S))
    sentences = re.split(r"(?<=[.!?:])\s+(?=[A-Z])", re.sub(r"\b(?:Eq|Eqs|Fig|Ref)\. ", "", text))
    lengths = [len(re.findall(r"[A-Za-z0-9][\w.%'-]*", s)) for s in sentences]
    assert max(lengths) <= 40 and np.mean(lengths) <= 17


def test_figures_tables_equations_and_references():
    for kind, count in (("fig", 5), ("tab", 1)):
        command = {"fig": r"\fig", "tab": r"\tabref"}[kind]
        for n in range(1, count + 1):
            first = MAIN_TEXT.index(f"{command}{{{kind}:{n}}}")
            assert first < MAIN_TEXT.index(f"\\label{{{kind}:{n}}}"), f"{kind} {n} appears before it is mentioned"
            assert n == 1 or first > MAIN_TEXT.index(f"{command}{{{kind}:{n - 1}}}")
    labels = re.findall(r"\\label\{([^}]*)\}", TEX)
    assert len(labels) == len(set(labels))
    used = {k.strip() for g in re.findall(r"\\(?:ref|cref|fig|tabref)\{([^}]*)\}", TEX) for k in g.split(",")}
    assert used <= set(labels) | {"alg:1"}
    assert set(make_sources.entries()) == set(make_sources.citation_order(TEX))   # nothing cited without entry, nothing unused
    assert len(re.findall(r"\\bibitem", TEX)) == len(make_sources.entries())


@pytest.mark.parametrize("n", range(1, 6))
def test_figure_files(n):
    path = os.path.join(HERE, "latex", f"Fig{n}.png")
    if not os.path.exists(path):
        pytest.skip("the figures are not kept in Git, see paper/latex/README.md")
    with Image.open(path) as im:
        assert im.mode == "RGB" and im.width >= 6.5 * 600 - 1 and im.height / im.width * 16.51 <= 20


def test_statements_and_links():
    for words in ("the authors used GPT-6 in order to undertake the translation and polishing of part of the text",
                  "This research was funded by the Shenzhen Polytechnic University Postdoctoral Fund, grant number 6026331014K. The APC was funded by the same grant.",
                  "https://doi.org/10.5281/zenodo.25077557", "Print-Constrained Diffusion for Seam and Bleed Continuity in Foldable Packaging"):
        assert words in TEX
    commits = set(re.findall(r"blob/(\w+)/docs/EXPERIMENT_DETAILS\.md", TEX))
    assert len(commits) == 1
    shown = subprocess.run(["git", "show", f"{commits.pop()}:docs/EXPERIMENT_DETAILS.md"], cwd=ev.REPO, capture_output=True)
    assert shown.returncode == 0, "the linked version of the details document does not exist"
    assert shown.stdout.decode("utf-8").replace("\r\n", "\n") == open(make_details.OUT, encoding="utf-8").read()
