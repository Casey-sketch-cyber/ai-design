# 任务 63：Zenodo 上传（草稿 + 预留 DOI）（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-10（作者要求由 Codex 代为操作）
- 分支：`codex/zenodo-upload`
- 沟通语言：中文

作者要求 Codex 代为完成 Zenodo 上传。按 `docs/DATA_RELEASE_PLAN.md` 的“作者上传步骤”，使用 Zenodo REST API 完成。

## 凭据（必须遵守）

- 需要作者在 Zenodo 网站（Account → Applications → Personal access tokens）生成一个个人访问令牌，勾选 `deposit:write` 和 `deposit:actions`，然后**由作者本人**设置为 Codex 运行环境的环境变量 `ZENODO_TOKEN`。
- 令牌**绝不能**写进仓库、任务书、PR、日志或任何提交的文件。脚本只从环境变量读取，输出中不得回显令牌。
- 没有令牌就停下来，在 PR 中说明需要作者提供什么，不要尝试其他登录方式。

## 要做的事

1. 先在 Zenodo Sandbox（sandbox.zenodo.org）上用同样的脚本完整演练一遍（作者另行提供 sandbox 令牌，环境变量 `ZENODO_SANDBOX_TOKEN`；没有就跳过演练，并在 PR 中说明）。
2. 在正式 Zenodo 上**新建一条 Dataset 草稿**，使用 `prereserve_doi` 预留 DOI。
3. 按 `docs/DATA_RELEASE_PLAN.md` 的分卷表上传全部文件（26 个 ZIP 加顶层文件），上传前后核对 SHA-256 与 `SHA256SUMS.txt` 一致；Zenodo 返回的 MD5 也要逐一核对。
4. 填写元数据：
   - 题名：*DieLineDiff: Benchmark Data and Reproduction Code for Print-Constrained Diffusion for Seam and Bleed Continuity in Foldable Packaging*；
   - 版本：1.0.0；
   - Creators：Tianhua Zhao（College of Arts and Media, Shenyang Institute of Technology）、Zhantu Liang（Shenzhen Institutes of Advanced Technology, Chinese Academy of Sciences; Institute of Ultrasonic Technology, Shenzhen Polytechnic University），顺序与论文一致；ORCID 留空，由作者补；
   - Funding：无；
   - 关键词按计划；Description 用计划中的英文；
   - 许可证：数据与图像 CC BY 4.0，作者代码 MIT，在 Description 中说明混合许可的范围；第三方模型和依赖保留原许可。
5. **只保存为草稿，不要点 Publish。** Zenodo 的记录一经发布就不能删除，最终发布由作者在网页上确认后自己点，或者在对话中明确告诉 Claude 后再另行安排。审稿期间如需私密访问，生成草稿预览链接。
6. 把预留的 DOI 填进：
   - `paper/manuscript.md` 的数据可用性相关表述和 S1 Data 说明；
   - `paper/supporting-information.md` 的 S1 Data 小节；
   - `paper/submission/cover-letter.md`（替换 `[AUTHOR: DOI]`；GitHub 链接填仓库地址加对应的提交或 tag）；
   - `paper/submission/CHECKLIST.md` 中的 Data Availability Statement 文本。
   然后运行 `bash paper/submission/build.sh` 重建 Word 稿。
7. 上传脚本 `code/scripts/zenodo_upload.py` 提交进仓库（只读环境变量，不含任何凭据），附运行记录：每个文件的大小和校验结果。不要提交令牌或 API 原始响应中的敏感字段。

## 交付

DOI、草稿链接（只在 PR 中给出，不写进论文）、上传核对表；更新 `docs/DATA_RELEASE_PLAN.md`（写明“草稿已建、未发布”）和 `docs/PROGRESS.md`。在分支 `codex/zenodo-upload` 上提交，推送并创建 PR，**不要自己合并**。
