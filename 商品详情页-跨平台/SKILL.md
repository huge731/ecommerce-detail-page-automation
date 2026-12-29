---
name: "商品详情页-跨平台"
description: "跨 agent 通用的电商详情页生产技能：证据池→钩子→屏序→生图→机器自检，全流程只依赖文件系统、任意生图渠道与 agent 视觉能力，不绑定任何特定工作台或模型。案例库不足时可浏览器自采补库，自带错题库自我进化机制。当用户说「做详情页」「商品详情」「PDP」「详情页长图」时，可在任意通用 AI Agent（如 Claude Code / OpenClaw / 千问 / 任意 CLI agent）中使用。"
metadata:
  version: "1.13.1"
  author: "坊趣内容工作台"
  owner: "fangqu"
  tag: ecommerce
  platform: "universal"
  source: 3
---

## 商业交付执行入口

用本包 scripts/detail_pipeline.py 执行以下命令，每步都传 --project-dir 指向同一项目。由执行 Agent 根据本次实拍、用户锁定卖点和确认内容生成 plan.md、business-plan.json 和 render-spec.json，契约见 references/business-plan.schema.json。证据用项目内相对文件路径。根据商品定义材质或成分、形态、动作、关系和禁用替代物。每屏按顺序对齐 screen_id、id 和真实资产角色。屏号不自动生成商品文案。layout 默认 standard，可选 hero、ingredients、formula、metrics、portable、closeup、scene、desk、label、action。

1. 依次执行 `init` → `preflight` → 准备真实/底图资产 → `plan-gate` → `product-form` → `render --spec ./render-spec.json` → `validate`（**并额外手动补跑** `check_copy_text.py`、`check_whitespace_gate.py`、`check_color_energy.py`）→ `review-record`（方案 A 两段式交接）→ `business-gate` → `finalize`。**`render-spec.json` 须放项目根目录且 `"output_dir": "."`**。仅调试可用 `render --technical-only`，结果没有放行资格。`detail_pipeline.py` 硬编码 `strict_route=True`（须配备完整案例库并命中已登记品类）；缺少案例库时只能走独立 `check_plan_gate.py --allow-no-case`。
2. 技术通过后交给独立审阅者执行**方案 A 两段式盲审交接**（详见 `references/pipeline-templates.md`）：零剧透盲审员仅看屏图与原始证据输出客观观察值与路径，主控在落盘 `review-input.json` 时补齐 `locator` 自由文本与 `readings` 顺序并核对原值（任何数值/单位/NRV% 差异仍硬阻断），再执行 `review-record --review-result` 回执路径。`review_scope` 列出全部 PNG 文件名，`source_files` 列出对应 `screens/` 文件、`qa/*-mobile.png` 和全部审阅材料。回执绑定当前 `qa/review-pack.json` 和各屏 SHA256。逐屏填写 `commercial_matrix` 和 `fact_matrix`，各行含 `criterion`、`status`、`evidence` 及绑定字段。`blocking_items` 逐项对应 FAIL。保留 `review_id`、`review_stage`、`reviewer_context`、`reviewer_reliability` 和 `independence`。初审失败后同时换审阅者和上下文，事实纠正不得代替 `FINAL_REVIEW`。
3. 仅在取得实际批准后执行 `business-gate --business-result` 批准文件路径（**原件须持久存放在项目目录内，不得放临时目录后移动/删除**）。批准文件含 `plan_gate`、`product_form_gate`、`independent_review`、`manual_readback`、`commercial_decision`、`approver_id`、`evidence_files` 和 `review_sha256`（`review-result.json` 文件摘要）。交付前重新执行 `finalize`，检查返回码和当前状态。材料变化后从失效步骤重跑。不得使用测试回执放行真实项目。

## 版本检查与 GitHub 更新

开工前先读取同目录 `skill-manifest.json` 和 `references/update-policy.md`，再运行 `python scripts/validate_skill_install.py`。如果更新源已配置，运行 `python scripts/update_skill.py` 检查 GitHub Release（`huge731/ecommerce-detail-page-automation`，清单 `latest.json`；公开仓默认免 Token）。版本检查必须先于商品任务。

- `UPDATED`：重新读取新版 `SKILL.md`、`流程图-v1.13.1.md` 与 `references/update-policy.md` 后再按新版执行。
- `CURRENT`：继续当前版本。
- `CHECK_UNAVAILABLE` 或普通 `UPDATE_FAILED`：保留当前版本并记录原因，普通商品项目继续执行，不增加用户问答。仅用户明确要求必须使用最新版本时才在该节点阻断。
- 更新脚本只读取运行环境中的 GitHub connector、`DETAIL_SKILL_GITHUB_TOKEN`、`GITHUB_TOKEN` 或 `GH_TOKEN`，严禁把凭据写入文件、日志、商品证据或项目产物。
- 升级替换边界仅为当前 Skill 根目录，**永不覆盖 `custom/`（含 `详情页审美风格库/custom/`）、`feedback/` 与自有案例库**。

## 执行入口

