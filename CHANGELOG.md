# 更新记录

## v1.13.1

- **尾屏聚焦核心营养成分（去文字墙）**：收紧 `references/aesthetic-readback.md`、`references/html-recipes.md` 样板 8 与 `references/food-nutrition-playbook.md`：尾屏核心聚焦**营养成分表**与**实拍背标原图**，不再另建大段文字卡重复抄录配料表长文、致敏原、企业厂址、电话、许可证或标准号等细则（若平台/法规有特殊强制展示要求，按具体平台规范补充）；归档 `流程图-v1.13.0.md` 至 `archive/v1.13.0/` 并新增 `流程图-v1.13.1.md`。

## v1.13.0

- **端到端流水线与冷启动加固**：新增 `scripts/detail_pipeline.py`、`scripts/render_detail_page.py`、`scripts/build_review_pack.py`、`scripts/review_policy.py`、`scripts/design_system.py`、`scripts/runtime_probe.py`、`references/business-plan.schema.json`、`references/html-recipes.md` 与 `references/pipeline-templates.md`（必需文件清单由 26 项升级为 35 项），打通 `init -> preflight -> plan-gate -> product-form -> render -> validate -> review-record -> business-gate -> finalize` 完整闭环，消除冷启动断点与脑补依赖。
- **可商用字体白名单与安全加固**：`design_system.py` 移除受限系统字体回退；`runtime_probe.py` 改为开源字体正白名单并检测 `numpy`；`update_skill.py` 增加 `_safe_extract_zip` 防 zip-slip；`check_color_energy.py` 与 `check_copy_text.py` 修复参数格式与残留硬编码；`render_detail_page.py` 全量渲染自动清理旧 `geometry.json` / `screen-map.json` 键并跳过 HTML 注释占位符替换。
- **独立盲审与绑定契约**：`review_policy.py` 引入 `review_contract`、`validate_bindings` 与 `HTMLParser` `% NRV` 精确解析，强制校对屏号、逐字标题、PNG/移动图与证据文件哈希及营养读数，并明确两阶段零剧透盲审交接规程。
- **文档与配方同步**：归档 `流程图-v1.12.0.md` 至 `archive/v1.12.0/`，新增 `流程图-v1.13.0.md`；同步更新 `SKILL.md`、`安装与升级.md`、`references/output-validation.md`、`references/aesthetic-readback.md`、`references/update-policy.md` 与 `references/html-recipes.md`（8 套配方全部通过 `check_copy_text.py`）。

## v1.12.0

- **品类成交契约注册表（单一真源）**：新增 `references/category-contracts.json`，将跨品类不变常量与品类专属成交变量（必交证据槽位、`max_proof_screens` 报告屏上限、`forbidden_playbooks` 禁混邻类卡、盲审必答 3 问）彻底解耦；`scripts/check_plan_gate.py` 升级支持 `--strict-route` / `--category` 四项硬拦截（100% 向后兼容 `v1.11.x`）。
- **四大行业完整 20 项案例库与品类卡（`001–022`）**：新增 `references/skincare-beauty-playbook.md`、`references/incense-emotion-playbook.md`、`references/homecare-scent-playbook.md`、`references/food-nutrition-playbook.md` 与 `references/copy-tension-playbook.md`，完整收录 22 张无缩水标杆案例卡（食品 10 + 线香 5 + 洗护 2 + 美妆 5）。
- **三大新机器硬门（零云端成本）**：`scripts/check_whitespace_gate.py`（双轨拦截纯平空白带与原图低纹理空墙，`GER-012`）、`scripts/check_color_energy.py`（客观鲜活度与发灰寡淡门禁，`GER-013`）、`scripts/check_plan_gate.py`（三轴包装信号路由 + 品类契约门禁）。
- **脱敏发布通过**：全部公开文档与案例卡通过 fail-closed 脱敏硬闸门，继续保持 `zipball` 免手工 ZIP 自动升级与 `custom/` / `feedback/` 隔离保护。

## v1.11.1

- **彻底脱敏与通用化发布**：生图接口与浏览器采集方式全面改为通用口径，由各家 agent 自行选用/配置，不写死特定供应商、网关、模型或私有工具。
- **支持 `zipball` 免手工 ZIP 自动升级**：`scripts/update_skill.py` 与 `latest.json` 支持 `source_mode: "zipball"`，直接拉取 GitHub 自动源码包并校验暂存完整性，无需手工上传 Release ZIP（同时保留旧版 Release 资产 + SHA256 兼容模式）；升级永不覆盖既有 `custom/` 与 `feedback/`。
- **错题库脱敏与发布硬闸门**：`错题库.md` 项目名泛化脱敏（完整保留防踩坑规则与索引）；案例库清理内部研究目录名与特定浏览器工具绑定；新增打包前内容级脱敏扫描硬闸门。
- **保留干净基线**：移除公开仓历史旧双包与过期归档入口，从 `v1.11.1` 单包通用版干净发布；保留 MIT 许可与版权署名。
