# Part 2 — Flowchart notes（现状 vs 提案）

## 交付物

| 文件 | 说明 |
|---|---|
| `Part2_Flowcharts.pdf` | 2 页 A4 横向：p1 现状流程（as is），p2 提案流程（to be） |
| `current_process.png` / `proposed_process.png` | 2× 分辨率截图（2246×1588） |
| `current_process.svg` / `proposed_process.svg` | 矢量图 |
| `Part2_Flowcharts.html` | 可在浏览器打开的独立页面（内联 SVG） |
| `source/` | 生成源码：`make_svgs.py`（SVG 生成）、`template.html`（版式）、`build.py`（组装） |

重新生成（Windows，需 Chrome）：`python source/make_svgs.py` → `python source/build.py` → 用 Chrome headless 截图或 `--print-to-pdf`。

---

## 图 1 · Current process（现状，as is）

**依据**：GUM Business Pack 与 PRD v0.5 §1；**没有任何内部流程材料，所以整张图是推断**，页面上已明确标注 "inferred … to validate"。

**假设与验证**

| 假设 | 验证方式 |
|---|---|
| 1 名合规/顾问负责人兼做监控，无专职岗位 | 访谈 DoE / 合规 |
| 每周检查 2–3 轮；4 个网站逐一打开，无统一列表 | 2 周工时记录 |
| 每站 10–15 分钟；每周约 25 条新公告，其中约 6 条相关 | 掐表 + 3 个月抓取计数 |
| 读/判 5 分钟/条；写/转 20 分钟/条 | 2 周工时记录 |
| 没有集中邮箱、登记表或现成告警工具 | 访谈 |

**时间账（图上的数字从哪来）**
- 人工浏览：4 站 × 3 轮 × 10 分钟 = **2.0 h/周**
- 阅读判断：25 条 × 5 分钟 = **2.1 h/周**
- 撰写转发：6 条 × 20 分钟 = **2.0 h/周**
- 合计 **≈6 h/周（区间 5–9 h）≈ 0.8 人日/周 ≈ 300 h/年**；不含深读咨询文件、起草客户沟通、延迟/漏报代价。
- 4 个空转格（2–3×/周）是节奏指标，不是时间。

**读图要点**：两个循环 —— "New item? → No · next site" 回到扫描；"Relevant? → No" 回到扫描（不记录）。终点状态 = 无日志、无 SLA、无覆盖保证、无一致评级。底部两条带子分别是"今天花多少时间"和"哪里会出错"（4 个痛点）。

---

## 图 2 · Proposed process（提案，to be）

按 6 个 stage 从上到下读；左侧黑色圆角编号 = stage 编号；颜色含义见右侧 Legend。

| Stage | 做了什么 | 对应 PRD v0.5 |
|---|---|---|
| **1 COLLECT** | 4 个监管、约 20 个 watch page；每 15 分钟轮询（Mon–Fri 07:45–20:00 HKT，其余 60 分钟）；API/RSS/email/HTML 任一通道；快照 + hash + first_seen；按 ref ID/URL+hash 去重、EN/zh 配对。源不健康 → 告警 DoE、暂停 SLA、走 fallback（email/manual capture） | §5.1, §5.2 |
| **2 FILTER & TAG** | AI 判"是否与 GUM 相关"；不相关 → Ignore（带理由存档，不进摘要）；相关 → 打业务线/地域/文件类型/受众标签 → 评 High/Medium/Low + 理由；置信度 <0.6 → needs_review。右侧虚线框是路由提示（业务线 → 分发组；Cross-cutting → 全员；Macau → 澳门/福利负责人） | §5.2, §5.4, §5.5 |
| **3 SUMMARISE** | 按固定模板生成 ≤180 词卡片（TL;DR / What changed / Why it matters / Action / Key dates / 1–3 条引用 / tags）；检查"每个论断是否有逐字引用"——没有 → needs_review；然后按紧急度分流（High / Medium / Low） | §5.3 |
| **4 HUMAN CHECK** | **人审所在**：High 由当值复核人（合规为主、资深顾问备份）在目标 ≤90 分钟内 approve / edit / reject；Medium 由业务线复核人当日 08:30 摘要前审；Low 周五前审。needs_review 也进人工（复核证据并定级） | §5.6 |
| **5 ALERT & DISTRIBUTE** | High：立即可 push + email，先 `UNVERIFIED — AI draft`，批准后 `VERIFIED`；收件人 Compliance、业务线顾问、Management。Medium：每日 08:30 HKT 摘要（业务线顾问、Compliance、Marketing）。Low：周一 08:30 HKT 周报 | §5.5 |
| **6 ARCHIVE, AUDIT & LEARN** | 所有卡片保存 snapshot hash、model/prompt 版本、reviewer、edits、dispatch log、可检索；Rejected/Ignored 带理由存档；反馈闭环：override → labelled example → 月度校准 → 规则；DoE 每周抽 10 条；3 个月回测 | §5.6, §7 |

**右侧栏补充的两条关键规则（图里没画成节点，避免线条交叉）**
- **SLA 时钟**：High 端到端 ≤4 工作小时（p95），中位约 1.5 h；从 `published_at`（源给出时间时）否则 `first_seen_at` 起算；只计 Mon–Fri 09:00–18:00 HKT（不含 HK 公众假期）。例：周五 17:30 发布 → 用 0.5 h → 周一 12:30 到期。
- **两状态分发**：`UNVERIFIED — AI draft` 在起草后 ≤1 分钟到达复核人 + 内部 High 频道；`VERIFIED` 在批准后 ≤5 分钟发出；之后编辑会发 correction notice。
- **Upgrade 阶梯（人为瓶颈时的保护）**：无决定 → 30 分钟提醒 → 60 分钟 backup → 120 分钟升级 DoE owner + Management → 180 工作分钟自动发 `UNVERIFIED — pending review`（audit-logged，需 Compliance 签字同意此政策）。

**图上画出来的异常/分支路径**
- 源不健康 → DoE operator alert（带 fallback）
- 不相关 → Ignore（archived with reason）
- 无逐字引用 / 低置信 → needs_review（进人工）
- 复核拒绝 → Rejected（Band 6 写明 archived with reason）
- 未被审批的 Medium/Low 只显示 "pending" 计数（sidebar）

**没画进图里的（by design）**
- 各源的具体 URL 与采集细节（在 PRD §5.1 的表里）
- 卡片字段级 schema、状态机的实现细节（在 PRD v0.5 附录 A）
- 回测/校准的具体指标（在 PRD §7）
- 分阶段时延预算表（v0.4 §2.4；v0.5 正文只保留端到端 SLA）

---

## 设计取舍（对应 PRD 的关键决定）

1. **为什么轮询 15 分钟**：4 小时预算主要被人审占用，不是采集；15 分钟检测留出 ≥3.5 小时给分诊/复核/派发（约 1,000 次轻量请求/天）。
2. **为什么 High 要两状态**：若等人工批准后再发，复核人一忙就破 4 小时；先发 `UNVERIFIED` 再发 `VERIFIED` 既保时延又保留"人批准"的正式状态，事后编辑发 correction notice。
3. **为什么所有 stage 用 band + 左栏编号**：把"采集 → 筛选 → 摘要 → 评级 → 告警 → 人工复核"做成一眼能读的 pipeline，色块统一（紫=外部、蓝=AI、琥珀=人审、红=High、绿=已分发、灰=归档/兜底）。
4. **为什么现状图放成本带和痛点带**：Part 2 要求的是流程图，但工作量估算和痛点把"为什么需要这个工具"带进了同一页，答辩时可以直接指着讲。