开工前先读取同目录 `流程图-v1.13.1.md`。本文件采用**渐进披露（Progressive Disclosure）**：主入口控制在 320 行内，只保留核心调度、不可妥协底线与硬锁；细分模板按需读取 `references/`。

普通项目按流程图完成资料识别、营销策划、场景判断、文案定稿、生图合成、机器校验、盲审与定向返修。默认采用方案确认模式，先集中补充影响商业方向的必要信息，再输出简版制作方案，由用户选择直接制作、先做首屏、调整方案或只保留策划。用户明确要求按 AI 判断直接制作完整套时，展示简短执行摘要后直接推进，不重复等待确认。仅当真实商品身份、主推 SKU、关键规格、价格活动、包装原图缺失，或用户锁定卖点与实拍/法规存在硬冲突时，才在对应阻断节点单点停下确认。

# 商品详情页-跨平台 v1.13.1：薄主 Skill + 双独立资源库

> 本版为跨平台通用版，所有落点为纯文件系统操作、生图渠道可插拔，不绑定特定平台、网关或模型。验收对象是**可直接上架的完整商品详情页**（分屏 PNG + 无缝长图 + 复核页 + 自检报告），不是单张产品摄影、场景图或海报。v1.13.0 在 v1.12.0（≥70% 欲望/摄影/情绪/场景、真人在场配比、证据退居脚注、香氛洗护家清赛道卡、`check_plan_gate.py` 预检门）基础上，升级为**商业精排 `html_file` 默认通道 + `design_system.py` + 8 套脱敏样板库 `html-recipes.md`、Playwright 确定性离线渲染与字号级差硬门、绑定式零剧透独立盲审（`review_policy.py`）、`business-gate`/`finalize` 放行链与 `SIL OFL-1.1` 商用字体授权探测**，并保持与 v1.12.0 / v1.11.x 全部脚本与参数 100% 向后兼容。

## 一、架构与双资源库调度

坚持 **1 个薄主 Skill + 2 个独立资源库**，不拆成多套平行入口 Skill：

| 组件 | 路径与定位 | 调度与隔离边界 |
|---|---|---|
| **薄主 Skill** | `商品详情页-跨平台/`（通用版，含 `错题库.md`） | 负责流程调度、4 道硬锁、欲望导演与合规转译、机器门与盲审放行 |
| **资源库 1** | `爆款详情页案例库/`（L1 `cases/` + L2 `mechanisms/`） | 查 `INDUSTRIES.md` 与同类案例借屏序、钩子机制与句式框架，**禁搬原商品数字、功效、配方、评价、Logo 或原文案**；按品类调 L2 通用欲望算子 `DES-01～06` 服务锁定卖点 |
| **资源库 2** | `详情页审美风格库/`（L3 色调推导与 7 轴风格卡） | `builtin/` 内置卡与 `custom/` 私有扩展严格分离（升级永不覆盖 `custom/`）；按商品本色与情绪弧线推导色角色，不死套预设模板 |

### 6 环自闭环与知识读取顺序

```text
[1 建档三栏锁定] → [2 L2 机制路由] → [3 欲望导演 + 视觉主次对齐 + 合规不失血转译]
       ↓
[6 自进化沉淀]   ← [5 机器门 + 独立盲审] ← [4 L3 色调推导与 7 轴骨架]
```

**固定读取顺序**：商品最高清原图与 `evidence.md` → 行业注册表与同类案例（L1）→ L2 通用欲望算子 `DES-01～06` → `错题库.md` 原始台账（仅溯源）→ 适用客户反馈卡 `feedback/`（仅项目级参考，不证转化或销量）→ `references/generalized-error-rules.md`（仅调用带 `GER-xxx`、适用边界与回归证据的规则）→ 当前商品方案与回读。缺失案例库、风格库、错题库或反馈卡时内部记录并按默认规则继续，不增加问答。

## 二、4 道用户卖点/利益点锁定硬锁

为兼顾「绝不乱动用户原给卖点/利益点」与「普通项目不加多余问卷」，执行四道硬锁：

| 硬锁 | 所在环节 | 强制约束 | 放行 / 拦截条件 |
|---|---|---|---|
| **锁 1 · 建档三栏分离** | Step 1 | 强拆 `LOCKED`（用户已给卖点/利益点原话、主辅顺序 **＋ 包装最高清原图原印主 Slogan** → 只读锁定，禁改/禁换/禁删/禁降级）、`EVIDENCE`（包装实拍与权威数据 → 只做支撑，禁自动升格为主卖点）、`CANDIDATE`（AI 新发掘或想加强的点 → 默认不进主位，仅列交付附注等用户确认） | `EVIDENCE` 偷占主卖点、`CANDIDATE` 偷占主标题或删丢原印 Slogan 即不放行 |
| **锁 2 · 策划与视觉主次对齐** | Step 2–4 | 主标题、核心屏、利益与收口主线只能围绕 `LOCKED` 展开；**严禁“换标题不换图”假改**——画面主体面积、道具数量、分组层级必须同步拉通 `LOCKED` | 例：主卖点锁定核心主角组合，画面却仍平铺全部辅料抢戏，直接驳回 |
| **锁 3 · 冲突单点确认** | Step 2 | 无硬冲突时直接严格按 `LOCKED` 出稿，不加多余问卷；仅当 `LOCKED` 与包装原图/法规**存在硬冲突**（如字面不一致、缺证功效/价格）时主动停下请用户拍板口径 | AI 发掘的加强点单列交付附注，不影响成稿 |
| **锁 4 · 机器门 + 盲审保真** | Step 5 | `scripts/check_copy_text.py --locked-claims` 校验锁定核心词全在位，`--banned-terms` 拦截未授权 `CANDIDATE` 主词与旧错词；独立盲审核查画面主次是否真拉通锁定卖点 | 任一锁定词缺失、降级、替换或混入未授权主词即驳回 |

