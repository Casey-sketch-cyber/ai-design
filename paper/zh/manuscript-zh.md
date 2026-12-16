# DieLineDiff：面向折叠包装接缝与出血连续性的印刷约束扩散方法

短题名：DieLineDiff：折叠包装的接缝与出血连续性

Tianhua Zhao^1^, Zhantu Liang^2,3,*^

^1^ 沈阳工学院艺术与传媒学院，抚顺 113122，中国

^2^ 中国科学院深圳先进技术研究院，深圳 518055，中国

^3^ 深圳职业技术大学超声技术研究所，深圳 518055，中国

\* 通讯作者。电子邮箱：liangzhantu@szpu.edu.cn

## 摘要

折叠纸盒以平面刀版（die-line）的形式印刷：六个版面的画面必须在折叠后形成的接缝处连续，并延伸到 3 mm 的印刷出血（print bleed）中。平面扩散模型把刀版当作普通图像处理，因此在平面上彼此分离、折叠后才相接的接缝处画面断开，出血区也得不到填充。多视角三维纹理生成方法遵循三维邻接关系，但大部分平面出血区留空，耗时约为两倍。本文提出 DieLineDiff，一种基于冻结 Stable Diffusion XL 的免训练方法，它直接在刀版坐标中生成画面，同时遵循折叠拓扑。该方法先把四个侧面作为一个连续侧环生成，使用循环填充（circular padding）并保留开放的出血缓冲区；再以冻结的侧环为条件，借助保留纹理的初始化与引导补绘顶盖和底盖，并把颜色拉向可印刷的 CMYK 色域。在 40 份留出的农产品包装简报上，与使用完全相同提示词的平面基线相比，DieLineDiff 把七条非原生接缝的接缝不连续比从 4.93 降至 1.84，把印刷出血填充率从 33.1% 提高到 52.0%。它在全部主要接缝与出血指标上优于六个平面及多视角基线，在一张消费级 GPU 上生成一个纸盒需 55 s。13 组单因素消融表明，循环填充、基于冻结侧环的盖面生成与开放出血缓冲区贡献了大部分提升。

## 1. 引言

反向插口盒（reverse-tuck-end，RTE）等折叠纸盒是零售食品（包括乡村农产品）的标准主包装，其图形设计显著影响消费者对产品的识别与选择 [1,2]。生成式人工智能（AI）正越来越多地用于起草这类包装 [3–5]。然而，印刷需要的不只是好看的效果图。印刷机印的是平面刀版：六个版面排在一张印张上，裁切线外有 3 mm 印刷出血，糊口保持白色，插舌和防尘翼保持素色，所有颜色都在胶印的青–品红–黄–黑（CMYK）色域内。印张折叠后，平面上相距很远的版面沿接缝相接，画面必须跨接缝连续。

现有生成方法恰恰在这些位置失效（**图 1**）。Stable Diffusion XL（SDXL）等文生图扩散模型 [6,7] 把刀版当作平面图像。它们能保持相邻版面一致，但对于两侧在印张上相距很远的接缝，模型从不把它看作同一条边，因此画面在此断开。这既影响闭合四面侧环的环绕接缝，也影响顶盖和底盖周围的六条接缝。出血区也在版面边界处被截断。多区域与全景采样器 [8,9] 只在平面或周期性画布上保证连续。多视角三维纹理生成 [10,11] 遵循三维邻接，但不产生平面出血，折痕旁的纹理会变模糊，每盒耗时约为两倍。这些失效有同一个根源：生成图像所用的坐标没有遵循纸盒的折叠拓扑。

我们提出 **DieLineDiff**，一种基于冻结 SDXL 的免训练方法，它在印刷坐标中生成刀版，同时遵循折叠拓扑（**图 2**）。核心思路是按版面的连接顺序生成纸盒。第一阶段把四个侧面作为一个侧环生成，并把每个卷积的零填充替换为水平循环填充，使环绕接缝像任何内部区域一样被生成。侧环画布延伸到裁切线之外，画面因此延续进出血区。第二阶段固定侧环，直接以从侧环复制的条带为边界补绘每个盖面，使每条盖面接缝都以它必须匹配的版面为条件。谐波加高频的初始化和一个纹理引导项使盖面与侧面一样细致，后期投影则把颜色拉进可印刷色域。

