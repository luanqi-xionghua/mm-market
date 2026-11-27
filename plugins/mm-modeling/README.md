# mm-modeling：数学建模竞赛「赛题分析 → 建模」

移植自 Modex 3.0.2 的两个技能，适配 Windows 上的 Claude Code（Git Bash + 本机 Python）。

## 安装

一步安装（Claude Code 2.1.275+）：

```bash
/plugin install mm-modeling --marketplace luanqi-xionghua/mm-market
```

或分两步：

```bash
/plugin marketplace add luanqi-xionghua/mm-market
/plugin install mm-modeling@mm-market
```

| 技能 | 调用 | 产出 |
|---|---|---|
| 赛题分析 | `/mm-modeling:comp-prob-analysis [题号] [--fast] [--scope 1,3] [--mcm] [--bigdata] [--flow] [--pages N] [--min-figs N] [--lang en]` | `PROBLEM_ANALYSIS.md`、`CAPABILITY_CHECKLIST.json`、`DATA_PROFILE.json`、`DATA_FACTS.json`（参数多时还有 `PROBLEM_FACTS.json`） |
| 建模 | `/mm-modeling:comp-modeling [补充要求]` | `MODELING_REPORT.md`（多问有跨问约束时还有 `CROSS_PROBLEM_LEDGER.json`） |

## 使用

1. 每道赛题建一个文件夹，题面（PDF / Word / 图片）和附件放进 `user_data/`，题面 PDF 放在 `user_data/` 顶层。
2. 在 Claude Code 里以这个文件夹开会话，运行赛题分析。第一次会生成 `CLAUDE.md`（任务配置）、把 `shared/` 复制到 `_utils/`，并逐页看图转写题面、与 PDF 文本层比对数字后冻结。
3. 自己过目 `PROBLEM_ANALYSIS.md` 和最终回复里列出的待核对条目，然后 `/clear` 或新开会话运行建模。

## 环境要求

- Git for Windows（Bash 工具依赖它）、Python ≥ 3.9，并安装 PyMuPDF、python-docx、pandas、openpyxl；Word 题面建议装 pandoc。
- 在 `~/.claude/settings.json` 的 `env` 里加 `"PYTHONUTF8": "1"`，否则临时脚本打印中文或 emoji 会因 GBK 编码报错（`_utils` 里的脚本自带处理，不受影响）。

## 目录

- `skills/comp-prob-analysis/`、`skills/comp-modeling/`：技能正文与按需读取的 `references/`。
- `shared/`：共享脚本与规则文档，运行时复制到赛题文件夹的 `_utils/`（`methods_table.md` 另复制到 `_references/`）。其中 `prepare_problem.py`（题面提取）、`mm_flags.sh`（读配置）、`pa_final_check.sh`、`mo_final_check.sh`、`mo_review_upgrades.sh`（原技能内联闸门）为本次移植新增。
- 升级插件时同步提升 `.claude-plugin/plugin.json` 的 `version` 和 `shared/VERSION`，旧赛题文件夹的 `_utils/` 会在下次运行时自动刷新。
