# SourceGround · 源证笔记

**版本：1.3.0** · 一个面向真实科研论文、可被 Agent 加载的“章节对齐 + 证据锚定”结构化阅读笔记 Skill。

> 本题是 Skill 创作任务。仓库中的演示论文、作者、期刊、DOI 和所有数值都是**明确标注的合成示例**，只用于展示接口，不是正式案例、真实研究或基准得分。正式三案例由平台提供。

## 1. 解决什么

普通摘要容易变成脱离论文结构的通篇压缩，也难以检查某条结论来自哪里。SourceGround 只聚焦一个明确问题：让 Agent 实际读完一篇论文，产出一份

- **对得上**：按原文真实标题和论证顺序组织章节笔记；
- **留得住**：统一记录研究问题、数据/材料、方法条件、主要结果、结论、局限；
- **找得回**：每条事实性主张绑定证据 ID，每个证据有原文块锚点和逐字短引；
- **用得上**：`result.json` 可机读，`notes.md` 可检索复用，知识点、不确定性和变更记录分开保存；
- **不硬编**：区分作者所述、推断、评价、冲突、未报告、不适用；读不到就诚实降级。

## 2. 包内资源

```text
SKILL.md                          Agent 加载入口：规则、步骤、异常处理
README.md                         人类使用与方法概览
CHANGELOG.md                      版本/维护记录
scripts/prepare_pack.py           实际文稿 -> 页/块锚点包（不总结）
scripts/finalize.py               证据与结构校验 -> result.json + notes.md
scripts/selftest.py               离线正/负例与文本资源限制自检
assets/result.template.json       带明确占位符的编辑起点，不能原样提交
references/output-schema.md       完整字段字典与状态语义
references/anchor-format.md       锚点格式、匹配规则、核验边界
references/method.md              设计理由、创新点、适用边界
references/paper-types.md         按论文类型保真：不同研究设计的关键条件/遗漏检查
references/evaluation.md          公平对照、人工评分与结果记录方案
examples/demo_input/              合成演示输入（论文、case.json、task.md）
examples/demo_draft.json          按实际锚点编写的合成演示草稿
examples/demo_output/             脚本真实生成的演示输出（非正式案例）
```

全部资源为 UTF-8 文本、无符号链接。设计约束是 ≤50 个文件、单文件 ≤500KB、总计 ≤2MB；当前包应显著低于上限，提交前用 `selftest.py` 再核对。

## 3. 依赖与安装

### 必需

- Python **3.10+**（使用了 `str | None`、内置泛型等）。
- 纯文本/Markdown/RST/HTML 抽取只用标准库。

### 真实论文通常已有的解析库

| 输入 | 首选 | 回退 | 说明 |
|---|---|---|---|
| PDF | `PyMuPDF`（导入名 `pymupdf` 或 `fitz`） | `pypdf` | 至少一个可导入即可；无 PDF 库时脚本会写 `extractor_unavailable` 而不编造文本。 |
| DOCX | `python-docx` | 标准库 `zipfile` + WordprocessingML XML | 无 page 概念，使用段落/表格定位。 |
| TXT/MD/RST | 标准库 | — | 保留文本行号定位。 |
| HTML | 标准库 `html.parser` | — | 抽取标题/段落/表格单元等文本。 |

建议环境（平台已预装时无需联网安装）：Python 3.12、pypdf 6.x 或 PyMuPDF、python-docx 1.x。若需自行安装，可在自己的虚拟环境运行 `python -m pip install pypdf python-docx`。本 Skill 不下载模型、不调用远程服务，不需要网络或 API key。

安装只需把本目录放到 Agent 可读位置；评测环境约定为 `/skills/weekly-skill`。下文命令用 `$SKILL_DIR` 代表该目录：

```bash
SKILL_DIR=/skills/weekly-skill
python3 "$SKILL_DIR/scripts/prepare_pack.py" --input /input --work /app/work/pack
# Agent 阅读实际文稿并编写 /app/work/note_draft.json
python3 "$SKILL_DIR/scripts/finalize.py" \
  --draft /app/work/note_draft.json --pack /app/work/pack \
  --out /app/output --case /input/case.json
```

## 4. 一次调用的输入、输出

**输入**

- 原始任务：`/input/case.json`、`/input/task.md`，以及它们提供的真实论文文件；`case_id`、输出约束和语言以这些实际文件为准。

**中间工作**

- `/app/work/pack/`：`manifest.json`、`blocks.jsonl`、`pages/*.txt`、`outline_candidates.json`。
- `/app/work/note_draft.json`：Agent 读完论文后按模板写的草稿。

**最终交付（`--out` 目录）**

