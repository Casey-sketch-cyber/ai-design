# Manuscript Number-by-Number Verification Table (`paper/manuscript.md`)

> 本对照表逐条列出 `paper/manuscript.md` 正文（表 1–3）以及移入补充材料（`S1 Text §4`、`S4 Table`、`S3 Fig`）中的全部定量数字、原文精读原始值（保留四位或原始精度）、舍入口径以及仓库中已提交的来源文件与精确行/列位置，供 Claude 逐项核对。

---

## 1. Abstract & Section 1 (Introduction)

| Manuscript Location | Manuscript Value | Exact Source Value | Rounding / Unit Note | Source File & Exact Row / Column |
| --- | --- | --- | --- | --- |
| Abstract / Sec 1 | `54.7 s` (`55 s` approx.) | `54.6776 s` | 1 decimal (`s/box`) | `docs/experiments/E02/STEP2.md` L522 (`Full`, `平均秒/盒`); `results-step2.csv` (`method=full, cohort=test, variant=preflight, elapsed_seconds`) |
| Abstract / Sec 1 | `1.84` (`7-seam SDR`) | `1.8413` | 2 decimals | `docs/experiments/E02/STEP2.md` L75 (`Full`, `七缝 SDR`); `results-step2.csv` (`non_native_7_sdr`) |
| Abstract / Sec 1 | `4.91–17.19` (6 baselines `SDR`) | `4.9077` (`B2-regional`) to `17.1909` (`SyncMVD`) | 2 decimals | `docs/experiments/E02/STEP2.md` L75–77, L210–212 (`参照均值`) |
| Abstract / Sec 1 | `52.0%` (`M3` bleed fill) | `52.0271%` | 1 decimal | `docs/experiments/E02/STEP2.md` L81 (`Full`, `M3 出血 %`) |
| Abstract | `1.455` (`v1`) vs. `1.343` (threshold) | `1.4550` vs. `1.3427` (`1.2 × 1.1189`) | 3 decimals | `docs/experiments/E02/STEP2.md` L106 (`条带 v1 非劣`) |
| S1 Text §4 / S4 Table | `0.362` (mean two-sided `d`, moved from Abstract per Task 61) | `0.3618` | 3 decimals | `docs/experiments/E02/TWO-SIDED-TEST.md` L11 (`Full (K3)`, `d 均值`) |
| Sec 1 P3 | `106–110 s` (3D baselines) | `105.71 s` (`Paint3D`), `110.19 s` (`SyncMVD`) | Rounded range | `docs/experiments/E02/STEP2.md` L526–527 (`平均秒/盒`) |
| Sec 1 P5 / Contrib 2 | `40` held-out briefs; `60`-brief benchmark; `13` ablations; `24 GB` GPU; `4 px/mm` | `40` TEST + `10` DEV + `10` Stress = `60`; `A1–A13`; RTX 3090 `24 GB`; `PIXELS_PER_MM = 4.0` | Exact integers | `data/briefs/E01_briefs.jsonl`, `S2_stress_briefs.jsonl`, `code/configs/E02_step2_k3.yaml`, `code/configs/E02_metrics.yaml` L26 |

---

## 2. Section 2 (Materials and Methods)

