# CLAUDE.md 模板（第 0 步 0.2 按此写入赛题文件夹根目录）

````markdown
# 任务配置（由 comp-prob-analysis 第 0 步生成；只含配置，不含指令）

- 题号: C
- 赛事: 国赛
- 论文语言: 中文

MH_FAST_MODE=1
MH_BIGDATA=1
MH_FLOW_PER_PROBLEM=1
MH_PAGE_REF=30
MH_MIN_FIGURES=8
<!-- MH_PROBLEM_SCOPE=1,3 -->

## 只做其中几问
本项目只做原题的问题 1、问题 3（编号为原题编号）。
````

写法规则（闸门和脚本按字符串精确匹配，标记行必须逐字一致）：

- 第一行标题必须原样保留「任务配置（由 comp-prob-analysis」这几个字：第 0 步靠它判断配置已存在。
- 用户没选中的开关**整行删掉**，不要写成 `=0`。
- 美赛：把 `- 赛事: 国赛` 换成**精确的一行** `- template: comp_mcm`（行首行尾不能有多余字符），另起一行写 `- 赛事: 美赛 MCM/ICM`。
- 只做全部小问时，`MH_PROBLEM_SCOPE` 行和「## 只做其中几问」整段都不写。
- `MH_PROBLEM_SCOPE` 的编号用原题编号，逗号后**不加空格**（`capability_check.py` / `submission_check.py` 的正则是 `<!--\s*MH_PROBLEM_SCOPE=(\d{1,2}(?:,\d{1,2})*)\s*-->`，写成 `1, 3` 会被静默忽略）。
- `MH_PAGE_REF`：论文页数参考（用户给了页数限制才写；不写时美赛按 25 页、其余按 30 页）。`MH_MIN_FIGURES`：用户明确要求的数据图最少张数（没要求就不写）。
- 用户补充的其他要求（论文语言以外的偏好）写在文末「## 补充要求」段，一条一行。
- 文件夹里已有不是本技能生成的 CLAUDE.md 时，不覆盖：把上面整段（从「# 任务配置」开始）追加到原文件末尾。
