#!/usr/bin/env bash
# 建模报告自检：原 comp-modeling SKILL.md 两段内联闸门（文件大小 + 输出前自检）合并成脚本。
# 两处 grep 改用 [\] 写法匹配 LaTeX 的 \min/\max/\le/\ge（原写法经 Bash 工具传递时反斜杠会被吞）。
# 用法（在赛题文件夹根目录）：bash _utils/mo_final_check.sh
# 退出码：0 = 没有 ❌；1 = 有 ❌（必须补充后再结束本步骤）。⚠ 项建议补充但不强制。
export PYTHONUTF8=1
HERE=$(cd "$(dirname "$0")" && pwd)
FAIL=0
bad() { echo "❌ $*"; FAIL=1; }
echo "=== 建模报告自检 ==="
[ -f MODELING_REPORT.md ] && SZ=$(wc -c < MODELING_REPORT.md) || SZ=0
if [ "$SZ" -ge 1500 ]; then echo "✅ MODELING_REPORT.md ($SZ bytes)"; else bad "MODELING_REPORT.md 缺失或过小 ($SZ bytes) — 立即用 Write 工具产出"; fi
[ -f MODELING_REPORT.md ] || { bad "MODELING_REPORT.md 不存在！"; exit 1; }

# 1. 子问题覆盖度（统一口径：只数标题行声明的子问题，中文/阿拉伯/英文编号都支持，
#    避免历史 bug：PROB_COUNT 用全文松匹配虚高、MODEL_SECTIONS 用标题匹配，两个口径比大小恒误报）
PROB_COUNT=$(bash "$HERE/count_subproblems.sh" PROBLEM_ANALYSIS.md 2>/dev/null)
MODEL_SECTIONS=$(bash "$HERE/count_subproblems.sh" MODELING_REPORT.md 2>/dev/null)
echo "赛题子问题数: ${PROB_COUNT:-?}, 建模报告覆盖: ${MODEL_SECTIONS:-?}"
SCOPE=$(grep -oE '<!-- *MH_PROBLEM_SCOPE=[0-9,]+' CLAUDE.md 2>/dev/null | head -1 | sed 's/.*=//')
if [ -n "$SCOPE" ]; then
  # 用户只做其中几问（原题编号）：按范围内的编号逐个核对，范围外的问不建模，不比个数
  MODEL_IDS=" $(bash "$HERE/count_subproblems.sh" --ids MODELING_REPORT.md 2>/dev/null) "
  for n in ${SCOPE//,/ }; do
    case "$MODEL_IDS" in *" $n "*) ;; *) bad "范围内的问题$n 没有建模小节！" ;; esac
  done
else
case "$PROB_COUNT:$MODEL_SECTIONS" in   # 计数脚本缺失/出错时输出为空，不能当成"已覆盖"
  *[!0-9:]*|:*|*:) bad "子问题计数没跑成（_utils/count_subproblems.sh 缺失或出错）：覆盖情况未核对" ;;
  *) [ "$MODEL_SECTIONS" -lt "$PROB_COUNT" ] && bad "有子问题未建模！" ;;
esac
fi

# 2. 每个子问题是否有目标函数或模型公式
#    ⛔ 计数写法：grep -c 零匹配时自己会输出 0 并返回 1，再接 `|| echo 0` 会得到两行 "0"，
#       后面的数值比较直接报错，唯一该报警的情况反而不报。用 ${VAR:-0} 兜底。
#    只认 LaTeX 的 \min/\max，裸 min/max 会被 minutes 之类的词撑成恒不为零。
OBJ_COUNT=$(grep -cE '目标函数|[\]min|[\]max|最小化|最大化|objective|模型公式|数学模型' MODELING_REPORT.md 2>/dev/null); OBJ_COUNT=${OBJ_COUNT:-0}
echo "目标函数/模型公式出现次数: $OBJ_COUNT"
[ "$OBJ_COUNT" -eq 0 ] && bad "未找到任何目标函数或模型公式！"

# 3. 约束条件（优化类必须有）
CONSTRAINT_COUNT=$(grep -cE '约束|s\.t\.|subject to|限制条件|≤|≥|[\]le|[\]ge' MODELING_REPORT.md 2>/dev/null); CONSTRAINT_COUNT=${CONSTRAINT_COUNT:-0}
echo "约束条件出现次数: $CONSTRAINT_COUNT"

# 4. 符号说明表是否存在
grep -q '符号.*说明\|符号.*含义\|Symbol.*Description' MODELING_REPORT.md && echo "✅ 符号说明表存在" || bad "缺少符号说明表"

# 5. 灵敏度分析方案是否存在
grep -qi '灵敏度\|sensitivity\|鲁棒性\|robustness\|稳健性' MODELING_REPORT.md && echo "✅ 灵敏度/鲁棒性分析方案存在" || echo "⚠ 缺少灵敏度分析方案（评审加分项）"

# 6. 图表预规划是否带入
grep -qi '图表预规划\|fig_\|TABLE_\|DrawIO' MODELING_REPORT.md && echo "✅ 图表预规划已带入" || bad "缺少图表预规划（须从 PROBLEM_ANALYSIS.md 带入）"

# 7. 编程实现要点是否存在
grep -qi '编程\|实现要点\|Python\|算法步骤\|伪代码' MODELING_REPORT.md && echo "✅ 编程实现要点存在" || echo "⚠ 缺少编程实现要点（后续编程需要）"

# 8. 问题递进性检查（最关键）
echo ""
echo "=== 问题递进性检查 ==="
echo "⛔ 人工审查：后一问相对前一问新增了什么（变量/资源/约束/机制），模型里是否真的体现？"
echo "   若后一问结果和前一问几乎相同：先核两问目标是否同口径、可行域是否包含关系。"
echo "   结果相同可以是正确结论（新增资源没被用上时要解释原因），"
echo "   不要为了制造差异去改假设、加约束或调参数。"

# 9. 假设参数化检查
PARAM_COUNT=$(grep -c '参数化:\|ALLOW_\|ENABLE_\|USE_\|开关变量' MODELING_REPORT.md 2>/dev/null); PARAM_COUNT=${PARAM_COUNT:-0}
echo "假设参数化标记数: $PARAM_COUNT"
[ "$PARAM_COUNT" -eq 0 ] && echo "⚠ 未找到假设参数化标记——关键假设应该在代码中做成可切换参数"

echo ""
if [ "$FAIL" = 1 ]; then echo "⛔ 自检有 ❌ 项 — 补充后重跑本脚本，再结束本步骤"; exit 1; fi
echo "✅ 自检无 ❌ 项（⚠ 项建议补充）"
