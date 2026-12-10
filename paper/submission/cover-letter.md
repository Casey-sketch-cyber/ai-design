# Cover Letter — PLOS ONE

[AUTHOR: Date]

Dear Editors of *PLOS ONE*,

We are pleased to submit our original research article, **"DieLineDiff: Print-Constrained Diffusion for Foldable Packaging and Two-Sided Crease Evaluation,"** for consideration in *PLOS ONE*.

Foldable paperboard cartons are printed as flat two-dimensional die-lines whose panels must align continuously after three-dimensional folding while extending cleanly into exterior print-bleed margins. General planar diffusion models break artwork along non-adjacent folded seams and truncate bleed borders, whereas multi-view three-dimensional mesh texturing pipelines roughly double single-GPU runtime and suffer heavy near-crease texture fading without flat bleed support. We introduce DieLineDiff, a training-free pipeline built on frozen Stable Diffusion XL that pairs horizontal circular padding in a cylindrical side-ring pass with sequential read-only cap outpainting, harmonic-plus-high-pass initialization, a margin-sparsity gate, isotropic cap texture uplift, and late-step CMYK lookup-table projection.

Evaluated objectively across 40 held-out rural agricultural briefs on one consumer GPU (54.7 s per box), DieLineDiff statistically outperforms all six planar and multi-view baselines on the primary seam and bleed metrics (seven-seam color-step ratio 1.84; dual-criterion bleed fill 52.0%), while 13 controlled ablations isolate active drivers from neutral or counterproductive hooks. Equally important, we report transparently that DieLineDiff fails non-inferiority on a one-sided crease strip index (1.455 vs. threshold 1.343). Descriptive two-sided crease measurements clarify why: the one-sided index flags mild near-crease density concentration (most often on one side fold) while overlooking heavy near-crease fading in baselines. Among the seven compared methods, DieLineDiff records the lowest near-crease blur rate (9.3%) and smallest mean two-sided log-energy deviation (0.362), showing why unfolded packaging benchmarks should pair one-sided indices with two-sided symmetry metrics.

This study fits *PLOS ONE*'s mandate for methodologically sound, transparently reported, and reproducible research—reporting both statistically supported gains and candid limitations with complete public artifacts. All minimal underlying data, briefs, code, statistical logs, and raw/preflight image archives will be publicly available without restriction upon publication via Zenodo (DOI: [AUTHOR: DOI]) and GitHub ([AUTHOR: GitHub release URL]), alongside Supporting Information tables and minimal datasets (`S1_Table.xlsx`–`S4_Table.xlsx`, `S1_Data.zip`).

We confirm that this manuscript is original, unpublished, and not under consideration elsewhere, and that both authors approve its submission to *PLOS ONE*. The author(s) received no specific funding for this work, and the authors have declared that no competing interests exist. Because this computational study involves no human participants or animal subjects, institutional ethics approval is not applicable. AI coding and writing assistance is disclosed in the Acknowledgments and S1 Text per *PLOS ONE* policy.

Thank you for your consideration.

Sincerely,

Zhantu Liang (Corresponding Author)
Shenzhen Institutes of Advanced Technology, Chinese Academy of Sciences, Shenzhen 518055, China
Institute of Ultrasonic Technology, Shenzhen Polytechnic University, Shenzhen 518055, China
E-mail: [AUTHOR: e-mail]

On behalf of all authors (Tianhua Zhao and Zhantu Liang)
