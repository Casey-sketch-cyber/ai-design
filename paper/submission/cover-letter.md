# Cover Letter — Electronics

December 21, 2026

Dear Editors of *Electronics*,

We submit our original research article **“DieLineDiff: Print-constrained diffusion for seam and bleed continuity in foldable packaging”** for consideration in *Electronics*.

Two edges that lie far apart on a printed sheet can meet when the carton is folded. A planar image generator may miss that connection. A 3D texturing model sees the seam but typically leaves the print bleed beyond the cut edges unfilled.

For *Electronics* readers working on computer vision and industrial applications of AI, DieLineDiff shows how to encode both constraints in a pretrained diffusion model without retraining it. Circular padding joins the four side panels into a ring. The model uses that ring as a fixed boundary when completing the top and bottom panels, while open buffers let the artwork extend beyond the cut edges.

Across 40 held-out packaging briefs, DieLineDiff reduced the seam discontinuity ratio from 4.93 to 1.84 and increased bleed fill from 33.1% to 52.0% compared with a planar baseline given identical prompts. Generation took 54.7 seconds per carton on a single consumer GPU. The data, images and code are available on [Zenodo](https://zenodo.org/records/25077557) (DOI [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557)).

We previously submitted this manuscript to *Symmetry*, which declined it before external peer review.

We confirm that neither the manuscript nor any parts of its content are currently under consideration for publication with or published in another journal. All authors have approved the manuscript and agree with its submission to *Electronics*.

The Shenzhen Polytechnic University Postdoctoral Fund (grant 6026331014K) funds both the research and the article processing charge. We declare no competing interests.

During the preparation of this work the authors used GPT-6 in order to undertake the translation and polishing of part of the text. After using this tool, the authors have reviewed and edited the content as needed and take full responsibility for the content of the published article.

Thank you for your consideration.

Sincerely,

Zhantu Liang (Corresponding Author)
Shenzhen Institutes of Advanced Technology, Chinese Academy of Sciences, Shenzhen 518055, China
Institute of Ultrasonic Technology, Shenzhen Polytechnic University, Shenzhen 518055, China
E-mail: liangzhantu@szpu.edu.cn

On behalf of all authors (Tianhua Zhao and Zhantu Liang)
