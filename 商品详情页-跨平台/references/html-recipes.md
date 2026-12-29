# 商业精排 HTML 骨架样板库（跨品类脱敏通用版）

> 全部样板均已完成跨品类脱敏，不含任何真实品牌、单品名、许可号或法规标准号。使用时复制对应骨架到项目目录，替换 `品牌名`、`产品名称`、`主标题` 等通用占位符与项目内资产路径。

## 通用规范

- **默认通道与画布**：全部商业出图默认走 `html_file` 通道，画布宽 `1024px`、弹性高度，四边关键文字留足 `>=52px` 安全边距。
- **语义标注与字号硬门**：必须为可见文案标注 `data-role="title|subtitle|body|footnote"`（禁止标在贴边容器上，且**禁止父子元素同时标注 `data-role`**，否则会触发 `overlapping boxes` 报错），确保 `footnote`/`caption` `<= 22px`、`max(title) / min(body) >= 1.8`、无重叠、无外链与本地绝对文件协议（资产一律使用 `{{asset:...}}` 或 `{{file:...}}`）。
- **数值折算铁律**：营养/数值折算统一直接用「原始标示值 × 单份系数」后四舍五入，禁止二次修约造成向上偏差；卡片与进度条须显式标注 `/100g`、`/份` 等基准。
- **商用字体授权（SIL OFL-1.1）**：默认推荐商用安全开源字体 `Noto Serif SC` / `Noto Sans SC` / `Source Han Serif SC` / `Source Han Sans SC`（**SIL OFL-1.1**）；仓库不打包 `.ttf/.otf` 字体文件，请通过 `DETAIL_SKILL_FONT_SERIF` / `DETAIL_SKILL_FONT_SANS` 环境变量或本地 `fonts/` 目录挂载。禁止在未确认授权下静默使用受限系统字体（如 `Microsoft YaHei`、`SimSun`、`STSong`、`PingFang`）导出商用成稿；品牌定制字体须自行核验商用授权；本地生成的 `_html/*.html` 可能含本机路径 URI，仅供本地离线渲染，勿直接对外分发。
- **背标资产绑定约定**：`needs_back` 场景下 `back_label` 角色须绑定原始背标证据图（如 `back.png`）；用于抠图展示的裁切版本请改用独立 `{{file:...}}`（如 `cut-back.png`）引入，避免混淆原始证据与展示裁切件。

## 样板 1：首屏英雄（品牌眉标 + 双行衬线主标 + 4 格 KPI 徽章 + 规格浮卡 + 实拍包装）