| Manuscript Location | Parameter / Value | Exact Source Value | Source File & Exact Line |
| --- | --- | --- | --- |
| Sec 2.1 | `70 × 45 × 160 mm`, `0.45 mm` thickness, `3.0 mm` bleed, `12.0 mm` glue/tuck, `20.0 mm` dust | `length=70.0`, `width=45.0`, `height=160.0`, `paper_thickness=0.45`, `bleed=3.0`, `glue_width=12.0`, `tuck_depth=12.0`, `dust_depth=20.0` | `code/dielinediff/dieline/geometry.py` L35–43 |
| Sec 2.1 | `6` printable faces, `12` edges (`5` native + `7` non-native) | `len(adjacent) == 12`; `(native_5, non_native_7, wrap_lb) == (5, 7, 1)` | `code/dielinediff/dieline/geometry.py` L94; `code/dielinediff/metrics/e02_physical.py` L84 |
| Sec 2.2 | `30` DDIM steps, CFG `5.0` | `steps: 30`, `guidance: 5.0` | `code/dielinediff/methods/v3_step2_ring.py` L27, L33 |
| Sec 2.2.1 | `1280 × 1024` px (`160 × 128` latents), `10–12 mm` vertical buffers | `ring: [1280, 1024]`, `LATENT_SCALE = 8`, `10 <= buffer_mm <= 12` | `code/configs/E02_step2_k3.yaml` L10; `code/dielinediff/methods/v3_geometry.py` L14, L91 |
| Sec 2.2.2 | `2×` local cap scale, `16`-latent frozen strips, `0` halo gap | `cap_scale: 2`, `top_band: 16`, `tight: True` (`bleed_cells = 0`) | `code/dielinediff/methods/v3_step2_caps.py` L58, L64; `v3_capgeom_geometry.py` L35 |
| Sec 2.2.3 | High-pass `σ = 14 px` at 1× (`28 px` at 2×); margin gate `5.0 mm`, threshold `0.15`; SDEdit strength `0.85` | `texture_sigma_px_at_scale_1: 14.0`, `MARGIN = {"band_mm": 5.0, "threshold": 0.15}`, `strength: 0.85` | `code/dielinediff/methods/v3_step2_caps.py` L31, L58–59 |
| Sec 2.2.4 | Cap texture uplift steps `6–22`, stride `2`, `3.0 mm` protected, `9–12 mm` ring ref, `γ = 0.40` | `(6, 22, 2)`, `protected_mm = 3.0`, `reference_mm = (9.0, 12.0)`, `guidance_gamma = 0.40` | `code/dielinediff/methods/v3_step2_caps.py` L43, L46–47; `v3_joint_cap_guidance.py` L8–9 |
| Sec 2.2.5 | `33³` LUT, final `30%` steps, stride `3`, strength `0.20` | `make_lut(..., size=33)`, `projection_tail: 0.30`, `projection_interval: 3`, `projection_strength: 0.20` | `code/dielinediff/color/__init__.py` L66; `v3_step2_ring.py` L34–36 |
| Sec 2.3 | `10` DEV (`E01-001..010`), `40` TEST (`E01-011..050`, `10` cats × `4`, `20/20` cont./non-cont.), seeds `42, 1234, 2026` (`120` runs/method); `10` stress (`S2-001..010`, seed `7777`) | Exact counts & IDs verified | `data/briefs/E01_briefs.jsonl`, `data/briefs/S2_stress_briefs.jsonl`, `code/configs/E02_step2_k3.yaml` L13–17 |
| Sec 2.4 | `4.0 px/mm`, `SDR` `0.5 mm` / floor `1.0 ΔE00`, `LPIPS` `5.0 mm`, `M2` `4.0 mm`, `M3` `3.0 mm` / `ΔE00 <= 9.0`, `flap_edge_threshold` `0.10`, `v1` `0–3 mm` vs `9–12 mm` / floor `(3/255)^2`, blur `< 0.5`, `CLIPScore` margin `−0.05` | Exact constants verified | `code/configs/E02_metrics.yaml` L1–34; `code/dielinediff/metrics/__init__.py` L21; `physical.py` L16–21; `STEP2.md` L112 |
| Sec 2.5 | Within-box seed variance `84.3%–100.0%`; `10,000` sign-flip permutations; `1.2×` non-inferiority (`1.343` vs `1.119`) | `0.8429` to `1.0000` (across seam/bleed/strip diffs); `10,000` draws; `1.3427` vs `1.1189` | `docs/experiments/E02/STEP2.md` L11, L106, L388–403 |

---

