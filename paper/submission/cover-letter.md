# Cover Letter — PLOS ONE

December 10, 2026

Dear Editors of *PLOS ONE*,

We are pleased to submit our original research article, **"DieLineDiff: Print-constrained diffusion for seam and bleed continuity in foldable packaging,"** for consideration in *PLOS ONE*.

Foldable paperboard cartons are printed as flat two-dimensional die-lines whose panels must align continuously after three-dimensional folding while extending cleanly into exterior print-bleed margins. General planar diffusion models break artwork along non-adjacent folded seams and truncate bleed borders, whereas multi-view three-dimensional mesh texturing pipelines roughly double single-GPU runtime and exhibit heavy near-crease texture fading without flat bleed support. We introduce DieLineDiff, a training-free pipeline built on frozen Stable Diffusion XL that pairs horizontal circular padding in a cylindrical side-ring pass with sequential read-only cap outpainting, harmonic-plus-high-pass initialization, a margin-sparsity gate, isotropic cap texture uplift, and late-step CMYK lookup-table projection.

Evaluated objectively across 40 held-out rural agricultural briefs on one consumer GPU (54.7 s per box), DieLineDiff statistically outperforms all six planar and multi-view baselines on all primary seam and bleed metrics (seven-seam color-step ratio 1.84; dual-criterion bleed fill 52.0%), while 13 controlled ablations isolate active architectural drivers from neutral or counterproductive additions. We also note transparently that DieLineDiff does not meet the non-inferiority margin on a one-sided crease strip index (1.455 vs. 1.343) due to mild near-crease texture concentration on one side fold, with supplementary two-sided diagnostics provided in S4 Table and S3 Fig.

This study aligns with *PLOS ONE*'s emphasis on methodologically sound, transparently reported, and reproducible research. All minimal underlying data, packaging briefs, source code, statistical logs, and raw/preflight image archives will be publicly available without restriction upon publication via Zenodo (reserved DOI: [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557)) and the [archived GitHub source](https://github.com/Casey-sketch-cyber/ai-design/tree/a62274c45e1225a3b532b4e77222d70b0aafb9ff), alongside Supporting Information workbooks and datasets (`S1_Table.xlsx`–`S4_Table.xlsx`, `S1_Data.zip`).

We confirm that this manuscript is original, unpublished, and not under consideration elsewhere, and that both authors approve its submission to *PLOS ONE*. The author(s) received no specific funding for this work, and the authors have declared that no competing interests exist. Because this computational study involves no human participants or animal subjects, institutional ethics approval is not applicable. AI coding and writing assistance is disclosed in the Acknowledgments and S1 Text per *PLOS ONE* policy.

Thank you for your consideration.

Sincerely,

Zhantu Liang (Corresponding Author)
Shenzhen Institutes of Advanced Technology, Chinese Academy of Sciences, Shenzhen 518055, China
Institute of Ultrasonic Technology, Shenzhen Polytechnic University, Shenzhen 518055, China
E-mail: liangzhantu@szpu.edu.cn

On behalf of all authors (Tianhua Zhao and Zhantu Liang)
