# 详情页交付技术验收（离线）

## 一、终稿文案机械门（`scripts/check_copy_text.py`，v1.11.0 · 零依赖）

基于 MIT 协议 `scan-final-copy.py` 与 `count-copy.py`（OpenClaw Community）整合扩展，纯 Python 标准库，无第三方依赖。只做确定性词法与清单核对，不替代事实核验、法规审查或人工看图盲审。

```bash
# 常规文案文件检查 + 字数计数 + 锁定卖点保真 + 禁用词拦截
python scripts/check_copy_text.py --file ./copy.txt --count --language zh \
  --locked-claims "核心卖点词1,核心卖点词2" \
  --banned-terms "未授权候选主词,旧错配料词"

# 使用 JSON 清单文件（推荐：当锁定词含全角逗号「，」时务必改用 JSON 文件，避免被拆分）
python scripts/check_copy_text.py --file ./copy.txt --locked-claims ./locked.json --banned-terms ./banned.json

# 检查内部策略稿（关闭面向买家文案的内部术语硬阻断）
python scripts/check_copy_text.py --no-internal-check "内部文案草案"

# 直接传英文文案并按单词计数
python scripts/check_copy_text.py --count --language en "Whole grain morning cup"
```

规则与退出码：
- **占位符硬阻断（HARD）**：拦截 `待补/待确认/待核`、`TODO/TBD/FIXME`、填空提示、空括号与连续占位符，命中即 `passed: false` 且退出码 `1`。
- **内部术语泄漏硬阻断**：拦截 `原话主张|坦诚反转|卖点|钩子|赋能|欲望算子|硬锚点|反向锚点|候选卖点|锁定卖点`（可通过 `--no-internal-check` 关闭），命中即退出码 `1`。
- **套话/内部口吻软提示（SOFT）**：仅输出提示供人工确认，不自动删词、不直接阻断（退出码仍可为 `0`）。
- **`--locked-claims`（硬锁 4）**：任一锁定核心词（**须同步包含用户原话卖点与包装原印主 Slogan**）未在文案中出现，记入 `missing_locked_claims` 并退出码 `1`。
- **`--tension-check`（文案张力与去说明书味检查，可选）**：自动剥离法定/免责脚注行后，仅对面向买家的正文执行：
  - 硬阻断：**策划元语言**（`翻译成…画面 / 一眼可读 / 买前不靠猜 / 透明核对页 / 视觉锤 / 情绪破冰` 等）、**客服防御腔**（`绝不混装误导 / 一目了然 / 一次说清楚 / 不藏着掖着` 等）、**反讽/引号引用合规敏感词**（如 `“零糖”`、`“补血”`）。
  - 软告警（不阻断，供人工裁决）：温吞形容词密度（默认 `> 1.2 / 100字`，可用 `--adj-threshold` 调整）与跨屏 `≥6` 字重复短语（自动豁免 `--locked-claims` 与常规规格单位）。
- **`--banned-terms`**：支持逗号分隔或正则列表（或 JSON 文件），命中未授权 `CANDIDATE` 主词或旧错词即记入 `matched_banned_terms` 并退出码 `1`。
- **`--count`**：`zh` 统计非空白字符数，`en` 统计单词数。

## 二、成图结构与弹性高度校验（`scripts/check_detail_output.py`）

只使用已导出的最终 PNG，不对商品事实、广告合规、审美或发布资格作自动认证。
准备 Python 3.9+ 和 Pillow 9.1+，不需要网络或 API Key。脚本不修改原图。

### 执行

例如九屏、1024×1536 的固定高度项目：

```bash
python scripts/check_detail_output.py --screens-dir ./screens --report-dir ./qa-run-01 --expected-count 9 --width 1024 --height 1536 --stitch
```

**变高弹性屏校验（v1.11.0 推荐）**：按内容弹性裁切、避免死锁 1536px 空墙时，传入 `--height 0`（宽度仍严格按 `--width` 核对，每屏允许不同高度并正常输出 360px 预览、总览与逐像素无缝长图）：

```bash
python scripts/check_detail_output.py --screens-dir ./screens --report-dir ./qa-run-elastic --expected-count 9 --width 1024 --height 0 --stitch
```

输出目录必须为新的独立目录。若已有最终长图，改用 `--long-image ./final-long.png`，逐屏比较真实像素与拼接顺序；若平台不接受长图，使用 `--module-only`。平台已有确认的高度上限时设置 `--max-long-height`；超过限制时脚本阻断，按屏边界切分，不臆造平台限值。屏数量与尺寸来自已定方案，不强行凑九屏。编号支持 01.png 和 01-first.png 等；混有总览、长图等派生 PNG 的既有输出目录，明确使用 --allow-extra-pngs，脚本会列出被忽略的文件，仍严格检查屏号及数量。

结果：
- `layout-check.json`：PNG 解码、分屏编号及数量、真实像素尺寸、完全重复画面、可选文字框检查、长图逐像素一致。
- `review-check.json`：长图技术检查、视觉回读/浏览器复核未运行标记。
- `NN-mobile.png`：每屏真实导出的 360 px 宽预览，必须实际打开逐屏查看。
- `overview.png`：整套缩略图，检查节奏和构图重复。
- `final-long.png`：仅 `--stitch` 时生成。