## 三、开工资料与事实底线

### 生图前资料分阶段

| 阶段 | 最低条件 | 缺失时的处理 |
|---|---|---|
| 策划 | 商品身份、至少一种可信资料、一个真实特点或用途、任务对象无歧义 | 先列缺口，允许完成商品分析、营销方向、屏序和文案 |
| 制作 | 主推 SKU/组合、真实商品主体素材、计划事实来源、核心卖点、平台或画幅、生成授权 | 只暂停依赖缺失资料的屏或动作，不生成伪造包装 |
| 交付 | 事实、文案、包装保真、机器检查、逐屏回读、盲审和一致性检查 | 不签发最终交付通过 |

### 生图前交互模式

- **方案确认模式**：用户只说“帮我做详情页”时使用。先输出简版方案确认卡，未获得制作选择前不调用正式生图。
- **全自动模式**：用户明确要求按 AI 判断直接制作完整套时使用。展示商品、卖点、规格、屏数和生成范围摘要后直接推进。出现事实冲突、资料缺失或授权不足时仍必须暂停。
- **首屏确认模式**：用户要求先看首屏时使用。只检查首屏依赖，首屏完成后等待反馈，不自动生成剩余屏。
- **仅策划模式**：用户要求先分析、先出方案或先给文案时使用，不调用生图。

方案确认卡至少包含商品和主推 SKU、核心人群建议、核心卖点及证据、视觉方向、屏数、价格活动规则、本次生成范围、必须补充资料和不使用的风险表达。

### 内部提取与核对（不发多余问卷）

- **内部提取四项**：标准品名（与包装一致）、面向人群（一句话画像）、用户卖点/利益（原样进 `LOCKED`）、当前有效活动利益（没有就写「无」）。
- **助手补充核对五项**：包装正面+背面+细节**实拍原图**（严禁用在架页截图、竞品图、案例卡配图当产品包装）、规格净含量、销售平台与画幅、品牌素材（Logo/标准色/字体）、禁用表达（默认按平台广告法）。
- **最小可策划资料**：商品身份、真实产品图或确认过的产品资料、至少一个真实卖点或用途。缺省展示层信息按默认值继续并在方案中标注工作假设。
- **最小可制作资料**：主推 SKU 或组合、可用于商品主体合成的真实或用户确认素材、计划使用事实的来源、平台或画幅、生成范围授权。缺少非关键角度时，只暂停依赖该角度的屏。

### 事实核验与不可妥协底线

1. **最高清原图核验**：开工建档、配料核对与成图回读涉及营养表、配料表、背标文字、规格与包装形态时，**必须直接回看本地最高清原图**，严禁盲信二手 `evidence.md` 转录文本。
2. **严禁编造**：不得编造功效、价格、活动、认证、检测报告、销量或冲调参数。未取得水温、水量、时长依据时，只写拆包、搅开等可见动作并注明「冲调方式以包装说明为准」。
3. **营养表两列分清**：宣称数字只取「每 100g 含量」列，`NRV%` 仅作括号标注；任何「N 样/无 X」断言必须逐字对照包装配料表原文。
4. **真实包装实拍合成**：外袋、内包和背标一律用用户提供或确认的实物照片抠图后合成。生成底图只做环境、人物手部、食物与道具，禁止生图模型重绘包装文字、Logo 或图案。生成场景图标注「场景示意」，合成实拍包装标注「包装为实物拍摄合成」。

### 高频错题速查（开工前自问）

| 类别 | 高频踩坑 | 预防动作 |
|---|---|---|
| 事实 | 营养表 `NRV%` 当含量抄；文案「N 样/无 X」与配料表冲突 | 数字只取含量列；数量/排除项逐字核对最高清原图配料表 |
| 来源 | 拿在架页截图当包装；轻信二手 `evidence.md` 转录 | 包装只用用户确认实拍原图；核验必须回看最高清原图 |
| 锁定 | 擅改用户卖点顺序；「换标题不换图」假改 | 执行 4 道硬锁，画面主次面积与分组层级同步拉通 `LOCKED` |
| 视觉 | 痛点屏冷蓝断层；模型重绘包身长字漂移 | 全片统一色板与光线；文字默认后期排版，包身走实拍白名单 |
| 配比 | 价格/利益挤占核心屏；把参数清单当详情页 | 利益 ≤2 屏、成分 ≥3 屏「料→因→果」；纯核对屏上限按 `references/category-contracts.json` 的 `max_proof_screens` 执行 |
| 场景 | 通用道具冒充专属场景；食品只有暖光无食欲证据 | ≥2 专属硬锚点+排反向锚点；≥2 类可观察食欲证据 |
| 钩子 | 平铺说明书标题；轻钩子同批扎堆 | 覆盖 ≥3 种机制，优先重钩子压阵，过 3 项复述自检 |

