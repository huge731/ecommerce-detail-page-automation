# 7 轴结构级风格卡字段规范（Style Card Schema）

版本：`1.11.0`  
适用范围：`builtin/*.md` 与 `custom/*.md` 所有结构级风格卡  
格式要求：零依赖纯文本 Markdown，头部使用 YAML Frontmatter 承载机器可读字段，正文承载跨品类适配说明、色角色建议与防翻车细则。

---

## 1. 核心原则：结构级，而非换肤级

如果两张风格卡仅在色板、字族和圆角上有差别，而整页高度、首屏构图、图文关系、数据画法与屏间过渡全部相同，则视为**换肤失败（Theme）**，不得入库。

每张风格卡必须完整定义 **7 个正交结构轴 + 4 个核心色角色槽位 + 对比度硬线 + 灰度去色盲测判据**。

---

## 2. YAML Frontmatter 字段规范

| 字段路径 | 类型 | 必填 | 说明与取值要求 |
|---|---|---|---|
| `style_id` | string | ✅ | 全局唯一短 ID（建议小写 kebab-case + 两位序号，如 `editorial-warm-01`）。`custom/` 建议加 `custom-` 前缀防冲突 |
| `version` | string | ✅ | 语义化版本号（如 `1.11.0`） |
| `scope` | enum | ✅ | `builtin`（随公开包分发，可随升级更新）或 `private`（用户私有，位于 `custom/`，升级永不覆盖） |
| `name` | string | ✅ | 中文名 + 骨架气质副标（如 `暖白柔光编辑（杂志呼吸流）`） |
| `status` | enum | ✅ | `candidate`（候选草案）/ `verified_cross_category`（已通过跨品类验证） |
| `applicable_traits` | string[] | ✅ | 适配的商品气质词（与具体品类解耦，如 `"自然材质"`、`"精密秩序"`） |
| `avoid_traits` | string[] | ✅ | 明确不建议套用的场景或气质 |
| `axes.rhythm` | string | ✅ | **轴 1 · 节奏**：画布高度策略、留白比例、快慢/明暗交替规律 |
| `axes.hero_archetype` | string | ✅ | **轴 2 · 首屏构图原型**：首屏第一眼由什么几何/主次关系建立 |
| `axes.image_text_coupling` | string | ✅ | **轴 3 · 图文关系**：文字与图像如何相处（融图/框线分栏/侧栏注解/硬边撞色块等） |
| `axes.data_grammar` | string | ✅ | **轴 4 · 数据可视化语法**：成分/参数/尺寸等理性证据的视觉承载方式（须写明“理性印章，不当主角”） |
| `axes.transition` | string | ✅ | **轴 5 · 屏间过渡**：屏与屏如何衔接（柔雾明度渐变/1px 网格线/明暗插页/硬边斜切等） |
| `axes.typography_system` | string | ✅ | **轴 6 · 字体排印体系**：字族角色配对、字号等级、对齐轴向、数字规范与标签形态 |
| `axes.cross_category_constraints` | string[] | ✅ | **轴 7 · 跨品类硬约束**：跨品类通用红线（禁改实物本色、防幽灵配件、反冷 PPT 约束、风格专属避坑上限等） |
| `color_roles` | object | ✅ | 色角色槽位（见第 3 节），所有参考值须注明“推导示例，禁死套” |
| `contrast_baseline` | object | ✅ | WCAG 2.1 AA 对比度基线声明（见第 4 节） |
| `verification` | object | ✅ | 验证状态：`grayscale_wireframe_distinct`、`cross_category_tested`、`consumer_test` |

---

## 3. 色角色槽位规范（`color_roles`）

风格卡定义的不是“永久写死的 Hex”，而是**色角色之间的明度、彩度与层级关系**。实际出稿时，主识别色必须先从商品/包装本色推导。

| 槽位键名 | 中文角色 | 职责与约束 |
|---|---|---|
| `primary_identity` | **主识别色** | **推导槽位**：优先提取自真实商品/包装本色；参考卡仅说明“如何搭配它”，严禁为迁就预设模板篡改实物色 |
| `reading_bg` | **阅读底色** | 低彩度中性主底色（及可选 `alt_bg` 次底色 / `interlude_bg` 明暗插页底），承载正文、证据与呼吸空间 |
| `desire_accent` | **欲望强调色** | 与包装本色和底色形成受控反差的焦点色；**每屏仅限 1 处主强调**（核心卖点/王炸数字/CTA）。深浅底若共用同一套卡片，须分别提供 `desire_accent_on_light` 与 `desire_accent_on_dark` |
| `data_neutral` | **数据中性色** | 承载表格线、坐标刻度、单位脚注、次级说明与 `ink` / `muted` 文字层级，保持低干扰、高可读 |
| `decorative`（可选） | **纯装饰色块** | 仅用于背景几何面、细线或图形点缀，**严禁在其上放置正文/证据小字**（除非单独校验 ≥4.5:1） |