## 3. Section 3.1 & Table 1 (Held-Out Test Benchmark, $N = 40$)

| Row / Prose Item | Metric | Manuscript Value | Exact Source Value | Source File & Exact Location |
| --- | --- | --- | --- | --- |
| Table 1 / Sec 3.1 | `DieLineDiff` `7-seam SDR` | `1.84` | `1.8413` | `STEP2.md` L75; `results-step2.csv` (`full`, `non_native_7_sdr`) |
| Table 1 / Sec 3.1 | `B2-regional-M` `7-seam SDR` | `4.93` (diff `−3.09` `[−3.37, −2.84]`, Holm `p = 1.1e-11`, `40/40`) | `4.9341` (`−3.0928` `[−3.3703, −2.8367]`, `1.1e-11`, `40/0/0`) | `STEP2.md` L77 |
| Table 1 | `B2-regional` / `B2-post` / `B2` / `Paint3D` / `SyncMVD` `7-seam SDR` | `4.91` / `6.78` / `6.76` / `8.06` / `17.19` | `4.9077` / `6.7832` / `6.7577` / `8.0645` / `17.1909` (all Holm `p <= 9.5e-11`) | `STEP2.md` L75–76, L210–212 |
| Table 1 / Sec 3.1 | `7-seam LPIPS`: `DieLineDiff` vs 6 baselines | `0.365` vs `0.391`, `0.395`, `0.458`, `0.458`, `0.430`, `0.478` | `0.3646` vs `0.3906` (`p=0.0016`), `0.3947` (`p=0.0004`), `0.4579`, `0.4577`, `0.4301`, `0.4775` (all `p <= 0.0016`) | `STEP2.md` L78–80, L213–215 |
| Table 1 / Sec 3.1 | `M3 Bleed %`: `DieLineDiff` vs 6 baselines | `52.0` vs `33.1`, `32.5`, `44.7`, `44.6`, `33.2`, `6.5` (all Holm `p <= 1.0e-4`) | `52.0271` vs `33.0572` (`+18.97 pp`, `p=3.6e-11`), `32.4817`, `44.7451` (`+7.28 pp`, `p=2.4e-5`), `44.6188` (`p=0.0001`), `33.2153`, `6.5409` | `STEP2.md` L81–83, L216–218 |
| Table 1 / Sec 3.1 | `M2 Edge`: `DieLineDiff` vs 6 baselines | `0.310` vs `0.083`, `0.081`, `0.115`, `0.115`, `0.040`, `0.063` (`40/40` vs all 6) | `0.3097` vs `0.0831`, `0.0810`, `0.1150`, `0.1152`, `0.0395`, `0.0633` | `STEP2.md` L164–165, L198, L237–239 |
| Table 1 | `L–B ΔE00`: `DieLineDiff` vs 6 baselines | `4.35` vs `15.06`, `14.85`, `14.78`, `14.83`, `12.94`, `35.24` | `4.3523` vs `15.0571`, `14.8471`, `14.7757`, `14.8256`, `12.9386`, `35.2380` | `STEP2.md` L162–163, L197, L234–236 |
| Table 1 | `Cap 6 ΔE00`: `DieLineDiff` vs 6 baselines | `5.29` vs `14.28`, `14.02`, `14.67`, `14.72`, `11.74`, `18.02` | `5.2861` vs `14.2761`, `14.0228`, `14.6716`, `14.7155`, `11.7438`, `18.0244` | `STEP2.md` L158–159, L195, L228–230 |
| Table 1 | `One-sided v1`: `DieLineDiff` vs 6 baselines | `1.455` vs `1.119`, `1.136`, `1.297`, `1.298`, `1.189`, `1.358` | `1.4550` vs `1.1189`, `1.1362`, `1.2969`, `1.2980`, `1.1886`, `1.3579` | `STEP2.md` L84–86, L219–221 |
| Table 1 / Sec 3.1 | `CLIPScore`: `DieLineDiff` vs 6 baselines | `0.681` vs `0.639`, `0.645`, `0.695`, `0.695`, `0.690`, `0.649` | `0.6812` vs `0.6389`, `0.6449`, `0.6948`, `0.6949`, `0.6904`, `0.649476` | `STEP2.md` L112–114, L258–260; `results-step2.csv` |
| Table 1 | `HPS v2`: `DieLineDiff` vs 6 baselines | `0.234` vs `0.231`, `0.232`, `0.239`, `0.239`, `0.225`, `0.222` | `0.234475` vs `0.2311`, `0.2322`, `0.239422`, `0.239491`, `0.2248`, `0.2221` | `STEP2.md` L149–150, L193, L222–224; `results-step2.csv` |
| Table 1 | `ImageReward`: `DieLineDiff` vs 6 baselines | `−1.616` vs `−1.772`, `−1.719`, `−1.470`, `−1.467`, `−1.677`, `−1.933` | `−1.6158` vs `−1.7719`, `−1.7194`, `−1.470454`, `−1.4670`, `−1.6767`, `−1.9334` | `STEP2.md` L151–152, L194, L225–227; `results-step2.csv` |
| Table 1 / Sec 3.1 | `M4 Repeat`: `DieLineDiff` vs 6 baselines | `0.798` vs `0.853`, `0.853` (`p=4.6e-6`), `0.787`, `0.787`, `0.702`, `0.686` | `0.7980` vs `0.8534`, `0.8527` (`p=4.6e-6`), `0.7871`, `0.7873`, `0.7023`, `0.6860` | `STEP2.md` L166–167, L199, L240–242 |
| Table 1 / Sec 3.1 | `Raw OOG %`: `DieLineDiff` vs 6 baselines | `0.015` vs `0.120`, `0.115`, `0.000`, `1.805`, `2.897`, `0.030` | `0.0154` vs `0.1201`, `0.1147`, `0.0000`, `1.8051`, `2.8974`, `0.0298` | `STEP2.md` L173–174, L200, L243–245 |
| Table 1 / Sec 3.1 | Runtime (`s/box`) & Peak VRAM (`GiB = MiB/1024`) | `54.7 s / 10.27 GiB` vs `43.1 / 10.21`, `43.1 / 10.21`, `14.2 / 9.70`, `14.0 / 9.70`, `105.7 / 4.12`, `110.2 / 4.89` | `54.68 s / 10520.3 MiB` vs `43.10 / 10455.8`, `43.14 / 10453.6`, `14.24 / 9929.0`, `14.04 / 9929.0`, `105.71 / 4223.1`, `110.19 / 5011.4` | `STEP2.md` L522–528 |
| Table 1 Note | Flap pattern-edge leakage (`preflight`) | `0.0%` all methods | `0.0000%` (`flap_edge_threshold = 0.10`) | `results-step2.csv` (`flap_edge_pct`); `code/dielinediff/metrics/__init__.py` L21, L111–119, L232 |