### 色调推导与三类资产职责（联动 L3 `详情页审美风格库/`）

- **四步推导色角色**：主识别色取自真实包装/商品本色 → 低彩度中性阅读底色 → 受控反差欲望强调色（每屏 ≤1 处主强调）→ 正文与证据文字对比度 ≥4.5:1。
- **情绪明暗弧线**：首屏与峰值屏用强聚光/高食欲对比，配料/数据/背标屏用高可读浅底，禁止连续 4 屏重色压抑。
- **三类资产分工**：商拍/飞溅/微距管「想买（欲望）」；转盘/雷达/等价图/对照表管「看懂值（算账）」；真实包装抠图/背标管「敢买（信任）」。

## 四、欲望导演、合规转译与核心纠偏硬规

### L2 通用欲望算子快速路由（`爆款详情页案例库/mechanisms/`）

| 算子 | 通用机制 | 调度原则 |
|---|---|---|
| `DES-01` | 多元内容物可视化 | 用分组/转盘/层析放大 `LOCKED` 主角，不平铺抢戏 |
| `DES-02` | 标尺等价换算 | 对比参照须有权威出处（同款/合理等价），标明口径 |
| `DES-03` | 单点王炸放大 | 把全品最强真实差异独立给 1 整屏主视觉 |
| `DES-04` | 替代品痛点对照 | 同形态控制变量对比，严禁偷换规格/干湿/比例 |
| `DES-05` | 场景压缩比控制 | 默认 1～1.5 屏讲完所有场景，严禁挤死卖点屏 |
| `DES-06` | 顾虑先杀/坦诚反转 | 主动摊开真实短板或顾虑再给解法反转 |

### 核心纠偏硬规（逐项硬门）

1. **欲望导演优先 + 证据归脚注（严禁防卫型报告化）**：先以欲望导演把 `LOCKED` 利益翻译为「想买 / 看懂值 / 敢买」三层表达。合规护栏拦截红线词时，**必须同步提供同强度合法替代建议**，严禁只删词留白。**所有报告编号、口径差异、未满瓶/暂缺背标等免责边界，一律退居底部小字脚注或唯一轻核对收口区；严禁把「缺什么报告 / 不是什么」升格为前中段整屏大标题**。
2. **三大反冷 PPT / 反表格摆锤规则**（防把详情页做成冷冰冰仪表盘或 Excel 报价单）：
   - **≥70% 画面给摄影大片 / 人物情绪 / 质感 / 场景**：整页至少 70% 视觉面积由全幅摄影、人物使用情绪、材质/流体微距、鲜活氛围物象承担；**严禁用后台圆角白卡、三色边框仪表盘或密密麻麻 Excel 表格冒充卖点屏与利益屏**。
   - **数据做轻量印章，禁重复轰炸**：同一检测数字或报告全页最多集中呈现 1 次（轻量标尺或角标），不当主角压倒商品与欲望视觉。
   - **纯核对/报告屏上限按品类契约执行**：读取 `references/category-contracts.json`（食品/洗护/香氛默认 `max_proof_screens = 1`；美妆功效/实证类 `max_proof_screens = 2`，允许「1 屏前后/仪器对比 + 1 屏检测报告原图与自评」），严禁把洗护/食品的反报表规则机械套到美妆。
