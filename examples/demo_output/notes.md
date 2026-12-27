# 文献结构化阅读笔记 — The MARGIN-Club Study (SYNTHETIC DEMO): A section-aligned note template for undergraduate paper reading

> **运行状态：** `success` — 已实际读取完整合成演示文本（22 个原文块、10 个原文章节标题）；所有关键字段均有锚定短引，自动核验全部通过。本文件仅是接口示例，不是组织方正式案例结果。
> **输入 case_id：** `demo-synthetic-001`  
> **笔记 schema：** `sourceground.notes/1.0` · **生成器：** SourceGround `1.3.0`
> 本文件由结构化结果渲染。原文短引用于核对；“推断/评价/未报告”不是作者事实陈述。

## 0. 论文卡片与证据说明

| 字段 | 内容 |
|---|---|
| 标题 | The MARGIN-Club Study (SYNTHETIC DEMO): A section-aligned note template for undergraduate paper reading |
| 作者 | Demo Author A; Demo Author B |
| 年份 | 2099 |
| 场所/期刊 | Fictional Journal of Reading Methods (illustrative venue only) |
| DOI | 10.0000/demo-only.not-a-real-doi |
| 研究类型 | Two-arm individually randomized synthetic demonstration |
| 元数据证据 | E001, E002 |
| 缺失字段 | real author affiliations; funding statement; competing-interest statement |

**来源文件：** `paper.md` · SHA-256 `c61450bfa5b5db6e5e85cb965cdd466365fd35e8fc805a31c75273c8cb514cbb`

## 2. 六个核心字段

### 研究问题

- **RQ01** `reported` — 本科生读者可能写出流畅却遗漏研究条件、或把结论系到错误段落的摘要。 〔证据：E006〕
- **RQ02** `reported` — 研究问题是：带证据锚点的笔记模板能否提高正确的来源归属，并减少所给段落并不支持的论断。 〔证据：E007〕

### 数据与材料

- **DAT01** `reported` — 分析样本为全部 64 名被随机分组的虚构本科生，随机后无人被排除；所有人阅读同一份 2,400 词合成研究报告，报告含摘要、引言、方法、结果、讨论和局限。 〔证据：E009〕
- **DAT02** `reported` — 这是一份合成演示：没有真实参与者或真实研究数据，不能当作经验证据引用。 〔证据：E010, E025〕

### 方法与条件

- **MET01** `reported` — 设计为两个臂、个体随机化的合成演示，在三个虚构的高校读书会开展；结果、排除规则与比较方式均在查看演示数据前预先指定。 〔证据：E008〕
- **MET02** `reported` — 参与者按计算机生成的序列以 1:1 分配；两组都拿到同一份报告并拥有 25 分钟。 〔证据：E011〕
- **MET03** `reported` — 模板组须保留报告原章节标题，并给每条事实性笔记附上一条原文锚点；对照组只收到自由摘要提示并要求注明来源，但没有章节或锚点结构。 〔证据：E012〕
- **MET04** `reported` — 两名对分组设盲的评分者评定 20 题摘要任务，分歧先讨论，未解决时由第三名评分者仲裁。 〔证据：E013〕
- **MET05** `reported` — 锚点准确率是事实性笔记中“所引段落确实包含所述事实”的百分比；若论断的强度或适用人群超出所给段落，则编码为过度断言。 〔证据：E013〕
- **MET06** `reported` — 主要分析是锚点准确率对分组作线性回归，并校正基线测验分数。 〔证据：E013〕

### 主要结果

- **RES01** `reported` — 全部 64 名随机参与者均纳入分析。模板组平均锚点准确率为 72%，自由摘要组为 48%；差值 24 个百分点（95% CI 15–33）。 〔证据：E014〕
- **RES02** `reported` — 校正后的差值相近：24 个百分点（95% CI 14–34）。 〔证据：E015〕
- **RES03** `reported` — 过度断言在模板组占 9% 的论断，在自由摘要组占 23%；风险差 -14 个百分点（95% CI -25 至 -3）。 〔证据：E016〕
- **RES04** `reported` — 制作笔记的中位时间为模板组 22 分钟、自由摘要组 21 分钟；差值 1.2 分钟（95% CI -1.0 至 3.4）。 〔证据：E017〕
- **RES05** `derived` — 时间差报告区间的下限为负、上限为正，跨过 0；因此该结果没有显示明确的时间差异，也不能当作等效性的证明。 〔证据：E017〕  
  推断/组合：证据 E017 报告差值 1.2 分钟、95% CI -1.0 至 3.4；区间包含 0，故不能据此断定两组时间有差，也不能凭不显著的区间证明等效。

