# GitHub 更新规则

## 适用范围

这份规则只处理 Skill 自身的版本检查和安装。商品详情页的证据池、受众判断、场景证据门、文案、成图和审美回读继续按 `SKILL.md` 与流程图执行。

## 启动顺序

1. 读取本地 `skill-manifest.json`，确认当前 Skill ID 和版本。
2. 读取更新源配置。优先使用环境变量 `DETAIL_SKILL_GITHUB_REPO`，没有时读取本地清单中的 `update_source.repository`。
3. 通过 GitHub connector、GitHub API 或已登录的 GitHub CLI 读取远程 `latest.json`。
4. 比较远程稳定版本和本地版本。远程版本相同或更低时标记 `CURRENT`，不替换文件。
5. 远程版本更高时下载对应源码包（`source_mode: "zipball"`，无需手工上传 Release ZIP）或 Release 资产（提供 `asset_sha256` 时严格校验 SHA256）。
6. 在暂存目录中检查 `SKILL.md`、`skill-manifest.json`、流程图、references 和更新脚本。
7. 暂存检查通过后备份旧目录，再只替换当前 Skill 目录。**升级永不覆盖 `custom/`（含 `详情页审美风格库/custom/`）与 `feedback/`（含客户反馈卡）**；Skill 同级的 `爆款详情页案例库`、`详情页审美风格库`、项目内 `preferences/`、商品证据和历史产物均不属于更新覆盖范围，必须保留。
8. 替换完成后重新读取新版 `SKILL.md` 和对应流程图，再开始商品任务。

## GitHub 配置

默认环境变量如下：

```text
DETAIL_SKILL_GITHUB_REPO=huge731/ecommerce-detail-page-automation
DETAIL_SKILL_GITHUB_MANIFEST_PATH=latest.json
DETAIL_SKILL_GITHUB_REF=main
DETAIL_SKILL_UPDATE_CHANNEL=stable
DETAIL_SKILL_GITHUB_TOKEN=<运行环境提供的访问令牌>
```

脚本也接受 `GITHUB_TOKEN` 和 `GH_TOKEN`。凭据只从运行环境读取，不写入 Skill 文件、版本清单、日志、项目证据或 OpenViking。

任意已授权的 GitHub connector、App、Token 或 SSH 均可读取仓库（公开仓库 `huge731/ecommerce-detail-page-automation` 默认免 Token；仅高频访问或私有镜像场景需要可选凭证）。

## 远程清单

仓库根目录的 `latest.json` 是跨平台版稳定更新入口（默认使用 GitHub 自动源码包 `source_mode: "zipball"`，免手工上传 Release ZIP），至少包含：

```json
{
  "skill_id": "商品详情页-跨平台",
  "version": "1.11.1",
  "channel": "stable",
  "source_mode": "zipball",
  "source_ref": "main",
  "required_files": [
    "SKILL.md",
    "流程图-v1.11.1.md",
    "skill-manifest.json",
    "错题库.md",
    "scripts/check_copy_text.py"
  ]
}
```

若使用固定 Release 资产模式（省略 `source_mode`），则需同时提供 `release_tag`、`asset_name` 与 `asset_sha256`。稳定通道只安装版本号高于本地版本的包，不自动降级。

更新脚本的替换边界是已安装 Skill 根目录。任何更新包均不得覆盖既有 `custom/`（自定义风格卡/扩展）与 `feedback/`（私有客户反馈），跨平台包即使携带默认 `爆款详情页案例库`，也不能覆盖安装目录旁已经存在的自有案例。更新前会把旧 Skill 根目录备份到同级备份目录，失败时恢复旧 Skill。案例库、风格库和项目偏好需要按各自规则单独维护。

## 状态和失败处理

| 状态 | 含义 | 处理 |
|---|---|---|
| `UPDATED` | 新版已校验并安装 | 重新读取新版 Skill |
| `CURRENT` | 本地已经是最新稳定版 | 继续当前任务 |
| `CHECK_UNAVAILABLE` | GitHub 权限、网络或更新源不可用 | 保留当前版本并记录 |
| `UPDATE_FAILED` | 下载、校验、解压或必需文件检查失败 | 删除暂存目录，保留旧版并记录 |

普通项目遇到 `CHECK_UNAVAILABLE` 或 `UPDATE_FAILED` 时继续使用当前版本，不新增用户问答。用户明确要求必须使用最新版本时，更新失败才会阻断任务。

## 安装后检查

先运行：

```text
python scripts/validate_skill_install.py
```

更新检查可以运行：

```text
python scripts/update_skill.py
```

本地测试可以指定远程清单和资产：

```text
python scripts/update_skill.py --remote-manifest <latest.json> --asset <skill-package.zip>
```

脚本输出 JSON 状态，便于 agent 写入更新日志和继续执行判断。

> 公开仓库 `huge731/ecommerce-detail-page-automation` 默认无需 Token 即可读取 `latest.json` 与对应 Release 资产；仅高频访问或私有镜像场景需要可选 PAT。升级不会覆盖既有 `custom/` 与 `feedback/`。
