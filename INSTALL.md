# 安装

安装只做一件事：**让你所用客户端的技能目录里，出现 `<技能名>/SKILL.md`**。

命令、路径、系统差异都是这一件事的实现细节，随客户端版本变动。本文定义契约，给出一个参考实现；具体路径以你的客户端文档为准。

harold-machine 可单独安装和升级。完整安装只包含本库技能及入口，入口附带与 NUCLEUS 的协作说明。NUCLEUS 有独立的安装和版本选择，使用本库无需安装它。两者同时使用时，按[使用手册](USAGE.md#与-nucleus-协作)确认各自负责的工作。

## 契约

四条同时满足即安装成功，与用什么手段放进去无关：

| 条件 | 说明 |
|---|---|
| 有技能根目录 | 客户端启动时扫描该目录，位置由客户端决定 |
| 一技能一目录 | 子目录名即技能名，与 `SKILL.md` 的 `name` 一致 |
| `SKILL.md` 在目录根部 | 不是平铺的单个文件，也不是多套一层 |
| frontmatter 完整 | 至少含 `name`、`description`，缺 `name` 无法注册 |

本仓每个技能目录都满足后三条。所以安装动作只剩第一条：把目录放进客户端扫描的位置。

## 四步

**1. 拿到仓库**

```bash
git clone https://github.com/harold-tsui/harold-machine.git
cd harold-machine
```

**2. 找到客户端的技能根目录**

在客户端文档里搜这几类词：`skills directory`、`skills root`、`技能目录`、`SKILL.md location`；配置项可能叫 custom skills folder、additional skills path。

本文示例一律用 `$SKILLS` 占位，不写死任何平台路径——写死即为过期来源。

**3. 选择安装范围**

| 选择 | 装哪些 | 当前项数 |
|---|---|---:|
| 日常使用（`core`） | 独立入口和全部核心技能 | 15 |
| 核心加扩展（`core` 配合 `EXTRAS`） | 在上面基础上补所需的专业扩展 | 15 加所选扩展数 |
| 全量（`all`） | 独立入口、14 个核心技能和 7 个专业扩展 | 22 |
| 单独选装（`custom`） | 仅安装 `EXTRAS` 中列出的技能 | 按所选项计算 |

具体名单见 [CATALOG.md](CATALOG.md#一技能分层)。例如，只想在写稿后做公众号排版，就在核心之外增加 `05-operations/harold-ops-wechat`。扩展可以单独选，无需装齐同组技能。

以下示例在分发仓根目录用 Bash 或 Zsh 运行。先将 `SKILLS` 换成已存在的技能根目录绝对路径。按需调整 `PROFILE` 和 `EXTRAS`。脚本先检查全部目标，遇到同名目录或其他来源的链接就停止。重复运行会保留已有的正确链接，选择核心不会移除已装扩展。

```bash
REPO="$PWD"
SKILLS="<你的客户端技能根目录>"
PROFILE=core
EXTRAS=()  # 例如 EXTRAS=(05-operations/harold-ops-wechat)

(
  set -e
  [ -d "$SKILLS" ] || { echo "请先设置 SKILLS"; exit 1; }
  case "$PROFILE" in
    core) selected=(
      using-harold-machine
      01-governance/harold-gov-gate
      02-decision/harold-decision-frame
      02-decision/harold-decision-systems
      02-decision/harold-decision-design
      02-decision/harold-decision-review
      03-research/harold-research-brief
      03-research/harold-research-transcribe
      04-production/harold-production-topic
      04-production/harold-production-copy
      04-production/harold-production-pack
      04-production/harold-production-polish
      04-production/harold-production-slides
      04-production/harold-production-visual
      05-operations/harold-ops-weekly
      "${EXTRAS[@]}"
    ) ;;
    all) selected=(using-harold-machine 0*/harold-*) ;;
    custom) selected=("${EXTRAS[@]}") ;;
    *) echo "请选择 core、all 或 custom"; exit 1 ;;
  esac
  [ "${#selected[@]}" -gt 0 ] || { echo "请填写 EXTRAS"; exit 1; }
  for rel in "${selected[@]}"; do
    target="$SKILLS/${rel##*/}"
    [ -r "$REPO/$rel/SKILL.md" ] || { echo "缺少 $rel/SKILL.md"; exit 1; }
    if [ -e "$target" ] || [ -L "$target" ]; then
      [ -L "$target" ] && [ "$(readlink "$target")" = "$REPO/$rel" ] && continue
      echo "请先核对同名项 $target"
      exit 1
    fi
  done
  for rel in "${selected[@]}"; do
    target="$SKILLS/${rel##*/}"
    [ -L "$target" ] || ln -s "$REPO/$rel" "$target"
    [ -r "$target/SKILL.md" ] && echo "$target → $(readlink "$target")"
  done
)
```

客户端不跟随软链接时，按相同清单将每个完整技能目录复制到技能根目录，保留其内部的参考资料和用例。无需复制外层数字目录。

**4. 验证**

1. 核对本次输出的技能名和指向。数量按所选组合计算，客户端目录里的其他技能不计入。复制安装则逐项核对 `<技能名>/SKILL.md` 是否可读。
2. 在客户端刷新技能列表或新开会话，点名一个已装技能做一次实际任务。使用核心组合时可让 `harold-production-pack` 根据已有结论拟一份汇报结构。
3. 已装入口时，试问“把定稿排成公众号样式该用哪个技能”。入口应识别 `harold-ops-wechat`，并能说明当前是否可用。缺少扩展时不会自动安装或报告已排版。

## 不在本文范围

以下都不改变契约，因此不展开：

- **系统与 shell 差异**：Windows 用 `New-Item -ItemType SymbolicLink` 或直接复制目录，语义等价
- **客户端额外配置**：启用开关、白名单、云同步、权限
- **分发方式**：包管理器、版本锁定、插件市场

契约不满足时，换再多命令都没用；契约满足后，细节随意。

## 更新与卸载

**更新**：让仓库变新即可。

```bash
cd "$REPO" && git pull
```

已有链接随源文件更新。若清单有变化，按第 3 步补充需要的新技能。复制安装须单独更新副本。只想从全量改为核心时，先核对已安装的扩展及其来源，再决定保留哪些。

**卸载**：删掉你放进去的那些目录或链接，不动仓库本体。

## 排错：先定位违反哪条契约

| 现象 | 违反的条件 | 处理 |
|---|---|---|
| 客户端完全看不到技能 | `SKILL.md` 不在目录根部 | 确认是 `<技能名>/SKILL.md`，不是平铺文件 |
| 技能列出来但无法调用 | frontmatter 缺 `name` 或与目录名不一致 | 改 `SKILL.md` 的 `name`，不要改目录名 |
| 链接在，技能不生效 | 软链用了相对路径，或客户端不跟随链接 | 改为绝对路径，或改用复制 |
| 两个同名技能互相覆盖 | 同名目录被装了两份 | 保留一份，检查是否来自不同来源 |
| 更新后行为没变 | 复制安装未重放 | 重新复制，或改用链接 |
| 入口装了却从不触发 | 客户端按 `description` 匹配，没有强触发 | 直接点名分诊，见 [USAGE.md](USAGE.md) |

装完进入 [USAGE.md](USAGE.md)，看一轮任务怎么走。