【图 1：**刀版拓扑与 DieLineDiff 要解决的问题。** 左：反向插口盒刀版，橙色为七条非原生接缝，虚线为五条原生折线，浅蓝色为 3 mm 印刷出血。中：DieLineDiff 在留出简报 `E01-012`（种子 42）上输出的折叠渲染。右：同一简报中 `L–B` 环绕接缝（左列）与出血边缘（右列）的裁块，依次为提示词匹配的平面基线 `B2-regional-M`（上）、三维纹理方法 `Paint3D`（中）与 DieLineDiff（下）；对勾和叉号标示接缝与出血是否连续。】
> 图件链接：[Release 高清 TIFF（paper-figures-claude-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/Fig1.tif) · [可编辑 PPTX](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/fig1.pptx) · [仓库内 PNG 预览（注：该 Release 未单独上传 PNG）](https://github.com/Casey-sketch-cyber/ai-design/blob/main/paper/figures/claude/fig1/fig1-preview.png)

在 40 份留出的农产品包装简报上，与使用完全相同提示词的平面基线相比，DieLineDiff 把七条非原生接缝的接缝不连续比从 4.93 降至 1.84，把印刷出血填充率从 33.1% 提高到 52.0%，在一张消费级图形处理器（GPU）上每盒耗时 54.7 s。本文的贡献如下：

1. **DieLineDiff**：一种免训练生成方法，通过侧环循环填充与基于冻结侧环的盖面补绘，使冻结扩散模型与纸盒折叠拓扑对齐（第 3 节）。
2. **物理印前基准**：60 份结构化包装简报，配套在 4 px/mm 网格上计算的接缝连续性、出血填充与折痕保真指标，并公开代码与生成结果（第 4.1 节）。
3. **组件分析**：13 组单因素消融表明，循环填充、基于冻结侧环的盖面生成与开放出血缓冲区驱动了提升，而 StyleAligned 与 SEGA 引导没有帮助（第 4.3 节）。

## 2. 相关工作

### 2.1 面向包装与平面设计的生成方法

近期研究把文生图模型用于地方产品的包装创意，例如茶叶 [3]、饼干 [4]、泥塑工艺品 [12] 与马奶酒 [5]，也有研究对包装图形如何吸引消费者注意力进行建模 [13]。平面设计系统可以生成海报版式 [14]、在图像中渲染多语言文字 [15–17]，以及生成透明图层 [18]。这些系统建立在潜在扩散 [6,7] 与 ControlNet 等结构条件控制 [19] 之上，输出的都是单张平面图像或透视效果图。一项针对 AI 生成城市设计的两级评估发现，看起来正确的结果常常违背其背后的空间规则 [20]；包装设计中，令人信服的效果图与可印刷的刀版之间也存在同样的差距。DieLineDiff 则直接生成印刷刀版本身，把折叠拓扑与出血纳入生成问题。

### 2.2 区域控制与无缝扩散

多区域采样器在一张画布上放置多个提示词。MultiDiffusion 融合重叠的去噪路径 [8]，Mixture of Diffusers 混合分区扩散过程 [21]，DenseDiffusion 按区域调制注意力 [22]。它们控制平面图像上什么内容出现在哪里，但对重叠窗口取平均会使过渡区模糊，而且没有任何机制告诉它们平面印张上哪些边在折叠后相接。全景与可平铺生成直接处理环绕连续性，包括 360° 全景 [23–25]、立方体贴图全景 [9] 与无缝平铺纹理 [26]，其可平铺性可用 TexTile 度量 [27]。这些方法假设场景均匀或纹理周期重复。纸盒则由一个四面侧环与两个正交盖面组成，每个面有自己的内容，外加外部出血。DieLineDiff 只对侧环施加循环连续，再以侧环为条件补绘盖面。

### 2.3 图像补绘与免训练引导

扩散补绘（inpainting）在掩码区域内生成与周围一致的内容，方法包括在去噪过程中重采样已知区域 [28] 或在潜空间中混合 [29]。SDEdit 从加噪的引导图像开始去噪，在忠实于引导图与真实感之间折中 [30]。经典图像融合为构造这样的引导图提供了工具：用于平滑填充的泊松编辑 [31] 与用于细节融合的多分辨率样条 [32]。免训练引导也可以在推理时调控生成，例如在图像间共享注意力 [33] 或沿语义方向引导 [34]。我们的盖面阶段结合了这些思路：以谐波加高频的引导图初始化 SDEdit 补绘，再以纹理统计量上的引导项使每个盖面与侧环同样细致。StyleAligned 与 SEGA 作为候选附加模块在消融中检验。

### 2.4 文本引导的三维纹理生成与评测

网格纹理方法从渲染视角为三维表面上色。TEXTure 与 Text2Tex 逐视角补绘纹理 [35,36]，TexFusion 在去噪过程中聚合多视角 [37]，Paint3D 生成无光照纹理贴图 [10]，SyncMVD、TexPainter 与 MVPaint 在生成过程中强制多视角一致 [11,38,39]。在纸盒网格上，这些方法天然遵循三维邻接，但它们只为折叠后的表面上色，没有平面出血区域。学习感知图像块相似度（LPIPS）、CLIPScore、人类偏好得分 v2（HPS v2）、ImageReward 等常用图像指标 [40–43] 与设计审核工具 [44] 都不衡量折叠后的接缝是否对齐，也不衡量画面是否延续进出血区。因此我们另行定义物理印前指标（第 4.1.3 节）。

## 3. 方法

### 3.1 问题定义

**刀版与折叠拓扑。** 我们采用 70 × 45 × 160 mm、0.45 mm 厚纸板的标准反向插口盒（**S1 Fig**）。其刀版包含六个可印刷版面 $\mathcal{P} = \{L, F, R, B, T, Btm\}$（左、前、右、后、顶、底），以及 12 mm 糊口、12 mm 插舌、20 mm 防尘翼和 3.0 mm 外出血。纸盒折叠后，各版面沿 12 条边的集合 $\mathcal{E}$ 相接。其中五条是*原生折线* $\mathcal{N} = \{F{-}L,\ F{-}R,\ B{-}R,\ F{-}T,\ B{-}Btm\}$，其两侧版面在平面印张上本来就共用边界。其余七条是*非原生接缝* $\mathcal{S} = \mathcal{E} \setminus \mathcal{N}$：闭合侧环的环绕接缝 $L{-}B$，以及把 $T$ 与 $L$、$R$、$B$ 相连和把 $Btm$ 与 $L$、$R$、$F$ 相连的六条接缝。

**任务。** 给定一份结构化简报（包含各面提示词和主色），我们生成一张刀版图像 $x$，要求每条边在折叠后都连续。对于连接版面 $p$ 与 $q$ 的边 $e \in \mathcal{E}$，记 $x_p^{e}$ 与 $x_q^{e}$ 为 $x$ 在两侧版面上沿 $e$ 的条带，$\pi_e$ 为印张上把 $x_q^{e}$ 摆到 $x_p^{e}$ 旁边（与折叠后的纸盒一致）的旋转与平移。我们要求

$$x_p^{e} \approx \pi_e\!\left(x_q^{e}\right) \quad \text{for all } e \in \mathcal{E}. \qquad (1)$$

对于原生折线，$\pi_e$ 是恒等变换，式 (1) 退化为普通的图像平滑性，任何图像生成器都能满足。对于非原生接缝，两条条带在印张上相距很远，在印张坐标中工作的生成器没有任何信号得知它们必须匹配。此外，画面必须从每个版面延续进出血区，糊口必须保持白色，插舌和防尘翼必须保持素色，所有颜色必须可印刷。

### 3.2 方法概览

DieLineDiff 用冻结的 SDXL 权重分两个阶段完成该任务，无需训练（**图 2**）。第一阶段把四个侧面作为一个侧环生成，使环绕接缝成为画布的内部区域（第 3.3 节）。第二阶段固定侧环，以从侧环复制的条带为边界逐个补绘两个盖面，使每条盖面接缝都以它必须匹配的版面为条件（第 3.4 节）。后期颜色投影与统一的印前处理使输出可印刷（第 3.5 节）。

【图 2：**DieLineDiff 概览。** 所有模型均冻结（雪花图标）。结构化简报为 `F`、`L/R` 与 `B` 提供分面提示词。第一阶段用水平循环填充（蓝色箭头）、分面区域交叉注意力和开放出血缓冲区（浅蓝色）把四个侧面作为一个侧环生成。第二阶段固定侧环（挂锁图标），以 2× 分辨率直接以从侧环复制的条带为边界补绘每个盖面，使用谐波加高频初始化、边缘稀疏度门控和盖面纹理增强；虚线矩形标示纹理增强不改动的折痕旁 3.0 mm 带。结果拼合成平面刀版，去噪过程中进行后期 CMYK 投影，导出时经过统一的印前步骤（`preflight`）。】
> 图件链接：[Release 高清 TIFF（paper-figures-claude-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/Fig2.tif) · [可编辑 PPTX](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/fig2.pptx) · [仓库内 PNG 预览（注：该 Release 未单独上传 PNG）](https://github.com/Casey-sketch-cyber/ai-design/blob/main/paper/figures/claude/fig2/fig2-preview.png)

### 3.3 基于循环填充的侧环生成

标准卷积在输入的左右边界补零。因此平面模型把版面 $L$ 的左边界和版面 $B$ 的右边界当作互不相关的图像边缘，尽管二者在环绕接缝处相接。我们把 $L$、$F$、$R$、$B$ 并排放在一张 1280 × 1024 px（160 × 128 个潜变量单元）的画布上，版面上下各留 10–12 mm 的开放缓冲区用于出血（**S1 Fig**）。在第一阶段，冻结 UNet 与变分自编码器（VAE）中所有做水平填充的卷积都改用循环填充。对宽度为 $W$、水平填充为 $(p_l, p_r)$ 的输入特征图 $X$，填充后的特征图为

$$X'_{:,:,j} = X_{:,:,\,(j - p_l) \bmod W}, \qquad j = 0, \dots, W + p_l + p_r - 1, \qquad (2)$$

即左侧填充重复最右侧的列，右侧填充重复最左侧的列。上下仍为零填充。下采样层在步长卷积前会追加一列零，我们把这一列替换为输入的第一列。VAE 分块（tiling）关闭，使整个侧环作为一张图像编码与解码。

每个面通过区域交叉注意力接收自己的提示词。对于属于面 $f(u)$ 的潜变量位置 $u$，注意力输出为

$$\mathrm{CA}(u) = \mathrm{softmax}\!\left(\frac{Q_u K_{f(u)}^{\top}}{\sqrt{d_k}}\right) V_{f(u)}, \qquad (3)$$

其中 $Q_u$ 是位置 $u$ 的查询，$K_f$ 与 $V_f$ 是面 $f$ 提示词的键与值投影，$d_k$ 是键的维度。简报的正面提示词驱动 $F$，侧面提示词驱动 $L$ 与 $R$，$B$ 使用侧面提示词并附加“为信息面留出安静背景”的要求。

有了循环填充，每一层都把 $L$ 与 $B$ 视为相邻，环绕接缝像任何内部区域一样被生成，且不增加任何参数。由于版面上下的缓冲区保持开放、不被压成白色，图案会越过裁切线延续进出血区。

### 3.4 以冻结侧环为条件的盖面生成

#### 3.4.1 冻结侧环盖面画布

每个盖面都必须延续与它相接的四个侧面的画面。若用窗口平均把盖面与侧环一起生成，接缝会变模糊且耗时增加；若在盖面周围留一圈无条件的间隙，盖面又会偏离相邻版面。因此 DieLineDiff 把第一阶段的侧环（图像与潜变量）冻结，并在各自的画布上以第一阶段两倍的分辨率（1408 × 1152 px）生成每个盖面（$T$ 与 $Btm$，**S1 Fig**）。在该画布上，盖面核心区直接紧贴四条从冻结侧环复制并旋转的 16 潜变量宽条带，中间没有间隙。拼合平面印张时，每条非原生盖面边外侧的 3.0 mm 出血按原生分辨率从折叠后与该边相接的侧面上裁取。这样每条盖面接缝都以它必须匹配的像素为条件，侧环也不会被覆盖。

#### 3.4.2 纹理初始化与边缘稀疏度门控

从随机噪声或仅从平滑的颜色填充开始补绘，盖面内部往往比侧面更素。因此我们用四条冻结条带 $S_e$（$e$ 索引盖面的四条边）为盖面核心区 $\Omega$ 构造引导图 $P$。首先，谐波填充 $H$ 把条带的颜色平滑地带过核心区 [31]：

$$\nabla^2 H = 0 \ \text{in } \Omega, \qquad H = S \ \text{on } \partial\Omega. \qquad (4)$$

其次，只保留每条条带的细节 [32]：

$$D_e = S_e - G_\sigma * S_e, \qquad (5)$$

其中 $G_\sigma$ 是 2× 尺度下 $\sigma = 28$ px 的高斯核。每层细节通过镜像延伸进核心区；距边缘超过 16 px 后，其采样位置还沿边缘方向逐渐平移，使内部不会镜像复制边界。四层延伸后的细节 $\tilde{D}_e$ 按到边 $e$ 的距离 $d_e$（像素）衰减的权重混合：

$$D = \frac{\sum_e w_e \tilde{D}_e}{\sqrt{\sum_e w_e^2}}, \qquad w_e = \frac{1}{d_e + 1}. \qquad (6)$$

用 $\sqrt{\sum_e w_e^2}$ 归一化使细节强度与条带中一致。距边缘超过 16 px 处，先去除 $D$ 的低频分量，再将 $D$ 的幅值限制在各 $\tilde{D}_e$ 的最大幅值以内，使其只添加细节。引导图为

$$P = \operatorname{clip}\!\left(H + A \odot D,\ 0,\ 1\right), \qquad (7)$$

其中余弦平方包络 $A$ 从盖面边缘的 1.0 降到中心的 0.6。$P$ 通过强度 0.85 的 SDEdit [30] 初始化冻结的 9 通道 SDXL 补绘模型。

然而有些设计有意留出素净的边缘，强行往这类盖面里填纹理会产生多余色块。边缘稀疏度门控在去噪前识别这类设计。我们用相邻像素差的均方值衡量纹理：

$$\mathcal{T}(\Omega') = \frac{1}{3\lvert \Omega' \rvert} \sum_{u \in \Omega'} \left\lVert x_{u+\delta} - x_u \right\rVert_2^2, \qquad (8)$$

其中 $x_u$ 是像素 $u$ 缩放到 [0, 1] 的 RGB 颜色，$\delta$ 是平行于最近版面边的一个像素步长（侧面内部为水平方向）。门控比较侧环上距盖面 5 mm 以内的条带 $\Omega_{\text{margin}}$ 与侧面内部 $\Omega_{\text{ring}}$：

$$\rho = \frac{\mathcal{T}(\Omega_{\text{margin}})}{\mathcal{T}(\Omega_{\text{ring}})}. \qquad (9)$$

$\rho < 0.15$ 的盖面使用延续素净边缘的提示词，并关闭第 3.4.3 节的纹理增强。每个盖面还接收一个列出十个版式词（如 “frame”“border”“label”）的负向提示词，防止它画出带框的标签；简报本身用到的词会从该列表中删去。

#### 3.4.3 盖面纹理增强

即使从有纹理的起点出发，反复的补绘步骤也会把盖面内部抹平。因此在盖面去噪的第 6, 8, …, 22 步，我们比较盖面与冻结侧环的纹理，在盖面不足处提升纹理。在第 $t$ 步，UNet 预测噪声 $\epsilon_\theta$，由此估计干净潜变量

$$\hat{x}_0 = \frac{z_t - \sigma_t\,\epsilon_\theta(z_t, t, c)}{\alpha_t}, \qquad (10)$$

其中 $z_t$ 是含噪潜变量，$c$ 是提示词，$\alpha_t = \sqrt{\bar{\alpha}_t}$，$\sigma_t = \sqrt{1 - \bar{\alpha}_t}$。记 $h$ 为 $\hat{x}_0$ 的高频部分（潜变量减去其 1.5 mm 半径内的局部均值），$\bar{h}$ 与 $\sigma_{\text{loc}}$ 为 $h$ 在 3.0 mm 半径内的局部均值与标准差。目标值 $\tau$ 是与盖面相接的侧面在 9–12 mm 带上同一高频部分的标准差（按潜变量通道分别计算）。我们计算更新量

$$\Delta\hat{x}_0 = \gamma\, M \odot \max\!\left(\tau - \sigma_{\text{loc}},\ 0\right) \odot \frac{h - \bar{h}}{\max(\sigma_{\text{loc}}, 10^{-6})}, \qquad (11)$$

其中 $\gamma = 0.40$，掩码 $M$ 选出距每条盖面边都超过 3.0 mm 且 $\sigma_{\text{loc}}$ 低于 $\tau$ 的盖面单元。随后在每个通道内减去 $\Delta\hat{x}_0$ 在这些单元上的均值，使更新只增加细节而不改变平均颜色。更新量再换算回噪声预测：

$$\tilde{\epsilon} = \epsilon_\theta - \frac{\alpha_t}{\sigma_t}\,\Delta\hat{x}_0, \qquad (12)$$

使 DDIM 步使用的干净潜变量估计为 $\hat{x}_0 + \Delta\hat{x}_0$。该更新按侧环设定的幅度放大盖面已有的细节。它从不降低纹理，不改动已经与侧环同样细致的单元，也从不修改冻结侧环或每条折痕旁的 3.0 mm 带。

### 3.5 面向印刷的颜色投影与印前规范化

在红–绿–蓝（RGB）空间工作的扩散模型可能生成胶印无法复现的颜色。我们用国际色彩联盟（ICC）特性文件 `ISOcoated_v2_eci.icc`（FOGRA39），以相对比色意图加黑场补偿 [45]，把 33 × 33 × 33 网格上的 RGB 颜色转换到 CMYK 再转回，得到把每个 RGB 颜色映射到其色域内对应色的查找表 $\mathrm{LUT}(\cdot)$。在最后 30% 的去噪过程中，每三步执行一次颜色投影。具体而言，我们解码干净潜变量估计、投影其颜色、编码结果，并把估计值向它移动一部分：

$$\hat{x}_0 \leftarrow (1-\lambda)\,\hat{x}_0 + \lambda\,\mathcal{E}\!\left(\mathrm{LUT}\!\left(\mathcal{D}(\hat{x}_0)\right)\right), \qquad \lambda = 0.20, \qquad (13)$$

其中 $\mathcal{D}$ 与 $\mathcal{E}$ 是 VAE 解码器与编码器。修正后的估计按式 (12) 的方式换算回噪声预测。后期且部分地投影，可以把颜色推向可印刷范围而不打乱早期构图。

导出时，每个参评方法都经过同一个确定性的印前步骤（`preflight`）：把印张背景和糊口设为白色，用简报主色填充插舌和防尘翼，六个版面和出血保持不变。由于 `preflight` 对所有方法一视同仁，方法间的差异只来自版面与出血。我们同时保留生成结果（`raw`）与规范化结果（`preflight`）。

## 4. 实验

### 4.1 实验设置

#### 4.1.1 基准

基准由面向乡村农产品的结构化包装简报组成（**S1 Data**）。每份简报规定产品品类、地域视觉风格、主色、正面/侧面/顶面提示词，以及设计是否需要绕侧面连续的标记。十份简报（`E01-001` 至 `E01-010`）构成方法设计期间使用的开发集。预注册的划分把其余 40 份简报（`E01-011` 至 `E01-050`）留作测试：10 个品类（茶叶、小米、大米、蜂蜜、香菇、果干、杂粮、花椒、荞麦和板栗）各 4 份，连续与非连续设计各 20 份。每份测试简报用种子 42、1234 与 2026 各运行一次，每个方法共 120 次盒–种子运行。为检验泛化能力，我们还用种子 7777 运行了 10 份来自未见食品品类、画面更暗且对比更强的简报（`S2-001` 至 `S2-010`；冷链海鲜、米酒、陈醋、草本滋补品、酱油、山茶油、腐乳、藕粉、腊肉和海带）。

#### 4.1.2 基线与消融

我们把 DieLineDiff 与六个基线比较，所有基线使用相同的种子和相同的 `preflight` 步骤。三个平面基线直接生成平面刀版：`B2-post` 结合平面 SDXL 与 Canny ControlNet [19]，并做事后 CMYK 投影；`B2-regional` 在平面 SDXL 上加入分面区域交叉注意力；提示词匹配基线 `B2-regional-M` 接收与 DieLineDiff 完全相同的正向和负向提示词，因此任何差异都来自几何与采样而非措辞。另外三个基线扩大比较范围：不做投影的平面 SDXL 加 ControlNet（`B2`），以及三维纹理方法 `SyncMVD` [11] 与 `Paint3D` [10]。

13 组单因素消融（`A1`–`A13`）各改变一个组件，在全部 40 份测试简报和三个种子上运行。五组改变侧环或整体流程：去掉循环填充（`A1`），用 MultiDiffusion 窗口平均把盖面与侧环一起生成、而非以冻结侧环为条件（`A2`），四个侧面都使用正面提示词（`A3`），把出血缓冲区压成白色（`A4`），去掉后期 CMYK 投影（`A5`）。六组改变盖面阶段：在每个盖面周围恢复 3.0 mm 间隙（`A7`），只用谐波填充初始化盖面（`A8`），退回不含版式词的早期盖面提示词模板（`A9`），去掉盖面纹理增强（`A10`），去掉边缘稀疏度门控（`A12`），把稀疏边缘盖面的提示词清理用于所有盖面（`A13`）。两组加入候选的免训练模块：侧环与盖面之间的 StyleAligned 注意力共享（`A6`）[33] 与 SEGA 语义引导（`A11`）[34]。

#### 4.1.3 评价指标

所有物理指标都在重采样到 4.0 px/mm 的刀版上计算。

**接缝连续性。** 对每条接缝 $e$，接缝色差 $\Delta E_{00}^{(e)}$ 是其两侧 0.5 mm 条带对应像素之间的平均 CIEDE2000 色差 [46]，$\Delta E_{00}^{\text{in}}$ 是六个版面内部相邻像素之间的平均色差。接缝集合 $\mathcal{S}'$ 上的接缝不连续比（SDR）为

$$\mathrm{SDR} = \frac{1}{\lvert \mathcal{S}' \rvert} \sum_{e \in \mathcal{S}'} \frac{\Delta E_{00}^{(e)}}{\max\!\left(\Delta E_{00}^{\text{in}},\ 1.0\right)}, \qquad (14)$$

SDR 为 1 表示接缝并不比版面内部的普通细节更显眼。我们报告七条非原生接缝上的 SDR（“7-seam”，$\mathcal{S}' = \mathcal{S}$），并以全部 12 条边上的 SDR 作为核对。我们还报告接缝两侧 5.0 mm 条带之间的LPIPS v0.1（AlexNet 骨干）[40]、环绕接缝的色差（`L–B` $\Delta E_{00}$）与六条盖面接缝的色阶（`Cap 6` $\Delta E_{00}$），以及显著边缘连续性 `M2`，它在 4.0 mm 带内衡量强亮度边缘跨接缝时方向与强度的保持程度。

**印刷出血与可印刷性。** 主要出血指标 `M3` 是 3.0 mm 出血像素中延续相邻版面的比例。一个出血像素合格的条件是：不是白色，与最近的版面像素之间的色差在 $\Delta E_{00} = 9.0$ 以内，并且在有纹理的版面边缘旁要把纹理向外延续，而不是重复单一平涂色。我们还报告白色出血像素比例（白边）、单准则出血填充率、在 sRGB–CMYK–sRGB 往返中颜色变化超过 $\Delta E_{00} = 2.0$ 的可印刷 `raw` 像素比例（色域外，`OOG`）、平均往返色差，以及插舌和防尘翼上的图案边缘泄漏。

**折痕保真。** 在五条原生折线的每一侧，我们沿折线方向计算式 (8) 的纹理能量：距折线 0–3 mm 的近折痕带为 $E$，距折线 9–12 mm 的参考带为 $R$。每个折线侧的得分为 $s = 1 + \max(0, E - R)/\bigl(R + (3/255)^2\bigr)$，一个纸盒的单侧折痕条带指数为

$$v_1 = \max_{n \in \mathcal{N}} \tfrac{1}{2}\left(s_n^{(1)} + s_n^{(2)}\right), \qquad (15)$$

其中 $s_n^{(1)}$ 与 $s_n^{(2)}$ 是折线 $n$ 两侧的得分。`v1` 惩罚折痕处的纹理拥挤（$E > R$），却给淡化的一侧（$E < R$）最好的分数。为同时刻画淡化，我们报告双侧不平衡度

$$d = \left\lvert \ln \frac{E}{R} \right\rvert, \qquad (16)$$

（对一个纸盒的 10 个折线侧取平均）以及模糊率，即 $E/R < 0.5$ 的折线侧比例。

**提示词遵循、美学与成本。** 提示词遵循用 CLIPScore [41] 衡量，非劣效界值为 −0.05。HPS v2 [42] 与 ImageReward [43] 给出学习得到的美学分数。面间重复度 `M4` 是 DINOv2-small 嵌入 [47] 在侧面之间以及正面左右两半之间的平均余弦相似度。我们记录每盒的实际耗时与 GPU 显存（VRAM）峰值。

#### 4.1.4 实现细节与统计分析

第一阶段使用 SDXL 1.0 base（`fp16`）[7]，第二阶段使用 9 通道 SDXL 1.0 补绘 UNet，两者都使用 `fp16` 安全的 SDXL VAE [48]；所有权重均冻结。每个阶段使用 30 步确定性去噪扩散隐式模型（DDIM）采样 [49]，无分类器引导系数为 5.0。所有方法都在一张 NVIDIA RTX 3090（24 GB）上运行。带 SHA-256 校验值的模型版本、配置与完整实现见公开代码仓库（见数据可用性）。

分析单位是简报（$N = 40$ 个纸盒）。我们对每个纸盒的三次种子运行取平均，并在同一简报上配对比较方法；没有排除任何纸盒或种子。配对差异的大部分方差（84.3%–100.0%）来自同一纸盒内不同种子之间（**S2 Table**），这支持在检验前对种子取平均。数据分析使用 Python 3.12.3、NumPy 2.1.3 与 SciPy 1.17.1，脚本为预注册的 [`code/dielinediff/analysis/step2_k3_stats.py`](https://github.com/Casey-sketch-cyber/ai-design/blob/c90327c98be6a73d16955a8bc23dd82086066288/code/dielinediff/analysis/step2_k3_stats.py)。比较采用配对 Wilcoxon 符号秩检验 [50]，在预设的检验族内做 Holm 校正 [51]，$\alpha = 0.05$。主要检验族包括与三个主要平面基线的比较（SDR、LPIPS 更低和出血填充更高用单侧检验，`v1` 用双侧检验）、与另外三个基线的比较、CLIPScore 非劣效检验，以及消融比较（双侧）；**S1 Data** 列出了全部检验族。A9、A11 和 A12 各有一项比较缺少拼贴盲评指标。我们对可用的 53 个 $p$ 值进行 Holm 校正，检验族大小仍按预设的 56 项计算。每项检验都用一万次配对符号翻转加以印证 [52,53]。我们报告配对均值差与 Hodges–Lehmann 位移 [54]，以及盒级偏差校正加速（BCa）95% 置信区间（CI）[55]。当配对差的 95% 下界高于 −0.05 时，CLIPScore 判定为非劣效。当 DieLineDiff 的均值及其 95% 上界都不超过最低基线均值的 1.2 倍（1.343，来自 `B2-regional-M` 的 1.119）时，`v1` 判定为非劣效。**S4 Table** 中双侧折痕指标的比较为探索性分析，未做多重校正。**S1 Data** 包含全部检验统计量与全精度校正后的 $p$ 值。

### 4.2 与基线的比较

在全部七个方法中，DieLineDiff 的接缝最连续、印刷出血最完整（**表 1**、**图 3**）。与提示词匹配的平面基线 `B2-regional-M` 相比，七缝 SDR 从 4.93 降至 1.84，且在全部 40 个测试纸盒上都更低（均值差 −3.09，BCa 95% CI [−3.37, −2.84]，Holm $p = 1.1 \times 10^{-11}$）。接缝 LPIPS 从 0.391 降至 0.365，出血填充率从 33.1% 升至 52.0%。与三个平面基线的九项主要比较在 Holm 校正后全部显著，在 12 边 SDR 与单准则出血定义下依然显著（**S1 Table**）。由于 `B2-regional-M` 接收完全相同的提示词，这些提升来自在折叠拓扑中生成，而非提示词措辞。

**表 1. 留出测试集上与六个平面及三维基线的比较（$N = 40$ 份简报，每盒对三个种子取平均；除 raw OOG 外均为 `preflight` 输出）。**

| 指标 | DieLineDiff | B2-regional-M | B2-regional | B2-post | B2 | Paint3D | SyncMVD |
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

*注*：粗体为每项指标的最佳值，下划线为次佳值。星号表示该基线显著劣于 DieLineDiff（Holm 校正的配对 Wilcoxon 检验，$p < 0.05$，$N = 40$）；`B2-regional-M` 的次要指标未做检验。经 `preflight` 后，所有方法的翼片图案边缘泄漏均为 0.0%（**S1 Table**）。

【图 3：**留出测试集上的接缝、出血与耗时比较（$N = 40$ 份简报）。** （A）七缝 SDR（越低越好）。（B）七缝 LPIPS（越低越好）。（C）双准则出血填充率 `M3`（越高越好）。（D）在一张 RTX 3090 上的每盒耗时（越低越好）。柱高为 40 个纸盒的均值（每盒先对三个种子取平均），DieLineDiff 为彩色，基线为灰色；误差线为盒级 BCa 95% CI。星号表示该基线显著劣于 DieLineDiff（Holm 校正的 Wilcoxon 检验，$p < 0.05$）。】
> 图件链接：[Release PNG 预览（paper-figures-v5）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig3.png)

多视角三维纹理生成会破坏纸盒接缝，也无法填充平面出血。`Paint3D` 与 `SyncMVD` 的七缝 SDR 分别为 8.06 与 17.19，约为 DieLineDiff 的四倍和九倍（**图 4**、**S2 Fig**）。由于三维投影没有平面出血区域，它们的出血填充率降到 33.2% 和 6.5%。跨接缝边缘连续性呈现同样的规律：DieLineDiff 的 `M2` 为 0.310，任何基线都不超过 0.115。DieLineDiff 的速度也约为两个三维方法的两倍（每盒 54.7 s，对比 105.7 s 与 110.2 s）。

【图 4：**四份留出简报的接缝、出血与折痕裁块。** 取自 `E01-012` 与 `E01-014`（连续环绕）以及 `E01-011` 与 `E01-013`（非连续）的裁块（种子 42），在四个 18 mm 窗口中比较 DieLineDiff、`B2-regional-M`、`B2-post`、`Paint3D` 与 `SyncMVD`：`L–B` 环绕接缝、`R–T` 盖面接缝、3 mm 出血边缘与 `B–R` 原生折线。所有裁块以相同物理比例显示，不做插值；刻度线标示接缝、折线或裁切线。】
> 图件链接：[Release PNG 预览（paper-figures-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig4.png)

这些提升没有以牺牲提示词遵循或可印刷性为代价。DieLineDiff 通过了全部三项 CLIPScore 非劣效检验（0.681），面间重复度低于平面区域基线（`M4` 0.798 对 0.853），`raw` 色域外像素保持在 0.015%，而 `B2` 为 1.8%，`Paint3D` 为 2.9%。它的 HPS v2 与 ImageReward 分数高于两个区域基线和两个三维方法，但低于 `B2-post` 与 `B2`。接缝与出血优势对连续和非连续设计都成立（**S2 Table**）。

DieLineDiff 在一个指标上表现较差，即单侧折痕指数 `v1`：它的得分为 1.455，`B2-regional-M` 为 1.119，未达到预设的非劣效界值 1.343。该得分最常由 `B–R` 折线旁略密的纹理决定（34.2% 的盒–种子运行）。由于 `v1` 不计入折痕淡化，**S1 Text** 另外衡量了淡化。DieLineDiff 是七个方法中模糊折线侧最少的：9.3%，而 `B2-regional-M` 为 15.8%，`SyncMVD` 与 `Paint3D` 分别为 56.3% 和 67.8%。

### 4.3 消融研究

三个组件贡献了大部分接缝与出血提升（**表 2**、**图 5**）。去掉循环填充（`A1`）使环绕接缝上的色差增加到三倍以上，从 4.35 升至 14.78 $\Delta E_{00}$。把基于冻结侧环的盖面生成换成 MultiDiffusion 窗口平均（`A2`），七缝 SDR 从 1.84 升至 6.52，每盒多耗时 37.0 s。把出血缓冲区压成白色（`A4`），出血填充率从 52.0% 降至 29.4%。这些效应都出现在 40 个测试纸盒中的至少 39 个上。

**表 2. 留出测试集上的单因素消融（$N = 40$ 份简报）。每行改变 DieLineDiff 的一个组件，并报告该组件针对的指标。**

| 消融 | 对 DieLineDiff 的改动 | 指标 | 消融均值 | DieLineDiff 均值 | 均值差 [BCa 95% CI] | Holm $p$ | 结论 |
| --------- | ------------------ | --------------- | --------: | -----------: | ----------------- | -----------: | ---------- |
| A1 | 去掉循环填充 | L–B ΔE00 ↓ | 14.78 | **4.35** | +10.43 [+9.11, +11.58] | $1.2 \times 10^{-10}$ | 保留 |
| A2 | MultiDiffusion 窗口 | 7-seam SDR ↓ | 6.52 | **1.84** | +4.68 [+4.44, +4.96] | $1.0 \times 10^{-10}$ | 保留 |
| A3 | 侧环统一用正面提示词 | Side CLIPScore ↑ | **0.706** | 0.695 | +0.011 [−0.001, +0.023] | 1.000 | 中性 |
| A4 | 出血缓冲区压成白色 | M3 Bleed (%) ↑ | 29.4 | **52.0** | −22.7 [−23.9, −21.5] | $1.0 \times 10^{-10}$ | 保留 |
| A5 | 去掉后期 CMYK 投影 | Raw OOG (%) ↓ | 0.018 | **0.015** | +0.003 [+0.000, +0.010] | 1.000 | 中性 |
| A6 | 加入 StyleAligned 共享 | Cap 6 ΔE00 ↓ | 5.99 | **5.29** | +0.70 [+0.61, +0.81] | $1.0 \times 10^{-10}$ | 排除 |
| A7 | 恢复 3 mm 盖面间隙 | Cap 6 ΔE00 ↓ | 11.17 | **5.29** | +5.89 [+5.36, +6.43] | $1.0 \times 10^{-10}$ | 保留 |
| A8 | 仅用谐波填充 | One-sided v1 ↓ | 1.834 | **1.455** | +0.379 [+0.297, +0.479] | $1.2 \times 10^{-10}$ | 保留 |
| A9 | 盖面提示词不含版式词 | Cap 6 ΔE00 ↓ | 5.46 | **5.29** | +0.17 [+0.14, +0.20] | $2.9 \times 10^{-9}$ | 保留 |
| A10 | 去掉盖面纹理增强 | 顶盖/侧环纹理比（→ 1） | 0.740 | **1.050** | −0.310 [−0.333, −0.288] | $1.0 \times 10^{-10}$ | 保留 |
| A11 | 加入 SEGA 引导 | Time (s/box) ↓ | 56.6 | **54.7** | +1.9 [+1.9, +2.0] | $1.0 \times 10^{-10}$ | 排除 |
| A12 | 去掉边缘稀疏度门控 | 7-seam LPIPS ↓ | 0.367 | **0.365** | +0.003 [+0.001, +0.007] | 0.297 | 局部 |
| A13 | 未触发门控的盖面也做词清理 | One-sided v1 ↓ | 1.462 | **1.455** | +0.007 [+0.000, +0.032] | 1.000 | 中性 |

*注*：粗体为两个均值中较好者。均值差为消融变体的均值减去 DieLineDiff 的均值。顶盖/侧环纹理比是顶盖纹理能量除以侧面纹理能量，接近 1 表示盖面与侧面同样细致。结论：*保留*，该组件属于 DieLineDiff，去掉它会损害目标指标；*排除*，该候选附加模块有害或无益，不予采用；*中性*，无显著效应；*局部*，效应仅出现在该组件起作用的纸盒上。**S3 Table** 给出每组消融的全部检验指标。

【图 5：**留出测试集上的消融结果（$N = 40$ 份简报）。** （A）七缝 SDR（越低越好）。（B）双准则出血填充率 `M3`（越高越好）。（C）盖面六缝 $\Delta E_{00}$（越低越好）。每根柱为 DieLineDiff（彩色）或某一单因素消融 `A1`–`A13`（灰色）在 40 个纸盒上的均值；误差线为 BCa 95% CI，虚线标示 DieLineDiff 的数值。星号表示在预设消融检验中经 Holm 校正后与 DieLineDiff 差异显著（**S3 Table**）。】
> 图件链接：[Release PNG 预览（paper-figures-v5）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/Fig5.png)

在盖面阶段内部，紧贴冻结侧环、高频初始化与纹理增强各有作用。在盖面周围恢复 3 mm 间隙（`A7`）使盖面接缝色差增加一倍以上，从 5.29 升至 11.17 $\Delta E_{00}$。只用谐波填充初始化盖面（`A8`）使盖面内部纹理损失约五分之四，`v1` 从 1.455 升至 1.834。去掉纹理增强（`A10`）后，顶盖只保留侧面纹理的 74%，而完整方法为 105%。不含版式词的盖面提示词（`A9`）对盖面接缝的影响较小但一致（+0.17 $\Delta E_{00}$）。

其余消融说明哪些附加模块没有帮助。用 StyleAligned 在侧环与盖面之间共享注意力（`A6`）在每个纸盒上都使盖面接缝变差，每盒多耗时 6.0 s、多占约 1 GiB 显存。SEGA 引导（`A11`）每盒多耗时 1.9 s，没有可测的收益。去掉后期 CMYK 投影（`A5`）几乎不改变色域外比例，因为农产品简报本身指定的就是可印刷的配色。边缘稀疏度门控（`A12`）只影响它被触发的七个纸盒，侧环统一提示词（`A3`）与对未触发门控的盖面做词清理（`A13`）均无显著效应。

### 4.4 在未见产品品类上的泛化

在十个画面更暗、对比更强的未见食品品类上，DieLineDiff 保持了接缝与出血优势（**表 3**）。它的七缝 SDR 为 1.54，而平面基线都高于 6.0；出血填充率为 51.2%；每盒耗时仍为 54.6 s。薄弱环节是盖面旁的折痕。在这些高对比提示词下，盖面一侧的折线侧发生淡化（`F–T(T)` 模糊率 90.0%，`B–Btm(Btm)` 为 70.0%；**S4 Table**），使双侧折痕不平衡度 $d$ 升至 1.028，而 `B2-regional-M` 为 0.566。

**表 3. 10 份未见食品品类简报上的结果（`S2-001` 至 `S2-010`，种子 7777，`preflight` 输出；描述性）。**

| 方法 | 7-seam SDR ↓ | 7-seam LPIPS ↓ | M3 Bleed (%) ↑ | One-sided v1 ↓ | Mean $d$ ↓ | Blur Rate (%) ↓ | CLIPScore ↑ | Time (s) ↓ |
| ---------------- | ----------: | ----------: | ---------: | ----------: | -------: | --------: | ----------: | -------: |
| DieLineDiff | **1.54** | **0.408** | **51.2** | 1.690 | 1.028 | [31.0]{.underline} | [0.641]{.underline} | 54.6 |
| B2-regional-M | [6.07]{.underline} | [0.423]{.underline} | 9.8 | **1.024** | **0.566** | **30.0** | 0.582 | [43.1]{.underline} |
| B2-regional | [6.07]{.underline} | 0.433 | 9.0 | [1.040]{.underline} | [0.621]{.underline} | [31.0]{.underline} | 0.586 | [43.1]{.underline} |
| B2-post | 6.63 | 0.466 | [45.1]{.underline} | 1.097 | 1.324 | 58.0 | **0.683** | **14.1** |

*注*：粗体为每列最佳值，下划线为次佳值。**S4 Table** 给出逐折线的折痕中位数。

## 5. 结论

DieLineDiff 表明，只要围绕折叠拓扑来组织冻结的文生图模型，就能直接在印刷坐标中生成纸盒画面：侧面作为一个循环侧环，盖面以冻结侧环为条件，出血作为开放画布。在 40 份留出简报上，与使用完全相同提示词的平面基线相比，这一做法消除了大部分接缝不连续，出血填充率提高约 19 个百分点。消融把这些提升归因于循环填充、基于冻结侧环的盖面生成与开放出血缓冲区，并表明加入 StyleAligned 或 SEGA 引导没有帮助。由于该方法无需训练，每盒耗时不到一分钟、显存 10.3 GiB，乡村合作社和小型设计工作室可以在一张桌面 GPU 上起草配准好的刀版。

仍有两处薄弱环节，都在折痕处。`B–R` 折线旁的纹理略密，使单侧折痕指数 `v1` 偏高；在高对比提示词下，盖面一侧的折痕会淡化，最可能的原因是增强后的盖面内部与受保护的 3 mm 带之间的纹理落差（**S1 Text**）。侧环相位正则化与更柔和的增强掩码是自然的下一步，把侧环加盖面的分解推广到自动锁底盒、屋顶盒等其他纸盒结构也是如此。

## 数据可用性

Zenodo 已为基准数据与复现代码预留 DOI [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557)，记录将在论文发表时公开。[归档源代码](https://github.com/Casey-sketch-cyber/ai-design/tree/a62274c45e1225a3b532b4e77222d70b0aafb9ff)标明了归档所用的确切版本。模型版本、校验值、配置与运行命令记录在仓库的 `code/README.md` 中。

## 致谢

Claude（Anthropic）协助审查研究设计和代码、绘制图件及修订稿件。Codex（OpenAI）协助编写实验代码和统计脚本、归档数据及排版。Gemini（Google）协助起草和翻译稿件。作者审阅了文字和图件，并将根据归档输出重新计算的结果与实验日志逐一核对。

在准备本研究稿件的过程中，作者使用 GPT-6 翻译和润色了部分文字。使用该工具后，作者已根据需要审阅和修改相关内容，并对所发表文章的内容承担全部责任。

## 参考文献

1. Silayoi P, Speece MW. The importance of packaging attributes: a conjoint analysis approach. Eur J Mark. 2007. doi: 10.1108/03090560710821279
2. Rundh B. Packaging design: creating competitive advantage with product packaging. Br Food J. 2009. doi: 10.1108/00070700910992880
3. Gao Z, Li Z. A tea packaging design method based on artificial intelligence generated content. J Eng Des. 2025. doi: 10.1080/09544828.2025.2489647
4. Liu X, Liu C, Guo K, Chen Z. An AI-Based Human–Computer Collaborative Packaging Design Method: A Case Study of Biscuit Packaging. IEEE Access. 2026. doi: 10.1109/access.2026.3723820
5. Zhao Z, Wang X, Wang M, Zhang X, Song W. Research on the application and evaluation of Mongolian saddle culture in kumis packaging design based on AIGC. Humanit Soc Sci Commun. 2026. doi: 10.1057/s41599-026-06948-z
6. Rombach R, Blattmann A, Lorenz D, Esser P, Ommer B. High-Resolution Image Synthesis with Latent Diffusion Models. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2022. pp. 10674–10685. doi: 10.1109/cvpr52688.2022.01042
7. Podell D, English Z, Lacey K, Blattmann A, Dockhorn T, Müller J, et al. SDXL: Improving Latent Diffusion Models for High-Resolution Image Synthesis. Twelfth International Conference on Learning Representations (ICLR). 2024 pp. 22275–22287. Available from: https://proceedings.iclr.cc/paper_files/paper/2024/hash/081b08068e4733ae3e7ad019fe8d172f-Abstract-Conference.html
8. Bar-Tal O, Yariv L, Lipman Y, Dekel T. MultiDiffusion: Fusing Diffusion Paths for Controlled Image Generation. Proceedings of the 40th International Conference on Machine Learning. PMLR; 2023 pp. 1737–1752. Available from: https://proceedings.mlr.press/v202/bar-tal23a.html
9. Kalischek N, Oechsle M, Manhardt F, Henzler P, Schindler K, Tombari F. CubeDiff: Repurposing Diffusion-Based Image Models for Panorama Generation. Thirteenth International Conference on Learning Representations (ICLR). 2025 pp. 57134–57146. Available from: https://proceedings.iclr.cc/paper_files/paper/2025/hash/c9ef471a579197c4ed99df2aa542ce97-Abstract-Conference.html
10. Zeng X, Chen X, Qi Z, Liu W, Zhao Z, Wang Z, et al. Paint3D: Paint Anything 3D With Lighting-Less Texture Diffusion Models. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2024. pp. 4252–4262. doi: 10.1109/cvpr52733.2024.00407
11. Liu Y, Xie M, Liu H, Wong T-T. Text-Guided Texturing by Synchronized Multi-View Diffusion. ACM SIGGRAPH Asia. 2024. pp. 1–11. doi: 10.1145/3680528.3687621
12. Song Q, Bai Z. Sustainable Application and Evaluation of the Novel Stingray Model in Non-Heritage Packaging: The Case of Clay Sculptures in Joon County. Appl Sci (Basel). 2025. doi: 10.3390/app15116033
13. Wu H. Fuzzy Logic and Deep Learning for Brand Attention: A Consumer-Centric Approach to Product Packaging Design. IEEE Access. 2025. doi: 10.1109/access.2025.3596858
14. Hsu H, He X, Peng Y, Kong H, Zhang Q. PosterLayout: A New Benchmark and Approach for Content-Aware Visual-Textual Presentation Layout. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2023. pp. 6018–6026. doi: 10.1109/cvpr52729.2023.00583
15. Tuo Y, Xiang W, He J-Y, Geng Y, Xie X. AnyText: Multilingual Visual Text Generation and Editing. Twelfth International Conference on Learning Representations (ICLR). 2024 pp. 20307–20323. Available from: https://proceedings.iclr.cc/paper_files/paper/2024/hash/fb8e5f198c7a5dcd48860354e38c0edc-Abstract-Conference.html
16. Tuo Y, Geng Y, Bo L. AnyText2: Visual Text Generation and Editing With Customizable Attributes. arXiv:2411.15245 [Preprint]. 2024 [cited 10 Dec 2026]. Available from: https://arxiv.org/abs/2411.15245. doi: 10.48550/arxiv.2411.15245
17. Gao Y, Lin Z, Liu C, Zhou M, Ge T, Zheng B, et al. PosterMaker: Towards High-Quality Product Poster Generation with Accurate Text Rendering. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2025. pp. 8083–8093. doi: 10.1109/cvpr52734.2025.00757
18. Zhang L, Agrawala M. Transparent Image Layer Diffusion using Latent Transparency. ACM Trans Graph. 2024. doi: 10.1145/3658150
19. Zhang L, Rao A, Agrawala M. Adding Conditional Control to Text-to-Image Diffusion Models. IEEE/CVF International Conference on Computer Vision (ICCV). 2023. pp. 3813–3824. doi: 10.1109/iccv51070.2023.00355
20. Jung S. Visually Sustainable but Spatially Broken? A Two-Level Assessment of How Generative AI Encodes Sustainable Urban Design Principles. Sustainability. 2026. doi: 10.3390/su18062943
21. Jiménez ÁB. Mixture of Diffusers for scene composition and high resolution image generation. arXiv:2302.02412 [Preprint]. 2023 [cited 10 Dec 2026]. Available from: https://arxiv.org/abs/2302.02412. doi: 10.48550/arxiv.2302.02412
22. Kim Y, Lee J, Kim J-H, Ha J-W, Zhu J-Y. Dense Text-to-Image Generation with Attention Modulation. IEEE/CVF International Conference on Computer Vision (ICCV). 2023. pp. 7667–7677. doi: 10.1109/iccv51070.2023.00708
23. Feng M, Liu J, Cui M, Xie X. Diffusion360: Seamless 360 Degree Panoramic Image Generation based on Diffusion Models. arXiv:2311.13141 [Preprint]. 2023 [cited 10 Dec 2026]. Available from: https://arxiv.org/abs/2311.13141. doi: 10.48550/arxiv.2311.13141
24. Zhang C, Wu Q, Gambardella CC, Huang X, Phung D, Ouyang W, et al. Taming Stable Diffusion for Text to 360° Panorama Image Generation. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2024. pp. 6347–6357. doi: 10.1109/cvpr52733.2024.00607
25. Frolov S, Moser BB, Dengel A. SpotDiffusion: A Fast Approach for Seamless Panorama Generation Over Time. IEEE/CVF Winter Conference on Applications of Computer Vision (WACV). 2025. pp. 2073–2081. doi: 10.1109/wacv61041.2025.00208
26. Madar O, Fried O. Tiled Diffusion. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2025. pp. 7795–7804. doi: 10.1109/cvpr52734.2025.00730
27. Rodríguez-Pardo C, Casas D, Garcés E, López-Moreno J. TexTile: A Differentiable Metric for Texture Tileability. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2024. pp. 4439–4449. doi: 10.1109/cvpr52733.2024.00425
28. Lugmayr A, Danelljan M, Romero A, Yu F, Timofte R, Van Gool L. RePaint: Inpainting using Denoising Diffusion Probabilistic Models. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2022. pp. 11451–11461. doi: 10.1109/cvpr52688.2022.01117
29. Avrahami O, Fried O, Lischinski D. Blended Latent Diffusion. ACM Trans Graph. 2023. doi: 10.1145/3592450
30. Meng C, He Y, Song Y, Song J, Wu J, Zhu J-Y, et al. SDEdit: Guided Image Synthesis and Editing with Stochastic Differential Equations. Tenth International Conference on Learning Representations (ICLR). 2022 pp. 13781–13813. Available from: https://iclr.cc/virtual/2022/poster/6268
31. Pérez P, Gangnet M, Blake A. Poisson image editing. ACM Trans Graph. 2003. doi: 10.1145/882262.882269
32. Burt PJ, Adelson EH. A multiresolution spline with application to image mosaics. ACM Trans Graph. 1983. doi: 10.1145/245.247
33. Hertz A, Voynov A, Fruchter S, Cohen-Or D. Style Aligned Image Generation via Shared Attention. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2024. pp. 4775–4785. doi: 10.1109/cvpr52733.2024.00457
34. Brack M, Friedrich F, Hintersdorf D, Struppek L, Schramowski P, Kersting K. SEGA: Instructing Text-to-Image Models using Semantic Guidance. Advances in Neural Information Processing Systems (NeurIPS). 2023. pp. 25365–25389. doi: 10.52202/075280-1102
35. Richardson E, Metzer G, Alaluf Y, Giryes R, Cohen-Or D. TEXTure: Text-Guided Texturing of 3D Shapes. ACM SIGGRAPH. 2023. pp. 1–11. doi: 10.1145/3588432.3591503
36. Chen DZ, Siddiqui Y, Lee H-Y, Tulyakov S, Nießner M. Text2Tex: Text-driven Texture Synthesis via Diffusion Models. IEEE/CVF International Conference on Computer Vision (ICCV). 2023. pp. 18512–18522. doi: 10.1109/iccv51070.2023.01701
37. Cao T, Kreis K, Fidler S, Sharp N, Yin K. TexFusion: Synthesizing 3D Textures with Text-Guided Image Diffusion Models. IEEE/CVF International Conference on Computer Vision (ICCV). 2023. pp. 4146–4158. doi: 10.1109/iccv51070.2023.00385
38. Zhang H, Pan Z, Zhang C, Zhu L, Gao X. TexPainter: Generative Mesh Texturing with Multi-view Consistency. ACM SIGGRAPH Conference (SIGGRAPH). 2024. pp. 1–11. doi: 10.1145/3641519.3657494
39. Cheng W, Mu J, Zeng X, Chen X, Pang A, Zhang C, et al. MVPaint: Synchronized Multi-View Diffusion for Painting Anything 3D. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2025. pp. 585–594. doi: 10.1109/cvpr52734.2025.00063
40. Zhang R, Isola P, Efros AA, Shechtman E, Wang O. The Unreasonable Effectiveness of Deep Features as a Perceptual Metric. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2018. pp. 586–595. doi: 10.1109/cvpr.2018.00068
41. Hessel J, Holtzman A, Forbes M, Le Bras RJ, Choi Y. CLIPScore: A Reference-free Evaluation Metric for Image Captioning. EMNLP. 2021. pp. 7514–7528. doi: 10.18653/v1/2021.emnlp-main.595
42. Wu X, Hao Y, Sun K, Chen Y, Zhu F, Zhao R, et al. Human Preference Score v2: A Solid Benchmark for Evaluating Human Preferences of Text-to-Image Synthesis. arXiv:2306.09341 [Preprint]. 2023 [cited 10 Dec 2026]. Available from: https://arxiv.org/abs/2306.09341. doi: 10.48550/arxiv.2306.09341
43. Xu J, Liu X, Wu Y, Tong Y, Li Q, Ding M, et al. ImageReward: Learning and Evaluating Human Preferences for Text-to-Image Generation. Advances in Neural Information Processing Systems (NeurIPS). 2023. pp. 15903–15935. doi: 10.52202/075280-0700
44. Wu Z, Song J-S. DesignCritic: Confidence-Banded Calibration and Principle-Aware Auditing for AI-Generated Graphic Design Evaluation. IEEE Access. 2026. doi: 10.1109/access.2026.3730226
45. European Color Initiative (ECI). ISOcoated_v2_eci.icc (FOGRA39 Offset Coated CMYK ICC Profile). European Color Initiative standard ICC profile; 2007 [cited 10 Dec 2026]. Available from: https://eci.org/
46. Sharma G, Wu W, Dalal EN. The CIEDE2000 color-difference formula: Implementation notes, supplementary test data, and mathematical observations. Color Res Appl. 2005;30: 21–30. doi: 10.1002/col.20070
47. Oquab M, Darcet T, Moutakanni T, Vo HV, Szafraniec M, Khalidov V, et al. DINOv2: Learning Robust Visual Features without Supervision. Transactions on Machine Learning Research. 2024 [cited 10 Dec 2026]. Available from: https://openreview.net/forum?id=a68SUt6zFt
48. Bohan OB. sdxl-vae-fp16-fix: Modified SDXL Variational Autoencoder for FP16 Precision. Hugging Face model repository; 2023 [cited 10 Dec 2026]. Available from: https://huggingface.co/madebyollin/sdxl-vae-fp16-fix/tree/207b116dae70ace3637169f1ddd2434b91b3a8cd
49. Song J, Meng C, Ermon S. Denoising Diffusion Implicit Models. Ninth International Conference on Learning Representations (ICLR). 2021 pp. 14205–14224. Available from: https://iclr.cc/virtual/2021/poster/2804
50. Wilcoxon F. Individual Comparisons by Ranking Methods. Biometr Bull. 1945;1: 80–83. doi: 10.2307/3001968
51. Holm S. A Simple Sequentially Rejective Multiple Test Procedure. Scand Stat Theory Appl. 1979;6: 65–70. Available from: https://www.jstor.org/stable/4615733
52. Phipson B, Smyth GK. Permutation P-values Should Never Be Zero: Calculating Exact P-values When Permutations Are Randomly Drawn. Stat Appl Genet Mol Biol. 2010. doi: 10.2202/1544-6115.1585
53. Dror R, Baumer G, Shlomov S, Reichart R. The Hitchhiker’s Guide to Testing Statistical Significance in Natural Language Processing. Annual Meeting of the Association for Computational Linguistics (ACL). 2018. pp. 1383–1392. doi: 10.18653/v1/p18-1128
54. Hodges JL, Lehmann EL. Estimates of Location Based on Rank Tests. Ann Math Statist. 1963. doi: 10.1214/aoms/1177704172
55. Efron B. Better Bootstrap Confidence Intervals. J Am Stat Assoc. 1987. doi: 10.1080/01621459.1987.10478410

## 补充信息

**S1 Text. 折痕诊断：DieLineDiff 为何未达到单侧 `v1` 界值。** 折线主导、双侧折痕平衡、盖面侧淡化与事后 `v1` 敏感性扫描。

**S1 Table. 全部 20 个参评方法（DieLineDiff、六个基线与 `A1`–`A13`）在留出测试集（$N = 40$ 份简报）上的完整 `raw` 与 `preflight` 结果。**

**S2 Table. 留出测试集上的逐种子结果、连续与非连续设计的分组结果以及方差分解。**

**S3 Table. 留出测试集上全部 13 组消融（`A1`–`A13`）的统计结果与盖面/侧环纹理比。**

**S4 Table. 折痕诊断：七个对比方法与三组消融的单侧 `v1` 与双侧折痕平衡、分组能量比、探索性配对比较、折线主导、压力测试中位数与事后分带能量分解。**

**S1 Data. 最小底层数据集：60 份结构化简报、逐盒与逐折线侧评测表、配对统计输出以及事后分带能量分解表。** 数据集预留 DOI 为 [10.5281/zenodo.25077557](https://doi.org/10.5281/zenodo.25077557)。

【S1 Fig：70 × 45 × 160 mm RTE 刀版到 1280 × 1024 px 侧环画布与 2× 盖面画布的坐标配准。】
> 图件链接：[Release PNG 预览（paper-figures-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S1_Fig.png)

【S2 Fig：**更多接缝与出血裁块。** 留出简报 `E01-015`、`E01-016` 与稀疏边缘简报 `E01-047`（种子 42），以及压力测试简报 `S2-001` 与 `S2-002`（种子 7777），排布方式同图 4。】
> 图件链接：[TEST 板 Release PNG 预览（paper-figures-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_TEST.png) · [压力测试板 Release PNG 预览（paper-figures-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_Stress.png)

【S3 Fig：**折痕诊断。** （A）七个对比方法在侧面折线侧与盖面折线侧上的模糊折线侧比例（$E/R < 0.5$；$N = 40$ 份留出简报）。（B、C）在八份留出简报上的事后 `v1` 敏感性扫描（种子 42；未采用任何扫描设置）。（B）无引导对照、八种引导方案与仅端点对照的平均 `v1`。（C）八种方案下参考带（$R$）与近折痕带（$E$）纹理幅度均方根的配对变化。】
> 图件链接：[Release PNG 预览（paper-figures-v5）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v5/S3_Fig.png)
