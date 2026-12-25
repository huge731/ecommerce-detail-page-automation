# 详情页交付技术验收（离线）

## 一、终稿文案机械门（`scripts/check_copy_text.py`，v1.11.0 · 零依赖）

基于 MIT 协议 `scan-final-copy.py` 与 `count-copy.py`（OpenClaw Community）整合扩展，纯 Python 标准库，无第三方依赖。只做确定性词法与清单核对，不替代事实核验、法规审查或人工看图盲审。

```bash
# 常规文案文件检查 + 字数计数 + 锁定卖点保真 + 禁用词拦截
py -3 scripts/check_copy_text.py --file ./copy.txt --count --language zh \
  --locked-claims "核心卖点词1,核心卖点词2" \
  --banned-terms "未授权候选主词,旧错配料词"

# 使用 JSON 清单文件（数组或含 locked_claims / banned_terms 键的对象）
py -3 scripts/check_copy_text.py --file ./copy.txt --locked-claims ./locked.json --banned-terms ./banned.json

# 检查内部策略稿（关闭面向买家文案的内部术语硬阻断）
py -3 scripts/check_copy_text.py --no-internal-check "内部文案草案"

# 直接传英文文案并按单词计数
py -3 scripts/check_copy_text.py --count --language en "Whole grain morning cup"
```

规则与退出码：
- **占位符硬阻断（HARD）**：拦截 `待补/待确认/待核`、`TODO/TBD/FIXME`、填空提示、空括号与连续占位符，命中即 `passed: false` 且退出码 `1`。
- **内部术语泄漏硬阻断**：拦截 `原话主张|坦诚反转|卖点|钩子|赋能|欲望算子|硬锚点|反向锚点|候选卖点|锁定卖点`（可通过 `--no-internal-check` 关闭），命中即退出码 `1`。
- **套话/内部口吻软提示（SOFT）**：仅输出提示供人工确认，不自动删词、不直接阻断（退出码仍可为 `0`）。
- **`--locked-claims`（硬锁 4）**：任一锁定核心词未在文案中出现，记入 `missing_locked_claims` 并退出码 `1`。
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