---

## 4. Section 3.2 & Table 2 (Single-Factor Ablations `A1–A13`, $N = 40$)

| Row / Prose Item | Ablation & Metric | Manuscript Value | Exact Source Value | Source File & Line |
| --- | --- | --- | --- | --- |
| Table 2 / Sec 3.2 | `A1` `L–B ΔE00` | `14.78` vs `4.35`, `+10.43 [+9.11, +11.58]`, `39/40`, `p=1.2e-10` | `14.7812` vs `4.3523`, `10.4290 [9.1145, 11.5781]`, `39/0/1`, `1.2e-10` | `STEP2.md` L268 |
| Table 2 / Sec 3.2 | `A2` `7-seam SDR`, `LPIPS`, Time | `6.52` vs `1.84`, `+4.68 [+4.44, +4.96]`; `LPIPS +0.119`; `+37.0 s`; `40/40`, `p=1.0e-10` | `6.5235` vs `1.8413`, `4.6822 [4.4412, 4.9625]`; `0.1188`; `37.0267 s`; `40/0/0`, `1e-10` | `STEP2.md` L274–276 |
| Table 2 | `A3` `Side CLIPScore` | `0.706` vs `0.695`, `+0.011 [−0.001, +0.023]`, `p=1.000` | `0.7059` vs `0.6952`, `0.0107 [−0.0007, 0.0229]`, `1.0000` | `STEP2.md` L277 |
| Table 2 / Sec 3.2 | `A4` `M3 Bleed %`, White Halo % | `29.4` vs `52.0`, `−22.7 [−23.9, −21.5]`; white halo `>30 pp` (`+30.15 pp`: `1.57%→31.72%`), `40/40`, `p=1.0e-10` | `29.3524` vs `52.0271`, `−22.6747 [−23.9342, −21.4738]`; `30.1457 pp`; `40/0/0`, `1e-10` | `STEP2.md` L280–281 |
| Table 2 | `A5` `Raw OOG %` | `0.018` vs `0.015`, `+0.003 [+0.000, +0.010]`, `p=1.000` | `0.0184` vs `0.0154`, `0.0030 [0.000092, 0.0101]`, `1.0000` | `STEP2.md` L283 |
| Table 2 / Sec 3.2 | `A6` `Cap 6 ΔE00`, Time, VRAM | `5.99` vs `5.29`, `+0.71 [+0.61, +0.81]`, `40/40`, `+6.0 s`, `~1 GiB` (`+999 MiB`), `p=1.0e-10` | `5.9911` vs `5.2861`, `0.7050 [0.6052, 0.8090]`, `5.9838 s`, `999.0312 MiB`, `1e-10` | `STEP2.md` L287, L289–290 |
| Table 2 / Sec 3.2 | `A7` `Cap 6 ΔE00` | `11.17` vs `5.29`, `+5.89 [+5.36, +6.43]`, `40/40`, `p=1.0e-10` | `11.1731` vs `5.2861`, `5.8870 [5.3575, 6.4262]`, `40/0/0`, `1e-10` | `STEP2.md` L291 |
| Table 2 / Sec 3.2 | `A8` `v1` & interior energy | `1.834` vs `1.455`, `+0.379 [+0.297, +0.479]`, `p=1.2e-10`; interior energy collapses ~4/5 (`0.0029→0.0006`, `0.0027→0.0005`) | `1.8335` vs `1.4550`, `0.3785 [0.2968, 0.4787]`, `1.2e-10`; `0.0006` vs `0.0029` (`−79.3%`), `0.0005` vs `0.0027` (`−81.5%`) | `STEP2.md` L296–297, L300 |
| Table 2 / Sec 3.2 | `A9` `Cap 6 ΔE00` | `5.46` vs `5.29`, `+0.17 [+0.14, +0.20]`, `p=2.9e-9` | `5.4585` vs `5.2861`, `0.1723 [0.1400, 0.2045]`, `2.9e-09` | `STEP2.md` L305 |
| Table 2 / Sec 3.2 | `A10` Top/bottom cap-to-ring ratio, `v1` | Top `0.740` vs `1.050`, `−0.310 [−0.333, −0.288]`, `p=1.0e-10` (bottom `−0.299`, ~`0.30`); `v1 +0.047`, `p=2.0e-7` | Top `0.7398` vs `1.0497` (`−0.3099`); bottom `0.6748` vs `0.9735` (`−0.2987`); `v1 +0.0468`, `2e-07` | `STEP2.md` L309–311 |
| Table 2 / Sec 3.2 | `A11` Time & edge energy | `56.6` vs `54.7`, `+1.9 [+1.9, +2.0]`, `p=1.0e-10`; edge energy `p=1.000` | `56.6157` vs `54.6776`, `1.9381 [1.8900, 1.9926]`; edge energy `p=1.0000` | `STEP2.md` L313–315 |
| Table 2 / Sec 3.2 | `A12` `7-seam LPIPS` | `0.368` vs `0.365`, `+0.003 [+0.001, +0.007]`, `7` boxes, `p=0.297` | `0.3675` vs `0.3646`, `0.0029 [0.0010, 0.0068]`, `7/33/0`, `0.2969` | `STEP2.md` L316 |
| Table 2 | `A13` `One-sided v1` | `1.462` vs `1.455`, `+0.007 [+0.000, +0.032]`, `p=1.000` | `1.4619` vs `1.4550`, `0.0070 [0.000062, 0.0322]`, `1.0000` | `STEP2.md` L320 |

