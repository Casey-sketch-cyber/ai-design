# DieLineDiff: Print-constrained diffusion for seam and bleed continuity in foldable packaging

Short title: DieLineDiff: Seam and bleed continuity in foldable packaging

Tianhua Zhao^1^, Zhantu Liang^2,3,\*^

^1^ College of Arts and Media, Shenyang Institute of Technology, Fushun 113122, China

^2^ Shenzhen Institutes of Advanced Technology, Chinese Academy of Sciences, Shenzhen 518055, China

^3^ Institute of Ultrasonic Technology, Shenzhen Polytechnic University, Shenzhen 518055, China

\* Corresponding author. E-mail: liangzhantu@szpu.edu.cn

## Abstract

Folding cartons are printed as flat die-lines: six panels whose artwork must continue across the seams formed after folding and extend into a 3 mm print bleed. Planar diffusion models treat the die-line as an ordinary image, so the artwork breaks at seams whose two sides lie apart on the flat sheet and stops short of the bleed. Multi-view 3D texturing respects 3D adjacency but leaves most of the flat bleed unfilled and takes about twice as long. We present DieLineDiff, a training-free method built on frozen Stable Diffusion XL that generates artwork directly in die-line coordinates while following the folding topology. It first generates the four side panels as one continuous ring with circular padding and open bleed buffers. It then inpaints the top and bottom panels against the frozen ring, using a texture-preserving initialization and guidance, and pulls colors toward the printable CMYK gamut. On 40 held-out agricultural packaging briefs, DieLineDiff lowers the seam discontinuity ratio over the seven non-native seams from 4.93 to 1.84 against a planar baseline given identical prompts and raises print-bleed fill from 33.1% to 52.0%. It outperforms six planar and multi-view baselines on all primary seam and bleed metrics and generates a box in 55 s on one consumer GPU. Thirteen single-factor ablations show that circular padding, frozen-ring cap generation and open bleed buffers account for most of these gains.

## 1. Introduction

Folding cartons such as reverse-tuck-end (RTE) boxes are the standard primary packaging for retail food, including rural agricultural products, and their graphics strongly shape how buyers recognize and choose a product [@silayoi2007importance; @rundh2009packaging]. Generative artificial intelligence (AI) is increasingly used to draft such packaging [@gao2025tea; @liu2026biscuit; @zhao2026kumis]. Printing, however, needs more than an attractive mockup. The press prints a flat die-line: six panels laid out on one sheet, a 3 mm print bleed beyond the cut lines, a white glue flap, plain tuck and dust flaps, and colors inside the cyan–magenta–yellow–key (CMYK) gamut of offset printing. Once the sheet is folded, panels that lie far apart on it meet along seams, and the artwork must continue across them.

Current generators fail at exactly these points (**Fig 1**). Text-to-image diffusion models such as Stable Diffusion XL (SDXL) [@rombach2022ldm; @podell2024sdxl] treat the die-line as a flat image. They keep neighboring panels consistent, but a seam whose two sides lie apart on the sheet is never seen as one edge, so the artwork breaks there. This affects the wraparound seam that closes the four-panel sleeve and the six seams around the top and bottom caps. The bleed is also cut off at the panel border. Multi-region and panoramic samplers [@bartal2023multidiffusion; @kalischek2025cubediff] provide continuity only on flat or periodic canvases. Multi-view 3D texturing [@zeng2024paint3d; @liu2024syncmvd] respects 3D adjacency but produces no flat bleed, blurs the texture next to the creases and takes about twice as long per box. The root cause is the same in each case: the coordinates in which the image is generated do not follow the folding topology of the carton.

We present **DieLineDiff**, a training-free method on frozen SDXL that generates the die-line in print coordinates while following the folding topology (**Fig 2**). Our key idea is to generate the carton in the order in which its panels connect. Stage 1 generates the four side panels as one ring and replaces the zero padding of every convolution with horizontal circular padding, so the wraparound seam is generated like any interior region. The ring canvas extends past the cut lines, so the artwork continues into the bleed. Stage 2 keeps the ring fixed and inpaints each cap directly against strips copied from it, so every cap seam is conditioned on the panel it must match. A harmonic-plus-high-pass initialization and a texture guidance term keep the caps as detailed as the sides, and a late projection pulls colors into the printable gamut.

**Fig 1.** **Die-line topology and the failures DieLineDiff addresses.** Left: reverse-tuck-end die-line with the seven non-native seams (orange), the five native folds (dashed) and the 3 mm print bleed (light blue). Center: folded rendering of a DieLineDiff output for held-out brief `E01-012` (seed 42). Right: crops of the `L–B` wraparound seam (left column) and the bleed edge (right column) from the same brief for the prompt-matched planar baseline `B2-regional-M` (top), the 3D texturing method `Paint3D` (middle) and DieLineDiff (bottom); ticks and crosses mark whether the seam and bleed are continuous.

On 40 held-out agricultural packaging briefs, DieLineDiff lowers the seam discontinuity ratio over the seven non-native seams from 4.93 to 1.84 against a planar baseline given identical prompts, and raises print-bleed fill from 33.1% to 52.0%, in 54.7 s per box on one consumer graphics processing unit (GPU). Our contributions are:

1. **DieLineDiff**, a training-free generation method that aligns a frozen diffusion model with carton folding topology through circular ring padding and frozen-ring cap inpainting (Section 3).
2. **A physical prepress benchmark** of 60 structured packaging briefs with metrics for seam continuity, bleed fill and crease fidelity on a 4 px/mm grid, released with code and generated outputs (Section 4.1).
3. **A component analysis** with 13 single-factor ablations, which shows that circular padding, frozen-ring cap generation and open bleed buffers drive the gains, while StyleAligned and SEGA guidance do not help (Section 4.3).

## 2. Related work

### 2.1 Generative design for packaging and graphics

