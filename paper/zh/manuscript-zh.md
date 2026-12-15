# DieLineDiff：面向折叠包装接缝与出血连续性的印刷约束扩散方法

Tianhua Zhao^1^, Zhantu Liang^2,3^\*

^1^ 沈阳工学院艺术与传媒学院，抚顺 113122，中国

^2^ 中国科学院深圳先进技术研究院，深圳 518055，中国

^3^ 深圳职业技术大学超声技术研究所，深圳 518055，中国

\* 通讯作者。电子邮箱：liangzhantu@szpu.edu.cn

## 摘要

折叠纸盒在印刷时采用平面二维刀版（flat two-dimensional die-line），其各个版面在三维折叠后必须对齐，同时画面需干净地延伸至印刷出血边（print-bleed margin）内。平面扩散模型会在折叠后才相邻的非邻接接缝处打断画面，并截断出血边缘。多视角三维网格纹理生成方法的推理耗时大约翻倍，同时会引入严重的近折痕模糊（near-crease blurring），且平面出血覆盖率较低。本文提出 DieLineDiff，一种基于冻结 Stable Diffusion XL（SDXL）的免训练（training-free）推理管线，将图像生成直接与纸盒折叠拓扑对齐。该方法先将四个侧面生成为一个连续侧环，并为印刷出血留出空间，随后依次将侧环画面延展到顶盖和底盖，并调整颜色以适应印刷。在单张消费级图形处理器上，基于 40 份留出乡村农产品包装设计简报开展客观评测（每盒耗时 54.7 s），DieLineDiff 将非原生七缝色阶比（non-native seven-seam color-step ratio）降至 1.84，并将双准则印刷出血填充率（dual-criterion print-bleed fill）提升至 52.0%。它在所有主要接缝与出血指标上均在统计意义上优于全部 6 个平面及多视角基线方法，13 组受控消融实验则分离出循环填充、顺序盖面外绘和出血缓冲区模块如何驱动这些提升。在单侧折痕条带指数（one-sided crease strip index）上，DieLineDiff（1.455）未达到非劣效界值（non-inferiority margin，1.343），反映出其中一条侧折线附近存在轻度的近折痕纹理集中——该局限性已在讨论部分及补充信息中说明。

## 1. 引言

折叠纸盒——尤其是反向插口盒（reverse-tuck-end，RTE）——是零售食品与乡村农产品供应链中的标准主包装容器。包装视觉图形对产品差异化与消费者识别具有重要影响 [1,2]。因此，近期研究探索利用生成式人工智能（AI）加速地域特色产品的包装创意构思 [3–7]。然而，商业胶版印刷无法直接使用透视效果图（perspective mockups）。实际生产需要一份精确配准的平面二维（2D）刀版图集（die-line atlas），包含六个可印刷版面、连续的外部印刷出血边、白色无印刷糊口（glue flap）、无图案的纯色插舌（tuck flap）与防尘翼（dust flap）、无光照纯漫反射表面色（flat lighting-free albedo）以及青、品红、黄、黑（CMYK）四色油墨可印刷的颜色。正如近期设计审计研究所指出的，视觉上看似合理的生成结果在转向实际生产时，往往会违背操作规范与空间有效性规则 [8]。因此，打通生成式视觉图稿与印前就绪刀版之间的鸿沟，需要将折叠拓扑与印前约束直接嵌入图像合成过程。

通用二维扩散模型与平面版式生成管线难以满足上述折叠约束，因为它们把展开后的印张当作普通平面图像处理。潜在扩散模型（如 Stable Diffusion XL，简称 SDXL）[9,10]、结构条件适配器（如 ControlNet）[11] 以及版式或文字渲染系统 [12–16] 都将每个版面边界视为孤立的平面边缘。因此，在平面刀版上彼此分离的版面，一旦折叠成三维（3D）纸盒就会在接缝处突然断裂，尤其是在水平环绕接缝（wraparound sleeve seam）和六条盖侧接缝（cap-to-side seams）上。多区域采样器——例如 MultiDiffusion [17]、Mixture of Diffusers [18] 与 DenseDiffusion [19]——可在平面画布上协调分区提示词，但重叠窗口加权平均会模糊接缝区域，且无法解决三维邻接关系。同样，扩散图像补全（diffusion inpainting）[20,21] 与全景或平铺扩散方法（panoramic or tiled diffusion）[22–27] 面向的是均匀球面或周期性纹理，而非带有外部印刷出血的非对称多面纸盒。

多视角三维网格纹理生成管线在原理上能够约束三维表面邻接，但应用于折叠纸盒时会引入几何、耗时与评测上的不匹配。代表性框架——包括 TEXTure [28]、Text2Tex [29]、TexFusion [30]、Paint3D [31]、SyncMVD [32]、TexPainter [33] 与 MVPaint [34]——将环绕视角的扩散渲染图投影到三维网格上。对于正交折角纸盒，斜向相机视角很可能促成了我们在基准评测中观测到的严重近折痕纹理淡化（near-crease texture fading）。此外，三维网格投影缺乏在折叠表面之外合成平面外切出血延伸区的机制。这些多视角管线在同一张消费级图形处理器（GPU）上的运行速度也大约是拓扑对齐二维生成方法的两倍慢（在 RTX 3090 上每盒约 106–110 s，而拓扑对齐方法约 55 s）。与此同时，常规视觉质量与设计审计指标 [35–39] 并不直接评测折叠接缝对齐度或外切印刷出血延续性，这促使我们需要建立专门的物理印前基准。

在本研究中，我们提出 **DieLineDiff**，一种基于冻结 SDXL 的免训练管线，在潜空间中直接编码三维纸盒折叠拓扑与二维印前出血边距（**图 1**）。我们的核心思路是将纸盒生成拆分为两个拓扑对齐的阶段，从而同时避免平面边界断裂与重叠窗口平均模糊。第一阶段将四个竖直侧版面作为一个整体圆柱侧环生成：它将水平循环填充应用于 U 形去噪网络（UNet）及变分自编码器（VAE）的全部卷积层，通过分面区域交叉注意力为各版面路由专属提示词，并在裁切线外保留开放的垂直出血缓冲区。第二阶段将该侧环冻结为只读上下文，以两倍局部解析度且零光晕间隙（zero halo gap）的方式顺序外绘顶盖与底盖。每个盖面均融合了谐波加高频纹理初始化、边缘稀疏度门控、单侧各向同性潜空间纹理增强（single-sided isotropic latent texture uplift）以及后期 CMYK 查找表（lookup-table，LUT）投影。与平面基线不同，DieLineDiff 直接配准全部七条非原生三维接缝（non-native 3D seams）与外部出血边缘；与三维网格纹理生成不同，它原生运行在平面印前坐标系上，且耗时仅为前者的一半左右。