### 结论

- **CON01** `reported` — 在这个合成演示中，相对同等阅读时间的自由摘要提示，要求保留原标题并为每条事实附锚点之后，来源归属更准确、过度陈述更少。 〔证据：E018, E004〕
- **CON02** `reported` — 对比同时打包了章节标题、逐条锚定和报告形式等多个成分，因此本研究不能识别究竟是哪一成分造成了差异。 〔证据：E019〕
- **CON03** `reported` — 作者认为结果支持在可比的短时读书会任务中继续试验该工作流，但并未显示一般阅读能力的持久改变。 〔证据：E020, E005〕
- **CON04** `derived` — 这篇演示可提供的只是短时、合成任务上的可行性信号，不能外推为真实课堂、长期学习或政策效果的证据。 〔证据：E019, E021, E024〕  
  推断/组合：证据 E019 说明多成分无法拆分，E021 与 E024 分别限定为短时合成任务且数据为演示编造；这些限定共同把可支持结论限制在演示性信号。

### 局限与边界

- **LIM01** `reported` — 任务只使用一份简短的合成文本，且只做即时评分；能否迁移到长篇真实论文以及延迟保持如何，仍未知。 〔证据：E021〕
- **LIM02** `reported` — 评分阶段虽然报告对分组设盲，但模板笔记可能让评分者看出参与者属于哪组。 〔证据：E022〕
- **LIM03** `reported` — 研究没有测量读者是否能独立判断研究质量。 〔证据：E023〕
- **LIM04** `reported` — 没有真实参与者被研究；数值结果只是为演示而编造。 〔证据：E024, E025〕
- **LIM05** `appraisal` — 即使把演示数值当作真实结果，其证据也不足以支持一般课堂政策：任务短、材料合成、结局即时，且干预成分捆绑。 〔证据：E021, E024, E019〕  
  限定：这是读者评价，不是作者的原始结论。
- **LIM06** `not_reported` — 长期保持与整篇真实论文上的表现没有被测量。 〔证据：E021〕  
  检索/判断范围：已检查全文所有 22 个锚点，尤其摘要 b0004、方法 b0008–b0014、结果 b0016、讨论 b0018、局限 b0020；E021 明确说迁移与延迟保持仍未知，未发现对应测量。

## 3. 按论文原有章节的阅读笔记

### 1. Abstract  `S01`

锚点 `b0003` · lines 5-5 · 标题类型 `original`

**本节要点**

- **S01-SUM01** `reported` — 摘要报告一项两臂随机合成演示：64 名虚构参与者，在同等阅读时间下比较模板与自由摘要，模板组锚点准确率更高、过度断言更少。 〔证据：E003, E004〕

**目的 / 问题**

- **S01-PUR01** `reported` — 检验章节对齐、带证据锚点的笔记模板能否改善本科生的论文摘要。 〔证据：E003〕

**结果**

- **S01-RES01** `reported` — 模板组锚点准确率 72% 对 48%（差值 24 个百分点，95% CI 15–33）；过度断言 9% 对 23%（风险差 -14 个百分点，95% CI -25 至 -3）。 〔证据：E004〕

**局限**

- **S01-LIM01** `reported` — 这些演示数据不能确立长期学习，也不能外推到该短任务以外的效果。 〔证据：E005〕

**复用提示：** 摘要同时给出设计、主要数值和作者自设边界；可作快速筛选，但应回看结果与局限段核对。

### 2. 1 Introduction  `S02`

锚点 `b0005` · lines 9-9 · 标题类型 `original`

**本节要点**

- **S02-SUM01** `reported` — 作者从“流畅摘要可能掩盖遗漏研究条件或错配结论”入手，提出证据锚点模板能否改善来源归属并减少不被段落支持的论断。 〔证据：E006, E007〕

**目的 / 问题**

