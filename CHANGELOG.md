# 更新记录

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
