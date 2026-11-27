#!/usr/bin/env bash
# 建模 Step 1：打印赛题分析里的覆盖度缺口、经典问题升级表、反向对照表（原 comp-modeling SKILL.md 内联块）。
# 用法（在赛题文件夹根目录）：bash _utils/mo_review_upgrades.sh
export PYTHONUTF8=1
[ -f PROBLEM_ANALYSIS.md ] || { echo "❌ 没有 PROBLEM_ANALYSIS.md：先运行赛题分析技能"; exit 1; }
echo "=== 审视赛题分析的升级结论 ==="
echo ""
echo "--- 标为⚠/❌的覆盖度缺口（需要在建模中审视是否补上）---"
# 只写 ⚠（U+26A0，不带 U+FE0F 变体符）：它同时匹配"⚠"和"⚠️"两种写法
grep -A 1 '⚠\|❌' PROBLEM_ANALYSIS.md | head -40
# 从含关键词的标题行打印到下一个同级或更高级标题；sed -n '/关键词/,/^##/p' 在正文先提到关键词时
# 会在"## 经典问题升级判定表"标题处就结束，表格一行都打不出来
print_section() {
  awk -v kw="$1" '
    !f && /^#+[ \t]/ && index($0, kw) { f=1; match($0, /^#+/); lv=RLENGTH; print; next }
    f && /^#+[ \t]/ { match($0, /^#+/); if (RLENGTH <= lv) exit }
    f' PROBLEM_ANALYSIS.md
}
echo ""
echo "--- 经典问题升级表（需要审视是否采用最终模型）---"
print_section '经典问题升级' | head -30
echo ""
echo "--- 反向对照的升级要求 ---"
print_section '反向对照' | head -30
# 什么都没打印出来（表格前没有 # 标题）时，用 Grep 搜关键词定位行号，再用 Read 读那一段
