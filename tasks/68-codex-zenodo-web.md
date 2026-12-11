# 任务 68：通过网页直接上传到 Zenodo，不用令牌（Codex）

- 执行者：Codex
- 下达：Claude，2026-12-11
- 分支：`codex/zenodo-web`（只用于回填 DOI 等文件改动）
- 沟通语言：中文

作者不想建令牌，希望直接上传。Zenodo 不接受匿名上传，必须由作者账户授权。不用令牌的做法是：**在作者本人已登录 Zenodo 的浏览器里，通过网页界面上传**。本任务取代任务 63 中的 API 上传部分；任务 63 已完成的校验结果（`docs/zenodo-task63-checks.csv`）继续有效。

## 1. 前提

- 你能操作一个**作者已经登录 zenodo.org 的浏览器**，并且能访问存放 30 个文件的机器（任务 63 中核对过的 26 个 ZIP 和 4 个文件，共 14,474,284,542 字节）。
- 如果浏览器尚未登录，**停下来让作者自己登录**。绝不输入、保存或读取作者的密码、验证码或 Cookie；不导出浏览器会话，也不建令牌。
- 如果你无法操作浏览器，或者无法访问文件所在的机器，就停下来在 PR 或回复中说明，不要绕路。

## 2. 步骤

1. 在 zenodo.org 点击 **New upload**，类型选 Dataset，点击 **Reserve DOI**，记下预留的 DOI。
2. 按 `docs/DATA_RELEASE_PLAN.md` 上传全部 30 个文件。Zenodo 网页上传一次最多 100 个文件、总计 50 GB，满足要求。大文件逐个上传；如果失败，只重传失败的那一个。
3. 上传后，在页面上逐个核对文件名和大小，并与 `docs/zenodo-task63-checks.csv` 对照。如果页面显示 MD5，也一并核对。
4. 按 `docs/DATA_RELEASE_PLAN.md` 填写元数据：
   - 标题；
   - 作者：Tianhua Zhao（Shenyang Institute of Technology），Zhantu Liang（Shenzhen Institutes of Advanced Technology, CAS; Shenzhen Polytechnic University）；
   - 描述；
   - 许可：数据和图像用 CC BY 4.0（代码用 MIT 的说明写进描述）；
   - 关键词；
   - 关联的 GitHub 仓库；
   - 访问权限：Open。
5. **只点 Save（保存草稿），绝不点 Publish。** Zenodo 一旦发布就无法删除，发布由作者在投稿前本人点击。
6. 截一张草稿页的截图（不要包含账户隐私信息），附在 PR 中。

## 3. 回填

把预留的 DOI 回填到以下位置，替换 `[AUTHOR: DOI]`：
- `paper/manuscript.md`（Data availability）；
- `paper/supporting-information.md`；
- `paper/submission/cover-letter.md`；
- `paper/submission/CHECKLIST.md`；
- 如果 `paper/latex/` 已存在，也同步进去。

然后重建 Word 稿，更新 `docs/PROGRESS.md`，在分支 `codex/zenodo-web` 上提交、推送并创建 PR，**不要自己合并**。PR 中写明：DOI、草稿链接、30 个文件的核对结果，以及“尚未发布，需作者点 Publish”。
