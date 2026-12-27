# SourceGround 字段字典（schema `sourceground.notes/1.0`）

`result.json` 是最终机器可读结果。`note_draft.json` 经 `scripts/finalize.py` 补齐 ID、证据的 `page`/`locator`/`verification` 后写入。**任务特殊 `output_contract` 优先**：把要求的额外字段直接放进草稿，最终脚本保留它们；未知合同不会被脚本自动猜解，需 Agent 对照任务检查。

## 顶层

| 字段 | 类型 | 说明 |
|---|---|---|
| `schema_version` | string | 固定 `sourceground.notes/1.0`，最终脚本会写入。 |
| `case_id` | string | **必须**是原始输入 `case.json` 的标识；最终脚本若收到 `--case` 会比对。 |
| `status` | enum | `success`/`partial`/`unreadable`/`refused`/`error`。见下。 |
| `status_reason` | string | 本次运行状态的具体原因与人工接管点，不能空泛“完成”。 |
| `note_language` | string | 可选；笔记语言，如 `zh-CN`。证据短引始终保留原文语言。 |
| `paper_card` | object | 书目信息与来源证据。 |
| `research_question` | Claim[] | 研究实际问的问题/假设/动机边界。 |
| `data_and_materials` | Claim[] | 数据、样本、材料、来源、纳入排除等。无经验数据时明确标记为 `not_applicable`/`not_reported`。 |
| `methods_and_conditions` | Claim[] | 设计、干预/比较、测量、分析、使结论成立的关键条件。 |
| `main_results` | Claim[] | 主要与重要次要结果、效应/不确定区间、比较对象与适用条件；不把不显著写成等效。 |
| `conclusions` | Claim[] | 作者结论与作者自己的限制/外推；读者评价不得混为 reported。 |
| `limitations` | Claim[] | 作者报告的、由证据推导的、读者评价的局限；需明确状态。 |
| `sections` | Section[] | **按原文出现顺序**的章节笔记。成功至少覆盖主要内容章节。 |
| `knowledge_points` | KnowledgePoint[] | 可检索概念/变量/方法/结果条目，可选但推荐。 |
| `evidence` | Evidence[] | 证据账本；`evidence_ids` 都必须能解析到这里。 |
| `uncertainties` | Uncertainty[] | 未报告、歧义、冲突、抽取边界、范围限制等。 |
| `coverage` | object | 实际阅读覆盖（尤其 success 必填）。 |
| `direct_answers` | Claim[] | 可选；题面有具体提问时逐条直接回答，每条仍带证据。 |
| `contract_outputs` | object | 可选；容纳任务要求的其他结果，不替代上述字段。 |
| `change_log` | object[] | 实际变更记录 `{at, change}`；最终脚本追加真实自动校验记录。 |
| `quality_checks` | object | 最终脚本写入，记录校验通过、计数、警告、语义复核限制。手稿中会被丢弃重算。 |

### 状态语义

| `status` | 何时用 | 结构要求 |
|---|---|---|
| `success` | 输入可读，已通读并生成所有关键字段与章节笔记，无未解决抽取/覆盖缺口，核验通过。 | 六字段非空；有章节和相关证据；`coverage.full_text_read:true`；`paper_card.evidence_ids` 非空；至少一条 `quote_matched` 证据。 |
| `partial` | 能交付部分可靠笔记，但材料/OCR/时间/覆盖等造成明确缺口。 | `status_reason`、`coverage`/`uncertainties` 说明缺口；未完成字段留空并解释，别硬填。 |
| `unreadable` | 加密/损坏/没有任何可读正文。 | 不写论文事实；空主张/证据数组可用，`uncertainties` 记 `extraction`，原因清楚。 |
| `refused` | 任务超出适用范围或有不可处理的合规边界。 | 原因与可人工接管位置；不伪造结果。 |
| `error` | 脚本/工具/环境出错而无法继续。 | 原因、已完成部分及重试入口。 |

`partial/unreadable/refused/error` 可以没有完整字段，仍须 `case_id`、`status`、`status_reason`。

## Claim（主张对象）

用于六字段、`direct_answers`、section 的 `summary`/`facets`。

| 字段 | 必填 | 说明 |
|---|---|---|
| `text` | 是 | 用任务语言写的自足主张，带该有的条件/比较对象/限制；不要空白。 |
| `evidence_ids` | 通常 | 引用 `evidence[].id`。`reported/derived/appraisal/uncertain/conflict` 至少一个；`not_reported/not_applicable` 可空并有检索范围。 |
| `status` | 建议/默认 reported | 见下；非作者事实的标注非常重要。 |
| `id` | 可选 | 不填则最终脚本确定性分配：`RQ01`、`DAT01`、`MET01`、`RES01`、`CON01`、`LIM01`、`S01-SUM01`、`S01-RES01`、`DA01` 等。 |
| `qualifier` | 可选 | 条件、不确定性、限定，不添加无证据事实。 |
| `derivation` | derived 必填 | 说明怎样从证据推出。不能只写“显然”。 |
| `search_scope` | not_reported 必填 | 实际检查了哪些章节、页、锚点或检索词；不要把未找到写成不存在。 |