3. **单一摄影世界观与色板主次律（禁跨品串色与多色糖果字）**：新单品开工必须先对**当前单品最高清实拍包装**采样 RGB/HSV，但**严格遵守「1 统一底调 + 1 主识别色 + ≤1 克制强调色」**——双色/多色产品严禁同时把 3 种高存在感色涂满主标题、卡片边框和渐变按钮；严禁惯性沿用上一个项目的色板。
4. **三轴路由 + 品类契约硬锁 + 标杆闭环入库**：开工（及每次大改风格返修前）必按三轴拆分——① **品类价值轴**（先匹配 `references/category-contracts.json`，**禁跨品类错引邻类 `playbook`，禁漏品类必交证据槽位**）；② **包装 3 信号 → 视觉母题 & 排除母题**（只读最高清实拍的容器材质/图形字体/底色彩度客观选轨，**严禁按品类字面盲猜古风或现代**）；③ **商业欲望物理底线**。未注册新行业必须先完成 ≥5 家标杆 20 项全拆入库并登记契约后再开工；无法识别品类/母题则直接问用户（开跑前必跑 `scripts/check_plan_gate.py --strict-route`）。
5. **真人在场配比（告别空桌空屋）**：生活/情绪/食品/香氛/洗护类全套至少规划 **1–2 屏自然真人在场场景**（优先背影/侧影/半身自然状态，禁 AI 假笑正脸怼镜头）**+ 1 屏手部动作微距**；禁止全套只靠空桌、空房间或静物冒充场景屏。
6. **受众场景证据门与食欲证据门**：每个声明场景须有 ≥2 类专属硬锚点且无相邻场景反向锚点（桌面、杯子、窗边、暖光、手、绿植、笔记本等通用元素不计专属锚点）；冲调类九屏 ≥3 屏可见真实使用场景，首屏含成品热食/饮品与生活时刻。食品类至少 2 类可观察食欲证据（成品状态 / 食物动作 / 质地 / 食品本色对比 / 使用关系）。
7. **对比图同款/同形态控制变量**：所有对照图、痛点图与标尺图必须保持同款、同品类或同形态控制变量，标注真实参照与口径。
8. **弹性高度裁切与空白带硬门（禁非满幅屏写死固定高度 / 禁原图大空墙）**：单屏按内容弹性裁高（校验配合 `check_detail_output.py --height 0`），**顶部留白 ≤15%**；非满幅卡片屏**严禁写死固定 `height:` 制造底部空白墙**，原图自带大片空墙须裁剪上移，出图必过 `scripts/check_whitespace_gate.py`（`GER-012`）。
9. **文字渲染三选一（C-05）+ 首图缩略图品类识别 + C-01 候选核验**：每屏执行卡须指定文字路线——① 无新增文字；② 留白后期排（HTML/合成层精确排字，**默认主力**）；③ 短字模型出字（单屏 ≤40 字且逐字回读）。首图 360px 缩略图遮住副文案仍须一眼认出品类。装箱清单外配件、未入配方整果及假透视装载不得入画（C-01 候选核验项，未满 ≥2 独立项目暂不晋级 `GER`）。

## 五、屏序、钩子与文案要点

### 默认屏序（7 屏基线，长决策链扩至 9 屏）

| 屏 | 回答的买家疑问 | 核心内容构成 |
|---|---|---|
| 1 首屏 | 这是什么、凭什么看我 | 商品主视觉 + 强钩子（≤12 字）+ 人群/场景锚点 + 真实活动角标（仅有效活动） |
| 2 痛点 | 我现在有什么麻烦 | 同暖调场景化痛点道具 + 具体时刻麻烦，不出现产品 |
| 3 解法 | 它怎么解决 | 使用动作与可见机制，≤3 条简洁说明 |
| 4 卖点 | 比别的强在哪 | 围绕 `LOCKED` 展开，一屏一主结论配可观察画面证据 |
| 5 细节 | 原料/做工靠不靠谱 | 粉体、冲调、微距、结构或「料→因→果」配方角色 |
| 6 信任 | 凭什么信你 | 理性印章、真实参数/背标核对（纯核对屏全套 ≤1） |
| 7 收口 | 现在买什么 | 回扣首屏钩子生活词 + 规格选择；有有效活动时 CTA 内嵌折算价格锚点 |

长决策链类目扩至 9 屏（增场景/成分/背标核对），仅有效活动时插独立利益屏；亚马逊 A+ 按模块拆，不硬拼长图。

### 钩子、配比与文案硬线

- **首屏钩子强度与覆盖门**：禁止「产品名 + 动作」平铺式说明书标题。内部比较 ≥3 种不同机制，优先重钩子（权威数字+口径脚注 / 顾虑反转 / 热词站队）压阵；过 3 项自检（10 字内可复述、含人群或场景词、竞品用会违和）。
- **卖点配比与「料→因→果」**：价格/利益类 ≤2 屏，成分/机制类 ≥3 屏且逐味讲清配方/感官角色，禁清单陈列冒充机制；全页 ≥1 个动态感镜头或视频槽位。
- **文案与节奏约束**：主标题 ≤12 字，副文案 ≤40 字；每屏只留 1 个唯一记忆节点；全片统一色调推导（至少 3 种明暗/饱和度层级，痛点屏同暖调以道具表达）；相邻屏禁止主体、景别、文案任务三项同时重复；九宫格 ≥3 种版面骨架。**跨品类通用张力层与色块密度分轨**按需读 `references/copy-tension-playbook.md`（文案张力全品类共用，色块密度按品类分轨，绝不一刀切）。

### 活动利益层（仅有效活动启用）

无有效活动时直接省略促销、改用规格与使用价值收口，不追问价格。有真实有效活动时三处必埋：

1. **首屏高对比角标**：呈现真实活动价或赠品，底色与主视觉形成受控反差。
2. **独立利益屏**（痛点后、参数前）：用折算句式（「一条约 X 元」）讲清买到什么、数量、赠品与保障。
3. **收口 CTA 放大**：折算价格锚点直接进按钮，降低最后一步行动阻力。

### 商业信息降噪与说明书测试

- 每屏先写一句「买家看到后应立刻判断什么」的反应句，主标题与第一焦点严格服务该判断。
- 信息屏按「一个结论 + 一条证据 + 一组备查」分层，四项以上等权数据严禁连续排成说明书清单。
- 遮住品牌和照片做说明书测试：仍像参数页或操作手册即重排。

## 六、制作落地与环境口径（跨平台版）

