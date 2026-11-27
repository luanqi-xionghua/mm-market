#!/usr/bin/env bash
# 从赛题文件夹的 CLAUDE.md 读出全部任务开关（CLAUDE.md 由 comp-prob-analysis 第 0 步生成）。
# 用法：bash _utils/mm_flags.sh            打印一行汇总
#       source _utils/mm_flags.sh          （在其他闸门脚本里）得到同名变量
# 标记格式必须逐字一致：MH_FAST_MODE=1 / MH_BIGDATA=1 / MH_FLOW_PER_PROBLEM=1 /
# 独占一行的「- template: comp_mcm」/ <!-- MH_PROBLEM_SCOPE=1,3 -->（逗号后无空格）/
# MH_PAGE_REF=25 / MH_MIN_FIGURES=8
_txt=$( [ -f CLAUDE.md ] && tr -d '\r' < CLAUDE.md )
_has() { printf '%s\n' "$_txt" | grep -q -- "$1"; }
FAST_MODE=0; _has 'MH_FAST_MODE=1' && FAST_MODE=1
BIGDATA=0;   _has 'MH_BIGDATA=1' && BIGDATA=1
FLOW=0;      _has 'MH_FLOW_PER_PROBLEM=1' && FLOW=1
MCM=0;       printf '%s\n' "$_txt" | grep -qxF -- '- template: comp_mcm' && MCM=1
SCOPE=$(printf '%s\n' "$_txt" | grep -oE '<!-- *MH_PROBLEM_SCOPE=[0-9,]+' | head -1 | sed 's/.*=//')
PAGE_REF=$(printf '%s\n' "$_txt" | grep -oE 'MH_PAGE_REF=[0-9]+' | head -1 | cut -d= -f2)
MIN_FIGURES=$(printf '%s\n' "$_txt" | grep -oE 'MH_MIN_FIGURES=[0-9]+' | head -1 | cut -d= -f2)
[ -z "$PAGE_REF" ] && { [ "$MCM" = 1 ] && PAGE_REF=25 || PAGE_REF=30; }
if [ "${BASH_SOURCE[0]}" = "$0" ]; then
  [ -f CLAUDE.md ] || echo "⚠ 当前目录没有 CLAUDE.md：先完成 comp-prob-analysis 第 0 步（以下均为默认值）"
  echo "FAST_MODE=$FAST_MODE BIGDATA=$BIGDATA MCM=$MCM FLOW=$FLOW SCOPE=${SCOPE:-全部} PAGE_REF=$PAGE_REF MIN_FIGURES=${MIN_FIGURES:-未指定}"
fi