---

## 5. Section 3.3 & S4 Table / S1 Text §4 / S3 Fig (One-Sided `v1`, Fold Dominance, and Supplementary Two-Sided Symmetry, $N = 40$; former Table 3 merged into S4 Table per Task 61)

| Row / Prose Item | Metric | Manuscript / Supplement Value | Exact Source Value | Source File & Exact Row / Line |
| --- | --- | --- | --- | --- |
| Sec 3.3 | `DieLineDiff` `v1` vs `B2-regional-M` & threshold | `1.455 [1.376, 1.701]` vs `1.119`, threshold `1.343`, shift `+0.336`, Holm `p=2.1e-10` | `1.4550 [1.3759, 1.7013]` vs `1.1189`, `1.3427`, `+0.3361`, `2.1e-10` | `STEP2.md` L86, L106 |
| Sec 3.3 / S4C | `B–R` sole max count & share | `41` of `120` (`34.2%`) | `max_count=41`, `n_box_seeds=120`, `max_share=0.341667` | `paper-evidence/fold-dominance.csv` L4 |
| S4 Overview / S1 Text §4 | `DieLineDiff` `B–R` medians (O) | `1.098 / 1.137` (P90s `1.693 / 1.499` in S4C) | `1.098051 / 1.137011` (`P90: 1.693153 / 1.499478`) | `paper-evidence/fold-dominance.csv` L4; `two-sided-summary.csv` L9–10 |
| S4 Overview / S1 Text §4 | `Mean d` & `Blur Rate %` (7 methods + `A1, A3, A10`) | `DieLineDiff`: `0.362 / 9.3%`; `B2-regional-M`: `0.415 / 15.8%`; `B2-regional`: `0.436 / 18.0%`; `B2-post`: `0.804 / 43.6%`; `B2`: `0.806 / 43.6%`; `Paint3D`: `2.093 / 67.8%`; `SyncMVD`: `2.138 / 56.3%`; `A1`: `0.311 / 7.4%`; `A3`: `0.406 / 11.8%`; `A10`: `0.348 / 7.3%` | `0.3618 / 9.25%`; `0.4151 / 15.83%`; `0.4355 / 18.00%`; `0.8038 / 43.58%`; `0.8056 / 43.58%`; `2.0927 / 67.83%`; `2.1376 / 56.25%`; `0.3114 / 7.42%`; `0.4057 / 11.75%`; `0.3482 / 7.25%` | `TWO-SIDED-TEST.md` L11–20; `paper-evidence/two-sided-paired.csv` L2–19 |
| S4 Overview / S4B / S1 Text §4 | Exploratory vs. `B2-regional-M` (`blur` & `d`) | Blur `−6.6 [−10.6, −3.7] pp`, `p=0.00024`; `d −0.053 [−0.103, +0.007]`, HL `−0.073 [−0.118, −0.013]`, `p=0.022` | Blur `−6.583% [−10.583%, −3.667%]`, `p=0.0002443`; `d −0.05329 [−0.10341, +0.00683]`, HL `−0.07284 [−0.11824, −0.01339]`, `p=0.02155` | `paper-evidence/two-sided-paired.csv` L8–9 |
| S4 Overview / S4B | Exploratory vs. other 5 baselines (`B2-regional`, `B2-post`, `B2`, `Paint3D`, `SyncMVD`) | Every mean diff, BCa 95% CI, and unadjusted Wilcoxon `p` in S4 Overview & S4B | Verified 1:1 against exact CSV floats | `paper-evidence/two-sided-paired.csv` L2–7, L10–13 |
| S4 Overview / S4B / S1 Text §4 | Exploratory vs. `A1`, `A3`, `A10` | `A1`: blur `+1.8 [+0.2, +3.7]`, `p=0.055`, `d +0.050 [+0.014, +0.097]`, `p=0.042`; `A3`: blur `−2.5`, `p=0.059`, `d −0.044`, `p=0.132`; `A10`: blur `+2.0 [+1.2, +3.2]` (`1` win / `17` losses), `p=0.00011`, `d +0.014 [+0.007, +0.021]`, `p=0.00068` | Exact CSV values (`A10` blur `wins=1, ties=22, losses=17`, `p=0.0001068`) | `paper-evidence/two-sided-paired.csv` L14–19 |
| S4 Overview / S4A / S1 Text §4 | Ring-8 Median `E/R` (O / B) & blur rate | `DieLineDiff`: `0.992 / 1.020` (`4.3%` blur); `B2-regional-M`: `0.749 / 0.790`; `B2-regional`: `0.739 / 0.789`; `B2-post`: `0.552 / 0.623`; `B2`: `0.551 / 0.622`; `Paint3D`: `0.148 / 0.248`; `SyncMVD`: `0.124 / 0.213`; `A1`: `1.001 / 1.027`; `A3`: `1.002 / 1.024`; `A10`: `0.992 / 1.020` | Exact `o_box_seed_side_e_over_r_median` / `b_box_side_seed_mean_e_over_r_median` (DieLineDiff ring blur `4.2708%`) | `paper-evidence/two-sided-summary.csv` L2, L15, L28, L41, L54, L67, L80, L93, L106, L119 |
| S4 Overview / S1 Text §4 | Cap medians `F–T(T)` / `B–Btm(Btm)` (O) & `A10` jump | `DieLineDiff`: `0.615 / 0.804` (blur `39.2% / 19.2%`); `A10`: `0.796 / 1.034` | `0.6153 / 0.8039` (`39.17% / 19.17%`); `A10`: `0.7965 / 1.0344` | `paper-evidence/two-sided-summary.csv` L12, L14, L129, L131 |
| S4 Overview | `A1`, `A3`, `A10` `One-sided v1` | `1.353`, `1.443`, `1.502` | `1.3526`, `1.4431`, `1.5017` | `results-step2.csv` (`a1, a3, a10`, `stripe_index`) |

