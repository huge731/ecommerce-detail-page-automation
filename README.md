# 电商详情页自动化

面向通用 AI Agent 与跨平台工作流的电商详情页 Skill 公开仓库。当前稳定版本为 **v1.13.0**（**无需 Token、无需手工下载 Release ZIP**）。

## 一句话让 Agent 安装（直接复制）

```text
请从 https://github.com/huge731/ecommerce-detail-page-automation 拉取仓库（或下载 GitHub 源码包 zipball），将「商品详情页-跨平台」及同级「爆款详情页案例库」「详情页审美风格库」（升级时保留我本地已有的 custom/ 和 feedback/）放到你的 Skills 目录，在「商品详情页-跨平台」内运行 python scripts/validate_skill_install.py 确认 version 为 1.13.0 后重新扫描并读取 SKILL.md 与 流程图-v1.13.0.md，然后汇报已就绪。
```

这套 Skill 把商品事实核验、卖点锁定、受众与场景锚点、欲望算子、审美风格推导、模块文案、弹性裁切、机器自检和独立挑剔买家盲审组织成完整闭环。生图渠道完全可插拔，由各家 agent 自行配置或选用。

## 目录结构

```text
<agent 的 Skills 目录>/
├─ 商品详情页-跨平台/          # 主入口 Skill（渐进披露）
│  ├─ SKILL.md
│  ├─ skill-manifest.json
│  ├─ 流程图-v1.13.0.md
│  ├─ 安装与升级.md
│  ├─ 错题库.md
│  ├─ references/
│  └─ scripts/
├─ 爆款详情页案例库/           # L1 案例卡 + L2 欲望算子 DES-01～06（不含私有 feedback）
└─ 详情页审美风格库/           # L3 色调推导 + 7 轴风格卡（不含私有 custom）
```

> 仓库根目录、ZIP 文件本身或资源库目录不能作为主 Skill 根目录；`商品详情页-跨平台/` 第一层必须直接包含 `SKILL.md`。

## 安装与校验

1. 克隆仓库或下载 GitHub 自动源码包（`https://github.com/huge731/ecommerce-detail-page-automation/archive/refs/heads/main.zip`）。
2. 将 `商品详情页-跨平台/` 及同级 `爆款详情页案例库/`、`详情页审美风格库/` 放入 agent 扫描的 Skills 目录（升级时保留本地已有的 `custom/` 与 `feedback/`）。
3. 在 `商品详情页-跨平台/` 内运行：

```bash
python scripts/validate_skill_install.py
```

Windows 可使用 `py -3 scripts/validate_skill_install.py`。输出包含 `"valid": true` 与 `"version": "1.13.0"` 即安装成功。

## 自动检查与升级（免手工 ZIP）

仓库根目录的 `latest.json` 使用 `source_mode: "zipball"`（公开仓库默认无需 Token，直接拉取 GitHub 自动源码包并做暂存完整性校验）：

```bash
# 仅检查版本
python scripts/update_skill.py --check-only

# 执行升级（自动备份旧版，永不覆盖既有 custom/ 与 feedback/）
python scripts/update_skill.py

# 复核安装完整性
python scripts/validate_skill_install.py
```

| 环境变量 | 是否必需 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `DETAIL_SKILL_GITHUB_REPO` | 否 | `huge731/ecommerce-detail-page-automation` | 切换镜像仓库时覆盖 |
| `DETAIL_SKILL_GITHUB_MANIFEST_PATH` | 否 | `latest.json` | 远程清单路径 |
| `DETAIL_SKILL_GITHUB_REF` | 否 | `main` | 分支或标签 |
| `DETAIL_SKILL_GITHUB_TOKEN` | 否 | 无 | 仅高频访问或私有镜像时可选（也兼容 `GITHUB_TOKEN` / `GH_TOKEN`） |

## 生图与运行环境说明

- 本 Skill **不绑定任何特定供应商、网关或模型型号**。
- 由运行环境与各家 agent 自行配置并选用可用的生图能力（内置生图工具、MCP 生图服务、通用文生图/图生图 API 或本地工作流）。
- 未配置可用生图渠道时，agent 会先完成方案、文案与生图提示词并提示用户/agent 配置后再出图。

## 核心能力（v1.13.0）

- **全流程流水线与冷启动模板**：新增 `scripts/detail_pipeline.py`（`init` / `preflight` / `plan-gate` / `product-form` / `render` / `validate` / `review-record` / `business-gate` / `finalize`）、`scripts/render_detail_page.py`、`scripts/build_review_pack.py`、`scripts/review_policy.py`、`scripts/design_system.py`、`scripts/runtime_probe.py`、`references/business-plan.schema.json`、`references/html-recipes.md` 与 `references/pipeline-templates.md`（共 35 个必需文件）。
- **商业级 HTML 渲染与可商用字体白名单**：支持 `html_file` 自定义商业视觉通道；`runtime_probe.py` 采用开源可商用字体正白名单（`SIL OFL-1.1`），自动区分 `open_source_fonts` / `unverified_fonts` / `restricted_fonts`。
- **严格独立盲审与绑定校验**：`review_policy.py` 增加 `review_contract`、`validate_bindings` 与 `HTMLParser` `% NRV` 精确解析，强制校验屏号、逐字标题、PNG/移动图与证据哈希、营养读数与两阶段零剧透盲审交接。
- **1 个主入口 + 2 个独立资源库 + 零依赖离线门禁**：搭配 L1+L2 `爆款详情页案例库/` 与 L3 `详情页审美风格库/`；升级支持 `zipball` 自动源码包与 zip-slip 防护，永不覆盖私有 `custom/` 与 `feedback/`。
- 完整变更见 [`CHANGELOG.md`](CHANGELOG.md)。

## 许可证与使用

本仓库中由坊趣内容工作台拥有或有权授权的 Skill、脚本、流程图、模板和案例库内容采用 MIT License，详见根目录 `LICENSE`。使用者应遵守所在平台的商品宣传、知识产权、隐私和广告合规要求，并对最终发布内容负责。仓库外部提供的素材或第三方内容不因本仓库采用 MIT License 而获得额外授权。
