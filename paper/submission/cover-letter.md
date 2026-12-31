December 30, 2026

Dear Editors of *Computers, Materials & Continua*,

We submit our original research article **“DieLineDiff: Print-Constrained Diffusion for Seam and Bleed Continuity in Foldable Packaging”** for publication in *Computers, Materials & Continua*.

A folding carton is printed flat and used folded. Edges that lie far apart on the printed sheet meet at the seams of the finished box, and image generators leave the artwork broken there. We find a simple reason: while the generator draws one edge, nothing tells it that this edge has a neighbor elsewhere on the sheet. DieLineDiff therefore draws a carton in the order in which it folds. It draws the four side panels as one closed ring, draws the top and the bottom against the finished ring, and leaves the area beyond the cut lines open for the print bleed. It works with a ready-made diffusion model and needs no training.

On 40 test designs, DieLineDiff reduces the break at the seams by 63% and raises the filled share of the bleed from one third to one half, compared with a generator that paints the flat sheet with the same model and the same prompts. One carton takes 55 s on a consumer graphics card. When we take one neighbor away, the seam that depends on it breaks. We hope that this will interest readers who work on artificial intelligence, multimedia, and design and manufacturing.

The manuscript is an original work. It has not been published before, in whole or in part, and it is not being considered for publication elsewhere. All authors have read the final manuscript, have approved its submission to the journal, and accept full responsibility for its delivery and contents. The study involved no human participants or animals. The authors declare no conflicts of interest.

This research was funded by the Shenzhen Polytechnic University Postdoctoral Fund, grant number 6026331014K. We commit to paying the article processing charge (APC).

The data are openly available on Zenodo ([https://doi.org/10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557)). The [source code](https://github.com/ZTL-SZPU/DieLineDiff/tree/dfb9c56ad797296b6c8450854f4d4535002f21ba) and [experiment details](https://github.com/ZTL-SZPU/DieLineDiff/blob/dfb9c56ad797296b6c8450854f4d4535002f21ba/docs/EXPERIMENT_DETAILS.md) are available at [https://github.com/ZTL-SZPU/DieLineDiff](https://github.com/ZTL-SZPU/DieLineDiff).

During the preparation of this work the authors used GPT-6 in order to undertake the translation and polishing of part of the text. After using this tool, the authors have reviewed and edited the content as needed and take full responsibility for the content of the published article.

Thank you for your consideration.

Sincerely,

Zhantu Liang (Corresponding Author)
Institute of Ultrasonic Technology, Shenzhen Polytechnic University, Shenzhen 518055, China
E-mail: liangzhantu@szpu.edu.cn

On behalf of all authors (Tianhua Zhao and Zhantu Liang)