| 依赖 / 环节 | 跨平台通用执行方式 |
|---|---|
| 工作目录与档案 | 默认 `./detail-output/<项目名>/`，写入 `evidence.md`（含 `LOCKED/EVIDENCE/CANDIDATE` 三栏）与 `plan.md` |
| 案例与风格库 | 直接读取 `爆款详情页案例库/cases/`、`INDUSTRIES.md` 与 `详情页审美风格库/`；缺失不阻断普通项目 |
| 生图渠道（可插拔） | 由运行环境与各家 agent 自行配置并选用（如内置生图工具、MCP 生图服务、任意通用文生图/图生图 API 或本地工作流），本 Skill 不写死特定供应商、网关或模型型号。生图前必先看参考图，包身文字严格白名单枚举。生图渠道只负责资料判断、文案策划和无字氛围底图，真实包装合成、排版、技术门、状态机与最终放行由 Skill 内置确定性运行时负责。未配置可用生图渠道时，先停在方案或底图阶段，不得签发完整详情页通过 |
| 浏览器自采（可选） | 仅任务明确要求补库且环境具备浏览器工具时按正常登录态采集，无则跳过并记录，不增加问答 |
| 中断续跑与落点 | 续跑先盘点已过门 `screens/*.png`，只补失败或缺失屏；由 `scripts/build_review_pack.py` 调用技术门生成 `final-long.png` |
| 交付留档 | `screens/*.png`、`final-long.png`、复核页、`evidence.md`、`plan.md`、`copy.txt`、`self-check.md`、`layout-check.json`、`review-check.json` |

### 商业精排 `html_file` 通道与设计系统基座

商业出图**默认走 `html_file` 商业精排通道**（先按 `references/html-recipes.md` 选用脱敏样板）；预设 `layout` 模式（100% 向后兼容）仅作极简兜底，且已统一接入 `scripts/design_system.py` 衬线+无衬线字号级差：

- **设计系统基座（`scripts/design_system.py`）**：通过 `/* DESIGN_SYSTEM */` 占位符（或自动注入 `</head>` 前）提供统一 CSS token（`--base`、`--primary`、`--accent`、`--font-title`、`--font-eyebrow`、`--font-body`、`--font-footnote`）、本地/环境变量字体解析（`DETAIL_SKILL_FONT_SERIF` / `DETAIL_SKILL_FONT_SANS` + 开源字体栈兜底）及 `.canvas`/`.screen`、`.eyebrow-bar`、`.kpi-card`、`.dtag`、`.qa-card`、`.compare-grid`、`.scene-card`、`.foot-strip`、`.closing-bar` 等基础组件类。
- **商用字体授权口径（SIL OFL-1.1）**：默认推荐商用安全开源字体 `Noto Serif SC` / `Noto Sans SC` / `Source Han Serif SC` / `Source Han Sans SC`（**SIL OFL-1.1**）；仓库不打包 `.ttf/.otf` 字体文件，请通过 `DETAIL_SKILL_FONT_SERIF` / `DETAIL_SKILL_FONT_SANS` 环境变量或本地 `fonts/` 目录挂载。禁止在未确认授权下静默使用受限系统字体（如 `Microsoft YaHei`、`SimSun`、`STSong`、`PingFang`）导出商用成稿；品牌定制字体须自行核验商用授权；本地 `_html/*.html` 可能含本机路径 URI，仅供本地离线渲染，勿直接对外分发。
- **资产白名单锁与确定性内联**：自定义 HTML 严禁使用任何 `http://`、`https://`、协议相对 `//`、原始 `file://` 资源引用（含 `src`/`srcset`/`href`/`url(...)`/`@import` 及 HTML 实体编码）或 `<iframe>`/`<object>`，渲染器同时通过 Playwright 离线路由拦截一切外部网络请求，并必须使用 `{{asset:<role>}}` 或 `{{file:<rel_path>}}` 占位符在项目根目录白名单内校验后内联为 `data:` URI；`detail_pipeline.py` 自动将 `html_file` 及其 `{{file:...}}` 引用文件纳入 SHA256 输入锁。
- **字号级差硬门**：商业精排屏须为可见文案元素标注 `data-role="title|heading|subtitle|body|caption|footnote"`（自动忽略 `display:none`/`visibility:hidden`/`opacity:0` 等隐藏元素）；渲染器在截图前强制校验主标题与正文均存在、`footnote`/`caption` 字号 **≤22px** 且主标题/正文字号比 **≥1.8x**，不达标即阻断且不残留孤儿 PNG。
- **盲跑避坑 3 条**：① 纯预设模式要求 `copy.txt` 与整段渲染文案一致，`html_file`/混合模式要求 `copy.txt` 逐字包含全部 `--locked-claims` 及 `render-spec.json` 剥离空白后的 `title`（含标点）；② `plan.md` 排除说明中勿直接点名被禁用的 `*-playbook.md` 文件名（会触发 `PLAYBOOK_REF_RE` 静态拦截）；③ `screen_jobs` 文本字段内勿以否定句出现 `forbidden_substitutes` 中的高危词（子串匹配会误击否定句）。

## 七、机器自检、独立盲审与放行硬门

