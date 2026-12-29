# 全链路契约与最小可复制模板（v1.13.0）

> 本文提供从 S0 到 S16 零脑补跑通详情页生产与放行链所需的 7 个最小可复制模块。所有 JSON 块均为合法标准 JSON，可直接复制替换字段与项目内相对路径。请勿在正式项目中照抄占位文本或使用测试回执放行。

---

## 模块 1：跨平台依赖安装与开源字体配置

默认统一使用 `python` 命令（Windows 未将 `python` 加入 PATH 时，可改用 `py -3`）：

```bash
python -m pip install playwright pillow numpy
python -m playwright install chromium
```

或合并执行：

```bash
pip install playwright pillow numpy && playwright install chromium
```

### 商用安全开源字体（SIL OFL-1.1）

仓库不打包字体文件。推荐下载并挂载 `Noto Serif SC` / `Noto Sans SC` / `Source Han Serif SC` / `Source Han Sans SC`（**SIL OFL-1.1**），常见文件名：

- 衬线标题：`NotoSerifSC-VF.ttf`、`NotoSerifSC-Regular.ttf`、`NotoSerifCJKsc-Regular.otf`
- 无衬线正文：`NotoSansSC-VF.ttf`、`NotoSansSC-Regular.ttf`、`NotoSansCJKsc-Regular.otf`

可放入 `fonts/`、`assets/fonts/`、`shared/fonts/` 或通过环境变量显式指定：

```bash
# macOS / Linux
export DETAIL_SKILL_FONT_SERIF="/path/to/NotoSerifSC-VF.ttf"
export DETAIL_SKILL_FONT_SANS="/path/to/NotoSansSC-VF.ttf"
```

```powershell
# Windows PowerShell
$env:DETAIL_SKILL_FONT_SERIF = "<字体目录>\NotoSerifSC-VF.ttf"
$env:DETAIL_SKILL_FONT_SANS  = "<字体目录>\NotoSansSC-VF.ttf"
```

运行环境探测确认依赖齐全（须包含 `RUNTIME.numpy` 与 `RUNTIME.chromium_smoke`）：

```bash
python scripts/runtime_probe.py --strict
```

---

## 模块 2：`plan.md` 最小过门模板

满足 `scripts/check_plan_gate.py --strict-route` 检查。**注意**：排除说明中切勿写出被禁用的品类指南文件名，否则会触发静态拦截。

```markdown
# 商品详情页策划方案

- 品类价值轴：食品 / 冲调营养 / 谷物麦片
- 参考案例：案例 001（仅借屏序与节奏，不搬运原商品数字、配料或文案）
- 单一摄影世界观：底调 #F8F1E6，主识别色 #7A1930，克制强调色 #B06B2D
- 包装 3 信号：容器材质（哑光纸盒与独立铝箔小袋）、图形字体（衬线品名与简洁网格）、底色彩度（暖米底配深酒红识别带）
- 命中视觉母题：晨间暖光食物特写与真实使用时刻
- 排除母题：冷蓝实验室风、后台报表拼贴风、高饱和糖果字风格
- 视觉能量波形：首屏暗调高光聚光峰值 → 中段暖浅底高可读配料与动作 → 收口稳重深色收束
- 产品本尊出镜率 & 视觉锤：实拍包装正面出镜 ≥4 屏，核心视觉锤为冲调倾倒质感与双标尺等价换算
- 反冷 PPT 配比与脚注归位：≥70% 面积给摄影/情绪/质感/场景；纯核对屏 ≤1；口径差异与免责声明全部退居底部脚注

## 品类必交证据覆盖

- 食欲与成品状态证据：冲调成品热饮与质地微距
- 配方三段角色（料→因→果）：主原料→工艺作用→可见口感/形态状态
- 营养含量列与 NRV 口径：以每 100g 含量列为准，NRV% 仅作括号标注

## 分屏规划

| 屏号 | 任务 | 人物/手部 | 主视觉与证据 |
|---|---|---|---|
| P1 | 首屏价值与识别 | 手部端起热饮杯 | 实拍正面包装 + 冲调成品热饮（场景示意） |
| P2 | 原料与冲调动作 | 自然人物侧影饮用 | 原料俯拍 + 冲调过程微距（每 100g 指标退居脚注） |
```