```html
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
/* DESIGN_SYSTEM */
.canvas { padding: 64px 56px; min-height: 1180px; background: var(--base); }
.hero-bg { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; z-index: 0; }
.hero-scrim { position: absolute; inset: 0; z-index: 1; background: linear-gradient(155deg, rgba(28,16,18,0.88) 0%, rgba(28,16,18,0.56) 46%, rgba(28,16,18,0.12) 78%); }
.hero-inner { position: relative; z-index: 2; }
.hero-title { font-size: 72px; line-height: 1.18; font-weight: 700; color: #fff6e5; margin: 18px 0 16px; }
.hero-sub { font-size: 26px; line-height: 1.5; color: #f6e7cb; margin: 0 0 32px; max-width: 580px; }
.hero-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; max-width: 620px; }
.hero-grid .kpi-card { background: rgba(255,255,255,0.92); color: var(--primary); }
.kpi-val { font-size: 32px; font-weight: 700; margin: 0; white-space: nowrap; }
.kpi-lbl { font-size: 18px; margin: 6px 0 0; opacity: 0.8; white-space: nowrap; }
.hero-bottom { display: flex; justify-content: space-between; align-items: flex-end; gap: 24px; margin-top: 220px; }
.spec-float { padding: 20px 24px; border-radius: 14px; background: rgba(255,248,238,0.94); color: var(--primary); max-width: 340px; }
.hero-pack { width: 340px; max-height: 440px; object-fit: contain; filter: drop-shadow(0 8px 10px rgba(0,0,0,0.34)) drop-shadow(0 24px 28px rgba(0,0,0,0.22)); }
.hero-foot { color: rgba(255,246,229,0.82); margin: 24px 0 0; font-size: 15px; line-height: 1.45; }
</style>
</head>
<body>
  <section class="canvas" id="s01">
    <img class="hero-bg" src="{{file:assets/hero-bg.jpg}}" alt="首屏场景底图" />
    <div class="hero-scrim"></div>
    <div class="hero-inner">
      <div class="eyebrow-bar" style="color:#ffd899;" data-role="subtitle">品牌名 · 核心系列定位</div>
      <h1 class="hero-title serif" data-role="title">主标题第一行<br>主标题第二行</h1>
      <p class="hero-sub sans" data-role="subtitle">围绕真实核心利益一句话说清：谁在何时用、获得什么可感知价值。</p>
      <div class="hero-grid">
        <div class="kpi-card"><p class="kpi-val num" data-role="body">指标 1</p><p class="kpi-lbl" data-role="body">口径 /100g</p></div>
        <div class="kpi-card"><p class="kpi-val num" data-role="body">指标 2</p><p class="kpi-lbl" data-role="body">口径 /份</p></div>
        <div class="kpi-card"><p class="kpi-val num" data-role="body">指标 3</p><p class="kpi-lbl" data-role="body">关键工艺</p></div>
        <div class="kpi-card"><p class="kpi-val num" data-role="body">指标 4</p><p class="kpi-lbl" data-role="body">真实规格</p></div>
      </div>
      <div class="hero-bottom">
        <div class="spec-float">
          <div class="dtag" data-role="subtitle">规格说明</div>
          <p class="sans" data-role="body" style="font-size:22px;margin:10px 0 0;line-height:1.45;">产品名称 · 净含量与包装形态说明</p>
        </div>
        <img class="hero-pack" src="{{asset:box_front}}" alt="产品实拍正面包装" />
      </div>
      <p class="hero-foot" data-role="footnote">场景示意；包装为实物拍摄合成，具体信息以实拍背标为准。</p>
    </div>
  </section>
</body>
</html>
```

## 样板 2：原料/成分透明屏（俯拍图 + 编号气泡 + 双栏分层卡）

```html
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
/* DESIGN_SYSTEM */
.canvas { padding: 64px 56px; background: var(--base); }
.sec-title { font-size: 62px; line-height: 1.2; font-weight: 700; margin: 12px 0 12px; color: var(--primary); }
.sec-sub { font-size: 24px; line-height: 1.5; margin: 0 0 28px; opacity: 0.85; }
.overhead-wrap { position: relative; border-radius: 18px; overflow: hidden; margin-bottom: 24px; }
.overhead-img { display: block; width: 100%; height: 480px; object-fit: cover; }
.pin { position: absolute; display: inline-flex; align-items: center; gap: 8px; padding: 8px 14px; border-radius: 999px; background: rgba(255,255,255,0.94); color: var(--primary); font-size: 18px; font-weight: 600; box-shadow: 0 8px 18px rgba(0,0,0,0.16); }
.pin-num { display: inline-grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: var(--primary); color: #fff8ee; font-size: 16px; }
.layer-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
.layer-card { padding: 24px 26px; border-radius: 16px; background: #fff; border: 1px solid rgba(0,0,0,0.08); }
.layer-card h3 { font-size: 26px; margin: 0 0 10px; color: var(--primary); }
.layer-card p { font-size: 21px; line-height: 1.55; margin: 0; color: #3d2c28; }
.foot-note { margin: 22px 0 0; font-size: 15px; line-height: 1.5; opacity: 0.72; }
</style>
</head>
<body>
  <section class="canvas" id="s02">
    <div class="eyebrow-bar" data-role="subtitle">原料 / 成分透明</div>
    <h2 class="sec-title serif" data-role="title">主标题：看得见的组成</h2>
    <p class="sec-sub sans" data-role="subtitle">核心主角与协同辅料分层呈现，配料来源与作用一一对应。</p>
    <div class="overhead-wrap">
      <img class="overhead-img" src="{{file:assets/ingredients-topdown.jpg}}" alt="原料俯拍示意" />
      <div class="pin" style="top:18%;left:12%;" data-role="body"><span class="pin-num">1</span>主原料名称</div>
      <div class="pin" style="top:42%;right:14%;" data-role="body"><span class="pin-num">2</span>辅原料 A</div>
      <div class="pin" style="bottom:16%;left:32%;" data-role="body"><span class="pin-num">3</span>辅原料 B</div>
    </div>
    <div class="layer-grid">
      <div class="layer-card"><h3 class="serif" data-role="subtitle">第一层 · 核心主角</h3><p data-role="body">描述主原料/核心成分在配方中的职责、感官贡献与可核实特性。</p></div>
      <div class="layer-card"><h3 class="serif" data-role="subtitle">第二层 · 协同配比</h3><p data-role="body">描述辅助成分如何平衡风味、质地或使用体验，不臆造未证实功效。</p></div>
    </div>
    <p class="foot-note" data-role="footnote">图为成分示意；完整配料表顺序与含量标示请以本页背标重排表及实物包装为准。</p>
  </section>
</body>
</html>
```