1. **文案机械门（`scripts/check_copy_text.py`）**：零依赖离线运行，执行占位符硬阻断、内部术语泄漏硬阻断、套话软提示、精确字数计数，并以 `--locked-claims` 校验 `LOCKED` 核心词、`--banned-terms` 拦截未授权 `CANDIDATE` 主词与旧错词。命令见 `references/output-validation.md`。
2. **图像技术门（`scripts/check_detail_output.py` + `check_whitespace_gate.py` + `check_color_energy.py`）**：核对编号、数量、PNG 解码、重复图、360px 预览与长图逐像素拼接（弹性高度屏传 `--height 0`）；同时必跑 `check_whitespace_gate.py`（拦截纯平空带与原图低纹理空墙，`GER-012`）与 `check_color_energy.py`（彩图/洗护防发灰寡淡，`GER-013`）。机器通过仍保留 `PENDING_MANUAL_READBACK`，不可替代人工看图。
3. **独立只读「挑剔买家盲审」**：成图后须以**不读 `plan.md`、不看脚本/提示词**的只读视角实际看图（优先交由独立只读会话/代理执行），核验前 3 秒停留、≥2 屏食欲/欲望峰值、滑屏动力、缩略图品类识别、C-01 幽灵配件/整果、以及**用户原给锁定卖点是否原样居主位且画面主次真拉通**。
4. **4 项排版硬门（逐屏）**：① 逐字文案（对照定稿与最高清原图）；② 5% 版式安全区；③ 3% 模块边界与净空；④ 360px 手机缩略图实读。任一失败或未验只返修受影响屏并重验，**禁带病交付**。
5. **一致性矩阵（全套）**：核对产品形态/Logo 一致、全片色板统一、各屏数字互不矛盾、首尾钩子呼应、场景无串场、真人在场配比（1–2 屏自然人物 + 1 屏手部动作）、反冷 PPT 占比（≥70% / 纯核对屏上限按 `references/category-contracts.json` 的 `max_proof_screens` 执行）与去掉装饰后是否仍成立。

### 商业证据清晰度门

`business-plan.json` 可声明 `evidence_quality`，用于阻断无法逐字核对的背标、营养表和标签证据。

```json
{"evidence_quality": {"min_short_side": 1200, "required_roles": ["back_label", "nutrition_evidence", "label"]}}
```

- `required_roles` 只检查指定资产角色，未声明时默认检查 `back_label`、`nutrition_evidence` 和 `label`。
- `min_short_side` 默认是 `1200` 像素。检查 PNG、JPEG 以及 SVG 内嵌位图的有效尺寸，该值是清晰度预警线，不是单独的硬阻断线。
- SVG 按内嵌原始位图尺寸计入证据清晰度，外层画布放大不能提升证据等级。
- 读取不到尺寸时仍然阻断。短边低于阈值时返回 `EVIDENCE_RESOLUTION_WARNING`，允许继续，但必须在独立盲审中确认背标关键数字、单位和配料文字实际可读。实际无法核对时，盲审回执必须 FAIL。
- 补齐高清原图后必须从策划门重新开始，并生成新的盲审回执。

### 证据行契约、`review-record` 绑定回执与零剧透盲审边界

- **`business-plan.json` 的 `review_rows` 契约**：每个含营养/指标读数的 `screen_jobs` 条目须声明 `review_rows` 数组，每行必须包含且仅包含 `source`、`locator`、`label`、`basis`、`value`、`unit`、`nrv` 七个非空字段（其中 `value` 须为纯数字串，如 `13.1`，不含单位）；`source` 须命中该屏 `fact_evidence`，同屏内 `(label, basis)` 不可重复，且页面文案中的全部营养读数与 `% NRV` 必须经单位归一后在 `review_rows` 中有精确依据。
- **`review-record` 绑定回执必填字段**：盲审回执 JSON 顶层须包含 `review_id`、`review_stage`、`reviewer_context`、`reviewer_reliability`、`independent_blind_review`、`manual_readback`、`report`、`independence`、`screens_sha256`、`commercial_matrix`、`fact_matrix`、`blocking_items`；其中 `commercial_matrix` 与 `fact_matrix` 的每屏每条回执项须同时包含 `criterion`、`status`、`evidence` 及绑定字段 `screen_id`、`png`、`observed_title`、`png_sha256`、`mobile_sha256`、`references`（`fact_matrix` 同时须绑定 `readings`）。
- **零剧透独立盲审边界**：派发纯只读审阅者执行独立盲审时，**仅**向审阅者传参读图可用屏图（`screens/*.png`）、手机预览图（`qa/*-mobile.png`）与原始证据图的绝对路径，回执 JSON 中的 `source_files` 与 `references` 仍须使用项目内相对路径；**严禁**传入 `plan.md`、`business-plan.json`、`render-spec.json` 或 `evidence.md`，确保审阅结论完全基于实际画面与原始证据读出。可复制标准派发模板与商业审美/事实一票否决卡见 `references/aesthetic-readback.md`。

### 运行时能力探测与三类执行结论（严禁混淆）