### Claim status

| 值 | 含义 | 证据要求 |
|---|---|---|
| `reported` | 作者/论文明确说的事实或结论。 | ≥1 证据 ID。 |
| `derived` | 跨证据合成或由本文事实逻辑推出的结论。 | ≥1 证据 + 非空 `derivation`；不要冒充作者原话。 |
| `appraisal` | 读者对质量、外推、政策含义等的评价。 | ≥1 证据指向被评价的事实 + 可选 `qualifier` 明示这是读者评价。 |
| `uncertain` | 证据不充分/含混，不能确定。 | ≥1 相关证据；在 `uncertainties` 说明。 |
| `conflict` | 论文内不同位置/图表彼此不一致。 | ≥1（建议两侧都列）证据；不静默取一边。 |
| `not_reported` | 实际范围内没报告/没测量。 | 不强制证据，但必须有 `search_scope`；若有“作者明说未知”的短引可附上且视为 reported 作者陈述的一部分。 |
| `not_applicable` | 该类信息不适用于该研究/设计。 | 不强制证据；`qualifier`/`search_scope` 建议说明理由。 |

## PaperCard

| 字段 | 类型 | 说明 |
|---|---|---|
| `title` / `venue` / `doi` / `study_type` | string/null | 从实际文稿读取；没有就 null 并列入 `missing_fields`；`study_type` 如随机试验、队列、模拟、综述等需有依据。 |
| `authors` | string[] | 按原文列；未报告用空数组/null。 |
| `year` | string/null | 别凭常识猜。 |
| `evidence_ids` | string[] | 元数据来源证据（title/authors/venue 等的短引可放同块）；success 必须非空。 |
| `missing_fields` | string[] | 实际缺失的元数据/声明字段，不得补造。 |

## Section

| 字段 | 说明 |
|---|---|
| `heading` | 原文章节标题（去除 Markdown 的 `#` 标记即可）；`heading_kind:"original"` 时必须是所给锚点块里可匹配的文本。 |
| `anchor` | 章节标题开始的 `blocks.jsonl` 锚点；最终脚本回填 `page`/`locator`。 |
| `heading_kind` | `original`（默认）或 `reader_added`；不要用通用模板标题伪装原文标题。 |
| `summary` | ≥1 条 Claim；忠实概括该节的目的/内容/作用，保留关键条件。 |
| `facets` | 可选对象；键可用 `purpose`、`data_and_materials`、`methods_and_conditions`、`results`、`conclusions`、`limitations`、`other`；值是 Claim[]。只填实际存在的方面。 |
| `reusable_note` | 可选；可检索复用提示，不引入新的无证据事实。 |
| `transition` | 可选；与相邻章节的承接关系，不能凭模板虚构因果/承接。 |
| `id`/`order`/`page`/`locator` | 最终脚本按数组顺序赋予/回填，无需手写。 |

## KnowledgePoint

`term`（必填）、`definition`（必填）、`evidence_ids`（必填非空）、`aliases`（string[] 可选）、`kind`（如 concept/variable/method/outcome/result）、`section_id`（可选；必须是实际 section ID，如 `S06`）、`id`（自动 `K001`）。同一术语不重复；缩写与全称合并为别名。`definition` 用自己的语言解释，`evidence_ids` 指到原文定义/操作化处。

## Evidence

作者在草稿中给：`id`（唯一，如 E001）、`anchor`、`kind`、`quote`，可选 `human_check`、`note`。最终脚本补/改：`page`、`page_label`（若 pack 有）、`locator`、`verification`。

| `verification` | 含义 |
|---|---|
| `quote_matched` | 规范化短引确实是对应块文本的子串；**只证明字面定位**。 |
| `unverified_visual` | 明确设 `human_check:true`、空短引且 kind 为 figure/formula/table/visual；仅待人工看图，不是已核实事实。 |
| `quote_mismatch` | 短引不在声明块；若在别块会提示可能的锚点。必须修正。 |
| `anchor_missing` | 锚点不存在。必须改。 |
| `quote_missing` / `quote_too_short` | 缺短引或有效字符 <3。必须改。 |

匹配只容忍空白折叠、大小写、NFKC 兼容、软连字符和行末换行连字符差异；不做模糊匹配、语义蕴含、省略号拼接或跨块拼接。详见 [锚点格式](anchor-format.md)。

## Uncertainty

`type`：`not_reported`/`ambiguity`/`conflict`/`extraction`/`scope`/`limitation`/`other`；`description` 必填；`impact` 说明不能推出什么；`evidence_ids` 相关证据；`needs_human` 是否需人复核；`id` 自动 `U001`。`not_reported` 类型不强制 ID，但其他类型有可观察证据时建议链接。

## Coverage

`full_text_read`（bool）、`reviewed_blocks`（锚点/范围的诚实记录）、`unread_or_unreadable_blocks`（列表或短字符串；success 时必须为空）、`omitted_from_notes`（可记录仅作书目/参考文献而没写成章节笔记的原始标题、锚点、理由）。最终脚本只用于强制 success 的诚实边界，不能验证 Agent 是否真的逐字阅读；这是需要人工复核的声明。