### 各品类 `evidence_slots` 自查提醒（对齐 `references/category-contracts.json`）

| 品类 ID | 必交证据槽位关键词要求 | `max_proof_screens` |
|---|---|---|
| `food-nutrition` | 食欲/成品状态；配方三段角色（料→因→果）；营养含量列与 NRV 口径 | `1` |
| `incense-emotion` | 情绪时刻与时间量化；香气刻度或香调可视化；真实香体/香器与 1:1 比例 | `1` |
| `homecare-scent` | 洁净或护衣体感证据；香调与留香体验；试香或规格利益漏斗 | `1` |
| `skincare-beauty` | 实拍用法与覆盖示范（三步/半涂全涂）；前后或仪器定量对比；第三方/临床检测报告原图或图表汇总 | `2` |

> **路由差异说明**：`scripts/detail_pipeline.py` 内部硬编码 `strict_route=True` 与 `strict_business=True`，要求同级存在完整 `爆款详情页案例库/cases/` 且命中已登记品类契约。冷启动小众品类若暂时缺少案例库，只能单独运行 `python scripts/check_plan_gate.py --plan ./plan.md --allow-no-case` 做基础预检，无法通过 `detail_pipeline.py` 正式放行链。

---

## 模块 3：`business-plan.json` 最小完整模板

```json
{
  "schema_version": "1.0",
  "product_identity": {
    "name": "示例谷物冲调粉",
    "sku": "示例规格 300g/盒（10小袋）",
    "unprepared_form": "独立小袋装干粉颗粒",
    "prepared_form": "热水冲调后的谷物饮品",
    "evidence_sources": [
      "assets/box-front.png",
      "assets/back-label.png"
    ],
    "required_assets": [
      {
        "role": "box_front",
        "path": "assets/box-front.png",
        "kind": "product_front"
      },
      {
        "role": "back_label",
        "path": "assets/back-label.png",
        "kind": "back_label"
      }
    ]
  },
  "evidence_quality": {
    "min_short_side": 1200,
    "required_roles": [
      "back_label"
    ]
  },
  "product_form_contract": {
    "ingredients": [
      {
        "id": "ing_oat",
        "required_terms": [
          "燕麦"
        ]
      }
    ],
    "forms": [
      {
        "id": "form_drink",
        "required_terms": [
          "冲调饮品"
        ]
      }
    ],
    "actions": [
      {
        "id": "act_stir",
        "required_terms": [
          "加水搅拌"
        ]
      }
    ],
    "relations": [
      {
        "id": "rel_oat_drink",
        "ingredient_ids": [
          "ing_oat"
        ],
        "form_ids": [
          "form_drink"
        ],
        "required_terms": [
          "燕麦冲调"
        ]
      }
    ],
    "forbidden_substitutes": [
      "膏体",
      "药丸"
    ],
    "repetition_policy": {
      "scope": "adjacent",
      "fields": [
        "new_purchase_reason"
      ],
      "allow_repeated_values": []
    }
  },
  "locked_claims": [
    "示例核心卖点词"
  ],
  "evidence_map": [
    {
      "claim": "示例核心卖点词",
      "sources": [
        "assets/box-front.png",
        "assets/back-label.png"
      ]
    }
  ],
  "commercial_proposition": {
    "audience": "晨间节奏紧凑的通勤人群",
    "use_moment": "早晨办公桌或居家快速冲调",
    "choice_reason": "独立分装便于定量取用，配料与营养口径透明",
    "visible_difference": "实拍干粉与冲调后饮品形态清晰可见"
  },
  "screen_jobs": [
    {
      "screen_id": "P1",
      "buyer_question": "这是什么产品，适合什么时候喝？",
      "memory_point": "示例核心卖点词",
      "new_purchase_reason": "独立小袋燕麦冲调饮品，快速完成一杯热饮",
      "fact_evidence": [
        "assets/box-front.png"
      ],
      "visual_anchor": [
        "实拍正面包装",
        "加水搅拌热饮动作"
      ],
      "forbidden_substitutes": [
        "胶囊"
      ],
      "ingredient_ids": [
        "ing_oat"
      ],
      "form_ids": [
        "form_drink"
      ],
      "action_ids": [
        "act_stir"
      ],
      "relation_ids": [
        "rel_oat_drink"
      ],
      "asset_roles": [
        "box_front"
      ]
    },
    {
      "screen_id": "P2",
      "buyer_question": "每100g营养数值与背标信息是否清楚？",
      "memory_point": "实拍背标与数据核对",
      "new_purchase_reason": "核对真实配料表与每100g营养表",
      "fact_evidence": [
        "assets/back-label.png"
      ],
      "visual_anchor": [
        "实拍背标原件"
      ],
      "forbidden_substitutes": [
        "虚假报告"
      ],
      "ingredient_ids": [],
      "form_ids": [],
      "action_ids": [],
      "relation_ids": [],
      "asset_roles": [
        "back_label"
      ],
      "review_rows": [
        {
          "source": "assets/back-label.png",
          "locator": "背标营养成分表-蛋白质行-每100g列",
          "label": "蛋白质",
          "basis": "100g",
          "value": "13.2",
          "unit": "g",
          "nrv": "22%"
        }
      ]
    }
  ],
  "closing_choice": "按日常饮用频次选择单盒体验装或双盒组合装"
}
```