## 样板 3：数据双标尺/图表屏（SVG 五维轮廓图 + 双向进度条 + 法定说明）

> **契约提示**：`business-plan.json` 中 `review_rows[].nrv` 仅写百分比（如 `"22%"`），不要带 `"NRV"` 后缀；页面含营养读数或 `% NRV` 时必须同步登记 `review_rows`。

```html
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
/* DESIGN_SYSTEM */
.canvas { padding: 64px 56px; background: var(--base); }
.sec-title { font-size: 60px; line-height: 1.2; font-weight: 700; margin: 12px 0 10px; color: var(--primary); }
.sec-sub { font-size: 23px; line-height: 1.5; margin: 0 0 28px; opacity: 0.85; }
.chart-row { display: grid; grid-template-columns: 360px minmax(0, 1fr); gap: 28px; align-items: center; }
.radar-box { background: #fff; border-radius: 16px; padding: 20px; border: 1px solid rgba(0,0,0,0.08); text-align: center; }
.bars-box { background: #fff; border-radius: 16px; padding: 26px; border: 1px solid rgba(0,0,0,0.08); }
.bar-item { margin-bottom: 18px; }
.bar-item:last-child { margin-bottom: 0; }
.bar-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; font-size: 20px; font-weight: 600; margin-bottom: 8px; color: var(--primary); }
.bar-row { display: grid; grid-template-columns: 62px minmax(0, 1fr); gap: 10px; align-items: center; margin-bottom: 8px; }
.bar-tag { font-size: 15px; font-weight: 600; opacity: 0.78; }
.bar-track { height: 12px; border-radius: 999px; background: rgba(0,0,0,0.08); overflow: hidden; }
.bar-fill-a { height: 100%; background: var(--primary); border-radius: 999px; }
.bar-fill-b { height: 100%; background: var(--accent); border-radius: 999px; opacity: 0.88; }
.bar-basis { font-size: 16px; margin-top: 4px; opacity: 0.72; }
.legal-strip { margin-top: 22px; padding: 16px 20px; border-radius: 12px; background: rgba(0,0,0,0.04); font-size: 15px; line-height: 1.55; }
</style>
</head>
<body>
  <section class="canvas" id="s03">
    <div class="eyebrow-bar" data-role="subtitle">数据双标尺</div>
    <h2 class="sec-title serif" data-role="title">主标题：双基准一眼看懂</h2>
    <p class="sec-sub sans" data-role="subtitle">上下两根独立进度条分别标示 /100g 与 /份，直接由原始标示值乘单份系数四舍五入。</p>
    <div class="chart-row">
      <div class="radar-box">
        <svg viewBox="0 0 360 300" style="width:100%;height:auto;display:block;" role="img" aria-label="五维轮廓图">
          <polygon points="180,52 268,116 234,220 126,220 92,116" fill="none" stroke="rgba(0,0,0,0.14)" stroke-width="1.5"/>
          <polygon points="180,88 235,128 214,193 146,193 125,128" fill="none" stroke="rgba(0,0,0,0.10)" stroke-width="1"/>
          <polygon points="180,68 252,124 220,204 138,196 112,126" fill="rgba(176,107,45,0.28)" stroke="var(--primary)" stroke-width="2.5"/>
          <circle cx="180" cy="68" r="4" fill="var(--primary)"/>
          <circle cx="252" cy="124" r="4" fill="var(--primary)"/>
          <circle cx="220" cy="204" r="4" fill="var(--primary)"/>
          <circle cx="138" cy="196" r="4" fill="var(--primary)"/>
          <circle cx="112" cy="126" r="4" fill="var(--primary)"/>
          <text x="180" y="24" text-anchor="middle" font-size="13" font-weight="600" fill="#4a3f3c">核心指标A</text>
          <text x="180" y="40" text-anchor="middle" font-size="11" fill="#7a6a65">示意刻度</text>
          <text x="278" y="114" text-anchor="start" font-size="13" font-weight="600" fill="#4a3f3c">指标B</text>
          <text x="278" y="130" text-anchor="start" font-size="11" fill="#7a6a65">示意刻度</text>
          <text x="242" y="244" text-anchor="middle" font-size="13" font-weight="600" fill="#4a3f3c">指标C</text>
          <text x="242" y="260" text-anchor="middle" font-size="11" fill="#7a6a65">示意刻度</text>
          <text x="118" y="244" text-anchor="middle" font-size="13" font-weight="600" fill="#4a3f3c">指标D</text>
          <text x="118" y="260" text-anchor="middle" font-size="11" fill="#7a6a65">示意刻度</text>
          <text x="82" y="114" text-anchor="end" font-size="13" font-weight="600" fill="#4a3f3c">指标E</text>
          <text x="82" y="130" text-anchor="end" font-size="11" fill="#7a6a65">示意刻度</text>
        </svg>
        <p class="bar-basis" data-role="footnote">五维轮廓示意（外环刻度上限 45，建议用示意刻度，避免写百分比 NRV 混淆真实指标；若图表刻度确需包含 % NRV，须在独立刻度节点上显式标注 data-nrv-scale="true"）</p>
      </div>
      <div class="bars-box">
        <div class="bar-item">
          <div class="bar-head"><span data-role="body">核心指标 A</span><span class="num" data-role="body">数值A /100g · 数值a /份</span></div>
          <div class="bar-row"><span class="bar-tag" data-role="footnote">/100g</span><div class="bar-track"><div class="bar-fill-a" style="width:62%;"></div></div></div>
          <div class="bar-row"><span class="bar-tag" data-role="footnote">/份</span><div class="bar-track"><div class="bar-fill-b" style="width:18%;"></div></div></div>
          <div class="bar-basis" data-role="footnote">上：/100g 标示值 ｜ 下：/份（直接按原始值×系数四舍五入）</div>
        </div>
        <div class="bar-item">
          <div class="bar-head"><span data-role="body">核心指标 B</span><span class="num" data-role="body">数值B /100g · 数值b /份</span></div>
          <div class="bar-row"><span class="bar-tag" data-role="footnote">/100g</span><div class="bar-track"><div class="bar-fill-a" style="width:45%;"></div></div></div>
          <div class="bar-row"><span class="bar-tag" data-role="footnote">/份</span><div class="bar-track"><div class="bar-fill-b" style="width:12%;"></div></div></div>
          <div class="bar-basis" data-role="footnote">上：/100g 标示值 ｜ 下：/份（显式标明计量基准）</div>
        </div>
        <div class="bar-item">
          <div class="bar-head"><span data-role="body">核心指标 C</span><span class="num" data-role="body">数值C /100g · 数值c /份</span></div>
          <div class="bar-row"><span class="bar-tag" data-role="footnote">/100g</span><div class="bar-track"><div class="bar-fill-a" style="width:32%;"></div></div></div>
          <div class="bar-row"><span class="bar-tag" data-role="footnote">/份</span><div class="bar-track"><div class="bar-fill-b" style="width:8%;"></div></div></div>
          <div class="bar-basis" data-role="footnote">上：/100g 标示值 ｜ 下：/份（NRV% 单独括号标注）</div>
        </div>
      </div>
    </div>
    <div class="legal-strip" data-role="footnote">法定说明：所有数值均以产品实物背标 /100g 标示值为唯一源头；单份折算采用「原始标示值 × 单份系数」一次四舍五入，禁止二次修约造成向上偏差。</div>
  </section>
</body>
</html>
```