开工前运行 `python scripts/runtime_probe.py --strict`。该探测区分 SPEC、GATE 和 RUNTIME 三层。缺少原生执行器、Playwright、Chromium 或中文字体时必须输出 `EXECUTION_RUNTIME_MISSING` 并阻断完整详情页放行。计划门、文案门和图像技术门通过只代表检查通过，不能替代原生执行器、人工回读或独立盲审。

- **自动通过**：`check_copy_text.py` 与 `check_detail_output.py` 通过，仅代表词法与文件结构达标。
- **盲审与回读通过**：独立只读挑剔买家盲审 + 逐屏 4 项排版硬门 + 全套一致性矩阵全部实际看图通过。
- **最终放行**：自动通过与人工/独立盲审通过缺一不可；任一「失败」或「未验」不得签发交付通过。

### 数字溯源与交付附注

- 文案与图表中的每个数字必须能在 `evidence.md` 数字溯源表中查到来源与计算式（如 `2.5g 蛋白/条 ← 12.5g/100g × 20g`）。
- AI 新发掘但未获用户授权入主位的 `CANDIDATE` 增强点，统一单列在交付附注「可选加强建议」中，供用户下次决定是否采纳。

## 八、错题回收与渐进式文档索引

每次用户修改产出即在 `错题库.md` 追加记录（日期/项目/原话/原文 vs 改动/六类根因/原始画面），累计 5 条复核；**单品定稿（如「这个可以」）只落该品 `self-check.md` / `feedback/`，严禁直改通用 `*-playbook.md`、`GER-xxx` 或主 Skill**。满足 ≥2 独立项目、脱离单品事实、边界清晰且回归通过四项条件，并获用户确认后，再晋级 `references/generalized-error-rules.md`（`GER-xxx`）。

| 按需读取文件 | 触发时机 |
|---|---|
| `流程图-v1.13.1.md` | 开工必读，核对 0～16 步输入输出、硬锁与门控 |
| `references/module-copy-rules.md` | 建档三栏、`evidence.md` 四来源/四级状态（C-03）、换品类测试与澄清归位（C-04）、合规同强度转译 |
| `references/commercial-aesthetic-rules.md` | 反冷 PPT 三法则、同款对照变量、弹性高度裁切、文字渲染三选一（C-05）、C-01 候选核验项 |
| `references/aesthetic-readback.md` | 独立挑剔买家盲审清单、零剧透派发模板、一票否决卡、首图缩略图自检、锁定卖点保真、最高清原图复核 |
| `references/html-recipes.md` | 商业精排 `html_file` 默认通道 8 类跨品类脱敏 HTML 骨架样板库 |
| `references/pipeline-templates.md` | 全链路 7 个最小可复制契约模板（依赖安装、`plan.md`、`business-plan.json`、`render-spec.json`、`copy.txt`、`review-result.json` 方案 A 两段式交接、`business-result.json`/`revocation.json`） |
| `references/output-validation.md` | `check_copy_text.py`、`check_detail_output.py --height 0`、`check_whitespace_gate.py` 与 `check_color_energy.py` 命令 |
| `references/audience-aesthetic-map.md` | 受众—审美映射与场景硬锚点/反向锚点模板 |
| `references/copy-tension-playbook.md` | **全品类文案张力通用层**（三层配合、双语域、5 大声道与色块密度分轨、三路打擂台、元语言拦截） |
| `references/food-nutrition-playbook.md` | 食品与冲调营养品类（饱满色块对比轨、NRV 口径显式标注、糖量坦诚反转、形态一致与合规披露） |
| `references/incense-emotion-playbook.md` | 线香与情绪香氛品类（三轴路由：现代植物灵感 vs 传统非遗古风双母题、冲突母题黑名单、时间量化、香气刻度尺、4 要素形态、1:1 机位与真人在场） |
| `references/homecare-scent-playbook.md` | 香氛洗护与家清品类（洁净质感摄影轨、双香对称、微胶囊/乳液质感、瓶袋试香漏斗、洗护红线；**禁混用于美妆护肤**） |
| `references/skincare-beauty-playbook.md` | 美妆护肤与涂抹/水光面膜品类（实拍三步+半涂全涂、前后/仪器对比、检测报告原图 `max_proof_screens=2`、红区微距防吓人、4 轨视觉母题） |
| `references/category-contracts.json` | **品类成交契约单一真源**（跨品类禁用卡片、必交证据槽位、`max_proof_screens`、盲审必答 3 问；被 `check_plan_gate.py` 直接消费） |
| `references/generalized-error-rules.md` | 已批准通用规则 `GER-001～013` 与适用边界 |
| `references/preference-rules.md` | 项目级偏好卡字段与适用范围 |
| `references/update-policy.md` / `安装与升级.md` | GitHub 升级、回滚与 `custom/`/`feedback/` 隔离 |

## 绝对边界

- 不承诺流量或转化率；商业审美回读不等于真实平台投放验证。
- 不生成虚假检测报告、虚假销量、虚假对比，不混入他牌产品图。
- 历史流程归档于 `archive/`（如 `archive/v1.12.0/流程图-v1.12.0.md`、`archive/v1.11.1/流程图-v1.11.1.md`），仅供溯源。