---

## 6. Section 3.4 & Table 3 (Renumbered from Table 4; Out-of-Domain Stress Test, `S2-001..010`, Seed 7777)

| Row / Prose Item | Method | Manuscript Value | Exact Source Value | Source File & Exact Line |
| --- | --- | --- | --- | --- |
| Table 3 / Sec 3.4 | `DieLineDiff` | `SDR 1.54`, `LPIPS 0.408`, `M3 51.2%`, `v1 1.690`, `d 1.028`, blur `31.0%` (`F–T(T) 90.0%`, `B–Btm(Btm) 70.0%`), `CLIP 0.641`, `54.6 s` | `1.5382`, `0.4083`, `51.1759%`, `1.69049`, `1.0278`, `31.00%` (`90.00%`, `70.00%`), `0.6407`, `54.5808 s` | `STEP2.md` L499; `TWO-SIDED-TEST.md` L51; `ROUTE-B2.md` L137–138; `results-step2.csv` |
| Table 3 | `B2-regional-M` | `SDR 6.07`, `LPIPS 0.423`, `M3 9.8%`, `v1 1.024`, `d 0.566`, blur `30.0%`, `CLIP 0.582`, `43.1 s` | `6.0747`, `0.4229`, `9.8187%`, `1.0242`, `0.5663`, `30.00%`, `0.58249`, `43.1051 s` | `STEP2.md` L501; `TWO-SIDED-TEST.md` L54; `results-step2.csv` |
| Table 3 | `B2-regional` | `SDR 6.07`, `LPIPS 0.433`, `M3 9.0%`, `v1 1.040`, `d 0.621`, blur `31.0%`, `CLIP 0.586`, `43.1 s` | `6.0680`, `0.43347`, `8.9904%`, `1.0400`, `0.6206`, `31.00%`, `0.5864`, `43.0658 s` | `STEP2.md` L500; `TWO-SIDED-TEST.md` L53; `results-step2.csv` |
| Table 3 | `B2-post` | `SDR 6.63`, `LPIPS 0.466`, `M3 45.1%`, `v1 1.097`, `d 1.324`, blur `58.0%`, `CLIP 0.683`, `14.1 s` | `6.6316`, `0.4661`, `45.0926%`, `1.0970`, `1.3237`, `58.00%`, `0.6830`, `14.1221 s` | `STEP2.md` L502; `TWO-SIDED-TEST.md` L52 |