## 样板 4：买前 3 问信任屏（实拍左图 + Q1/Q2/Q3 全角问号卡片）

```html
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
/* DESIGN_SYSTEM */
.canvas { padding: 64px 56px; background: var(--base); }
.sec-title { font-size: 60px; line-height: 1.2; font-weight: 700; margin: 12px 0 28px; color: var(--primary); }
.qa-layout { display: grid; grid-template-columns: 360px minmax(0, 1fr); gap: 28px; align-items: stretch; }
.qa-photo { border-radius: 16px; overflow: hidden; background: #fff; border: 1px solid rgba(0,0,0,0.08); display: flex; align-items: center; justify-content: center; padding: 18px; }
.qa-photo img { width: 100%; max-height: 460px; object-fit: contain; }
.qa-stack { display: flex; flex-direction: column; gap: 16px; }
.qa-q { font-size: 24px; font-weight: 700; margin: 0 0 8px; color: var(--primary); }
.qa-a { font-size: 21px; line-height: 1.55; margin: 0; color: #3d2c28; }
.qa-foot { margin: 22px 0 0; font-size: 15px; opacity: 0.72; }
</style>
</head>
<body>
  <section class="canvas" id="s04">
    <div class="eyebrow-bar" data-role="subtitle">买前 3 问</div>
    <h2 class="sec-title serif" data-role="title">下单前最常问的三件事</h2>
    <div class="qa-layout">
      <div class="qa-photo">
        <img src="{{asset:box_front}}" alt="产品实拍包装" />
      </div>
      <div class="qa-stack">
        <div class="qa-card">
          <p class="qa-q" data-role="subtitle">Q1｜核心成分或工艺是否可靠？</p>
          <p class="qa-a" data-role="body">用一句可核实事实直接回答，附对应依据或查看本页背标重排表。</p>
        </div>
        <div class="qa-card">
          <p class="qa-q" data-role="subtitle">Q2｜日常使用会不会麻烦？</p>
          <p class="qa-a" data-role="body">说明真实的使用步骤、取用方式与适配场景，未核实参数注明以包装为准。</p>
        </div>
        <div class="qa-card">
          <p class="qa-q" data-role="subtitle">Q3｜买回去怎么保存更稳妥？</p>
          <p class="qa-a" data-role="body">按包装背标实际贮存条件与保质期说明填写，不自行臆造。</p>
        </div>
      </div>
    </div>
    <p class="qa-foot" data-role="footnote">包装为实物拍摄；具体用法与贮存条件以产品外包装说明为准。</p>
  </section>
</body>
</html>
```