---

## 4. 对比度基线（WCAG 2.1 AA）

- **硬线**：所有正文、次级说明、配料/参数/尺寸证据文字、合规脚注以及强调色文字，对其直接背景的 WCAG 2.1 相对亮度对比度必须 **≥ 4.5:1**。
- **反底徽章**：若在深色按钮、胶囊或强色块上放反白/深色字，前景文字对色块背景同样必须 **≥ 4.5:1**。
- **计算口径**：按 sRGB 线性化相对亮度 `L = 0.2126R + 0.7152G + 0.0722B`，对比度 `(L_max + 0.05) / (L_min + 0.05)`。
- **核验要求**：内置与自定义风格卡若给出示例 Hex 色板，所有文本组合必须经脚本实算验证并注明实算比值，禁止目测估写。
- **大字补充**：即便 WCAG 对 ≥24px（或 ≥18.67px 粗体）放宽至 3:1，本库仍建议优先达到 ≥4.5:1，确保手机端户外强光与缩略图可读。

---

## 5. 灰度去色盲测判据（去换肤化验收闸门）

任何风格卡从 `candidate` 晋级或与其它风格卡并列验收时，必须通过以下三关：

1. **纯灰度缩小盲测**：
   - 将候选风格渲染为完整详情页后，执行：① 完全去色（纯灰度）；② 模糊文字至不可辨识具体词句；③ 等比缩小至 `360px` 宽并排对照。
   - **通过标准**：遮住颜色与文字后，仍能一眼辨认出各套风格拥有**不同的首屏构图、屏高节奏、图文关系与数据骨架**。
   - **失败判定**：任意 2 套在灰度缩小下看起来像同一副线框模板，判为**换肤失败**，退回重写 7 轴结构。
2. **首尾遮字测试**：
   - 单独抽取一版，遮住首屏与收口主标题，仍须能够辨认真实商品主体、读出核心使用/材质关系，并看出该风格独有的构图语言。
3. **商业可读性与反冷 PPT 回读**：
   - 风格服务购买欲望与决策效率：≥60% 画面占比用于食欲/质感/场景呈现；数据只做理性印章不当主角；纯核对屏 ≤1 屏；360px 手机端扫读不拥挤、真实包装与证据文字清晰可读。

---

## 6. 正文必备章节清单

每张风格卡的 Markdown 正文应至少包含：
1. 气质定位与核心骨架摘要
2. 7 轴结构细则（逐轴可执行的构图与排印规则）
3. 色板角色建议（含实算对比度核验表，并声明示例色板≠死套模板）
4. 跨品类适配矩阵（**至少覆盖食品、3C、家居三类**，分别说明首屏、核心卖点、证据区、收口的表现形态）
5. 防翻车硬规则（本风格最易犯的审美错误与明确量化上限）
6. 灰度盲测自检点与验证状态

---

## 7. 空白模板（供 `custom/` 复制使用）

```yaml
---
style_id: "custom-your-style-01"
version: "0.1.0"
scope: "private"
name: "风格名称（骨架气质副标）"
status: "candidate"
applicable_traits: ["特征1", "特征2"]
avoid_traits: ["忌用场景1"]
axes:
  rhythm: "画布高度与明暗/留白节奏"
  hero_archetype: "首屏构图原型"
  image_text_coupling: "图文相处方式"
  data_grammar: "数据可视化语法（作为理性印章）"
  transition: "屏间过渡语言"
  typography_system: "字族角色、字号差、对齐轴向、数字与标签形态"
  cross_category_constraints:
    - "不改变真实商品/包装本色"
    - "依据本风格专属防翻车上限补充条目"
color_roles:
  primary_identity: "derived-from-product-photo"
  reading_bg: "#F7F5F0"
  alt_bg: "#ECEAE3"
  desire_accent: "#1B5A5F"
  data_neutral: "#56524C"
  ink: "#23272A"
  muted: "#56524C"
contrast_baseline:
  body_text_min: 4.5
  evidence_text_min: 4.5
  verified_by_script: false
verification:
  grayscale_wireframe_distinct: "pending"
  cross_category_tested: []
  consumer_test: "not_run"
---
```