---

## 7. Section 4 (Discussion 4.1–4.2) & S1 Text §4 (Moved Controlled Eight-Box Trade-Off)

| Location | Quantity | Reported Value | Exact Source Value | Source File & Exact Row |
| --- | --- | --- | --- | --- |
| S1 Text §4 / S4E / S3 Fig b | Unguided control (`zero`, 8 boxes, seed 42, 64 ring sides) | `v1 1.474`, ring median `E/R 0.967`, `mean \|log(E/R)\| 0.227` | `v1_mean=1.4736`, `energy_ratio_median=0.9667`, `mean_abs_log_energy_ratio=0.2273` | `paper-evidence/route-b2-band-decomposition.csv` L2 |
| S1 Text §4 / S4E / S3 Fig b | 8 guided schedules (steps `8–29` ± endpoint) | `v1 1.121–1.228`; `ΔR_rms +13.4% to +23.9%` (`ΔR_energy +29.3% to +55.7%`); `ΔE_rms +4.5% to +6.5%` (`ΔE_energy +9.3% to +13.6%`); ring median `E/R 0.762–0.853`; `d 0.253–0.339`; `ΔM4 +0.012 to +0.023` | `v1: 1.1209–1.2281`; `delta_r_rms_mean: +13.42% to +23.93%` (`delta_r_energy_mean: +29.26% to +55.69%`); `delta_e_rms_mean: +4.52% to +6.52%` (`delta_e_energy_mean: +9.32% to +13.56%`); `energy_ratio_median: 0.7619–0.8531`; `mean_abs_log_energy_ratio: 0.2533–0.3393`; `delta_m4_mean: +0.0124 to +0.0226` | `paper-evidence/route-b2-band-decomposition.csv` L3–10 |
| S1 Text §4 / S4E / S3 Fig b | Endpoint-only control (`L2_only_e50`) | `v1 1.342` (S4E: `E/R 0.883`, `ΔM4 +0.009`) | `v1_mean=1.3423`, `energy_ratio_median=0.8830`, `delta_m4_mean=+0.0089` | `paper-evidence/route-b2-band-decomposition.csv` L11 |
| Sec 4.1 | `M2` ratio vs 3D baselines | `five- to eight-fold` | `0.3097 / 0.0633 = 4.89×` (`SyncMVD`), `0.3097 / 0.0395 = 7.84×` (`Paint3D`) | `STEP2.md` L238–239 |
| Sec 4.2 | Limitations repeated numbers (Lim. 3–7 only; Lim. 1–2 concise without number lists per Task 61) | `0.003 pp`; `70×45×160 mm`; `24 GB` | Identical to Tables 1–2 & Sec 2 above | Cross-checked against Sections 2–4 above |