机器检查失败，修复对应屏后用新目录复验。没有提供几何或实际视觉证据时，不得称布局或文字通过。所有机器通过仍保留 `PENDING_MANUAL_READBACK`。

## 可选几何输入

来自实际渲染器、OCR 测量或经过人工核对的框坐标，须绑定最终 PNG 文件 SHA256。不可用设计稿的坐标冒充成图坐标。

```json
{
  "screens": {
    "01-first.png": {
      "sha256": "<最终PNG的64位SHA256>",
      "module_boxes": [{"id":"hero","bbox":[0,0,1024,750]}],
      "text_boxes": [{"id":"title","bbox":[100,100,900,220],"module_id":"hero"}]
    }
  }
}
```

使用 `--geometry-json ./geometry.json`，所有屏文件名必须与最终分屏相同。默认检查实际提供的文字框 5% 安全边距、框重叠及分配模块边界；不推断漏标的文字、字体是否清晰、语义与商品事实。标题有实际逐行框时，可提供 role=title、font_px 和 line_boxes（每行或每个行内片段真实四坐标）；脚本按纵向位置聚合片段，提示小于 1.5 em 的异常短行，返回 REVIEW，需人工判断断行是否合理。没有证据返回 NOT_RUN，需按原规则实际读图，不能作为完成验收。

最终交付仍依赖 `evidence.md`、`plan.md`、逐字回读、场景及包装真实性、手机缩略图和整体商业审美审查；技术脚本不替代它们，也不会触发重出图、付费或发布。

## 三、策划方案预检门（`scripts/check_plan_gate.py`，v1.12.0 新增 · 零依赖）

开跑生图前执行轻量预检，防止跳过学习库、跨品串色、全套空屋空桌或遗漏脚注归位规则：

```bash
python scripts/check_plan_gate.py --plan ./plan.md
# 完整严格品类路由 + 商业契约 + render-spec 一致性校验：
python scripts/check_plan_gate.py --plan ./plan.md \
  --cases-dir ../爆款详情页案例库/cases \
  --strict-route \
  --category food-nutrition \
  --contracts ./references/category-contracts.json \
  --business-plan ./business-plan.json \
  --strict-business \
  --render-spec ./render-spec.json
# 冷启动极小众无案例库时允许显式豁免（仅独立预检，不适用于 detail_pipeline.py）：
python scripts/check_plan_gate.py --plan ./plan.md --allow-no-case
```

校验 4 项基础门：① 检出实拍包装采样色值（`#RRGGBB`）；② 显式引用真实存在的案例卡编号（`cases/0XX-*.md`）；③ 明确规划真人在场/手部交互场景；④ 声明证据/脚注归位或反冷 PPT 配比（`≥70%` / `≤1` 核对屏）。附加参数 `--cases-dir`、`--strict-route`、`--category`、`--contracts`、`--business-plan`、`--strict-business`、`--render-spec` 用于启用三轴路由、品类契约、结构化商业策划与资产一致性硬门。

## 四、客观像素鲜活度体检（`scripts/check_color_energy.py`，增量 · 零云端成本）

防止“过度克制/铺厚白雾”导致整套发灰寡淡（需 Pillow + numpy）：

```bash
python scripts/check_color_energy.py --screens-dir ./screens --ref-dir ./benchmark-slices
# 默认豁免文件名包含以下子串的核对屏：--audit-skip "09,audit,trust,back"
```

输出每屏 `CF`（Hasler–Süsstrunk 鲜活分）、`sat_mean`、`vivid_pct (S>30%)`、`muted_pct (S<12%)`、`contrast`，默认在连续 ≥2 张非核对屏出现 `CF < 26` 且 `muted > 65%` 或均值低于标杆 `78%` 时返回退出码 `1`。

## 五、空白带与原图空墙硬门禁（`scripts/check_whitespace_gate.py`，v1.12.0 增补 · 零云端成本）

同时拦截两类反复漏检的无效空白（需 Pillow + numpy）：

```bash
python scripts/check_whitespace_gate.py --screens-dir ./screens
# 仅在显式批准的无字呼吸过渡屏上使用：
python scripts/check_whitespace_gate.py --screens-dir ./screens --skip "breath"
```

- **纯平空白带（`flat_band`）**：去两侧边距后行 RGB 标准差 `< 12.0`，且连续高度 **`≥ 120px` 且占屏高 `≥ 12%`**（精准拦截硬编码 `height:` 导致的底部白墙）。
- **低纹理空墙（`empty_wall`）**：降采样灰度行水平+垂直平均梯度 `< 2.0`，且连续高度 **`≥ 200px` 且占屏高 `≥ 15%`**（覆盖带柔和斜窗影的原图顶部空墙）。
- 命中任一即返回退出码 `1` 并列出精确 `y_start..y_end` 像素区间与占比，先裁剪/改自然高再重验。纯增量脚本，不影响 v1.11.x 任何旧命令。
