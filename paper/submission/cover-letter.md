# Cover Letter — Symmetry

December 17, 2026

Dear Editors of *Symmetry*,

We submit our original research article **“DieLineDiff: Print-constrained diffusion for seam and bleed continuity in foldable packaging”** for consideration in *Symmetry*.

Carton artwork must align across panels that meet only after folding and extend beyond the cut edges for printing. Planar image generators often break the artwork at these seams. Methods that paint a folded mesh leave little artwork in the print bleed.

The study will interest readers of *Symmetry* because it tests how an asymmetric generation order affects continuity across paired edges. DieLineDiff first generates the four side panels as a continuous ring. It then holds the ring fixed while completing the top and bottom panels to match the adjacent edges. The method requires no additional training.

Across 40 held-out agricultural packaging briefs, DieLineDiff reduced the seam discontinuity ratio from 4.93 to 1.84 and increased bleed fill from 33.1% to 52.0% compared with a planar baseline given identical prompts. Generation took 54.7 seconds per carton on a single consumer GPU. The one-sided crease texture index did not meet the prespecified non-inferiority criterion. See Table S4 and Figure S3.

The supporting files include the briefs, measurements and statistical results. The full benchmark, image archive and reproduction code will be publicly available through Zenodo (reserved DOI [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557)) upon publication. The [source code](https://github.com/Casey-sketch-cyber/ai-design/tree/a62274c45e1225a3b532b4e77222d70b0aafb9ff) is already available on GitHub.

We confirm that neither the manuscript nor any parts of its content are currently under consideration for publication with or published in another journal. All authors have approved the manuscript and agree with its submission to *Symmetry*.

We received no specific funding for this work and declare no competing interests. Because this computational study involves no human participants or animal subjects, institutional ethics approval is not applicable.

Thank you for your consideration.

Sincerely,

Zhantu Liang (Corresponding Author)
Shenzhen Institutes of Advanced Technology, Chinese Academy of Sciences, Shenzhen 518055, China
Institute of Ultrasonic Technology, Shenzhen Polytechnic University, Shenzhen 518055, China
E-mail: liangzhantu@szpu.edu.cn

On behalf of all authors (Tianhua Zhao and Zhantu Liang)