### `business-plan.json` 易错硬约束

- `product_identity.evidence_sources`、`evidence_map[].sources`、`screen_jobs[].fact_evidence` 一律填写**项目内相对文件路径**。
- `screen_jobs[].forbidden_substitutes` 禁止包含空字符串 `""`；且 `screen_jobs` 文本与 HTML 可见文本做**子串匹配**，勿在否定句中写入被禁用词。
- 含营养读数（如 `蛋白质 13.2g`）或 `% NRV` 的屏必须填写 `review_rows`（每项精确 7 个非空字符串字段）：
  - `source` 必须命中该屏 `fact_evidence`。
  - `value` 必须是纯数字串（如 `"13.2"`），不得携带单位。
  - `nrv` 仅写百分比（如 `"22%"`），**不要带 `"NRV"` 后缀**。
  - 同屏内 `(label, basis)` 组合不可重复。
- `screen_jobs[].asset_roles` 必须与 `render-spec.json` 对应屏声明的角色精确相等（`html_file` 模式下为 `images[].role` 与非注释 `{{asset:...}}` 占位符的并集）。
- `action_ids` 非空时，`asset_roles` 不可为空；且 `actions[].required_terms` 仅在 `visual_anchor` 数组中检查。

---

## 模块 4：`render-spec.json` 最小完整模板与字段说明表

**重要**：`render-spec.json` **必须放在项目根目录**，且 `"output_dir"` 必须设为 `"."`（`detail_pipeline.py` 会强校验 `spec_path.parent == root` 且解析后的输出目录等于项目根目录）。

```json
{
  "output_dir": ".",
  "theme": {
    "base": "#f8f1e6",
    "primary": "#7a1930",
    "accent": "#b06b2d"
  },
  "assets": {
    "box_front": "assets/box-front.png",
    "back_label": "assets/back-label.png"
  },
  "screens": [
    {
      "id": "P1",
      "title": "示例核心卖点词",
      "html_file": "src_html/p1.html"
    },
    {
      "id": "P2",
      "layout": "label",
      "title": "实拍背标与数据核对",
      "subtitle": "每100g标示值与完整配料对照",
      "background": "assets/label-bg.png",
      "images": [
        {
          "role": "back_label",
          "path": "assets/back-label.png"
        }
      ],
      "modules": [
        {
          "label": "蛋白质",
          "text": "13.2g/100g（22% NRV）"
        }
      ],
      "caption": "包装为实物拍摄合成，数值以实拍背标为准。"
    }
  ]
}
```

### 字段说明表