## 样板 5：真人使用场景屏（护脸留白 + 核心参数胶囊 + 底部 4 格摘要）

> **禁忌提醒**：严禁把 2D 小包/外袋抠图直接悬空贴在人物衣物或手臂前方；产品须自然处于桌面支撑面或人物真实手持透视中。当人物或主体占据画面左侧时，请改用顶部独立标题条，避免文字压脸或压主体。

```html
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
/* DESIGN_SYSTEM */
.canvas { padding: 0; background: var(--base); }
.scene-hero { position: relative; width: 1024px; height: 680px; overflow: hidden; }
.scene-photo { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: center top; }
.scene-mask { position: absolute; inset: 0; background: linear-gradient(90deg, rgba(25,18,16,0.72) 0%, rgba(25,18,16,0.18) 44%, rgba(25,18,16,0) 64%); pointer-events: none; }
.scene-copy { position: absolute; top: 68px; left: 56px; max-width: 410px; z-index: 2; color: #fff8ee; }
.scene-title { font-size: 58px; line-height: 1.2; font-weight: 700; margin: 14px 0 14px; }
.scene-sub { font-size: 23px; line-height: 1.5; margin: 0 0 20px; color: #f6e7cb; }
.pill-row { display: flex; flex-wrap: wrap; gap: 10px; }
.pill { padding: 8px 16px; border-radius: 999px; background: rgba(255,248,238,0.92); color: var(--primary); font-size: 18px; font-weight: 600; }
.scene-summary { padding: 36px 56px 56px; background: var(--base); }
.sum-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }
.sum-cell { padding: 18px 16px; border-radius: 12px; background: #fff; border: 1px solid rgba(0,0,0,0.08); text-align: center; }
.sum-k { font-size: 24px; font-weight: 700; color: var(--primary); margin: 0; }
.sum-v { font-size: 17px; margin: 6px 0 0; opacity: 0.78; }
.scene-foot { margin: 18px 0 0; font-size: 15px; opacity: 0.72; }
</style>
</head>
<body>
  <section class="canvas" id="s05">
    <div class="scene-hero">
      <img class="scene-photo" src="{{file:assets/human-scene.jpg}}" alt="真人使用场景示意" />
      <div class="scene-mask"></div>
      <div class="scene-copy">
        <div class="eyebrow-bar" style="color:#ffd899;" data-role="subtitle">真实使用场景</div>
        <h2 class="scene-title serif" data-role="title">主标题：<br>适配日常节奏</h2>
        <p class="scene-sub sans" data-role="subtitle">文案锚定具体生活时刻，护脸留白区避开五官与交互双手。</p>
        <div class="pill-row">
          <span class="pill" data-role="body">核心参数 1</span>
          <span class="pill" data-role="body">核心参数 2</span>
        </div>
      </div>
    </div>
    <div class="scene-summary">
      <div class="sum-grid">
        <div class="sum-cell"><p class="sum-k" data-role="body">时刻</p><p class="sum-v" data-role="body">适用时段</p></div>
        <div class="sum-cell"><p class="sum-k" data-role="body">步骤</p><p class="sum-v" data-role="body">简明动作</p></div>
        <div class="sum-cell"><p class="sum-k" data-role="body">规格</p><p class="sum-v" data-role="body">单份 / 净含量</p></div>
        <div class="sum-cell"><p class="sum-k" data-role="body">体验</p><p class="sum-v" data-role="body">可观察状态</p></div>
      </div>
      <p class="scene-foot" data-role="footnote">场景示意；绝不使用贴在人物身上的悬空小包贴图。</p>
    </div>
  </section>
</body>
</html>
```