【图 1：刀版折叠拓扑与真实失效模式对比。左：反向插口盒（RTE）刀版结构示意图，橙色标示七条非原生三维接缝，虚线标示五条原生平面折线，浅蓝色标示 3 mm 外部印刷出血边。中：DieLineDiff 在按规则选定的留出测试纸盒（`E01-012`，随机种子 42）上的归档 `preflight` 输出等轴测折叠渲染图。右：取自同一留出测试纸盒（`E01-012`，随机种子 42，冻结 `preflight` 输出）在两个相同物理观察窗口上的未修饰原像素裁块——`L–B` 水平环绕接缝（左列，橙色刻度线）与 3 mm 外部印刷出血边缘（右列，蓝色刻度线）——对比提示词匹配的平面区域基线（`B2-regional-M`，上行）、多视角三维纹理生成方法（`Paint3D`，中行）与 DieLineDiff（下行），并附通过/未通过标记。所有裁块严格采用整数倍最近邻像素复制放大，不做平滑插值，以对齐物理显示比例。】
> 图件链接：[Release 高清 TIFF（paper-figures-claude-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/Fig1.tif) · [可编辑 PPTX](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/fig1.pptx) · [仓库内 PNG 预览（注：该 Release 未单独上传 PNG）](https://github.com/Casey-sketch-cyber/ai-design/blob/main/paper/figures/claude/fig1/fig1-preview.png)

在单张 RTX 3090 GPU 上针对 40 份留出乡村农产品包装设计简报进行客观评测，DieLineDiff 相比全部六个平面及多视角基线方法，显著降低了非原生接缝不连续性并提高了印刷出血填充率。本文作出两项可验证的贡献：

1. **免训练的拓扑对齐生成管线**：我们在冻结 SDXL 上无需微调构建了 DieLineDiff，将非原生七缝色阶比降至 1.84（六个基线为 4.91–17.19），同时在单张 24 GB GPU 上以每盒 55 s 以内的耗时将双准则印刷出血填充率提升至 52.0%。

2. **物理基准与 13 组消融研究**：我们在 4 px/mm 物理网格上发布了一套可复现的 60 份 RTE 包装简报基准，简报、代码与归档输出见数据可用性声明中的链接。13 组受控消融实验将起核心作用的拓扑与盖面纹理驱动模块同中性或起反作用的附加模块清晰区分开来。

## 2. 材料与方法

### 2.1 反向插口盒刀版几何与折叠拓扑

我们基于标准化的 RTE 折叠纸盒对折叠包装合成任务建模，其外部尺寸为 70 mm（长）× 45 mm（宽）× 160 mm（高）。纸板厚度为 0.45 mm，印刷出血边距为 3.0 mm，糊口与插舌延伸 12.0 mm，防尘翼延伸 20.0 mm。将该纸盒展开至平面印张后，形成六个可印刷版面——左侧面（`L`）、正面（`F`）、右侧面（`R`）、背面（`B`）、顶盖（`T`）和底盖（`Btm`）——以及结构性糊口、插舌与防尘翼（**S1 Fig**）。

在三维折叠形态下，六个版面沿 12 条双侧棱边相接。然而在平面刀版图上，只有 **5 条原生平面折线（native planar folds）**（`F–L`、`F–R`、`B–R`、`F–T` 与 `B–Btm`）共享连续像素边界。其余 **7 条非原生三维接缝（non-native 3D seams）** 在平面图集上彼此分离：其中一条水平环绕接缝（`L–B`）闭合四面侧环桶身，另外六条盖侧接缝分别将 `T` 连接到 `L`、`R`、`B`，以及将 `Btm` 连接到 `L`、`R`、`F`。面向生产的纸盒视觉图稿必须在全部 12 条折叠边上保持视觉连续，同时填满 3.0 mm 外部出血边，保持糊口纯白无印刷，并使插舌与防尘翼不出现杂散图案。

### 2.2 DieLineDiff 免训练架构

DieLineDiff 完全在推理阶段运行，使用冻结的预训练权重：SDXL 1.0 基础模型（`fp16`）[10]、9 通道 SDXL 1.0 图像补全 UNet（`diffusers/stable-diffusion-xl-1.0-inpainting-0.1`）以及 `fp16` 安全的 VAE（`madebyollin/sdxl-vae-fp16-fix`）[40]。每个去噪阶段均采用 30 步确定性去噪扩散隐式模型（DDIM）采样 [41]，无分类器引导尺度（classifier-free guidance scale）设为 5.0。与单次生成整张平面刀版或对重叠分块取平均的做法不同，DieLineDiff 执行两阶段管线（**图 2**）。完整公式与 SHA-256 权重校验和归档于 **S1 Text**。

【图 2：DieLineDiff 免训练管线架构。从左至右基于冻结 SDXL（雪花图标）：结构化包装设计简报（彩色色条代表 `F`、`L/R` 与 `B` 的分面提示词）进入第一阶段（圆柱侧环阶段），通过分面区域交叉注意力、浅蓝色开放垂直出血缓冲区以及水平循环填充（底部蓝色环绕箭头跨过虚线竖直原生折线，在内部连接橙色 `L–B` 边缘），将四个竖直侧版面合成为单一闭合环带。第二阶段将侧环冻结为只读上下文（挂锁图标），以零光晕间隙顺序外绘每个 2× 盖面核心区；内部虚线矩形标示 3.0 mm 近折痕保护带，底部模块图标依次示意谐波加高频纹理初始化、5.0 mm 边缘稀疏度门控与盖面纹理增强。最终输出拼接为平面 `preflight` 刀版图集（白色糊口及按简报主色纯色平涂的插舌与防尘翼），四个 CMYK 圆点代表后期 CMYK LUT 色域投影。】
> 图件链接：[Release 高清 TIFF（paper-figures-claude-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/Fig2.tif) · [可编辑 PPTX](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-claude-v2/fig2.pptx) · [仓库内 PNG 预览（注：该 Release 未单独上传 PNG）](https://github.com/Casey-sketch-cyber/ai-design/blob/main/paper/figures/claude/fig2/fig2-preview.png)

#### 2.2.1 基于水平循环填充的圆柱侧环阶段

标准二维卷积在画布左右边缘执行零填充，从而切断了圆柱形的 `L–B` 环绕接缝。同时，在平面裁切线外施以白墙截断（white-wall clamping）会阻碍画面进入 3.0 mm 出血区域。

为解决上述边界失效，我们将 `L–F–R–B` 按比例排布在单张与潜空间对齐的 1280 × 1024 像素（160 × 128 潜空间网格）侧环画布上。盒身带上下方各保留 10–12 mm 无约束的开放垂直出血缓冲区，不做白墙截断。在该阶段中，我们临时修补冻结 UNet 与 VAE 中的每一个 `nn.Conv2d` 和 `Downsample2D` 层（实现细节见 **S1 Text**）：每个被修补的层沿水平轴应用循环填充，同时沿垂直轴保持原生零填充。我们同时关闭 VAE 分块解码（VAE tiling），使整条侧环作为单一圆柱画布整体解码；空间分面区域交叉注意力则将各版面专属提示词（`F`、共享的 `L/R` 与 `B`）路由到各自对应的列区间。

该圆柱侧环阶段以零参数代价在 `L–B` 环绕接缝上强制实现了水平连续性；与此同时，开放的垂直缓冲区允许图案自然越过裁切边流入印刷出血区域。

#### 2.2.2 紧贴冻结侧环的盖面布局与外切出血直接搬运

同步 MultiDiffusion 窗口平均 [17] 通过融合重叠的去噪轨迹来协调盖面与侧面，但这种平均会在接缝带产生模糊并大幅增加耗时。反之，若在每个盖面四周保留 3.0 mm 未受条件约束的出血光晕区，则会使盖面图形与相邻侧壁脱离联系。

为此，DieLineDiff 将第一阶段生成的侧环图像与潜空间张量冻结为只读上下文。对于每个盖面（`T` 与 `Btm`），我们构建局部 2× 放大尺度的补全画布，让矩形盖面核心区以零光晕间隙直接紧贴其四条旋转对齐后的 16 潜格冻结侧环条带。在最终刀版图集拼接阶段，每条非原生盖侧边所需的 3.0 mm 外切出血直接按原生实体解析度从相邻冻结侧版面中裁取搬运。

冻结侧环可防止跨盖面边界的相互覆盖，并消除 3 mm 不连续光晕带；直接从侧环向盖面裁取出血则进一步确保全部六条非原生盖侧边达到像素级精确配准。

#### 2.2.3 谐波加高频纹理初始化与边缘稀疏度路由

从随机噪声或纯谐波插值（harmonic interpolation）[42] 初始化的图像补全虽能平滑衔接低频边缘色调，却容易使盖面内部过度平滑；反过来，向原本设计为洁净、稀疏的边缘强行注入稠密纹理续绘，则会产生杂乱的拼贴伪影。

为兼顾两类风格，我们首先由四条冻结侧环条带计算覆盖盖面核心区的谐波填充，随后注入从同一组条带中提取并按距离加权的多尺度高频纹理残差（1× 尺度下 $\sigma = 14$ px，即 2× 尺度下 28 px）[43]。在去噪开始前，边缘稀疏度门控（margin-sparsity gate）测量盖面外缘 5.0 mm 范围内的冻结侧环边缘纹理密度。边缘密度低于 0.15 的盖面被路由至稀疏边缘续绘提示词，并关闭纹理增强；其余盖面则使用去边框续绘提示词（de-bordered continuation prompt，在词边界上自动去除与正向简报关键词冲突的负向词），并基于冻结的 9 通道 SDXL 图像补全模型以强度 0.85 运行 SDEdit [44]。

这种初始化策略既能在盖面内部播下高频纹理结构，又能使洁净留白风格的包装保持整洁。

#### 2.2.4 单侧各向同性潜空间纹理增强

即使经过高频初始化，迭代补全仍倾向于在盖面中心区域相对于周围侧壁衰减精细纹理能量。

在常规盖面去噪的第 6–22 步（步幅 2），我们施加单侧各向同性潜空间纹理增强（后文简称为“盖面纹理增强”，cap texture uplift；完整公式见 **S1 Text**）。在每个生效步中，我们根据 UNet 噪声预测估计干净潜变量，并在屏蔽掉 3.0 mm 近折痕保护带后计算盖面内部的局部高频标准差，再将其与 9–12 mm 冻结侧环参考带的高频标准差进行对比。凡是盖面纹理低于侧环参考之处，均施加按 $\gamma = 0.40$ 缩放的零均值增强项，并将引导后的潜变量映射回 DDIM 噪声预测。

这一单侧引导在不改动冻结侧环、也不直接修改受保护的 3.0 mm 折痕带的前提下，恢复了盖面与侧环之间均衡的内部纹理密度。

#### 2.2.5 后期 CMYK LUT 投影与统一印前规范化

不受约束的红、绿、蓝（RGB）色彩空间扩散可能生成超出胶版印刷 CMYK 色域的颜色，并在结构翼片上渗漏杂散图案。为在不扭曲早期构图的前提下促进可印刷性，我们依据胶印用国际色彩联盟（ICC）格式的配置文件 `ISOcoated_v2_eci.icc`（FOGRA39，相对色度意图并启用黑场补偿）[45]，构建了一个冻结的 33³ 三线性 RGB 至色域内 RGB 查找表（LUT）。在去噪最后 30% 的步骤中（步幅 3），将解码得到的干净潜变量图像以 0.20 的强度轻柔混合向该 LUT 投影（**S1 Text**）。

在导出阶段，所有参评方法——包括 DieLineDiff、全部六个基线与全部 13 组消融——均接受完全相同的统一确定性印前规范化处理（unified deterministic prepress normalization，`preflight`）。该步骤将版面外部背景与糊口重置为纯白色，同时用简报指定的平面主色纯色填充插舌与防尘翼，而全部六个可印刷版面与出血像素保持完全不变。同时记录规范化前（`raw`）与规范化后（`preflight`）的输出，使所有方法的色域合规性与翼片洁净度完全透明。

### 2.3 基准数据集、基线方法与消融实验组

我们在以乡村农产品为核心的结构化包装设计简报集上评测全部方法（归档于 **S1 Data** 与公开数据仓库）。每份简报规定产品类别、地域视觉风格、主色十六进制色值、分面提示词（`front`、`side`、`top`）以及二元的环绕连续性标志。其中 10 份简报（`E01-001` 至 `E01-010`）构成用于管线设计的开发集（development set）。按预登记的划分，其余 40 份简报（`E01-011` 至 `E01-050`）全部留作测试。样本量由这一固定基准确定，10 个乡村农产品品类各留出 4 份（茶叶、小米、大米、蜂蜜、香菇、果干、杂粮、花椒、荞麦与板栗），均匀分为 20 份连续环绕设计与 20 份非连续设计。每份测试简报在三个固定随机种子（42、1234 与 2026）下评测，每个方法共产生 120 次盒-种子运行。为进行描述性域外压力测试（out-of-domain stress testing），我们还在随机种子 7777 下评测了 10 份未见食品品类简报（`S2-001` 至 `S2-010`），涵盖冷链海鲜、米酒、陈醋、草本滋补品、酱油、山茶油、腐乳、藕粉、腊肉与干海带。

我们在相同随机种子和统一 `preflight` 规范化条件下，将 DieLineDiff 与六个基线方法进行对比。其中三个为作用于平面刀版的主要平面基线：第一，`B2-post` 将平面 SDXL + Canny ControlNet [11] 与后处理 CMYK LUT 投影结合；第二，`B2-regional` 在平面 SDXL 中加入分面区域交叉注意力；第三，**提示词匹配的平面区域基线（`B2-regional-M`）** 接收与 DieLineDiff 完全一致的去重分面正负提示词，从而将几何与采样机制从提示词措辞中剥离出来。另外三个辅助基线进一步拓宽对比范围：不带后处理 LUT 的平面 SDXL + ControlNet（`B2`）、同步多视角三维纹理生成（`SyncMVD`）[32] 以及无光照三维纹理生成（`Paint3D`）[31]。

为隔离各个设计要素的作用，我们在全部 40 份测试简报和三个种子上运行了 13 组单因素消融实验（`A1–A13`，**表 2**）。侧环与架构消融包括关闭循环填充（`A1`）、改用同步 MultiDiffusion 重叠窗口（`A2`）、将侧面提示词合并为单一正面提示词（`A3`）、恢复白墙截断（`A4`）以及关闭后期 CMYK LUT（`A5`）。盖面阶段消融包括恢复 3.0 mm 盖面光晕间隙（`A7`）、移除高频纹理播撒（`A8`）、取消去边框盖面提示词（`A9`）、关闭盖面纹理增强（`A10`）、关闭边缘稀疏度门控（`A12`）以及对未触发门控的常规盖面施加词级清理（`A13`）。另外两组变体测试了被 DieLineDiff 排除在外的候选免训练改动：StyleAligned 侧环至盖面注意力共享（`A6`）[46] 与 SEGA 语义引导（`A11`）[47]。

### 2.4 客观评价指标

所有物理指标均在标准化的 4.0 px/mm 图集网格上计算（精确公式与代码模块映射见 **S1 Text**）。本评测严格客观，不涉及人类受试者、个人数据或动物实验对象；因此机构伦理审查与知情同意不适用。

**接缝连续性（Seam continuity）。** 跨越七条非原生三维接缝（并同时核查全部 12 条棱边），我们计算接缝不连续比（Seam Discontinuity Ratio，`SDR`，越低越好）。`SDR` 将 0.5 mm 跨缝平均 CIEDE2000 色差阶跃 [48] 除以版面内部相邻像素色差变化（下限截断为 1.0 $\Delta E_{00}$）。我们将 `SDR` 与 5.0 mm 跨缝条带的学习感知图像块相似度（Learned Perceptual Image Patch Similarity，`LPIPS` v0.1，AlexNet 骨干；距离越低，相似度越高）[35] 配对报告，同时报告水平环绕缝色差（`L–B` $\Delta E_{00}$）、六条盖侧缝色差（`cap 6-seam` $\Delta E_{00}$）以及跨缝显著梯度连续性（`M2`，越高越好，在 4.0 mm 带宽内计算）。

**印刷出血与可印刷性（Print bleed and printability）。** 双准则出血填充率（`M3`，越高越好）衡量 3.0 mm 外部出血像素中同时通过两项检查的比例：颜色连续性（$\Delta E_{00} \le 9.0$ 且无白边光晕）以及向外图案延续而非落入纯色平底陷阱。我们还记录单准则出血填充率、白边光晕率（white-halo rate）、`raw` 状态下 CMYK 超色域像素占比（`OOG%`）、`raw` ICC 往返色差 $\Delta E_{00}$ 以及 `preflight` 后的翼片图案边缘泄漏率（插舌与防尘翼内部相邻像素亮度阶跃超过 0.10 的比例）。

**折痕保真度（单侧与双侧，Crease fidelity）。** 沿五条原生折线的每一侧（每盒共 10 个折线侧），令 $E$ 表示 0–3 mm 近折痕条带内沿折线方向的一阶差分纹理能量，令 $R$ 表示 9–12 mm 内部参考条带内对应的纹理能量。**单侧折痕条带指数（one-sided crease strip index，`v1`，越低越好）** 对每一侧计算 $1 + \max(0, E - R) / (R + (3/255)^2)$，对每条折线两侧取均值，再取全部五条折线的最大值。因此，`v1` 会惩罚近折痕纹理过密（$E > R$），但会把所有纹理淡化的一侧（$E \le R$）一律截断为下界 1.0。为对称检视两种现象，我们在同一批归档 `preflight` 输出上计算了两项**描述性双侧折痕指标（descriptive two-sided crease descriptors）**：盒级平均绝对对数能量比 $d = |\log(E/R)|$（越低表示对称性越紧密）与**近折痕模糊率（near-crease blur rate）**（满足 $E/R < 0.5$ 的折线侧占比）。针对分组能量比（八条侧环折线侧、两条盖面折线侧或全部 10 侧），我们报告两种聚合口径：**观测级聚合（observation-level aggregation，O）** 直接对所有“盒×种子×侧”观测行取中位数，而**盒均值聚合（box-averaged aggregation，B）** 先在每个盒-侧上对三个种子求算术平均再取中位数。

**护栏与算力指标（Guardrail and compute metrics）。** 提示词遵循度由 `CLIPScore` 衡量（越高越好，非劣效界值 −0.05）[36]。学习型美学代理分数通过人类偏好评分第二版（Human Preference Score v2，`HPS v2`） [37] 与 `ImageReward` [38] 记录，并严格视作自动化模型评分而非人类偏好。跨面视觉重复度（`M4`，越低越好）计算各版面之间的 DINOv2-small 余弦相似度 [49]。每盒挂钟耗时（秒/盒）与显存（video random-access memory，VRAM）峰值占用（GiB）均在单张 NVIDIA RTX 3090（24 GB）上实测记录。

### 2.5 统计分析与可复现性

统计推断以简报为单位（$N = 40$ 盒）。我们先在每盒内对三个种子的测量取均值，再按同一份简报配对比较不同方法。20 种方法各自的 120 个预登记盒–种子组合均纳入数值分析。未剔除任何盒或种子，也未移除任何异常值。方差分解证实，配对的接缝、出血与条带差值方差中有 84.3%–100.0% 来自盒内不同种子之间（**S2 Table**）。

我们使用 Python 3.12.3、NumPy 2.1.3 和 SciPy 1.17.1，以预登记的 [`code/dielinediff/analysis/step2_k3_stats.py`](https://github.com/Casey-sketch-cyber/ai-design/blob/c90327c98be6a73d16955a8bc23dd82086066288/code/dielinediff/analysis/step2_k3_stats.py) 脚本进行分析。采用配对 Wilcoxon 符号秩检验 [50]，在预先指定的各比较家族内以 $\alpha = 0.05$ 进行 Holm 多重校正 [51]。针对三个主要基线（`B2-regional`、`B2-post` 和 `B2-regional-M`），12 项比较组成一个家族，其中对七缝 SDR 和 LPIPS 的降低、出血填充率的提高作单侧检验，对 `v1` 的差异作双侧检验。三项原窗口指标另成一个 9 项比较家族。针对三个辅助基线（`B2`、`SyncMVD` 和 `Paint3D`），四个主要终点和另外 13 个终点共同构成一个 51 项比较家族。`CLIPScore` 的非劣效检验以 −0.05 为界值，分别对相对于 `B2-regional`、`B2-post` 和 `B2` 的配对差值作单侧检验，三项同属一个家族。预登记的判定标准要求配对均值差的 95% 置信下限高于 −0.05。消融比较采用双侧检验。其 Holm 家族保留了全部 56 项预登记比较，其中 3 项缺少贴片判读标签，53 项可评估。

配对差值为零时不计入秩和，并列时取平均秩。我们用 10,000 次配对符号翻转置换检验交叉核验符号秩检验的结果 [52,53]。报告配对均值差和 Hodges–Lehmann 位移估计 [54]，并以盒为重抽样单位计算偏差校正加速（bias-corrected and accelerated，BCa）95% 置信区间（confidence intervals，CIs）[55]。`v1` 的非劣效判据要求 DieLineDiff 的均值及其 95% 置信上限均不高于最低基线均值的 1.2 倍（`B2-regional-M` 均值为 1.119，对应界值为 1.343）。双侧折痕指标（`d`、模糊率、$E/R$ 与折线主导占比）作描述性报告。补充材料中关于 `d` 与模糊率的盒级配对比较（**S4 Table**、**S1 Data**）属于**未预先指定的探索性分析**，报告未校正的双侧 Wilcoxon $p$ 值。**S1 Data** 中的 `metrics/step2-stats.json` 给出符号秩统计量（`w_plus`、`w_minus`）和全精度的校正 $p$ 值。所有模型权重、简报与代码版本均以 SHA-256 哈希值固定（**S1 Text**）。

## 3. 结果

### 3.1 DieLineDiff 在全部六个基线上降低了非原生接缝不连续性并提升了印刷出血填充率

在 40 份留出乡村农产品简报上，DieLineDiff 在每一项主要接缝与出血对比中均优于全部三个主要平面基线（`B2-regional-M`、`B2-regional` 与 `B2-post`，**表 1**、**图 3**）。DieLineDiff 的非原生七缝 `SDR` 降至 1.84，而提示词匹配的平面基线 `B2-regional-M` 为 4.93，DieLineDiff 在全部测试盒上胜出（均值差 −3.09，BCa 95% CI [−3.37, −2.84]，Holm $p = 1.1 \times 10^{-11}$）。DieLineDiff 的跨缝感知距离（`7-seam LPIPS`）为 0.365，三个基线依次为 `B2-regional-M` 的 0.391（Holm 校正 $p = 0.001597$）、`B2-regional` 的 0.395（$p = 0.0003959$）和 `B2-post` 的 0.458（$p = 4.457 \times 10^{-11}$）。双准则印刷出血填充率（`M3`）提高至 52.0%，超出 `B2-regional-M` 近 19 个百分点，超出 `B2-post` 逾 7 个百分点（Holm $p \le 2.4 \times 10^{-5}$）。在原始 12 缝与单准则出血定义下，全部九项对比依然显著（**S1 Table**）。因此，即使跨方法完全匹配提示词，将潜空间拓扑与纸盒折叠几何对齐仍能带来一致的连续性收益。

**表 1. 留出测试基准对比：DieLineDiff 与六个二维平面及三维多视角基线方法（$N = 40$ 份独立简报，每盒对三个种子取均值，除 `Raw OOG (%)` 外均为 `preflight` 主结果）。**

| 方法（Method） | 7-seam SDR ↓ | 7-seam LPIPS ↓ | M3 Bleed (%) ↑ | M2 Edge ↑ | L–B ΔE00 ↓ | Cap 6 ΔE00 ↓ | One-sided v1 ↓ | CLIPScore ↑ | HPS v2 ↑ | ImageReward ↑ | M4 Repeat ↓ | Raw OOG (%) ↓ | Time (s) ↓ | VRAM (GiB) ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **DieLineDiff** | **1.84** | **0.365** | **52.0** | **0.310** | **4.35** | **5.29** | 1.455 | 0.681 | 0.234 | −1.616 | 0.798 | 0.015 | 54.7 | 10.27 |
| B2-regional-M | 4.93\* | 0.391\* | 33.1\* | 0.083 | 15.06 | 14.28 | **1.119** | 0.639 | 0.231 | −1.772 | 0.853 | 0.120 | 43.1 | 10.21 |
| B2-regional | 4.91\* | 0.395\* | 32.5\* | 0.081\* | 14.85\* | 14.02\* | 1.136 | 0.645 | 0.232 | −1.719 | 0.853\* | 0.115 | 43.1 | 10.21 |
| B2-post | 6.78\* | 0.458\* | 44.7\* | 0.115\* | 14.78\* | 14.67\* | 1.297 | 0.695 | **0.239** | −1.470 | 0.787 | **0.000** | 14.2 | 9.70 |
| B2 | 6.76\* | 0.458\* | 44.6\* | 0.115\* | 14.83\* | 14.72\* | 1.298 | **0.695** | **0.239** | **−1.467** | 0.787 | 1.805\* | **14.0** | 9.70 |
| Paint3D | 8.06\* | 0.430\* | 33.2\* | 0.040\* | 12.94\* | 11.74\* | 1.189 | 0.690 | 0.225 | −1.677 | 0.702 | 2.897\* | 105.7\* | **4.12** |
| SyncMVD | 17.19\* | 0.478\* | 6.5\* | 0.063\* | 35.24\* | 18.02\* | 1.358 | 0.649\* | 0.222\* | −1.933\* | **0.686** | 0.030 | 110.2\* | 4.89 |

*注*：粗体标示每列的最佳数值。星号（\*）标示经 Holm 校正的成对 Wilcoxon 符号秩检验显著劣于 DieLineDiff 的基线（$p < 0.05$，$N = 40$）。`B2-regional-M` 的次要指标为描述性结果。所有方法在 `preflight` 后的翼片图案边缘泄漏率均为 0.0%（**S1 Table**）。原始逐盒数据记录归档于 **S1 Data** 与公开数据仓库。

【图 3：七种方法在主留出测试基准上的对比（$N = 40$ 份独立简报）。各分图分别对比：（A）非原生七缝色阶比（`SDR`，越低越好）；（B）七缝感知距离（`LPIPS`，越低越好）；（C）双准则 3 mm 印刷出血填充率（`M3`，越高越好）；（D）单盒 RTX 3090 耗时与七缝 `SDR` 散点关系。数据点表示 40 盒均值（每盒对三个种子取均值），误差线为盒级 BCa 95% 置信区间；图 A–C 中的星号表示相对 DieLineDiff 的 Holm 校正 Wilcoxon $p < 0.05$。】
> 图件链接：[Release PNG 预览（paper-figures-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig3.png)

DieLineDiff 在全部九项接缝与出血检验中也超越了三个辅助基线（`B2`、`SyncMVD` 与 `Paint3D`，Holm $p \le 1.0 \times 10^{-4}$；**表 1**、**图 4**、**S2 Fig**）。多视角三维网格纹理管线在正交纸盒接缝处表现出严重不连续性，`Paint3D` 的七缝 `SDR` 超过 DieLineDiff 的四倍，`SyncMVD` 超过九倍。DieLineDiff 的跨缝边缘连续性（`M2`）达到 0.310——相对每一个基线均在全部测试盒上胜出——而两个三维基线均跌破 0.07。由于三维投影缺乏平面外切出血支持，`SyncMVD` 的出血填充率跌至 6.5%，`Paint3D` 为 33.2%。因此，直接在拓扑对齐的二维刀版坐标系上合成，能够同时规避多视角三维投影带来的接缝色阶跃变与出血丢失。

【图 4：四个物理检测窗口上的定性原像素对比。取自四份按规则选定的留出测试简报（连续环绕：`E01-012` 与 `E01-014`；非连续：`E01-011` 与 `E01-013`；随机种子 42，归档 `preflight` 输出）的未修饰裁块，在四个 18 mm 窗口——`L–B` 环绕接缝、`R–T` 盖侧接缝、3 mm 外部出血边缘与 `B–R` 原生折线——对比 DieLineDiff、`B2-regional-M`、`B2-post`、`Paint3D` 与 `SyncMVD`。为在不做平滑插值的前提下对齐物理显示比例，原像素严格按整数倍最近邻复制放大：6.4 px/mm 网格（DieLineDiff、`B2-regional-M`）为 2×，128/31 px/mm 网格（`B2-post`、`Paint3D`、`SyncMVD`）为 3×。窗口框外细刻度指示接缝、折线或裁切线位置，不遮挡像素。】
> 图件链接：[Release PNG 预览（paper-figures-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/Fig4.png)

接下来我们检验这些结构增益是否在不同简报类型上均成立，并满足语义、色域与算力护栏要求（**表 1**、**S1–S2 Tables**）。按连续性分层检视测试简报证实，无论是连续环绕设计（$n = 20$）还是版面独立设计（$n = 20$），DieLineDiff 均保持清晰的接缝与出血优势，且在画面需跨折线连续环绕时 `LPIPS` 收益更为显著（**S2 Table**）。DieLineDiff 通过了全部三项 `CLIPScore` 非劣效检验（0.681），将跨面视觉重复度（`M4`）降至低于平面区域基线（相对 `B2-regional` 的 Holm $p = 4.6 \times 10^{-6}$），并将 `raw` 超色域像素控制在 0.015%，而 `B2` 与 `Paint3D` 均超过 1.8%。在学习型偏好代理分数（`HPS v2` 与 `ImageReward`）上，DieLineDiff 高于 `B2-regional-M`、`Paint3D` 与 `SyncMVD`，但低于不受拓扑约束的单画布 `B2-post`。最后，DieLineDiff 每盒运行耗时 54.7 s（RTX 3090 峰值显存 10.27 GiB），速度约为 `SyncMVD` 与 `Paint3D` 的两倍。综合以上核验，接缝与出血上的优势均严格满足语义、可印刷性与单 GPU 算力约束。

### 3.2 13 组受控消融实验分离出接缝、出血与盖面纹理增益的架构驱动因素

DieLineDiff 内部究竟是哪些模块真正驱动了这些改进？覆盖全部 40 份测试简报的单因素消融表明，三项拓扑与缓冲区设计主导了主要的接缝与出血收益（**表 2**、**图 5**、**S3 Table**）。移除水平循环填充（`A1`）会切断环绕接缝，使 `L–B` $\Delta E_{00}$ 上升 +10.43（39/40 盒变差，Holm $p = 1.2 \times 10^{-10}$）。用同步 MultiDiffusion 重叠窗口平均替代顺序冻结侧环盖面外绘（`A2`），会使七缝 `SDR` 恶化 +4.68、`LPIPS` 恶化 +0.119，并使每盒耗时增加 37.0 s（全部 40 盒，Holm $p = 1.0 \times 10^{-10}$）。恢复白墙截断（`A4`）会使 `M3` 出血填充率骤降 22.7 个百分点，并使白边光晕伪影扩大逾 30 个百分点（全部 40 盒，Holm $p = 1.0 \times 10^{-10}$）。因此，循环环绕、只读顺序盖面外绘与开放垂直出血缓冲区共同构成了 DieLineDiff 的结构主干。

**表 2. 留出测试集上相对 DieLineDiff 的单因素组件消融结果（$N = 40$ 份独立简报；正位移表示消融变体的指标数值更高）。**

| 消融编号（Ablation） | 干预组件（Intervened Component） | 主要诊断指标（Primary Diagnostic Metric） | 消融均值（Ablation Mean） | DieLineDiff 均值（DieLineDiff Mean） | 均值差 [BCa 95% CI] | Holm $p$ | 结论（Outcome） |
| --- | --- | --- | ---: | ---: | --- | ---: | --- |
| A1 | 移除水平循环填充（Remove circular X-padding） | L–B ΔE00 ↓ | 14.78 | 4.35 | +10.43 [+9.11, +11.58] | $1.2 \times 10^{-10}$ | 保留（Retained） |
| A2 | MultiDiffusion 重叠窗口（MultiDiffusion overlapping windows） | 7-seam SDR ↓ | 6.52 | 1.84 | +4.68 [+4.44, +4.96] | $1.0 \times 10^{-10}$ | 保留（Retained） |
| A3 | 侧环改用单一正面提示词（Single front prompt on side ring） | Side CLIPScore ↑ | 0.706 | 0.695 | +0.011 [−0.001, +0.023] | 1.000 | 中性（Neutral） |
| A4 | 恢复白墙截断（Restore white-wall clamping） | M3 Bleed (%) ↑ | 29.4 | 52.0 | −22.7 [−23.9, −21.5] | $1.0 \times 10^{-10}$ | 保留（Retained） |
| A5 | 关闭后期 CMYK LUT 投影（Disable late CMYK LUT projection） | Raw OOG (%) ↓ | 0.018 | 0.015 | +0.003 [+0.000, +0.010] | 1.000 | 中性（Neutral） |
| A6 | 加入 StyleAligned K/V 共享（Add StyleAligned K/V sharing） | Cap 6 ΔE00 ↓ | 5.99 | 5.29 | +0.70 [+0.61, +0.81] | $1.0 \times 10^{-10}$ | 排除（Excluded） |
| A7 | 恢复 3 mm 盖面光晕间隙（Restore 3 mm cap halo gaps） | Cap 6 ΔE00 ↓ | 11.17 | 5.29 | +5.89 [+5.36, +6.43] | $1.0 \times 10^{-10}$ | 保留（Retained） |
| A8 | 仅谐波填充、无高频注入（Harmonic fill only, no high-pass） | One-sided v1 ↓ | 1.834 | 1.455 | +0.379 [+0.297, +0.479] | $1.2 \times 10^{-10}$ | 保留（Retained） |
| A9 | 移除去边框盖面提示词（Remove de-bordered cap prompts） | Cap 6 ΔE00 ↓ | 5.46 | 5.29 | +0.17 [+0.14, +0.20] | $2.9 \times 10^{-9}$ | 保留（Retained） |
| A10 | 关闭盖面纹理增强（Disable cap texture uplift） | Top cap/ring ratio | 0.740 | 1.050 | −0.310 [−0.333, −0.288] | $1.0 \times 10^{-10}$ | 保留（Retained） |
| A11 | 加入 SEGA 语义引导（Add SEGA semantic guidance） | Time (s/box) ↓ | 56.6 | 54.7 | +1.9 [+1.9, +2.0] | $1.0 \times 10^{-10}$ | 排除（Excluded） |
| A12 | 关闭 5 mm 边缘稀疏度门控（Disable 5 mm margin-sparsity gate） | 7-seam LPIPS ↓ | 0.367 | 0.365 | +0.003 [+0.001, +0.007] | 0.297 | 局部生效（Localized） |
| A13 | 对未触发门控盖面做词级清理（Word cleanup on un-gated caps） | One-sided v1 ↓ | 1.462 | 1.455 | +0.007 [+0.000, +0.032] | 1.000 | 中性（Neutral） |

*注*：完整的多指标消融统计（含胜/平/负盒数、置换检验 $p$ 值与底盖纹理比）见 **S3 Table**。`A6` 与 `A11` 测试了被 DieLineDiff 排除的候选附加模块；`A11` 未产生显著的盖面贴折边缘能量变化（Holm $p = 1.000$）。原始逐盒数据记录归档于 **S1 Data** 与公开数据仓库。

【图 5：13 组单因素组件消融的配对效应量（$N = 40$ 份留出测试简报）。横坐标为配对秩双列相关（$r \in [-1, 1]$）。圆点表示方向对齐的端点，正值代表消融后性能恶化；菱形表示无预设方向的四个双侧端点（`A6` 盖六缝 $\Delta E_{00}$、`A10` 顶盖与底盖相对于侧环的纹理能量比以及 `A11` 顶盖近折痕能量），按原始 `Ablation − DieLineDiff` 符号绘制。两类标记均以实心表示 Holm 校正 Wilcoxon $p < 0.05$，空心表示 $p \ge 0.05$。右侧文本列给出原始配对均值差（`Ablation − DieLineDiff`）与盒级 BCa 95% 置信区间（`A5` 超色域占比取 `raw`，其余全部端点取 `preflight`）。】
> 图件链接：[Release PNG 预览（paper-figures-v3）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v3/Fig5.png)

在顺序盖面阶段内部，紧贴条带拼接、高频播撒与盖面纹理增强各自都带来了显著增益（**表 2**、**S3 Table**）。在盖面四周恢复 3.0 mm 光晕间隙（`A7`）会使盖面六缝 $\Delta E_{00}$ 翻倍有余（全部 40 盒均值上升 +5.89）。移除多尺度高频纹理注入（`A8`，仅保留谐波填充）会使盖面内部纹理能量坍塌约五分之四，并使单侧 `v1` 膨胀 +0.379（Holm $p = 1.2 \times 10^{-10}$）。关闭盖面纹理增强（`A10`）会使顶盖与底盖相对于侧环的纹理比在全部测试盒上均下降约 0.30，同时使 `v1` 上升 +0.047（Holm $p = 2.0 \times 10^{-7}$）。移除去边框盖面提示词（`A9`）则引起较小但稳定的盖缝退化（+0.17 $\Delta E_{00}$，Holm $p = 2.9 \times 10^{-9}$）。由此可见，盖面视觉保真度需要把零光晕紧贴拼接与显式纹理初始化及内部增强相结合。

该消融组同样识别出了在冻结 SDXL 上起反作用、呈中性或仅局部生效的候选改动（**表 2**、**S3 Table**）。加入 StyleAligned 键/值注意力共享（`A6`）在每一盒上都恶化了盖面六缝 $\Delta E_{00}$，同时增加 6.0 s 耗时和近 1 GiB 显存。加入 SEGA 语义引导（`A11`）未带来任何边缘能量收益（Holm $p = 1.000$），却每盒增加 1.9 s 开销，从实证上证明了排除这两项改动的合理性。关闭后期 CMYK LUT 投影（`A5`）对 `raw OOG%` 仅引起微小且不显著的变化，这是因为我们的农产品简报原本即指定了可印刷色板。关闭边缘稀疏度门控（`A12`）仅在触发该门控的 7 份稀疏边缘盒上轻微恶化 `LPIPS`（Holm $p = 0.297$），而单提示词侧环条件（`A3`）与未触发门控时的词级清理（`A13`）在统计上均保持中性。将活跃驱动模块与无效变体区分开来，有助于准确厘清本方法实证收益的真正来源。

### 3.3 原生折线条带指数核查

在单侧原生折线折痕条带指数 `v1` 上，DieLineDiff 均值为 1.455（BCa 95% CI [1.376, 1.701]），未达到相对 `B2-regional-M`（1.119）设定的 1.343 非劣效界值（配对差值 +0.336，Holm $p = 2.1 \times 10^{-10}$；**表 1**、**S2 Table**）。在各折线中，`B–R` 最常取得最高分。120 次盒–种子运行中，该折线有 41 次（34.2%）达到最高分，表现为轻度近折痕纹理集中（**S4 Table**）。由于 `v1` 将每一条发生纹理淡化的折线侧（$E \le R$）一律截断为 1.0，它无法捕捉基线方法中普遍存在的近折痕纹理衰减。完整的描述性双侧折痕对称性分布、核查消融数据与受控开发集敏感性检验归档于 **S4 Table**、**S3 Fig** 与 **S1 Text**。

### 3.4 域外压力测试保持了接缝与出血优势，同时暴露出高对比提示词下的盖侧衰减

为描述性地探测模型在农产品测试域之外的表现，我们在 10 份未见食品品类简报（具有更暗色调与更高对比度图形，随机种子 7777）上将 DieLineDiff 与三个主要平面基线进行了对比（**表 3**、**S4 Table**、**S2 Fig**）。DieLineDiff 保持了其结构性接缝与出血优势，七缝 `SDR` 维持在 1.54（平面基线均超过 6.0），`M3` 出血填充率达 51.2%，单盒耗时仍为 54.6 s。然而在这些高对比度提示词下，折痕不对称性明显加剧：DieLineDiff 的 `v1` 升至 1.690，双侧指标 $d$ 升至 1.028（`B2-regional-M` 为 0.566），盖侧近折痕模糊率在 `F–T(T)` 上达到 90.0%、在 `B–Btm(Btm)` 上达到 70.0%（**S4 Table**）。因此，高对比度盖面过渡是当前管线在域外场景下最突出的薄弱环节。

**表 3. 10 份未见食品品类简报上的描述性域外压力测试（`S2-001` 至 `S2-010`，单一随机种子 7777，`preflight`）。**

| 方法（Method） | 7-seam SDR ↓ | 7-seam LPIPS ↓ | M3 Bleed (%) ↑ | One-sided v1 ↓ | Mean $d$ ↓ | Blur Rate (%) ↓ | CLIPScore ↑ | Time (s) ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DieLineDiff | 1.54 | 0.408 | 51.2 | 1.690 | 1.028 | 31.0 | 0.641 | 54.6 |
| B2-regional-M | 6.07 | 0.423 | 9.8 | 1.024 | 0.566 | 30.0 | 0.582 | 43.1 |
| B2-regional | 6.07 | 0.433 | 9.0 | 1.040 | 0.621 | 31.0 | 0.586 | 43.1 |
| B2-post | 6.63 | 0.466 | 45.1 | 1.097 | 1.324 | 58.0 | 0.683 | 14.1 |

*注*：结果为描述性统计（$n = 10$，单一随机种子；未做推断检验）。各折线压力测试中位数见 **S4 Table**。压力测试原始数据归档于 **S1 Data** 与公开数据仓库。

## 4. 讨论

### 4.1 与既有研究的关系及实践意义

DieLineDiff 在全景二维扩散与多视角三维网格纹理生成之间占据了一个务实的中间位置。全景与可平铺扩散方法 [22,23,25,26] 解决的是均质场景上的环向或周期性连续问题；相比之下，折叠纸盒将四面圆柱桶身与两个正交盖面、分面语义以及外部 3.0 mm 印刷出血耦合在一起。多视角三维纹理生成框架 [31,32,34] 通过环绕渲染强制三维邻接，但存在严重的近折痕淡化（很可能源于斜向视角）、缺失平面外切出血，且单盒耗时约为本方法的两倍。直接在拓扑对齐的二维刀版坐标系上运行，使耗时缩减约一半，同时将跨缝梯度连续性相对 `SyncMVD` 与 `Paint3D` 提升五至八倍。

对于乡村农业合作社与小型设计工作室而言，在单张 RTX 3090 上不到一分钟且仅需 10.3 GiB 显存即可完成免训练生成，使精确配准的刀版起草得以落地桌面级硬件。这将既有包装 AIGC 研究 [3,4,6] 从孤立的概念效果图推进至面向印刷配准的平面刀版图集。此外，我们的负向消融结果也提供了可操作的工程启示：加入 StyleAligned 跨阶段注意力（`A6`）在更高耗时与显存开销下反而恶化了盖面接缝，而 SEGA 语义引导（`A11`）增加了开销却未带来任何边缘收益，凸显了对每一个候选免训练引导模块进行实证检验的重要性。

### 4.2 局限性与研究范围

我们将 DieLineDiff 的真实方法局限性与本研究有意设定的范围边界区分如下：

1. **单侧 `v1` 未达非劣效界值及 `B–R` 近折痕纹理集中（方法局限性）**：DieLineDiff 在单侧条带指数 `v1` 上未通过非劣效检验，盒级最大值最常落在 `B–R` 折线上，该处存在轻度的近折痕纹理集中。由于 `v1` 标记纹理过密却忽略近折痕淡化，补充材料中的双侧分析与开发集核查（**S4 Table**、**S3 Fig**、**S1 Text**）表明，在冻结潜空间中压低 `v1` 会以牺牲折痕对称性与多样性为代价。未来工作应测试温和的侧环相位正则化，以在不引发近折痕淡化的前提下减轻 `B–R` 集中现象。

2. **与盖面纹理增强保护带相关的盖侧近折痕衰减（方法局限性）**：DieLineDiff 沿盖面折线表现出相对近折痕淡化，在高对比度压力测试提示词下尤为明显。探索性消融对比（**S4 Table**）与“在硬边界折痕保护掩码之外提升盖面内部纹理时引入边缘密度阶跃”的现象相吻合。柔化增强掩码的空间过渡边界是未来工作的明确方向。

3. **在可印刷色板上后期 LUT 边际收益有限（方法局限性）**：由于我们的农产品简报指定了柔和的可印刷色调，后期 CMYK LUT 投影（`A5`）仅使 `raw OOG%` 变化了 0.003 个百分点。在高饱和荧光色或广色域简报上验证色域投影效果仍有待开展。

4. **单一结构刀版几何（范围边界）**：全部实验均采用标准化的 70 × 45 × 160 mm RTE 折叠纸盒。将 DieLineDiff 推广至自动扣底盒、屋顶盒或极端长宽比盒型，需要重新参数化侧环与盖面的潜空间网格。

5. **仅限纯画面位图轨道（范围边界）**：文字排版、条形码与强制性食品标签版式有意留给确定性的矢量叠加阶段处理，而不由位图扩散生成。

6. **纯客观评测、未开展人类用户研究（范围边界）**：全部结论均建立在客观物理指标与基于模型的代理指标之上；我们不对人类主观视觉偏好或消费者行为作任何断言。

7. **单一硬件平台（范围边界）**：运行耗时与显存预算仅在单张 NVIDIA RTX 3090（24 GB）GPU 上完成基准测试。

## 致谢

**AI 工具使用披露：** 作者使用了三种 AI 助手。Claude（Anthropic）用于审查研究设计与代码，并绘制图件。Codex（OpenAI）用于编写实验代码和统计脚本、归档数据及投稿排版。Gemini（Google）用于起草与翻译手稿。全部实验由公开仓库中的脚本执行，每个报告数值均根据归档输出重新生成，并与实验日志核对。作者审阅并编辑了全部文字与图件，对论文内容承担全部责任。

## 参考文献

1. Silayoi P, Speece MW. The importance of packaging attributes: a conjoint analysis approach. European Journal of Marketing. 2007. doi:10.1108/03090560710821279
2. Rundh B. Packaging design: creating competitive advantage with product packaging. British Food Journal. 2009. doi:10.1108/00070700910992880
3. Gao Z, Li Z. A tea packaging design method based on artificial intelligence generated content. Journal of Engineering Design. 2025. doi:10.1080/09544828.2025.2489647
4. Song Q, Bai Z. Sustainable Application and Evaluation of the Novel Stingray Model in Non-Heritage Packaging: The Case of Clay Sculptures in Joon County. Applied Sciences. 2025. doi:10.3390/app15116033
5. Wu H. Fuzzy Logic and Deep Learning for Brand Attention: A Consumer-Centric Approach to Product Packaging Design. IEEE Access. 2025. doi:10.1109/access.2025.3596858
6. Liu X, Liu C, Guo K. An AI-Based Human–Computer Collaborative Packaging Design Method: A Case Study of Biscuit Packaging. IEEE Access. 2026. doi:10.1109/access.2026.3723820
7. Zhao Z, Wang X, Wang M, Zhang X, Song W. Research on the application and evaluation of Mongolian saddle culture in kumis packaging design based on AIGC. Humanities and Social Sciences Communications. 2026. doi:10.1057/s41599-026-06948-z
8. Jung S. Visually Sustainable but Spatially Broken? A Two-Level Assessment of How Generative AI Encodes Sustainable Urban Design Principles. Sustainability. 2026. doi:10.3390/su18062943
9. Rombach R, Blattmann A, Lorenz D, Esser P, Ommer B. High-Resolution Image Synthesis with Latent Diffusion Models. IEEE/CVF conference on computer vision and pattern recognition (CVPR). 2022. doi:10.1109/cvpr52688.2022.01042
10. Podell D, English Z, Lacey K, Blattmann A, Dockhorn T, Müller J, et al. SDXL: Improving Latent Diffusion Models for High-Resolution Image Synthesis. Twelfth International Conference on Learning Representations (ICLR). 2024 pp. 22275–22287. Available from: https://proceedings.iclr.cc/paper_files/paper/2024/hash/081b08068e4733ae3e7ad019fe8d172f-Abstract-Conference.html
11. Zhang L, Rao A, Agrawala M. Adding Conditional Control to Text-to-Image Diffusion Models. IEEE/CVF international conference on computer vision (ICCV). 2023. doi:10.1109/iccv51070.2023.00355
12. Hsu H, He X, Peng Y, Kong H, Zhang Q. PosterLayout: A New Benchmark and Approach for Content-Aware Visual-Textual Presentation Layout. IEEE/CVF conference on computer vision and pattern recognition (CVPR). 2023. doi:10.1109/cvpr52729.2023.00583
13. Tuo Y, Xiang W, He J-Y, Geng Y, Xie X. AnyText: Multilingual Visual Text Generation and Editing. Twelfth International Conference on Learning Representations (ICLR). 2024 pp. 20307–20323. Available from: https://proceedings.iclr.cc/paper_files/paper/2024/hash/fb8e5f198c7a5dcd48860354e38c0edc-Abstract-Conference.html
14. Tuo Y, Geng Y, Bo L. AnyText2: Visual Text Generation and Editing With Customizable Attributes. arXiv; 2024. doi:10.48550/arxiv.2411.15245
15. Zhang L, Agrawala M. Transparent Image Layer Diffusion using Latent Transparency. ACM Transactions on Graphics (SIGGRAPH). 2024. doi:10.1145/3658150
16. Gao Y, Lin Z, Liu C, Zhou M, Ge T, Zheng B. PosterMaker: Towards High-Quality Product Poster Generation with Accurate Text Rendering. IEEE/CVF conference on computer vision and pattern recognition (CVPR). 2025. doi:10.1109/cvpr52734.2025.00757
17. Bar-Tal O, Yariv L, Lipman Y, Dekel T. MultiDiffusion: Fusing Diffusion Paths for Controlled Image Generation. Proceedings of the 40th International Conference on Machine Learning. PMLR; 2023 pp. 1737–1752. Available from: https://proceedings.mlr.press/v202/bar-tal23a.html
18. Jiménez ÁB. Mixture of Diffusers for scene composition and high resolution image generation. arXiv; 2023. doi:10.48550/arxiv.2302.02412
19. Kim Y, Lee J, Kim J-H, Ha J-W, Zhu J-Y. Dense Text-to-Image Generation with Attention Modulation. IEEE/CVF international conference on computer vision (ICCV). 2023. doi:10.1109/iccv51070.2023.00708
20. Lugmayr A, Danelljan M, Romero A, Yu F, Timofte R, Van Gool L. RePaint: Inpainting using Denoising Diffusion Probabilistic Models. IEEE/CVF conference on computer vision and pattern recognition (CVPR). 2022. doi:10.1109/cvpr52688.2022.01117
21. Avrahami O, Fried O, Lischinski D. Blended Latent Diffusion. ACM Transactions on Graphics (SIGGRAPH). 2023. doi:10.1145/3592450
22. Feng M, Liu J, Cui M, Xie X. Diffusion360: Seamless 360 Degree Panoramic Image Generation based on Diffusion Models. arXiv; 2023. doi:10.48550/arxiv.2311.13141
23. Zhang C, Wu Q, Gambardella CC, Huang X, Phung D, Ouyang W, et al. Taming Stable Diffusion for Text to 360° Panorama Image Generation. IEEE/CVF conference on computer vision and pattern recognition (CVPR). 2024. doi:10.1109/cvpr52733.2024.00607
24. Frolov S, Moser BB, Dengel A. SpotDiffusion: A Fast Approach for Seamless Panorama Generation Over Time. IEEE/CVF winter conference on applications of computer vision (WACV). 2025. doi:10.1109/wacv61041.2025.00208
25. Kalischek N, Oechsle M, Manhardt F, Henzler P, Schindler K, Tombari F. CubeDiff: Repurposing Diffusion-Based Image Models for Panorama Generation. Thirteenth International Conference on Learning Representations (ICLR). 2025 pp. 57134–57146. Available from: https://proceedings.iclr.cc/paper_files/paper/2025/hash/c9ef471a579197c4ed99df2aa542ce97-Abstract-Conference.html
26. Madar O, Fried O. Tiled Diffusion. IEEE/CVF conference on computer vision and pattern recognition (CVPR). 2025. doi:10.1109/cvpr52734.2025.00730
27. Rodríguez-Pardo C, Casas D, Garcés E, López-Moreno J. TexTile: A Differentiable Metric for Texture Tileability. IEEE/CVF conference on computer vision and pattern recognition (CVPR). 2024. doi:10.1109/cvpr52733.2024.00425
28. Richardson E, Metzer G, Alaluf Y, Giryes R, Cohen-Or D. TEXTure: Text-Guided Texturing of 3D Shapes. ACM SIGGRAPH. 2023. doi:10.1145/3588432.3591503
29. Chen DZ, Siddiqui Y, Lee H-Y, Tulyakov S, Nießner M. Text2Tex: Text-driven Texture Synthesis via Diffusion Models. IEEE/CVF international conference on computer vision (ICCV). 2023. doi:10.1109/iccv51070.2023.01701
30. Cao T, Kreis K, Fidler S, Sharp N, Yin K. TexFusion: Synthesizing 3D Textures with Text-Guided Image Diffusion Models. IEEE/CVF international conference on computer vision (ICCV). 2023. doi:10.1109/iccv51070.2023.00385
31. Zeng X, Chen X, Qi Z, Liu W, Zhao Z, Wang Z. Paint3D: Paint Anything 3D With Lighting-Less Texture Diffusion Models. IEEE/CVF conference on computer vision and pattern recognition (CVPR). 2024. doi:10.1109/cvpr52733.2024.00407
32. Liu Y, Xie M, Liu H, Wong T-T. Text-Guided Texturing by Synchronized Multi-View Diffusion. ACM SIGGRAPH Asia. 2024. doi:10.1145/3680528.3687621
33. Zhang H, Pan Z, Zhang C, Zhu L, Gao X. TexPainter: Generative Mesh Texturing with Multi-view Consistency. ACM SIGGRAPH conference (SIGGRAPH). 2024. doi:10.1145/3641519.3657494
34. Cheng W, Mu J, Zeng X, Chen X, Pang A, Zhang C, et al. MVPaint: Synchronized Multi-View Diffusion for Painting Anything 3D. IEEE/CVF conference on computer vision and pattern recognition (CVPR). 2025. doi:10.1109/cvpr52734.2025.00063
35. Zhang R, Isola P, Efros AA, Shechtman E, Wang O. The Unreasonable Effectiveness of Deep Features as a Perceptual Metric. IEEE/CVF conference on computer vision and pattern recognition (CVPR). 2018. doi:10.1109/cvpr.2018.00068
36. Hessel J, Holtzman A, Forbes M, Le Bras RJ, Choi Y. CLIPScore: A Reference-free Evaluation Metric for Image Captioning. EMNLP. 2021. doi:10.18653/v1/2021.emnlp-main.595
37. Wu X, Hao Y, Sun K, Chen Y, Zhu F, Zhao R. Human Preference Score v2: A Solid Benchmark for Evaluating Human Preferences of Text-to-Image Synthesis. arXiv; 2023. doi:10.48550/arxiv.2306.09341
38. Xu J, Liu X, Wu Y, Tong Y, Li Q, Ding M. ImageReward: Learning and Evaluating Human Preferences for Text-to-Image Generation. Advances in neural information processing systems (NeurIPS). 2023. doi:10.52202/075280-0700
39. Wu Z, Song J-S. DesignCritic: Confidence-Banded Calibration and Principle-Aware Auditing for AI-Generated Graphic Design Evaluation. IEEE Access. 2026. doi:10.1109/access.2026.3730226
40. Bohan OB. sdxl-vae-fp16-fix: Modified SDXL Variational Autoencoder for FP16 Precision. Hugging Face Model Repository (madebyollin/sdxl-vae-fp16-fix); 2023. Available: https://huggingface.co/madebyollin/sdxl-vae-fp16-fix
41. Song J, Meng C, Ermon S. Denoising Diffusion Implicit Models. Ninth International Conference on Learning Representations (ICLR). 2021 pp. 14205–14224. Available from: https://iclr.cc/virtual/2021/poster/2804
42. Pérez P, Gangnet M, Blake A. Poisson image editing. ACM Transactions on Graphics (SIGGRAPH). 2003. doi:10.1145/882262.882269
43. Burt PJ, Adelson EH. A multiresolution spline with application to image mosaics. ACM Transactions on Graphics (TOG). 1983. doi:10.1145/245.247
44. Meng C, He Y, Song Y, Song J, Wu J, Zhu J-Y, et al. SDEdit: Guided Image Synthesis and Editing with Stochastic Differential Equations. Tenth International Conference on Learning Representations (ICLR). 2022 pp. 13781–13813. Available from: https://iclr.cc/virtual/2022/poster/6268
45. European Color Initiative (ECI). ISOcoated_v2_eci.icc (FOGRA39 Offset Coated CMYK ICC Profile). European Color Initiative standard ICC profile; 2007. Available: https://eci.org/
46. Hertz A, Voynov A, Fruchter S, Cohen-Or D. Style Aligned Image Generation via Shared Attention. IEEE/CVF conference on computer vision and pattern recognition (CVPR). 2024. doi:10.1109/cvpr52733.2024.00457
47. Brack M, Friedrich F, Hintersdorf D, Struppek L, Schramowski P, Kersting K. SEGA: Instructing Text-to-Image Models using Semantic Guidance. Advances in neural information processing systems (NeurIPS). 2023. doi:10.52202/075280-1102
48. Sharma G, Wu W, Dalal EN. The CIEDE2000 color-difference formula: Implementation notes, supplementary test data, and mathematical observations. Color Research & Application. 2005;30: 21–30. doi:10.1002/col.20070
49. Oquab M, Darcet T, Moutakanni T, Vo HV, Szafraniec M, Khalidov V, et al. DINOv2: Learning Robust Visual Features without Supervision. Transactions on Machine Learning Research. 2024 [cited 10 Dec 2026]. Available from: https://openreview.net/forum?id=a68SUt6zFt
50. Wilcoxon F. Individual Comparisons by Ranking Methods. Biometrics Bulletin. 1945;1: 80–83. doi:10.2307/3001968
51. Holm S. A Simple Sequentially Rejective Multiple Test Procedure. Scandinavian Journal of Statistics. 1979. doi:10.2307/4615733
52. Phipson B, Smyth GK. Permutation P-values Should Never Be Zero: Calculating Exact P-values When Permutations Are Randomly Drawn. Statistical Applications in Genetics and Molecular Biology. 2010. doi:10.2202/1544-6115.1585
53. Dror R, Baumer G, Shlomov S, Reichart R. The Hitchhiker’s Guide to Testing Statistical Significance in Natural Language Processing. Annual meeting of the association for computational linguistics (ACL). 2018. doi:10.18653/v1/p18-1128
54. Hodges JL, Lehmann EL. Estimates of Location Based on Rank Tests. The Annals of Mathematical Statistics. 1963. doi:10.1214/aoms/1177704172
55. Efron B. Better Bootstrap Confidence Intervals. Journal of the American Statistical Association (JASA). 1987. doi:10.1080/01621459.1987.10478410

## 补充信息

**S1 Text. 详细实现规范、数学指标定义、固定模型校验和、受控开发集折痕权衡分析及 AI 辅助工作流说明。**

**S1 Table. 留出测试集（$N = 40$ 份简报）上全部 20 个参评方法（`DieLineDiff`、六个基线及 `A1–A13`）的完整 `raw` 与 `preflight` 指标汇总。**

**S2 Table. 留出测试集上的逐随机种子（`42`、`1234`、`2026`）、连续性分层（20 份连续对比 20 份非连续简报）及方差分解明细。**

**S3 Table. 留出测试集上完整的 13 组消融（`A1–A13`）统计对比与盖面相对侧环的纹理能量比。**

**S4 Table. 七种对比方法与三组核查消融的综合单侧 `v1` 与描述性双侧折痕对称性汇总、观测级（O）与盒均值（B）分组能量比、探索性盒级配对置信区间、折线主导计数、压力测试逐折线中位数及八盒开发集带能量分解。**

**S1 Data. 归档于公开仓库的最小底层数据集，包含 60 份结构化包装简报、逐盒与逐折线侧 CSV/JSON 评测表、配对统计输出及开发集带能量分解表。**

【S1 Fig：坐标配准示意图，展示将 70 × 45 × 160 mm RTE 刀版映射至 1280 × 1024 圆柱侧环画布与紧贴 2× 冻结侧环盖面画布的对应关系。】
> 图件链接：[Release PNG 预览（paper-figures-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S1_Fig.png)

【S2 Fig：补充原像素定性对比图板，覆盖额外留出测试简报（`E01-015`、`E01-016` 与稀疏边缘 `E01-047`，种子 42）及域外压力测试简报（`S2-001` 与 `S2-002`，种子 7777；冻结 `preflight` 输出），严格采用整数倍最近邻像素复制放大（6.4 px/mm 网格为 2×；128/31 px/mm 网格为 3×），并以框外刻度标示接缝、折线与裁切线位置。】
> 图件链接：[TEST 板 Release PNG 预览（paper-figures-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_TEST.png) · [压力测试板 Release PNG 预览（paper-figures-v2）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v2/S2_Fig_Stress.png)

【S3 Fig：描述性双侧折痕对称性与受控开发集权衡分析。（a）七种对比方法在五条原生折线上的自然对数能量比 $\ln(E/R)$ 分布（$N = 40$ 份留出测试简报，每条折线每侧 120 个盒-种子观测；虚线标示 $E/R = 1$），纵轴显示范围截断至 $[-4, 3]$，边缘箭头标注每折线侧落入界外的总观测数（总计 508 个低于 $-4$、3 个高于 $3$）。（b）描述性八盒开发集敏感性扫描（8 盒，种子 42，描述性），绘制单侧 `v1` 与侧环中位 $E/R$ 的关系，并按跨面重复度漂移（$\Delta\text{M4}$）着色。】
> 图件链接：[Release PNG 预览（paper-figures-v4）](https://github.com/Casey-sketch-cyber/ai-design/releases/download/paper-figures-v4/S3_Fig.png)