- **S02-PUR01** `reported` — 研究目的聚焦两项结果：正确来源归属与减少过度断言。 〔证据：E007〕

**承接关系：** 由摘要中的问题意识转入第 2 节的设计与操作化。

### 3. 2 Methods  `S03`

锚点 `b0007` · lines 13-13 · 标题类型 `original`

**本节要点**

- **S03-SUM01** `reported` — 总体设计为两臂、个体随机化的合成演示，在三个虚构读书会进行；结果、排除与比较方式预先指定。 〔证据：E008〕

**承接关系：** 接下来的 2.1–2.3 分别交代样本材料、随机化与阅读条件、测量与分析。

### 4. 2.1 Participants and data  `S04`

锚点 `b0009` · lines 17-17 · 标题类型 `original`

**本节要点**

- **S04-SUM01** `reported` — 样本为 64 名全部被随机分组的虚构本科生，无随机后排除；每人读同一份 2,400 词合成报告，材料为演示而无真实数据。 〔证据：E009, E010〕

### 5. 2.2 Randomization and reading conditions  `S05`

锚点 `b0011` · lines 21-21 · 标题类型 `original`

**本节要点**

- **S05-SUM01** `reported` — 按计算机序列 1:1 分配，两组同为 25 分钟同一报告；模板要求保留原标题并对每条事实附原文锚点，对照组仅自由摘要且被要求标注来源。 〔证据：E011, E012〕

### 6. 2.3 Measures and analysis  `S06`

锚点 `b0013` · lines 25-25 · 标题类型 `original`

**本节要点**

- **S06-SUM01** `reported` — 两名设盲评分者评定 20 题摘要任务；锚点准确率检验所引段落是否包含事实，过度断言看强度或人群是否超过段落；主要分析是校正基线分数的线性回归。 〔证据：E013〕

### 7. 3 Results  `S07`

锚点 `b0015` · lines 29-29 · 标题类型 `original`

**本节要点**

- **S07-SUM01** `reported` — 全部 64 名随机参与者均纳入；模板组平均锚点准确率 72% 对 48%，未校正差值 24 个百分点（95% CI 15–33），校正差值 24 个百分点（95% CI 14–34）。 〔证据：E014, E015〕

**结果**

- **S07-RES01** `reported` — 过度断言 9% 对 23%，风险差 -14 个百分点（95% CI -25 至 -3）；制作笔记中位时间 22 对 21 分钟，差值 1.2 分钟（95% CI -1.0 至 3.4）。 〔证据：E016, E017〕
- **S07-RES02** `derived` — 时间差的 95% CI 跨 0，不能据此声称有明显时间差，也不能证明两组等效。 〔证据：E017〕  
  推断/组合：E017 的差值 1.2 分钟、95% CI -1.0 至 3.4 包含 0；只可说不确定，不可把不显著改写成等效。

**承接关系：** 结果段先给主要准确率与校正结果，再给过度断言和时间；随后第 4 节解释并限定。

### 8. 4 Discussion  `S08`

锚点 `b0017` · lines 33-33 · 标题类型 `original`

**本节要点**

- **S08-SUM01** `reported` — 作者解释：在合成演示中，保留原标题并逐条附锚点的要求之后，来源归属更准确、过度陈述更少；但干预捆绑多个成分，不能识别原因。 〔证据：E018, E019〕
- **S08-SUM02** `reported` — 作者把外推限定为可比的短时读书会任务，明确说未显示一般阅读能力的持久改变。 〔证据：E020〕

### 9. 5 Limitations  `S09`

锚点 `b0019` · lines 37-37 · 标题类型 `original`

**本节要点**

- **S09-SUM01** `reported` — 局限包括：短文本、即时评分，长期保持与真实长文迁移未知；评分者虽设盲但可能从笔记识别分组；未测独立判断研究质量；参与者与数值均为虚构或编造。 〔证据：E021, E022, E023, E024〕

**局限**

- **S09-LIM01** `appraisal` — 从研究设计看，证据只能提示后续在短时任务中试验，不可当成一般课堂政策的依据。 〔证据：E021, E019〕  
  限定：读者评价；作者本人只说支持在可比短任务中继续试验（E020）。

### 10. Data availability  `S10`

锚点 `b0021` · lines 41-41 · 标题类型 `original`