Recent studies apply text-to-image models to packaging ideation for regional products such as tea [@gao2025tea], biscuits [@liu2026biscuit], clay-sculpture crafts [@song2025stingray] and kumis [@zhao2026kumis], and model how packaging graphics draw consumer attention [@wu2025fuzzy]. Graphic-design systems generate poster layouts [@hsu2023posterlayout], render multilingual text in images [@tuo2024anytext; @tuo2024anytext2; @gao2025postermaker] and produce transparent layers [@zhang2024layerdiffusion]. These systems build on latent diffusion [@rombach2022ldm; @podell2024sdxl] and structural conditioning such as ControlNet [@zhang2023controlnet], and all of them output a single flat image or a perspective mockup. A two-level assessment of AI-generated urban designs found that outputs that look right often break the underlying spatial rules [@jung2026twolevel], and packaging shows the same gap between a convincing mockup and a printable die-line. DieLineDiff instead generates the print die-line itself and makes folding topology and bleed part of the generation problem.

### 2.2 Region-controlled and seamless diffusion

Multi-region samplers place several prompts on one canvas. MultiDiffusion fuses overlapping denoising paths [@bartal2023multidiffusion], Mixture of Diffusers blends regional diffusion processes [@jimenez2023mixture], and DenseDiffusion modulates attention by region [@kim2023densediffusion]. They control what appears where on a flat image, but averaging overlapping windows blurs the transition zones, and nothing tells them which edges of a flat sheet meet after folding. Panoramic and tileable generation addresses wraparound continuity directly, for 360° panoramas [@feng2023diffusion360; @zhang2024taming360; @frolov2025spotdiffusion], cube-map panoramas [@kalischek2025cubediff] and seamless tiles [@madar2025tiled], whose tileability can be measured with TexTile [@rodriguezpardo2024textile]. These methods assume a homogeneous scene or a periodic texture. A carton instead combines a four-panel sleeve with two orthogonal caps, each with its own content, plus an exterior bleed. DieLineDiff applies circular continuity only to the sleeve and generates the caps by conditioned inpainting against it.

### 2.3 Inpainting and training-free guidance

Diffusion inpainting fills a masked region so that it agrees with its surroundings, either by resampling the known region during denoising [@lugmayr2022repaint] or by blending in latent space [@avrahami2023blended]. SDEdit starts denoising from a noised guide image and so trades faithfulness to the guide against realism [@meng2022sdedit]. Classical image blending provides the tools we use to build such a guide: Poisson editing for smooth fills [@perez2003poisson] and multiresolution splines for fine detail [@burt1983spline]. Training-free guidance can also steer generation at inference time, for example by sharing attention across images [@hertz2024stylealigned] or by semantic guidance directions [@brack2023sega]. Our cap stage combines these ideas: a harmonic-plus-high-pass guide image initializes SDEdit inpainting, and a guidance term on texture statistics keeps each cap as detailed as the ring. We test StyleAligned and SEGA as candidate additions in our ablations.

### 2.4 Text-guided 3D texturing and evaluation

Mesh texturing methods paint a 3D surface from rendered views. TEXTure and Text2Tex inpaint the texture view by view [@richardson2023texture; @chen2023text2tex], TexFusion aggregates views during denoising [@cao2023texfusion], Paint3D generates lighting-less texture maps [@zeng2024paint3d], and SyncMVD, TexPainter and MVPaint enforce consistency across views during generation [@liu2024syncmvd; @zhang2024texpainter; @cheng2025mvpaint]. On a carton mesh these methods respect 3D adjacency by construction, but they texture only the folded surface and have no flat bleed region. Common image metrics such as LPIPS, CLIPScore, HPS v2 and ImageReward [@zhang2018lpips; @hessel2021clipscore; @wu2023hpsv2; @xu2023imagereward] and design-auditing tools [@wu2026designcritic] do not measure whether a folded seam lines up or whether the artwork continues into the bleed. We therefore also define physical prepress metrics (Section 4.1.3).

## 3. Method

### 3.1 Problem formulation

**Die-line and folding topology.** We use a standard RTE carton of 70 × 45 × 160 mm made of 0.45 mm board (**S1 Fig**). Its die-line contains six printable panels $\mathcal{P} = \{L, F, R, B, T, Btm\}$ (left, front, right, back, top and bottom), a 12 mm glue flap, 12 mm tuck flaps, 20 mm dust flaps and a 3.0 mm outer bleed. When the carton is folded, the panels meet along a set $\mathcal{E}$ of 12 edges. Five of them are *native folds*, $\mathcal{N} = \{F{-}L,\ F{-}R,\ B{-}R,\ F{-}T,\ B{-}Btm\}$, whose two panels already share a border on the flat sheet. The other seven are *non-native seams*, $\mathcal{S} = \mathcal{E} \setminus \mathcal{N}$: the wraparound seam $L{-}B$ that closes the sleeve, and six seams that join $T$ to $L$, $R$ and $B$ and join $Btm$ to $L$, $R$ and $F$.

**Task.** Given a structured brief with prompts for each face and a primary color, we generate a die-line image $x$ in which every edge is continuous after folding. For an edge $e \in \mathcal{E}$ between panels $p$ and $q$, let $x_p^{e}$ and $x_q^{e}$ be the strips of $x$ along $e$ on each panel, and let $\pi_e$ be the rotation and translation on the sheet that places $x_q^{e}$ next to $x_p^{e}$ as in the folded box. We require

$$x_p^{e} \approx \pi_e\!\left(x_q^{e}\right) \quad \text{for all } e \in \mathcal{E}. \qquad (1)$$

For a native fold, $\pi_e$ is the identity and Eq (1) reduces to ordinary image smoothness, which any image generator provides. For a non-native seam, the two strips are far apart on the sheet, so a generator that works in sheet coordinates has no signal that they must match. In addition, the artwork must continue from each panel into the bleed, the glue flap must stay white, the tuck and dust flaps must stay plain, and all colors must be printable.

### 3.2 Overview

DieLineDiff solves this task in two stages with frozen SDXL weights and no training (**Fig 2**). Stage 1 generates the four side panels as one ring, which makes the wraparound seam an interior region of the canvas (Section 3.3). Stage 2 keeps the ring fixed and inpaints the two caps one at a time against strips copied from the ring, which conditions each cap seam on the panel it must match (Section 3.4). A late color projection and a shared prepress step make the output printable (Section 3.5).

