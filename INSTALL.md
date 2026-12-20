# 安装与升级

让客户端能找到 `<技能目录>/<技能名>/SKILL.md`。保留技能内的参考、脚本和素材。数字层目录只在分发仓中使用。harold-machine 可单独使用，NUCLEUS、资料库和平台连接器均按需另外配置。

## 选择安装范围

| 用途 | 预演时增加的参数 | 新目录会增加什么 |
|---|---|---|
| 日常使用 | 默认或 `--profile core` | 入口与 13 个核心技能，共 14 项 |
| 日常使用并选装专题或维护 | `--add harold-ops-wechat --add harold-method-governance` | 核心组合加点名的两项 |
| 只装指定技能 | `--profile custom --add harold-decision-review` | 仅点名的一项，可重复使用 `--add` |
| 全部 | `--profile all` | 入口、核心、7 个专题扩展与 1 个维护技能，共 22 项 |

各集合见[技能目录](CATALOG.md)。`manifest.json` 记录路径、改名映射和运行文件摘要。只装一个技能也能直接点名。要自动选择方法，记得安装 `using-harold-machine`。

## 在新目录安装

在可信来源取得的分发仓根目录运行。下面以支持符号链接的客户端和 Python 3.9 以上为例。先将 `SKILLS` 设置为客户端实际扫描的已有目录。路径只是示例。每次执行都使用新的回执文件名，放在安装目录和分发仓之外。

```bash
git clone https://github.com/harold-tsui/harold-machine.git harold-machine-new
cd harold-machine-new
SKILLS="$HOME/.agents/skills"
python3 -B install.py --links "$SKILLS"
python3 -B install.py --links "$SKILLS" --apply --receipt "$PWD/../core.json"
```

默认只预演，查看 `enabled` 和 `changes` 中的名称及新旧指向。选装时两条命令增加相同的参数。执行会重新检查清单、文件摘要和链接来源。遇到同名实体目录、失效链接或其他来源时先查清来源。已链接本版的其他技能会保留。无变化时不产生回执。预演和执行期间请避免其他进程同时调整这些链接。

不支持链接时，按清单把所选的完整目录复制到客户端技能目录，先备份原副本。复制安装需手工更新和还原。不要同时保留同名副本和链接。

## 从旧版升级

保留正在使用的旧目录，另外取得新版。**不要在旧链接指向的目录直接更新**，否则旧名称可能在迁移前失效。以下操作在新分发仓根目录执行。`OLD` 指向原分发仓根目录，内含五层技能目录及独立入口。

| 旧入口 | 当前入口 | 负责什么 |
|---|---|---|
| `harold-gov-gate` | `harold-method-governance` | 仅负责本库方法准入、效果验证和维护 |
| `harold-decision-thinking` | `harold-decision-creator-business` | 内容经营方向与取舍 |
| `harold-production-pack` | `harold-production-communication` | 汇报结构与论证 |

```bash
OLD="$HOME/harold-machine-old"
RECEIPT="$PWD/../upgrade.json"
python3 -B install.py --links "$SKILLS" --previous-root "$OLD"
python3 -B install.py --links "$SKILLS" --previous-root "$OLD" --apply --receipt "$RECEIPT"
```

升级沿用已安装的选择，包括已装的维护技能，不会补齐未装的扩展。可加 `--add`，请勿同时选 `--profile`。旧名在入口中仍可理解，客户端不注册旧名别名。请同步更新自动化脚本与直接调用。用于战略、日常选择与止损的 `harold-decision-review` 和用于进展报告、个人复盘的 `harold-ops-weekly` 保留原名。

## 核对与回退

刷新客户端或新开会话，核对实际名称和路径。可以请 `harold-production-communication` 为一个尚未批准的试点拟汇报结构。只有核心时，询问公众号发布应识别所缺扩展，不能声称已发送。

需要回退时保留新旧两个目录，核对本次生成的回执，按操作的相反顺序逐次还原。在对应的新分发仓运行以下命令。初装回退将回执变量换为初装回执即可。

```bash
python3 -B install.py --links "$SKILLS" --rollback "$RECEIPT"
python3 -B install.py --links "$SKILLS" --rollback "$RECEIPT" --apply
```

回退核对入口集合、待还原链接和旧入口。发现后续调整时停下核对，不强制覆盖。卸载单项时只移除自己安装且已核对来源的链接，保留原仓与其他技能。之后按[使用手册](USAGE.md)验证实际任务。