**本节要点**

- **S10-SUM01** `reported` — 数据可用性声明：这只是合成接口示例，没有真实参与者数据，不可引作经验证据。 〔证据：E025〕

## 4. 可检索知识点

| ID | 术语/概念 | 释义 | 别名 | 类型 | 证据 |
|---|---|---|---|---|---|
| K001 | 证据锚定笔记模板 / evidence-anchored note template | 要求保留报告原章节标题，并给每条事实性笔记附上一条对应原文锚点的笔记结构。 | section-aligned template; evidence-anchored template | method | E012 |
| K002 | 锚点准确率 / anchor accuracy | 事实性笔记中，所引段落确实包含所述事实的百分比。 | source-anchor accuracy | outcome | E013 |
| K003 | 过度断言 / overclaiming | 论断的强度或适用人群超出所给原文段落所支持的强度或范围。 | claims judged to exceed the source | outcome | E013 |
| K004 | 校正后差值 / adjusted difference | 锚点准确率对分组作线性回归并校正基线测验分数之后的组间差值；本演示中为 24 个百分点（95% CI 14–34）。 |  | statistical_result | E013, E015 |

## 5. 不确定、冲突与未报告

- **U001** `ambiguity` — 评分阶段声称对分组设盲，但模板笔记可能让评分者识别组别；报告没有量化实际破盲程度。 | 影响：可能影响评分者判断，是内部效度威胁。 | 相关证据：E022 | 建议人工复核
- **U002** `not_reported` — 没有延迟后测、长期保持或长篇真实论文迁移的数据；作者明确说这些仍未知。 | 影响：不能推断模板对长期学习或真实论文阅读有效。 | 相关证据：E021
- **U003** `not_reported` — 提供的材料没有参与者级数据或分析代码；数据可用性声明指出整个演示没有真实参与者数据。 | 影响：数值不能由报告独立重算，更不能当作经验证据。 | 相关证据：E025 | 建议人工复核
- **U004** `scope` — 作者明确说数值为演示而编造，本文仅是接口示例。 | 影响：所有结果只能用于测试笔记结构，不能用于真实决策。 | 相关证据：E024, E025

## 6. 证据账本（原文回链）

`quote_matched` 表示短引经规范化（空白、大小写、连字符、兼容字符）后确实出现在指定原文块；它不代替对语义、语境和图表含义的学术判断。