**Fig 2.** **Overview of DieLineDiff.** All models are frozen (snowflake icons). A structured brief provides per-face prompts for `F`, `L/R` and `B`. Stage 1 generates the four side panels as one ring with horizontal circular padding (blue arrow), per-face regional cross-attention and open bleed buffers (light blue). Stage 2 keeps the ring fixed (padlock icons) and inpaints each cap at 2× resolution directly against strips copied from the ring, using harmonic-plus-high-pass initialization, the margin-sparsity gate and cap texture uplift; the dashed rectangle marks the 3.0 mm band beside the creases that the uplift leaves unchanged. The results are assembled into the flat die-line, with late CMYK projection during denoising and a shared prepress step (`preflight`) at export.

### 3.3 Side-ring generation with circular padding

A standard convolution pads the left and right borders of its input with zeros. A planar model therefore treats the left border of panel $L$ and the right border of panel $B$ as unrelated image edges, although they meet at the wraparound seam. We place $L$, $F$, $R$ and $B$ side by side on one canvas of 1280 × 1024 px (160 × 128 latent cells), with open buffers of 10–12 mm above and below the panels for the bleed (**S1 Fig**). During Stage 1, every convolution of the frozen UNet and variational autoencoder (VAE) that pads horizontally uses circular padding instead. For an input feature map $X$ of width $W$ with horizontal padding $(p_l, p_r)$, the padded map is

$$X'_{:,:,j} = X_{:,:,\,(j - p_l) \bmod W}, \qquad j = 0, \dots, W + p_l + p_r - 1, \qquad (2)$$

so the left margin repeats the rightmost columns and the right margin repeats the leftmost ones. The top and bottom keep zero padding. In the downsampling layers, which append one zero column before a strided convolution, that column is replaced by the first column of the input. VAE tiling is switched off so that the whole ring is encoded and decoded as one image.

Each face receives its own prompt through regional cross-attention. For a latent position $u$ in face $f(u)$, the attention output is

$$\mathrm{CA}(u) = \mathrm{softmax}\!\left(\frac{Q_u K_{f(u)}^{\top}}{\sqrt{d_k}}\right) V_{f(u)}, \qquad (3)$$

where $Q_u$ is the query at $u$, $K_f$ and $V_f$ are the key and value projections of the prompt for face $f$, and $d_k$ is the key dimension. The front prompt of the brief drives $F$, its side prompt drives $L$ and $R$, and $B$ receives the side prompt with a request for a calm background that leaves room for product information.

With circular padding, every layer sees $L$ and $B$ as neighbors, so the wraparound seam is generated like any interior region and no parameters are added. Because the buffers above and below the panels remain open rather than clamped to white, patterns continue past the cut lines into the bleed.

### 3.4 Cap generation against the frozen ring

#### 3.4.1 Frozen-ring cap canvas

Each cap must continue the artwork of the four side panels it touches. Generating the caps together with the ring by window averaging blurs the seams and costs time, whereas leaving an unconditioned gap around each cap lets the cap drift away from its neighbors. DieLineDiff therefore freezes the Stage 1 ring, as both image and latent, and generates each cap ($T$ and $Btm$) on its own canvas of 1408 × 1152 px at twice the Stage 1 resolution (**S1 Fig**). On this canvas the cap core directly abuts four 16-latent strips copied and rotated from the frozen ring, with no gap. When the flat sheet is assembled, the 3.0 mm bleed beyond each non-native cap edge is cropped at native resolution from the side panel that meets this edge in the folded box. Each cap seam is thus conditioned on the exact pixels it must match, and the ring is never overwritten.

#### 3.4.2 Texture initialization and margin-sparsity gate

Inpainting from random noise, or from a smooth color fill alone, tends to leave the cap interior plainer than the sides. We therefore build a guide image $P$ for the cap core $\Omega$ from the four frozen strips $S_e$, where $e$ indexes the four cap edges. First, a harmonic fill $H$ carries the colors of the strips smoothly across the core [@perez2003poisson]:

$$\nabla^2 H = 0 \ \text{in } \Omega, \qquad H = S \ \text{on } \partial\Omega. \qquad (4)$$

Second, we keep only the fine detail of each strip [@burt1983spline],

$$D_e = S_e - G_\sigma * S_e, \qquad (5)$$

where $G_\sigma$ is a Gaussian kernel with $\sigma = 28$ px at the 2× scale. Each detail layer is extended into the core by reflection; beyond 16 px from the edge, its sampling position also shifts gradually along the edge so that the interior does not mirror the border. The four extended layers $\tilde{D}_e$ are blended with weights that decay with the distance $d_e$ (in pixels) from edge $e$:

$$D = \frac{\sum_e w_e \tilde{D}_e}{\sqrt{\sum_e w_e^2}}, \qquad w_e = \frac{1}{d_e + 1}. \qquad (6)$$

Normalizing by $\sqrt{\sum_e w_e^2}$ keeps the detail as strong as in the strips. Beyond 16 px from the edges, the low-frequency part of $D$ is removed and $D$ is clipped to the largest magnitude among the $\tilde{D}_e$, so that it adds only fine detail. The guide image is

$$P = \operatorname{clip}\!\left(H + A \odot D,\ 0,\ 1\right), \qquad (7)$$

where the cosine-squared envelope $A$ falls from 1.0 at the cap edges to 0.6 at the center. $P$ initializes the frozen 9-channel SDXL inpainting model through SDEdit at strength 0.85 [@meng2022sdedit].

Some designs, however, leave a deliberately plain margin, and forcing texture into such a cap creates spurious patches. A margin-sparsity gate detects these designs before denoising. We measure texture as the mean squared difference between neighboring pixels,

