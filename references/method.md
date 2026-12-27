# 方法、创新点与适用边界

## 1. 观察到的基线失败与设计回应

常见“读论文并总结”的基线容易：套用统一摘要模板、按摘要/标题想当然、把讨论/背景拼成结论、压缩后丢失样本与条件、给模糊出处或错误页码、把推断写成作者结论、遇到扫描件仍硬编。下表是本 Skill 的对应设计，不是对其他产品的评测断言。

| 风险 | SourceGround 的机制 | 产生的可检查记录 |
|---|---|---|
| 通用摘要骨架覆盖原文结构 | 先看实际锚点文本与标题候选，再以真实标题/出现顺序生成 `sections`；`heading_kind` 区分原文与读者添加；每节 `summary` + 可选 facet/transition。 | `sections[].heading/anchor/order`；`coverage.omitted_from_notes`。 |
| 研究问题、数据、条件、结果、局限丢失 | 六个跨章节核心字段；每条是带状态的自足主张；section facet 保留该节特有信息；限制必须 explicit。按 `references/paper-types.md` 对实证、定性、综述、理论/建模等分别检查关键条件，防止套同一摘要模板。 | 六字段计数、section 数、限制定性状态。 |
| 结论回不到原文/引用错段 | 每个 `evidence` 绑定块锚点与逐字短引；主张必须引用 ID；`finalize.py` 实际检索同块规范化子串；错块会提示是否在别块出现。 | `evidence[].verification`、`validation_report.json` 计数与错误定位。 |
| 把推断、评价、未报告写成事实 | 主张必须注明 `reported/derived/appraisal/uncertain/conflict/not_reported/not_applicable`；`derived` 需推导说明，`not_reported` 需搜索范围。 | 每条主张状态与说明，`uncertainties` 另录影响。 |
| 缺失/冲突/扫描件硬猜 | 明确抽取状态、稀疏页、布局提示；读不到返回 `needs_ocr`/`unreadable_encrypted`/`unreadable` 并可写诚实失败/部分结果；视觉证据单列未核验。 | `manifest.json`、`status_reason`、`coverage`、`unverified_visual`。 |
| 笔记不可复用/难检索 | 固定 JSON schema、稳定 ID、Markdown 双输出、`knowledge_points` 含别名/释义/证据、`change_log`；字段字典与模板随包。 | `result.json`、`notes.md`、`knowledge_points`、`change_log`。 |

## 2. 最小而完整的处理链

1. **原始材料识别**：枚举输入，读取 `case.json`/`task.md`，优先使用其中引用的实际论文；有歧义不猜。
2. **锚点化**：`prepare_pack.py` 抽取实际 PDF/DOCX/文本块，产生稳定锚点、定位、页标签、稀疏页/双栏提示。此步不写摘要、不调用外部答案。
3. **实际阅读与结构识别**：Agent 读 `pages`、核对真实标题；标题候选只是引用，不能代替阅读。按原文顺序建章节，综合全文六字段。
4. **证据先行**：抄录同块逐字短引建账本，再写状态清楚的结构化主张；对图/公式/未报告/冲突分流。
5. **确定性收尾**：校验锚点/短引/引用闭包/状态/成功字段；回填页和定位、赋稳定主张 ID、渲染 Markdown 与报告。失败不出最终结果。
6. **人工式复核**：回看数值、条件、图表、任务额外合同与语气，再交付；自动检查边界明示。

## 3. 相对通用摘要/笔记模板的新增点

- **主张级证据图**：不是文末给几个来源链接，而是每条非平凡主张 `evidence_ids → evidence → anchor → quote → block` 可追；同短引可复用，不制造重复引用。
- **字面可核验的错误定位**：错引不仅提示“不匹配”，还在完整论文块中寻找可能真实位置并报告；支持从错误中修改而不是盲重试。
- **结构保真与忠实摘要耦合**：章节标题必须锚到实际块、按顺序；同一结果还有六字段交叉综合，防止只做“每节一句话”而漏条件。
- **认识状态一等公民**：reported/derived/appraisal/uncertain/conflict/not_reported/not_applicable 区分并进入机器输出；读者评价、未报告不能伪装作者事实。
- **诚实的降级路径**：抽取质量状态驱动 OCR/partial/refused 等动作，视觉证据有单独未核验通道，失败不产生假成功。

以上是机制层的新增能力；是否在正式三案例上带来得分/效率提升必须由平台固定对照与真实运行证明，作品不预填收益数字。

## 4. 适用与不适用

适合：有实际输入文本的单篇科研论文/综述/方法学文章的结构化精读、论文卡片、章节笔记、知识条目与可追溯问答。多文件附录可明确分别定位；默认一次一篇主文档，不解析嵌入附件。

不替代：系统综述的穷尽检索与偏倚风险正式量表、统计/计算复现、同行评议结论、医疗法律等专业建议、对未提供全文的猜测。读取不到/不确定不是“没有”，要查范围或标不确定。

## 5. 维护与版本

`metadata.version`/CHANGELOG/脚本 `VERSION` 是发布标识。修改字段/规则时须同步：template、schema 文档、selftest 的合成草稿/期望计数与演示输出。不要静默改变锚点含义或把自动核验描述成语义真实验证。