## 样板 6：微距感官/真相说明屏（满幅特写 + 深色反转浮卡）

```html
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
/* DESIGN_SYSTEM */
.canvas { padding: 0; background: #1e1210; }
.macro-wrap { position: relative; width: 1024px; min-height: 920px; overflow: hidden; }
.macro-bg { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.macro-scrim { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(24,14,12,0.18) 0%, rgba(24,14,12,0.08) 42%, rgba(24,14,12,0.88) 78%, rgba(24,14,12,0.96) 100%); }
.macro-inner { position: relative; z-index: 2; padding: 64px 56px; display: flex; flex-direction: column; justify-content: space-between; min-height: 920px; }
.macro-top { max-width: 680px; }
.macro-title { font-size: 64px; line-height: 1.2; font-weight: 700; color: #fff6e5; margin: 14px 0 0; }
.flip-card { padding: 32px 36px; border-radius: 18px; background: rgba(24,14,12,0.86); border: 1px solid rgba(255,222,168,0.28); color: #fff6e5; }
.flip-tag { display: inline-block; padding: 6px 14px; border-radius: 999px; background: var(--accent); color: #fff; font-size: 17px; font-weight: 600; margin-bottom: 14px; }
.flip-head { font-size: 32px; font-weight: 700; margin: 0 0 12px; color: #ffe3ae; }
.flip-body { font-size: 22px; line-height: 1.6; margin: 0; color: rgba(255,246,229,0.92); }
.macro-foot { margin: 18px 0 0; font-size: 15px; color: rgba(255,246,229,0.7); }
</style>
</head>
<body>
  <section class="canvas" id="s06">
    <div class="macro-wrap">
      <img class="macro-bg" src="{{file:assets/macro-texture.jpg}}" alt="微距质地特写" />
      <div class="macro-scrim"></div>
      <div class="macro-inner">
        <div class="macro-top">
          <div class="eyebrow-bar" style="color:#ffd899;" data-role="subtitle">感官与真相</div>
          <h2 class="macro-title serif" data-role="title">主标题：<br>把真实质地摊开看</h2>
        </div>
        <div>
          <div class="flip-card">
            <span class="flip-tag" data-role="subtitle">真实质地说明</span>
            <p class="flip-head serif" data-role="subtitle">先说常见顾虑，再给真实依据</p>
            <p class="flip-body sans" data-role="body">主动交代真实口感、颜色深浅或质地特征背后的原因（来自工艺或原料本性），不夸大、不掩饰。</p>
          </div>
          <p class="macro-foot" data-role="footnote">微距示意；天然原料或不同批次呈现细微色差属正常现象，具体以实物为准。</p>
        </div>
      </div>
    </div>
  </section>
</body>
</html>
```

## 样板 7：痛点对比屏（左右 VS 对比卡片）