| 字段 | 必填 | 说明 |
|---|---|---|
| `output_dir` | 是 | 固定填 `"."`，输出目录必须与项目根目录相同 |
| `theme` | 推荐 | 含 `base`、`primary`、`accent` 三个安全色值，注入 `design_system.py` CSS 变量 |
| `assets` | 是 | 角色到项目内相对路径的映射，必须与 `business-plan.json` 的 `required_assets` 完全一致 |
| `screens[].id` | 是 | 必须与 `screen_jobs[].screen_id` 顺序和值严格一致 |
| `screens[].title` | 是 | 标题文本；**即使在 `html_file` 模式下也必填**，且剥离空白后须同时出现在 HTML 可见文本与 `copy.txt` 中 |
| `screens[].html_file` | 商业精排必填 | 项目内自定义 HTML 文件路径；内联图片用 `{{asset:<role>}}` 或 `{{file:<rel_path>}}`，禁外链/`iframe`/`object` |
| `screens[].images` | 按需 | 预设模式或混用模式声明 `{role, path}`；与非注释 `{{asset:...}}` 的并集须精确等于 `screen_jobs[].asset_roles` |
| `screens[].background` | 可选 | 预设模式背景图相对路径（自动纳入 SHA256 输入锁） |
| `screens[].layout` | 可选 | 预设模式兜底版式，默认 `standard`，可选 `hero`、`ingredients`、`formula`、`metrics`、`portable`、`closeup`、`scene`、`desk`、`label`、`action` |
| `screens[].subtitle` | 可选 | 预设模式副标题 |
| `screens[].modules` | 可选 | 预设模式模块列表 `[{"label": "...", "text": "..."}]` |
| `screens[].caption` | 可选 | 预设模式脚注（字号须 `<= 22px`） |

### 配套最小 `src_html/p1.html` 示例（与上方 `P1` 直接对齐）

```html
<!doctype html>
<html lang="zh-CN">
<head><meta charset="utf-8"><style>/* DESIGN_SYSTEM */
.canvas { padding: 64px 56px; min-height: 780px; background: var(--base); }
.t { font-size: 68px; line-height: 1.2; margin: 0 0 20px; }
.b { font-size: 24px; line-height: 1.5; margin: 0 0 24px; }
.p { display: block; width: 360px; max-height: 420px; object-fit: contain; margin: 0 0 20px; }
.f { font-size: 15px; margin: 0; }
</style></head>
<body>
  <section class="canvas" id="P1">
    <h1 class="t serif" data-role="title">示例核心卖点词</h1>
    <p class="b sans" data-role="body">独立小袋燕麦冲调饮品，加水搅拌即可饮用。</p>
    <img class="p" src="{{asset:box_front}}" alt="实拍正面包装" />
    <p class="f" data-role="footnote">包装为实物拍摄合成，信息以实物背标为准。</p>
  </section>
</body>
</html>
```

> 实际交付时请将 `"示例核心卖点词"` 替换为真实面向买家的标题（避开 `check_copy_text.py` 内部术语词表），并同步保持 `business-plan.json`、`render-spec.json` 与 `copy.txt` 中的标题一致。

---

## 模块 5：`copy.txt` 格式约定与手动补跑门禁

### 两种对齐规则（`detail_pipeline.py` 自动判定）

1. **纯预设模式（无任何 `html_file` 屏）**：
   - 剥离全部空白字符后，`copy.txt` 必须与所有屏 `title + subtitle + module.label + module.text + caption` 拼接结果**完全相等**。
   - **切勿在 `copy.txt` 中混入 `[P1]`、`[P2]` 等屏头标记**，否则会导致对齐失败。
2. **`html_file` / 混合模式（至少一屏含 `html_file`）**：
   - 每个 `html_file` 屏的 `title`（剥离空白，含标点）必须同时存在于该 HTML 可见文本和 `copy.txt` 中；
   - 每个预设屏的完整拼接文案必须作为子串出现在 `copy.txt` 中；
   - 建议同时逐字收录全部 `--locked-claims`（含标点），便于 `check_copy_text.py` 统一校验。

### `--tension-check` 与 `--locked-claims` 传参技巧

- `--tension-check` 的跨屏 `≥6` 字重复检测依赖 `[P1]`、`[P2]` 屏头分段。纯预设模式请单独生成带屏头的副本（如 `copy-tension.txt`）跑张力检查，保持 `copy.txt` 纯净用于流水线对齐。
- 若某条锁定卖点本身含有全角逗号 `，`，命令行字符串传参会被 `split_items()` 误拆分；请一律改为 JSON 文件传参（数组或含 `locked_claims` 键的对象）：