$$\mathcal{T}(\Omega') = \frac{1}{3\lvert \Omega' \rvert} \sum_{u \in \Omega'} \left\lVert x_{u+\delta} - x_u \right\rVert_2^2, \qquad (8)$$

where $x_u$ is the RGB color at pixel $u$ scaled to [0, 1], and $\delta$ is a one-pixel step parallel to the nearest panel edge (horizontal inside the side panels). The gate compares the ring bands within 5 mm of the cap, $\Omega_{\text{margin}}$, with the side-panel interiors, $\Omega_{\text{ring}}$:

$$\rho = \frac{\mathcal{T}(\Omega_{\text{margin}})}{\mathcal{T}(\Omega_{\text{ring}})}. \qquad (9)$$

A cap with $\rho < 0.15$ receives a prompt that continues a plain border, and the texture uplift of Section 3.4.3 is switched off for it. Every cap also receives a negative prompt listing ten layout terms, such as "frame", "border" and "label", which stop it from drawing a framed label; a term that the brief itself uses is removed from this list.

#### 3.4.3 Cap texture uplift

Even from a textured start, repeated inpainting steps smooth the cap interior. On cap denoising steps 6, 8, …, 22, we therefore compare the texture of the cap with that of the frozen ring and raise it where it falls short. At step $t$, the UNet predicts the noise $\epsilon_\theta$, from which we estimate the clean latent

$$\hat{x}_0 = \frac{z_t - \sigma_t\,\epsilon_\theta(z_t, t, c)}{\alpha_t}, \qquad (10)$$

where $z_t$ is the noisy latent, $c$ the prompt, $\alpha_t = \sqrt{\bar{\alpha}_t}$ and $\sigma_t = \sqrt{1 - \bar{\alpha}_t}$. Let $h$ be the high-frequency part of $\hat{x}_0$ (the latent minus its local average over a 1.5 mm radius), and let $\bar{h}$ and $\sigma_{\text{loc}}$ be the local mean and standard deviation of $h$ over a 3.0 mm radius. The target $\tau$ is the standard deviation, per latent channel, of the same high-frequency part on the 9–12 mm band of the side panels that border the cap. We compute the update

$$\Delta\hat{x}_0 = \gamma\, M \odot \max\!\left(\tau - \sigma_{\text{loc}},\ 0\right) \odot \frac{h - \bar{h}}{\max(\sigma_{\text{loc}}, 10^{-6})}, \qquad (11)$$

with $\gamma = 0.40$, where the mask $M$ selects cap cells that lie more than 3.0 mm from every cap edge and whose $\sigma_{\text{loc}}$ is below $\tau$. We then subtract the mean of $\Delta\hat{x}_0$ over these cells in each channel, so the update adds detail without shifting the average color. The update is converted back into a noise prediction,

$$\tilde{\epsilon} = \epsilon_\theta - \frac{\alpha_t}{\sigma_t}\,\Delta\hat{x}_0, \qquad (12)$$

so that the DDIM step uses the clean-latent estimate $\hat{x}_0 + \Delta\hat{x}_0$. The update amplifies detail that the cap already has, by an amount set by the ring. It never lowers texture, leaves cells that are already as detailed as the ring unchanged, and never modifies the frozen ring or the 3.0 mm band beside each crease.

### 3.5 Print-aware color projection and prepress normalization

A diffusion model working in red–green–blue (RGB) color can produce colors that offset printing cannot reproduce. We convert a 33 × 33 × 33 grid of RGB colors to CMYK and back with the International Color Consortium (ICC) profile `ISOcoated_v2_eci.icc` (FOGRA39), using relative colorimetric intent with black-point compensation [@eci_isocoated_v2]. The result is a lookup table $\mathrm{LUT}(\cdot)$ that maps each RGB color to its in-gamut counterpart. During the last 30% of denoising steps, on every third step, we decode the clean-latent estimate, project its colors, encode the result and move the estimate part of the way toward it:

$$\hat{x}_0 \leftarrow (1-\lambda)\,\hat{x}_0 + \lambda\,\mathcal{E}\!\left(\mathrm{LUT}\!\left(\mathcal{D}(\hat{x}_0)\right)\right), \qquad \lambda = 0.20, \qquad (13)$$

where $\mathcal{D}$ and $\mathcal{E}$ are the VAE decoder and encoder. The corrected estimate is converted back into a noise prediction as in Eq (12). Projecting late and only partially moves colors toward the printable range without disturbing the early composition.

At export, every evaluated method passes through the same deterministic prepress step (`preflight`). It sets the sheet background and the glue flap to white, fills the tuck and dust flaps with the brief's primary color, and leaves the six panels and the bleed unchanged. Because `preflight` treats all methods identically, differences between methods come only from the panels and the bleed. We keep both the generated (`raw`) and normalized (`preflight`) outputs.

## 4. Experiments

### 4.1 Experimental setup

#### 4.1.1 Benchmark

The benchmark consists of structured packaging briefs for rural agricultural products (**S1 Data**). Each brief defines a product category, a regional visual style, a primary color, prompts for the front, side and top faces, and a flag for whether the design should wrap continuously around the sides. Ten briefs (`E01-001` to `E01-010`) formed the development set used while the method was designed. The preregistered split reserved the other 40 briefs (`E01-011` to `E01-050`) for testing: four in each of 10 categories (tea, millet, rice, honey, shiitake mushroom, dried fruit, mixed grain, peppercorn, buckwheat and chestnut), split evenly into 20 continuous and 20 non-continuous designs. Each test brief is run with seeds 42, 1234 and 2026, giving 120 box-seed runs per method. To test generalization, we also run 10 briefs from unseen food categories with darker, higher-contrast artwork (`S2-001` to `S2-010`; cold-chain seafood, rice wine, aged vinegar, herbal tonic, soy sauce, camellia oil, fermented tofu, lotus-root starch, cured meat and dried kelp) once with seed 7777.

#### 4.1.2 Baselines and ablations

We compare DieLineDiff with six baselines that use the same seeds and the same `preflight` step. Three planar baselines generate the flat die-line directly: `B2-post` combines flat SDXL and Canny ControlNet [@zhang2023controlnet] with a post-hoc CMYK projection; `B2-regional` adds per-face regional cross-attention to flat SDXL; and the prompt-matched baseline `B2-regional-M` receives exactly the same positive and negative prompts as DieLineDiff, so that any difference comes from geometry and sampling rather than wording. Three further baselines broaden the comparison: flat SDXL with ControlNet and no projection (`B2`), and the 3D texturing methods `SyncMVD` [@liu2024syncmvd] and `Paint3D` [@zeng2024paint3d].

Thirteen single-factor ablations (`A1`–`A13`) each change one component on all 40 test briefs and three seeds. Five change the side ring or the overall pipeline: they remove circular padding (`A1`), generate the caps together with the ring by MultiDiffusion window averaging instead of against the frozen ring (`A2`), use the front prompt for all four side panels (`A3`), clamp the bleed buffers to white (`A4`) or remove the late CMYK projection (`A5`). Six change the cap stage: they restore a 3.0 mm gap around each cap (`A7`), initialize the caps with the harmonic fill alone (`A8`), revert to an earlier cap prompt template without the layout terms (`A9`), remove the cap texture uplift (`A10`), remove the margin-sparsity gate (`A12`) or apply the prompt cleanup of sparse-margin caps to all caps (`A13`). Two add candidate training-free modules: StyleAligned attention sharing between ring and caps (`A6`) [@hertz2024stylealigned] and SEGA semantic guidance (`A11`) [@brack2023sega].

#### 4.1.3 Evaluation metrics

All physical metrics are computed on the die-line resampled to 4.0 px/mm.

**Seam continuity.** For each seam $e$, the seam step $\Delta E_{00}^{(e)}$ is the mean CIEDE2000 color difference [@sharma2005ciede2000] between corresponding pixels of the 0.5 mm strips on its two sides, and $\Delta E_{00}^{\text{in}}$ is the mean color difference between neighboring pixels inside the six panels. The seam discontinuity ratio over a seam set $\mathcal{S}'$ is

$$\mathrm{SDR} = \frac{1}{\lvert \mathcal{S}' \rvert} \sum_{e \in \mathcal{S}'} \frac{\Delta E_{00}^{(e)}}{\max\!\left(\Delta E_{00}^{\text{in}},\ 1.0\right)}, \qquad (14)$$

so an SDR of 1 means that the seams are no more visible than ordinary detail inside a panel. We report SDR over the seven non-native seams ("7-seam", $\mathcal{S}' = \mathcal{S}$) and, as a check, over all 12 edges. We also report Learned Perceptual Image Patch Similarity (LPIPS v0.1, AlexNet backbone) [@zhang2018lpips] between the 5.0 mm strips on either side of each seam, the seam step itself for the wraparound seam (`L–B` $\Delta E_{00}$) and the six cap seams (`Cap 6` $\Delta E_{00}$), and salient edge continuity `M2`, which scores how well strong luminance edges keep their direction and strength across a seam within a 4.0 mm band.

**Print bleed and printability.** The primary bleed metric `M3` is the share of 3.0 mm bleed pixels that continue the adjacent panel. A bleed pixel passes if it is not white, lies within $\Delta E_{00} = 9.0$ of the nearest panel pixel and, beside a textured panel edge, continues that texture outward instead of repeating one flat color. We also report the share of white bleed pixels (white halo), the single-criterion bleed fill, the share of printable `raw` pixels whose color moves by more than $\Delta E_{00} = 2.0$ in an sRGB–CMYK–sRGB round trip (out-of-gamut, `OOG`), the mean round-trip color change, and pattern-edge leakage on the tuck and dust flaps.

**Crease fidelity.** On each side of the five native folds, we compute the texture energy of Eq (8) along the fold direction in the near-crease band 0–3 mm from the fold ($E$) and in the reference band 9–12 mm from the fold ($R$). Each fold side scores $s = 1 + \max(0, E - R)/\bigl(R + (3/255)^2\bigr)$, and the one-sided crease strip index of a box is

$$v_1 = \max_{n \in \mathcal{N}} \tfrac{1}{2}\left(s_n^{(1)} + s_n^{(2)}\right), \qquad (15)$$

where $s_n^{(1)}$ and $s_n^{(2)}$ are the scores of the two sides of fold $n$. `v1` penalizes texture crowding at a crease ($E > R$) but gives a faded side ($E < R$) the best score. To capture fading as well, we report the two-sided imbalance

$$d = \left\lvert \ln \frac{E}{R} \right\rvert, \qquad (16)$$

averaged over the 10 fold sides of a box, and the blur rate, the share of fold sides with $E/R < 0.5$.

**Prompt adherence, aesthetics and cost.** Prompt adherence is measured with CLIPScore [@hessel2021clipscore], with a non-inferiority margin of −0.05. Human Preference Score v2 (HPS v2) [@wu2023hpsv2] and ImageReward [@xu2023imagereward] give learned aesthetic scores. Inter-face repetition `M4` is the mean cosine similarity of DINOv2-small embeddings [@oquab2023dinov2] among the side panels and between the two halves of the front panel. We record wall-clock time and peak GPU memory (VRAM) per box.

#### 4.1.4 Implementation details and statistical analysis

Stage 1 uses SDXL 1.0 base (`fp16`) [@podell2024sdxl], Stage 2 uses the 9-channel SDXL 1.0 inpainting UNet, and both use the `fp16`-safe SDXL VAE [@bohan2023sdxlvaefix]; all weights are frozen. Every stage uses 30 deterministic denoising diffusion implicit model (DDIM) steps [@song2021ddim] with classifier-free guidance scale 5.0. All methods run on one NVIDIA RTX 3090 (24 GB). Model revisions with SHA-256 checksums, configurations and the full implementation are available in the public code repository (see Data availability).

The unit of analysis is the brief ($N = 40$ boxes). We average the three seed runs of each box and pair methods on the same brief; no box or seed was excluded. Most of the variance of paired differences (84.3%–100.0%) lies between seeds within a box (**S2 Table**), which supports averaging seeds before testing. We analyzed the data with Python 3.12.3, NumPy 2.1.3 and SciPy 1.17.1 using the preregistered [`code/dielinediff/analysis/step2_k3_stats.py`](https://github.com/Casey-sketch-cyber/ai-design/blob/c90327c98be6a73d16955a8bc23dd82086066288/code/dielinediff/analysis/step2_k3_stats.py) script. Comparisons use paired Wilcoxon signed-rank tests [@wilcoxon1945individual] with Holm correction [@holm1979simple] at $\alpha = 0.05$ within prespecified families. The main families cover the three primary planar baselines (one-sided tests for lower SDR and LPIPS and higher bleed fill; two-sided tests for `v1`), the three further baselines, the CLIPScore non-inferiority tests and the ablations (two-sided); **S1 Data** lists every family. Ten thousand paired sign flips corroborate each test [@phipson2010permutation; @dror2018hitchhiker]. We report paired mean differences and Hodges–Lehmann shifts [@hodges1963estimates] with box-level bias-corrected and accelerated (BCa) 95% confidence intervals (CIs) [@efron1987bca]. CLIPScore is non-inferior when the lower 95% bound of the paired difference exceeds −0.05. `v1` is non-inferior when the DieLineDiff mean and its upper 95% bound are at most 1.2 times the lowest baseline mean (1.343, from `B2-regional-M` at 1.119). Comparisons of the two-sided crease metrics in **S4 Table** are exploratory and unadjusted. **S1 Data** contains all test statistics and full-precision adjusted $p$-values.

### 4.2 Comparison with baselines

DieLineDiff produces the most continuous seams and the most complete print bleed of all seven methods (**Table 1**, **Fig 3**). Against the prompt-matched planar baseline `B2-regional-M`, the seven-seam SDR falls from 4.93 to 1.84 and is lower on every one of the 40 test boxes (mean difference −3.09, BCa 95% CI [−3.37, −2.84], Holm $p = 1.1 \times 10^{-11}$). Seam LPIPS falls from 0.391 to 0.365, and bleed fill rises from 33.1% to 52.0%. All nine primary comparisons with the three planar baselines are significant after Holm correction, and they remain significant under the 12-seam and single-criterion bleed definitions (**S1 Table**). Because `B2-regional-M` receives identical prompts, these gains come from generating in the folding topology rather than from prompt wording.

**Table 1. Comparison with six planar and 3D baselines on the held-out test set ($N = 40$ briefs, three seeds averaged per box; `preflight` outputs except raw OOG).**

| Metric | DieLineDiff | B2-regional-M | B2-regional | B2-post | B2 | Paint3D | SyncMVD |
| ------------------ | -------------: | -----------: | -----------: | ---------: | ---------: | -----------: | ------------: |
| 7-seam SDR ↓ | **1.84** | 4.93\* | [4.91]{.underline}\* | 6.78\* | 6.76\* | 8.06\* | 17.19\* |
| 7-seam LPIPS ↓ | **0.365** | [0.391]{.underline}\* | 0.395\* | 0.458\* | 0.458\* | 0.430\* | 0.478\* |
| M3 Bleed (%) ↑ | **52.0** | 33.1\* | 32.5\* | [44.7]{.underline}\* | 44.6\* | 33.2\* | 6.5\* |
| M2 Edge ↑ | **0.310** | 0.083 | 0.081\* | [0.115]{.underline}\* | [0.115]{.underline}\* | 0.040\* | 0.063\* |
| L–B ΔE00 ↓ | **4.35** | 15.06 | 14.85\* | 14.78\* | 14.83\* | [12.94]{.underline}\* | 35.24\* |
| Cap 6 ΔE00 ↓ | **5.29** | 14.28 | 14.02\* | 14.67\* | 14.72\* | [11.74]{.underline}\* | 18.02\* |
| One-sided v1 ↓ | 1.455 | **1.119** | [1.136]{.underline} | 1.297 | 1.298 | 1.189 | 1.358 |
| CLIPScore ↑ | 0.681 | 0.639 | 0.645 | [0.695]{.underline} | **0.695** | 0.690 | 0.649\* |
| HPS v2 ↑ | [0.234]{.underline} | 0.231 | 0.232 | **0.239** | **0.239** | 0.225 | 0.222\* |
| ImageReward ↑ | −1.616 | −1.772 | −1.719 | [−1.470]{.underline} | **−1.467** | −1.677 | −1.933\* |
| M4 Repeat ↓ | 0.798 | 0.853 | 0.853\* | 0.787 | 0.787 | [0.702]{.underline} | **0.686** |
| Raw OOG (%) ↓ | [0.015]{.underline} | 0.120 | 0.115 | **0.000** | 1.805\* | 2.897\* | 0.030 |
| Time (s) ↓ | 54.7 | 43.1 | 43.1 | [14.2]{.underline} | **14.0** | 105.7\* | 110.2\* |
| VRAM (GiB) ↓ | 10.27 | 10.21 | 10.21 | 9.70 | 9.70 | **4.12** | [4.89]{.underline} |

*Notes:* Bold marks the best value in each row and underlining the second best. Asterisks mark baselines that are significantly worse than DieLineDiff (Holm-adjusted paired Wilcoxon test, $p < 0.05$, $N = 40$); the secondary metrics of `B2-regional-M` were not tested. All methods have 0.0% flap pattern-edge leakage after `preflight` (**S1 Table**).

**Fig 3.** **Seam, bleed and runtime comparison on the held-out test set ($N = 40$ briefs).** (A) Seven-seam SDR (lower is better). (B) Seven-seam LPIPS (lower is better). (C) Dual-criterion bleed fill `M3` (higher is better). (D) Runtime per box on one RTX 3090 (lower is better). Bars show means over the 40 boxes (three seeds averaged per box), DieLineDiff in color and baselines in gray; error bars show box-level BCa 95% CIs. Asterisks mark baselines that are significantly worse than DieLineDiff (Holm-adjusted Wilcoxon test, $p < 0.05$).

Multi-view 3D texturing breaks the carton seams and cannot fill the flat bleed. `Paint3D` and `SyncMVD` reach seven-seam SDRs of 8.06 and 17.19, about four and nine times that of DieLineDiff (**Fig 4**, **S2 Fig**). Because 3D projection has no flat bleed region, their bleed fill drops to 33.2% and 6.5%. Cross-seam edge continuity shows the same pattern: `M2` is 0.310 for DieLineDiff and at most 0.115 for any baseline. DieLineDiff is also about twice as fast as both 3D methods (54.7 s against 105.7 s and 110.2 s per box).

**Fig 4.** **Seam, bleed and crease crops from four held-out briefs.** Crops from `E01-012` and `E01-014` (continuous wraparound) and `E01-011` and `E01-013` (non-continuous), seed 42, compare DieLineDiff, `B2-regional-M`, `B2-post`, `Paint3D` and `SyncMVD` in four 18 mm windows: the `L–B` wraparound seam, the `R–T` cap seam, the 3 mm bleed edge and the `B–R` native fold. All crops are shown at the same physical scale without interpolation; tick marks indicate the seam, fold or trim line.

These gains do not cost prompt adherence or printability. DieLineDiff passes all three CLIPScore non-inferiority tests (0.681), repeats itself across faces less than the planar regional baselines (`M4` 0.798 against 0.853), and keeps raw out-of-gamut pixels at 0.015%, against 1.8% for `B2` and 2.9% for `Paint3D`. Its HPS v2 and ImageReward scores exceed those of both regional baselines and both 3D methods but trail `B2-post` and `B2`. The seam and bleed advantage holds for both continuous and non-continuous designs (**S2 Table**).

DieLineDiff does worse on one metric, the one-sided crease index `v1`: it scores 1.455 against 1.119 for `B2-regional-M` and misses the prespecified non-inferiority margin of 1.343. The score is most often set by slightly denser texture next to the `B–R` fold (34.2% of box-seed runs). Because `v1` does not count faded creases, **S1 Text** also measures fading. DieLineDiff blurs the fewest fold sides of the seven methods: 9.3%, against 15.8% for `B2-regional-M` and 56.3% and 67.8% for `SyncMVD` and `Paint3D`.

### 4.3 Ablation study

Three components account for most of the seam and bleed gains (**Table 2**, **Fig 5**). Removing circular padding (`A1`) more than triples the color step across the wraparound seam, from 4.35 to 14.78 $\Delta E_{00}$. Replacing frozen-ring cap generation with MultiDiffusion window averaging (`A2`) raises the seven-seam SDR from 1.84 to 6.52 and adds 37.0 s per box. Clamping the bleed buffers to white (`A4`) lowers bleed fill from 52.0% to 29.4%. Each of these effects appears on at least 39 of the 40 test boxes.

**Table 2. Single-factor ablations on the held-out test set ($N = 40$ briefs). Each row changes one component of DieLineDiff and reports the metric that this component targets.**

| Ablation | Change to DieLineDiff | Metric | Ablation | DieLineDiff | Mean shift [BCa 95% CI] | Holm $p$ | Outcome |
| --------- | ------------------ | --------------- | --------: | -----------: | ----------------- | -----------: | ---------- |
| A1 | Remove circular padding | L–B ΔE00 ↓ | 14.78 | **4.35** | +10.43 [+9.11, +11.58] | $1.2 \times 10^{-10}$ | Retained |
| A2 | MultiDiffusion windows | 7-seam SDR ↓ | 6.52 | **1.84** | +4.68 [+4.44, +4.96] | $1.0 \times 10^{-10}$ | Retained |
| A3 | One front prompt on the ring | Side CLIPScore ↑ | **0.706** | 0.695 | +0.011 [−0.001, +0.023] | 1.000 | Neutral |
| A4 | Clamp bleed buffers to white | M3 Bleed (%) ↑ | 29.4 | **52.0** | −22.7 [−23.9, −21.5] | $1.0 \times 10^{-10}$ | Retained |
| A5 | Remove late CMYK projection | Raw OOG (%) ↓ | 0.018 | **0.015** | +0.003 [+0.000, +0.010] | 1.000 | Neutral |
| A6 | Add StyleAligned sharing | Cap 6 ΔE00 ↓ | 5.99 | **5.29** | +0.70 [+0.61, +0.81] | $1.0 \times 10^{-10}$ | Excluded |
| A7 | Restore 3 mm cap gaps | Cap 6 ΔE00 ↓ | 11.17 | **5.29** | +5.89 [+5.36, +6.43] | $1.0 \times 10^{-10}$ | Retained |
| A8 | Harmonic fill only | One-sided v1 ↓ | 1.834 | **1.455** | +0.379 [+0.297, +0.479] | $1.2 \times 10^{-10}$ | Retained |
| A9 | No layout terms in cap prompts | Cap 6 ΔE00 ↓ | 5.46 | **5.29** | +0.17 [+0.14, +0.20] | $2.9 \times 10^{-9}$ | Retained |
| A10 | Remove cap texture uplift | Top cap/ring ratio (→ 1) | 0.740 | **1.050** | −0.310 [−0.333, −0.288] | $1.0 \times 10^{-10}$ | Retained |
| A11 | Add SEGA guidance | Time (s/box) ↓ | 56.6 | **54.7** | +1.9 [+1.9, +2.0] | $1.0 \times 10^{-10}$ | Excluded |
| A12 | Remove margin-sparsity gate | 7-seam LPIPS ↓ | 0.367 | **0.365** | +0.003 [+0.001, +0.007] | 0.297 | Localized |
| A13 | Word cleanup on un-gated caps | One-sided v1 ↓ | 1.462 | **1.455** | +0.007 [+0.000, +0.032] | 1.000 | Neutral |

*Notes:* Bold marks the better of the two means. Shifts are ablation minus DieLineDiff. The top cap/ring ratio divides the texture energy of the top cap by that of the side panels; values near 1 mean that the cap is as detailed as the sides. Outcome: *Retained*, the component is part of DieLineDiff and removing it hurts the target metric; *Excluded*, the candidate addition hurts or does not help and is not used; *Neutral*, no significant effect; *Localized*, the effect is confined to the boxes where the component is active. **S3 Table** gives every tested metric of every ablation.

**Fig 5.** **Ablation results on the held-out test set ($N = 40$ briefs).** (A) Seven-seam SDR (lower is better). (B) Dual-criterion bleed fill `M3` (higher is better). (C) Cap six-seam $\Delta E_{00}$ (lower is better). Each bar is the mean over the 40 boxes for DieLineDiff (colored) or one single-factor variant `A1`–`A13` (gray); error bars show BCa 95% CIs, and the dashed line marks the DieLineDiff value. Asterisks mark differences from DieLineDiff that are significant after Holm correction among the prespecified ablation tests (**S3 Table**).

Within the cap stage, abutting the frozen ring, high-pass initialization and texture uplift each matter. Restoring a 3 mm gap around the caps (`A7`) more than doubles the cap-seam color step, from 5.29 to 11.17 $\Delta E_{00}$. Initializing the caps with the harmonic fill alone (`A8`) removes about four-fifths of the cap interior texture and raises `v1` from 1.455 to 1.834. Without texture uplift (`A10`), the top cap keeps 74% of the side-panel texture instead of 105%. Cap prompts without the layout terms (`A9`) have a smaller but consistent effect on the cap seams (+0.17 $\Delta E_{00}$).

The remaining variants show which additions do not help. Sharing attention between ring and caps with StyleAligned (`A6`) worsens the cap seams on every box and adds 6.0 s and about 1 GiB of memory per box. SEGA guidance (`A11`) adds 1.9 s per box without a measurable benefit. Removing the late CMYK projection (`A5`) barely changes the out-of-gamut share, because the agricultural briefs already specify printable palettes. The margin-sparsity gate (`A12`) affects only the seven boxes in which it triggers, and a single ring prompt (`A3`) and word cleanup on un-gated caps (`A13`) have no significant effect.

### 4.4 Generalization to unseen product categories

DieLineDiff keeps its seam and bleed advantages on ten unseen food categories with darker, higher-contrast artwork (**Table 3**). Its seven-seam SDR stays at 1.54, against more than 6.0 for the planar baselines, and its bleed fill stays at 51.2%, at an unchanged 54.6 s per box. The weak point is the crease next to the caps. Under these high-contrast prompts the cap-side fold sides fade (blur rate 90.0% on `F–T(T)` and 70.0% on `B–Btm(Btm)`; **S4 Table**), which raises the two-sided crease imbalance $d$ to 1.028, against 0.566 for `B2-regional-M`.

**Table 3. Results on 10 briefs from unseen food categories (`S2-001` to `S2-010`, seed 7777, `preflight` outputs; descriptive).**

| Method | 7-seam SDR ↓ | 7-seam LPIPS ↓ | M3 Bleed (%) ↑ | One-sided v1 ↓ | Mean $d$ ↓ | Blur Rate (%) ↓ | CLIPScore ↑ | Time (s) ↓ |
| ---------------- | ----------: | ----------: | ---------: | ----------: | -------: | --------: | ----------: | -------: |
| DieLineDiff | **1.54** | **0.408** | **51.2** | 1.690 | 1.028 | [31.0]{.underline} | [0.641]{.underline} | 54.6 |
| B2-regional-M | [6.07]{.underline} | [0.423]{.underline} | 9.8 | **1.024** | **0.566** | **30.0** | 0.582 | [43.1]{.underline} |
| B2-regional | [6.07]{.underline} | 0.433 | 9.0 | [1.040]{.underline} | [0.621]{.underline} | [31.0]{.underline} | 0.586 | [43.1]{.underline} |
| B2-post | 6.63 | 0.466 | [45.1]{.underline} | 1.097 | 1.324 | 58.0 | **0.683** | **14.1** |

*Notes:* Bold marks the best value in each column and underlining the second best. **S4 Table** gives the per-fold crease medians.

## 5. Conclusion

DieLineDiff shows that carton artwork can be generated directly in print coordinates by arranging a frozen text-to-image model around the folding topology: the side panels as one circular ring, the caps against that frozen ring, and the bleed as open canvas. On 40 held-out briefs this removes most seam discontinuities and raises bleed fill by about 19 percentage points over a planar baseline given identical prompts. The ablations attribute these gains to circular padding, frozen-ring cap generation and open bleed buffers, and show that adding StyleAligned or SEGA guidance does not help. Because the method needs no training and runs in under a minute and 10.3 GiB of memory per box, rural cooperatives and small design studios can draft registered die-lines on a single desktop GPU.

Two weaknesses remain, both at creases. Texture is slightly denser next to the `B–R` fold, which raises the one-sided crease index `v1`, and the cap-side creases fade under high-contrast prompts, most likely because of the texture step between the uplifted cap interior and its protected 3 mm band (**S1 Text**). Ring-phase regularization and a softer uplift mask are natural next steps, as is extending the ring-and-cap decomposition to other carton structures such as auto-bottom and gable-top boxes.

## Data availability

Zenodo has reserved DOI [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557) for the benchmark data and reproduction code. The record will be made public upon publication. The [archived source code](https://github.com/Casey-sketch-cyber/ai-design/tree/a62274c45e1225a3b532b4e77222d70b0aafb9ff) identifies the exact revision used for the archive. Model revisions, checksums, configurations and run commands are documented in `code/README.md` of the repository.

## Acknowledgments

**AI tool disclosure:** The authors used three AI assistants: Claude (Anthropic) for study design review, code review, figure drawing and manuscript revision; Codex (OpenAI) for experiment code, statistical scripts, data archiving and submission formatting; and Gemini (Google) for manuscript drafting and translation. All experiments were run by scripts in the public repository, and every reported number was regenerated from archived outputs and checked against the experiment logs. The authors reviewed and edited all text and figures and take full responsibility for the content.

## References

<div id="refs"></div>

## Supporting information

**S1 Text. Crease diagnostics: why DieLineDiff does not meet the one-sided `v1` margin.** Fold dominance, two-sided crease balance, cap-side fading and a post-hoc `v1` sensitivity sweep.

**S1 Table. Full `raw` and `preflight` results for all 20 evaluated methods (DieLineDiff, six baselines and `A1`–`A13`) on the held-out test set ($N = 40$ briefs).**

**S2 Table. Seed-level results, results for continuous and non-continuous designs, and variance decomposition on the held-out test set.**

**S3 Table. Statistics for all 13 ablations (`A1`–`A13`) and cap-to-ring texture ratios on the held-out test set.**

**S4 Table. Crease diagnostics: one-sided `v1` and two-sided crease balance for the seven compared methods and three ablations, grouped energy ratios, exploratory paired comparisons, fold dominance, stress-test medians and the post-hoc band-energy decomposition.**

**S1 Data. Minimal underlying dataset: the 60 structured briefs, per-box and per-fold-side evaluation tables, paired statistical outputs and the post-hoc band-energy decomposition tables.** The reserved dataset DOI is [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557).

**S1 Fig. Coordinate registration of the 70 × 45 × 160 mm RTE die-line onto the 1280 × 1024 px side-ring canvas and the 2× cap canvases.**

**S2 Fig. Additional seam and bleed crops.** Held-out briefs `E01-015`, `E01-016` and the sparse-margin brief `E01-047` (seed 42), and stress briefs `S2-001` and `S2-002` (seed 7777), shown as in Fig 4.

**S3 Fig. Crease diagnostics.** (A) Share of blurred fold sides ($E/R < 0.5$) on the side panels and on the caps for the seven compared methods ($N = 40$ held-out briefs). (B, C) Post-hoc `v1` sensitivity sweep on eight held-out briefs (seed 42; no swept setting was adopted). (B) Mean `v1` of the unguided control, the eight guidance schedules and the endpoint-only control. (C) Paired change in the RMS texture amplitude of the reference band ($R$) and the near-crease band ($E$) for the eight schedules.