| ID | 核验 | 锚点 | PDF 页/定位 | 类型 | 原文短引（verbatim） |
|---|---|---|---|---|---|
| E001 | quote_matched | b0001 | lines 1-1 | text | The MARGIN-Club Study (SYNTHETIC DEMO): A section-aligned note template for undergraduate paper reading |
| E002 | quote_matched | b0002 | lines 3-3 | text | Demo Author A, Demo Author B · Fictional Journal of Reading Methods (illustrative venue only) · 2099 · DOI: 10.0000/demo-only.not-a-real-doi |
| E003 | quote_matched | b0004 | lines 7-7 | text | We tested whether a section-aligned, evidence-anchored note template improved undergraduate students' written summaries of a research report. In a two-arm individually randomized synthetic demonstration with 64 fictional participants, we compared the template with a free-summary prompt under equal reading time. |
| E004 | quote_matched | b0004 | lines 7-7 | text | The template group had higher source-anchor accuracy (mean 72% versus 48%; difference 24 percentage points, 95% CI 15 to 33) and a lower rate of claims judged to exceed the source (9% versus 23%; difference -14 percentage points, 95% CI -25 to -3). |
| E005 | quote_matched | b0004 | lines 7-7 | text | These demonstration data do not establish long-term learning or effects outside this brief task. |
| E006 | quote_matched | b0006 | lines 11-11 | text | Undergraduate readers often produce fluent summaries that omit study conditions or attach a conclusion to the wrong paragraph. |
| E007 | quote_matched | b0006 | lines 11-11 | text | We therefore asked whether an evidence-anchored note template improves correct source attribution and reduces claims that the supplied passage does not support. |
| E008 | quote_matched | b0008 | lines 15-15 | text | We conducted a two-arm, individually randomized synthetic demonstration in three fictional university journal clubs. The outcomes, exclusions, and contrast below were specified before the demonstration data were inspected. |
| E009 | quote_matched | b0010 | lines 19-19 | text | The analytic sample comprised all 64 fictional undergraduate participants who were randomized; no participant was excluded after randomization. Each participant read the same 2,400-word synthetic research report, which contained an abstract, introduction, methods, results, discussion, and a limitations section. |
| E010 | quote_matched | b0010 | lines 19-19 | text | No real people or real study data were involved in this example. |
| E011 | quote_matched | b0012 | lines 23-23 | text | Participants were assigned 1:1 by a computer-generated sequence. Both arms had 25 minutes with the same report. |
| E012 | quote_matched | b0012 | lines 23-23 | text | The template asked readers to preserve the report's original headings and to attach one verbatim source anchor to each factual note. The comparison condition received a free-summary prompt and was told to cite sources, but was not given the heading or anchor structure. |
| E013 | quote_matched | b0014 | lines 27-27 | text | Two raters masked to condition scored a 20-item summary task. Anchor accuracy was the percentage of factual notes whose cited paragraph actually contained the stated fact. A claim was coded as overclaiming when its strength or population exceeded the supplied passage. Raters resolved disagreements by discussion; a third rater would adjudicate unresolved cases. The primary analysis was a linear regression of anchor accuracy on condition, adjusted for baseline quiz score. |
| E014 | quote_matched | b0016 | lines 31-31 | text | All 64 randomized participants were included. Template participants achieved a mean anchor accuracy of 72%, compared with 48% in the free-summary group (difference 24 percentage points, 95% CI 15 to 33). |
| E015 | quote_matched | b0016 | lines 31-31 | text | The adjusted difference was similar at 24 percentage points (95% CI 14 to 34). |
| E016 | quote_matched | b0016 | lines 31-31 | text | Overclaiming was recorded for 9% of claims in the template group and 23% in the free-summary group (risk difference -14 percentage points, 95% CI -25 to -3). |
| E017 | quote_matched | b0016 | lines 31-31 | text | Median time spent producing notes was 22 minutes in the template group and 21 minutes in the free-summary group (difference 1.2 minutes, 95% CI -1.0 to 3.4). |
| E018 | quote_matched | b0018 | lines 35-35 | text | In this synthetic demonstration, requiring original headings and one source anchor per factual note was followed by more accurate attribution and fewer overstatements than a free-summary prompt with the same reading time. |
| E019 | quote_matched | b0018 | lines 35-35 | text | The contrast bundles several components—headings, per-claim anchoring, and the reporting form—so the demonstration cannot identify which component caused the difference. |
| E020 | quote_matched | b0018 | lines 35-35 | text | The results support testing this workflow in comparable short journal-club tasks; they do not show a lasting change in general reading ability. |
| E021 | quote_matched | b0020 | lines 39-39 | text | The task used one brief synthetic text and immediate scoring, so transfer to long real papers and delayed retention remain unknown. |
| E022 | quote_matched | b0020 | lines 39-39 | text | Raters were masked to condition during scoring, but the template notes may have made group membership apparent. |
| E023 | quote_matched | b0020 | lines 39-39 | text | The study did not measure whether readers could independently judge study quality. |
| E024 | quote_matched | b0020 | lines 39-39 | text | No real participants were studied, and the numerical results are fabricated for demonstration purposes only. |
| E025 | quote_matched | b0022 | lines 43-43 | text | This is a synthetic interface example. It contains no real participant data and must not be cited as empirical evidence. |

## 7. 自动核验与维护记录

- 结构核验通过：`True`；错误 0 项，警告 0 项。
- 原文短引核验：25 条匹配；0 条为待人工查看的视觉/公式证据。
- 自动核验仅证明定位与字面匹配，不证明解释、统计推断或外部真实性；本笔记不声称已有基准得分。

### 变更记录

- `2026-12-26T13:36:00Z` — Agent-authored synthetic demonstration draft from the extracted 22 blocks; all quoted spans copied from the supplied demo paper.
- `2026-12-26T15:24:18Z` — finalize.py 1.3.0: validated 25 verbatim quote(s); enriched evidence locators and claim IDs; rendered result.json/notes.md/validation_report.json.

---
*SourceGround · 源证笔记 · 证据优先，结构随原文，未报告不写成事实。*