```json
{
  "locked_claims": [
    "含全角逗号的卖点，完整保留",
    "另一条核心卖点词"
  ]
}
```

### 重要提醒：`validate` 不会自动运行以下三项脚本

`detail_pipeline.py validate` 仅调用 `build_review_pack.py` → `check_detail_output.py`。交付前必须**额外手动补跑**：

```bash
python scripts/check_copy_text.py --file ./copy.txt --count --language zh --locked-claims ./locked.json --banned-terms ./banned.json
python scripts/check_whitespace_gate.py --screens-dir ./screens
python scripts/check_color_energy.py --screens-dir ./screens
```

---

## 模块 6：`review-result.json` 最小完整模板 + 方案 A 两段式盲审交接协议

### 方案 A：两段式零剧透盲审交接（不放松事实校验）

1. **第一段 · 零剧透盲审员（纯只读 `auditor`）**：
   - 仅允许读取：`screens/01.png .. NN.png`、`qa/01-mobile.png .. NN-mobile.png`、原始包装证据图及脱敏书面确认单。
   - **严禁读取**：`plan.md`、`business-plan.json`、`render-spec.json`、`evidence.md`、`src_html/`、`_html/`、生图提示词及渲染脚本。
   - 输出：逐屏客观观察到的标题、画面依据、视觉与事实判定状态、原始读数（数值、单位、基准、NRV%、证据文件路径）及命中的一票否决项。
2. **第二段 · 主控对齐绑定并落盘 `review-input.json`**：
   - 主控依据盲审员原话与原始证据，补齐 `review_rows` 对应的自由文本 `locator` 字段和 `readings` 数组顺序，填充项目内相对路径、文件 SHA256 与 `review_pack_sha256`，生成待提交的 `review-input.json`。
   - **硬底线**：主控只做结构对齐，**严禁篡改盲审员观察到的数值、单位、NRV% 或 PASS/FAIL 判定**；任何数值/单位/NRV% 与原图或契约不一致仍由 `review_policy.py` 硬阻断。

### 关键校验硬规

- **顶层 12 必填字段**：`review_id`、`review_stage`、`reviewer_context`、`reviewer_reliability`、`independent_blind_review`、`manual_readback`、`report`、`independence`、`screens_sha256`、`commercial_matrix`、`fact_matrix`、`blocking_items`。
- **`independence` 6 子字段**：
  - `reviewer_id` 与 `producer_id`（不得相同，忽略大小写与首尾空白）
  - `blind`：必须为布尔值 `true`
  - `review_scope`：纯文件名数组，如 `["01.png", "02.png"]`，须与 `screens_sha256` 键集一致
  - `source_files`：项目内相对路径非空数组；**必须包含全部 `screens/NN.png`、`qa/NN-mobile.png`、全部 `references` 文件以及 `report` 正文中提到的任何文件名**（`NN-mobile.png` 若在 `qa/` 已列出亦可匹配）
  - `review_pack_sha256`：当前 `qa/review-pack.json` 的 64 位 SHA256
- **`review_stage` 枚举**：`FIRST_REVIEW` / `CORRECTION_REVIEW` / `FACT_REVIEW` / `FINAL_REVIEW`；`FINAL_REVIEW` 必须配合 `reviewer_reliability: "HIGH"`。
- **状态字符串**：`independent_blind_review` 与 `manual_readback` 放行时必须为字符串 `"PASS"`；`fact_matrix` 中不允许出现 `"LOW"`。
- **失败后重审**：上一轮若存在失败，`independent_blind_review: "PASS"` 的重审必须**同时更换 `reviewer_id` 与 `reviewer_context`**。
- **`blocking_items`**：每项含 `screen`、`matrix`、`criterion` 三字段，必须与两矩阵中全部 `status == "FAIL"` 的项精确一一对应（`LOW` 不得写入）。
- **屏号引用限制**：每条 `evidence` 文本内切勿写跨屏 `P[0-9]+` 屏号（如在 P1 的 `evidence` 中提到 `P2` 会触发校验报错）；仅引用当前屏 `screen_id`。

### `review-result.json` 最小完整模板