- `result.json`：输入 `case_id`、`status`、六字段主张、原文章节、知识点、证据账本、不确定性、覆盖、变更记录及任务额外字段。
- `notes.md`：面向人的结构化笔记，含证据账本。
- `validation_report.json`：自动检查是否通过、短引匹配计数、警告、范围限制。

返回使用的中文/英文等语言跟随任务；原文短引不翻译。完整字段见 [字段字典](references/output-schema.md)。

## 5. 调用示例（合成演示，不是正式答案）

输入见 [`examples/demo_input/paper.md`](examples/demo_input/paper.md)、[`case.json`](examples/demo_input/case.json) 与 [`task.md`](examples/demo_input/task.md)。示例论文标题含 `SYNTHETIC DEMO`，作者是 `Demo Author A/B`，年份 2099，DOI 也为虚构。它是一份人为编写的接口测试短文，不来自组织方三案例。

```bash
python3 "$SKILL_DIR/scripts/prepare_pack.py" \
  --input "$SKILL_DIR/examples/demo_input" --work /app/work/demo_pack
python3 "$SKILL_DIR/scripts/finalize.py" \
  --draft "$SKILL_DIR/examples/demo_draft.json" --pack /app/work/demo_pack \
  --out /app/output --case "$SKILL_DIR/examples/demo_input/case.json"
```

演示草稿从实际抽取的 22 个块中选了 25 条逐字短引，覆盖摘要、引言、方法子节、结果、讨论、局限与数据可用性共 10 个原文章节；最终脚本核对 25/25 匹配，生成 43 条主张（含 2 条 `derived`、2 条 `appraisal`、1 条 `not_reported` 示例）、4 个知识点和 4 条不确定性。示意输出已放在 [`examples/demo_output/`](examples/demo_output/)，其中 `notes.md` 是真正由 `finalize.py` 渲染，不是手工伪造的运行日志。

这些数字只说明**合成示例上的流程与格式自检**，不是学术质量评分、真实对照增益或平台分数。

## 6. 异常时会发生什么

- 扫描件/空文本：`needs_ocr`，不猜正文；使用可用 OCR/渲染并按页核对，否则返回 `partial`/`unreadable`。
- 加密/损坏：`unreadable_encrypted`/`unreadable`，不绕过权限。
- 多候选文件：`ambiguous_source` 并打印候选；Agent 看真实输入后用 `--paper PATH` 明确选择。
- PDF 抽取稀少页：`partial_text` 并列出页；报告未解决页，不称成功。
- 上下文/时间有限：按 `SKILL.md` 的“完成顺序”先保证六字段、主要章节和证据链的可交付完成集，再补子节和知识点；不创建/提交空骨架。
- 图文证据不可抽取：可明确标为 `unverified_visual`，计入警告与人工复核，不算已核验短引。
- 引用错、跨块拼接、漏证据、错 `case_id`、缺关键字段、把无证据推断写成事实：`finalize.py` 报错、退出码 1，且不发布 `result.json`。

更完整的故障处置在 [SKILL.md](SKILL.md) 的流程与表格中。

## 7. 自测与维护

```bash
python3 "$SKILL_DIR/scripts/selftest.py"
```

自测在独立临时目录重跑合成演示，不改写本包；检查正例 25/25 匹配、把一条短引篡改后必须拒绝、非法草稿不产生 `result.json`，并检查文件数、大小、UTF-8 和无符号链接。这是**软件行为自测**，不是三案例 Official Evaluation。

维护时：修改规则或代码请同步更新 `metadata.version`、本文相关描述和 [CHANGELOG.md](CHANGELOG.md)；不要为了“好看”后填写已有运行日志或基准成绩。维护者是提交本作品的参赛者；本包不依赖其个人机器文件、私有路径或凭证。

## 8. 限制和非目标

- 自动核验只证明“锚点存在、短引在指定原文块内字面出现”，**不证明解释正确或论证充分**；必须由 Agent/人回读原文。
- frontmatter 使用稳定标识 `sourceground-paper-notes`；评测安装目录 `/skills/weekly-skill` 只是调用路径，通过 SKILL.md 加载即可。本版本不采用空骨架流程或额外强校验，按预算内的完成顺序先保证六字段、真实主章节和证据链的可交付完成集。
- 默认 schema 是通用科研阅读与结构化笔记，不替代系统综述筛选、统计重算、临床/法律意见、同行评审或领域专用标注协议。任务有特殊 `output_contract` 时以任务为准并在额外字段中给出。
- PDF 的页号是文件物理页；非 PDF 没有可靠页码。图表纯视觉/OCR 的核验边界在 [锚点说明](references/anchor-format.md) 中明示。
- 本作品不声称已获得任何未实际返回的分数、奖励或验证；GitHub 公共加分链接仅在确实公开可访问时提供。