> **合规提醒**：禁止无证据宣称“同款配方两种装法”；若证据仅包含当前包装形态，请使用「独立小装 VS 常见散装」等客观形态区隔并标注对照口径。

```html
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
/* DESIGN_SYSTEM */
.canvas { padding: 64px 56px; background: var(--base); }
.sec-title { font-size: 60px; line-height: 1.2; font-weight: 700; margin: 12px 0 12px; color: var(--primary); }
.sec-sub { font-size: 23px; line-height: 1.5; margin: 0 0 28px; opacity: 0.85; }
.vs-wrap { position: relative; gap: 40px; }
.vs-badge { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); width: 58px; height: 58px; border-radius: 50%; background: var(--primary); color: #fff8ee; display: grid; place-items: center; font-size: 22px; font-weight: 800; z-index: 3; box-shadow: 0 10px 22px rgba(0,0,0,0.2); }
.vs-card { padding: 28px 36px; border-radius: 18px; background: #fff; border: 1px solid rgba(0,0,0,0.08); }
.vs-card.good { border: 2px solid var(--primary); background: linear-gradient(180deg, #fffdf9 0%, #fff 100%); }
.vs-card.other { background: #f2ece6; opacity: 0.92; }
.vs-tag { display: inline-block; padding: 6px 14px; border-radius: 999px; font-size: 17px; font-weight: 700; margin-bottom: 16px; }
.vs-card.good .vs-tag { background: var(--primary); color: #fff8ee; }
.vs-card.other .vs-tag { background: rgba(0,0,0,0.12); color: #4a3f3c; }
.vs-img { display: block; width: 100%; height: 260px; object-fit: contain; border-radius: 12px; margin-bottom: 18px; background: rgba(255,255,255,0.65); }
.vs-list { margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 12px; }
.vs-list li { font-size: 21px; line-height: 1.5; color: #3d2c28; }
.vs-foot { margin: 22px 0 0; font-size: 15px; line-height: 1.5; opacity: 0.72; }
</style>
</head>
<body>
  <section class="canvas" id="s07">
    <div class="eyebrow-bar" data-role="subtitle">形态对比</div>
    <h2 class="sec-title serif" data-role="title">主标题：一眼分清差异</h2>
    <p class="sec-sub sans" data-role="subtitle">以常见日常痛点作客观对照，清晰标注对比对象与口径边界。</p>
    <div class="compare-grid vs-wrap">
      <div class="vs-badge" aria-hidden="true">VS</div>
      <div class="vs-card good">
        <span class="vs-tag" data-role="subtitle">本品 · 独立小装</span>
        <img class="vs-img" src="{{asset:sachet}}" alt="本品独立小装实拍" />
        <ul class="vs-list">
          <li data-role="body">优点 1：单份定量取用，便于控制用量</li>
          <li data-role="body">优点 2：独立密封携带，降低受潮风险</li>
          <li data-role="body">优点 3：可观察包装结构，信息清晰可核</li>
        </ul>
      </div>
      <div class="vs-card other">
        <span class="vs-tag" data-role="subtitle">对比 · 常见散装</span>
        <img class="vs-img" src="{{file:assets/bulk-reference.jpg}}" alt="常见散装对比示意" />
        <ul class="vs-list">
          <li data-role="body">痛点 1：需额外量具估量，每次误差较大</li>
          <li data-role="body">痛点 2：反复开封接触空气，存放不便</li>
          <li data-role="body">痛点 3：外出携带占用空间，易洒漏</li>
        </ul>
      </div>
    </div>
    <p class="vs-foot" data-role="footnote">对照说明：仅对比常见装法与使用体验差异，不涉及未经证实的跨品配方宣称。</p>
  </section>
</body>
</html>
```

## 样板 8：背标原件 + 高清完整重排表 + 品牌深色收口条

> **资产绑定提示**：`needs_back` 场景下，`back_label` 角色绑定原始背标证据图（如 `back.png`）；如需在展示区使用抠图或裁切版本，请使用独立 `{{file:...}}`（如 `cut-back.png`）。