```json
{
  "review_id": "rev-001",
  "review_stage": "FINAL_REVIEW",
  "reviewer_context": "blind-audit-session-001",
  "reviewer_reliability": "HIGH",
  "independent_blind_review": "PASS",
  "manual_readback": "PASS",
  "report": "已完成逐屏视觉盲审与原始证据核对，检查文件 screens/01.png、qa/01-mobile.png、assets/box-front.png，未发现阻断项。",
  "independence": {
    "reviewer_id": "auditor-001",
    "producer_id": "producer-001",
    "blind": true,
    "review_scope": [
      "01.png"
    ],
    "source_files": [
      "qa/review-pack.json",
      "screens/01.png",
      "qa/01-mobile.png",
      "assets/box-front.png"
    ],
    "review_pack_sha256": "0000000000000000000000000000000000000000000000000000000000000000"
  },
  "screens_sha256": {
    "01.png": "1111111111111111111111111111111111111111111111111111111111111111"
  },
  "commercial_matrix": {
    "01.png": [
      {
        "criterion": "首屏层级与品类识别",
        "status": "PASS",
        "evidence": "P1 在 01.png 与 01-mobile.png 中主标题清晰，包装主体一眼可辨。",
        "screen_id": "P1",
        "png": "01.png",
        "observed_title": "示例核心卖点词",
        "png_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
        "mobile_sha256": "2222222222222222222222222222222222222222222222222222222222222222",
        "references": {
          "assets/box-front.png": "3333333333333333333333333333333333333333333333333333333333333333"
        }
      }
    ]
  },
  "fact_matrix": {
    "01.png": [
      {
        "criterion": "包装形态与实拍一致",
        "status": "PASS",
        "evidence": "P1 包装正面与 assets/box-front.png 一致，无重绘错字。",
        "screen_id": "P1",
        "png": "01.png",
        "observed_title": "示例核心卖点词",
        "png_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
        "mobile_sha256": "2222222222222222222222222222222222222222222222222222222222222222",
        "references": {
          "assets/box-front.png": "3333333333333333333333333333333333333333333333333333333333333333"
        },
        "readings": []
      }
    ]
  },
  "blocking_items": []
}
```

> 若某屏在 `business-plan.json` 中存在 `review_rows`，则该屏 `fact_matrix` 条目的 `readings` 必须与 `review_rows` 完全相等（含 `source`、`locator`、`label`、`basis`、`value`、`unit`、`nrv` 7 个字段），且每个 `source` 都必须出现在该条目的 `references` 中。

---

## 模块 7：`business-result.json` 与可选 `revocation.json` 最小模板

**重要**：传给 `--business-result` 的原始批准文件**必须持久存放在项目目录内**（例如 `./business-result.json`），切勿放进临时目录后移动或删除，因为 `finalize` 会重新校验 `approval_source` 原件的 SHA256。

### `business-result.json`（商业放行批准文件）

- `plan_gate`、`product_form_gate`、`independent_review`、`manual_readback` 必须为字符串 `"PASS"`。
- `commercial_decision` 必须为字符串 `"APPROVED"`。
- `review_sha256` 必须等于项目根目录 `review-result.json` 的 64 位 SHA256（与 `run-state.json` 中 `review_sha256` 一致）。

```json
{
  "plan_gate": "PASS",
  "product_form_gate": "PASS",
  "independent_review": "PASS",
  "manual_readback": "PASS",
  "commercial_decision": "APPROVED",
  "approver_id": "owner-001",
  "evidence_files": [
    "plan.md",
    "business-plan.json",
    "review-result.json",
    "qa/layout-check.json"
  ],
  "review_sha256": "4444444444444444444444444444444444444444444444444444444444444444"
}
```

### `revocation.json`（可选撤销文件）

```json
{
  "revoker_id": "owner-001",
  "revoked_at": "2026-01-01T00:00:00Z",
  "reason": "包装版面更新，旧批准作废，需重新走审批链",
  "approval_sha256": "5555555555555555555555555555555555555555555555555555555555555555"
}
```

其中 `approval_sha256` 必须等于项目根目录当前 `business-release.json` 的 64 位 SHA256。执行撤销命令：

```bash
python scripts/detail_pipeline.py revoke --project-dir . --business-result ./revocation-input.json
```