```html
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
/* DESIGN_SYSTEM */
.canvas { padding: 64px 56px; background: var(--base); }
.sec-title { font-size: 56px; line-height: 1.2; font-weight: 700; margin: 12px 0 24px; color: var(--primary); }
.label-grid { display: grid; grid-template-columns: 390px minmax(0, 1fr); gap: 24px; align-items: start; margin-bottom: 32px; }
.label-orig { background: #fff; border-radius: 16px; padding: 16px; border: 1px solid rgba(0,0,0,0.08); }
.label-orig img { display: block; width: 100%; height: auto; border-radius: 8px; }
.label-cap { font-size: 15px; margin: 10px 0 0; text-align: center; opacity: 0.72; }
.label-table-card { background: #fff; border-radius: 16px; padding: 24px; border: 1px solid rgba(0,0,0,0.08); }
.tbl-head { font-size: 23px; font-weight: 700; color: var(--primary); margin: 0 0 12px; }
.nut-table { width: 100%; border-collapse: collapse; margin-bottom: 18px; }
.nut-table th, .nut-table td { padding: 10px 12px; border-bottom: 1px solid rgba(0,0,0,0.08); font-size: 18px; text-align: left; }
.nut-table th { background: rgba(0,0,0,0.04); font-weight: 700; color: var(--primary); }
.meta-list { margin: 0; font-size: 18px; line-height: 1.65; color: #3d2c28; }
.meta-list strong { color: var(--primary); }
.closing-row { display: grid; grid-template-columns: minmax(0, 1fr) 220px; gap: 24px; align-items: center; }
.closing-title { font-size: 40px; line-height: 1.25; font-weight: 700; margin: 0 0 10px; color: #fff8ee; }
.closing-sub { font-size: 20px; line-height: 1.5; margin: 0; color: rgba(255,248,238,0.88); }
.closing-pack { display: block; width: 200px; max-height: 220px; object-fit: contain; justify-self: end; filter: drop-shadow(0 12px 20px rgba(0,0,0,0.34)); }
.legal-foot { margin: 18px 0 0; font-size: 15px; opacity: 0.72; }
</style>
</head>
<body>
  <section class="canvas" id="s08">
    <div class="eyebrow-bar" data-role="subtitle">合规信息核对</div>
    <h2 class="sec-title serif" data-role="title">背标原件与高清信息重排</h2>
    <div class="label-grid">
      <div class="label-orig">
        <img src="{{asset:back_label}}" alt="产品背标实拍原件" />
        <p class="label-cap" data-role="footnote">实拍背标原件（未做文字重绘）</p>
      </div>
      <div class="label-table-card">
        <p class="tbl-head" data-role="subtitle">营养成分表 / 核心参数（基准：/100g）</p>
        <table class="nut-table">
          <thead>
            <tr><th data-role="body">项目</th><th data-role="body">每 100g</th><th data-role="body">NRV%</th></tr>
          </thead>
          <tbody>
            <tr><td data-role="body">能量</td><td class="num" data-role="body">按背标原值</td><td class="num" data-role="body">按背标原值</td></tr>
            <tr><td data-role="body">项目 A</td><td class="num" data-role="body">按背标原值</td><td class="num" data-role="body">按背标原值</td></tr>
            <tr><td data-role="body">项目 B</td><td class="num" data-role="body">按背标原值</td><td class="num" data-role="body">按背标原值</td></tr>
          </tbody>
        </table>
        <div class="meta-list" data-role="body">
          <p style="margin:0 0 6px;"><strong>配料表：</strong>按实拍背标逐字完整抄录</p>
          <p style="margin:0 0 6px;"><strong>产品标准号：</strong>执行标准占位符</p>
          <p style="margin:0 0 6px;"><strong>净含量 / 规格：</strong>规格占位符</p>
          <p style="margin:0 0 6px;"><strong>保质期与贮存：</strong>按实拍背标抄录</p>
          <p style="margin:0;"><strong>厂址与服务电话：</strong>生产企业名称、厂址占位符、电话占位符</p>
        </div>
      </div>
    </div>
    <div class="closing-bar closing-row">
      <div>
        <p class="closing-title serif" data-role="subtitle">品牌名 · 产品名称</p>
        <p class="closing-sub sans" data-role="body">呼应首屏核心价值与日常使用场景，清晰列出可选规格完成收口。</p>
      </div>
      <img class="closing-pack" src="{{asset:box_front}}" alt="产品正面实拍包装" />
    </div>
    <p class="legal-foot" data-role="footnote">包装为实物拍摄合成，产品信息与营养数值以实物外包装为准。</p>
  </section>
</body>
</html>
```
