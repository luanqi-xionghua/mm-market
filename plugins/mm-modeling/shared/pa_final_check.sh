#!/usr/bin/env bash
# 赛题分析「完成铁律」产出验证：原 comp-prob-analysis SKILL.md 的内联闸门抽成脚本，
# 逻辑逐行照搬（只换了图数预算的配置来源和提示语，另加转写稿冻结检查）。
# 以文件形式运行，不经过 Bash 工具的命令字符串，正则里的反斜杠不会被吞。
# 用法（在赛题文件夹根目录）：
#   bash _utils/pa_final_check.sh                  完整验证；退出码 0 = 通过，1 = 未通过
#   bash _utils/pa_final_check.sh --manifest-only  只打印 FIGURE_MANIFEST 各类图数与前缀检查
export PYTHONUTF8=1
HERE=$(cd "$(dirname "$0")" && pwd)
source "$HERE/mm_flags.sh"

if [ "$1" = "--manifest-only" ]; then
START=$(grep -n '<!-- BEGIN FIGURE_MANIFEST -->' PROBLEM_ANALYSIS.md | head -1 | cut -d: -f1)
END=$(grep -n '<!-- END FIGURE_MANIFEST -->' PROBLEM_ANALYSIS.md | head -1 | cut -d: -f1)
if [ -z "$START" ] || [ -z "$END" ]; then
  echo "❌ FIGURE_MANIFEST 区块缺失, 必须补"
else
  MANIFEST=$(sed -n "${START},${END}p" PROBLEM_ANALYSIS.md)
  # (原 ALL_FIGS 变量已移除：改用与完成铁律块一致的 DATA= 标记法后不再需要 fig_ 总数做减法)
  N_DRAWIO=$(echo "$MANIFEST" | grep -cE '^[[:space:]]*-[[:space:]]+fig_(roadmap|flow_|pipeline|index_|gantt|network|framework|model_decision)')
  N_GPTIMG=$(echo "$MANIFEST" | grep -cE '^[[:space:]]*-[[:space:]]+fig_scene')
  N_TIKZ=$(echo "$MANIFEST" | grep -cE '^[[:space:]]*-[[:space:]]+tikz_')
  # ⛔ 数据图计数口径必须与「完成铁律」块(本文件开头 PASS 块)完全一致：优先取 DATA=N 标记，
  #    取不到再数 "**数据图**" 章节内的 - fig_ 行。之前这里用 ALL_FIGS-N_DRAWIO-N_GPTIMG 的减法
  #    白名单口径，DrawIO 图若命名不在白名单(如 fig_solve_q1)会被误算进数据图 → 与完成铁律块
  #    给出不同张数 → AI 反复回查。统一到标记法后两处口径一致，消除矛盾。
  N_DATA=$(echo "$MANIFEST" | grep -oE 'DATA=[0-9]+' | head -1 | grep -oE '[0-9]+')
  if [ -z "$N_DATA" ]; then
    N_DATA=$(echo "$MANIFEST" | awk '/^\*\*数据图/{f=1;next} /^\*\*/{f=0} f&&/^[[:space:]]*-[[:space:]]+fig_/{c++} END{print c+0}')
  fi
  N_DATA=${N_DATA:-0}
  TOTAL_LINE=$(echo "$MANIFEST" | grep -E '总数:|ALL=')
  echo "✅ FIGURE_MANIFEST: data=$N_DATA, drawio=$N_DRAWIO, tikz=$N_TIKZ, gptimg=$N_GPTIMG（data 口径同完成铁律块）"
  echo "  $TOTAL_LINE"
  # ⛔ 前缀合规校验：抓 BEGIN..END 之间的列表项，凡不以 fig_/tikz_ 开头的报警
  BAD=$(echo "$MANIFEST" | grep -E '^[[:space:]]*-[[:space:]]+' | grep -vE '^[[:space:]]*-[[:space:]]+(fig_|tikz_)' | sed -E 's/^[[:space:]]*-[[:space:]]*//')
  if [ -n "$BAD" ]; then
    echo "❌ 以下图名缺少 fig_/tikz_ 前缀，计数和后续对照都会漏掉它，必须改名（如 image2 → fig_q1_xxx）："
    echo "$BAD" | sed 's/^/    · /'
  else
    echo "✅ 所有图名前缀合规（fig_/tikz_）"
  fi
fi
exit 0
fi

PASS=true

# 1. 文件大小
[ -f PROBLEM_ANALYSIS.md ] && SZ=$(wc -c < PROBLEM_ANALYSIS.md) || SZ=0
if [ "$SZ" -ge 1500 ]; then
    echo "✅ PROBLEM_ANALYSIS.md ($SZ bytes)"
else
    echo "❌ PROBLEM_ANALYSIS.md 缺失或过小 ($SZ bytes) — 必须补全后重新跑验证, 不要结束本步骤"
    PASS=false
fi

# 2. ⛔ FIGURE_MANIFEST 区块必须存在（图表规划的机器可读清单，建模阶段会带入）
if grep -q '<!-- BEGIN FIGURE_MANIFEST -->' PROBLEM_ANALYSIS.md 2>/dev/null \
    && grep -q '<!-- END FIGURE_MANIFEST -->' PROBLEM_ANALYSIS.md 2>/dev/null; then
    # 数下规划了几张图
    START=$(grep -n '<!-- BEGIN FIGURE_MANIFEST -->' PROBLEM_ANALYSIS.md | head -1 | cut -d: -f1)
    END=$(grep -n '<!-- END FIGURE_MANIFEST -->' PROBLEM_ANALYSIS.md | head -1 | cut -d: -f1)
    MANIFEST_CONTENT=$(sed -n "${START},${END}p" PROBLEM_ANALYSIS.md)
    # 总图数（数据图 + DrawIO 流程图 + TikZ + GPT Image 合计）— 仅供参考
    TOTAL_COUNT=$(echo "$MANIFEST_CONTENT" | grep -cE '^[[:space:]]*-[[:space:]]+(fig_[a-zA-Z0-9_]+|tikz_[a-zA-Z0-9_]+)')
    # ⛔ 前缀合规硬校验：没前缀的图名（image2/图2/chart1）会被计数和后续对照漏掉 → 硬阻塞
    BAD_NAMES=$(echo "$MANIFEST_CONTENT" | grep -E '^[[:space:]]*-[[:space:]]+' | grep -vE '^[[:space:]]*-[[:space:]]+(fig_|tikz_)' | sed -E 's/^[[:space:]]*-[[:space:]]*//')
    if [ -n "$BAD_NAMES" ]; then
        echo "❌ FIGURE_MANIFEST 有图名缺少 fig_/tikz_ 前缀，计数和后续对照都会漏掉它，必须改名（如 image2 → fig_q1_xxx）："
        echo "$BAD_NAMES" | sed 's/^/    · /'
        PASS=false
    fi
    # ⛔ 图型描述硬校验（治"只写图名的光秃清单"）：
    #   只写 `- fig_q1_xxx` 不写图型 → 之后作图时没有任何图型信息，只能临场猜，
    #   画出来就是一堆单 panel 折线/柱状（实测差距最大的根因）。每行必须写明画什么图。
    #   兼容两种写法：① 表格行（| 图名 | 图型 | ... |，>=3 个竖线）② 列表行（- fig_x — 图型 — 说明）
    # ⛔ 判据必须按【全文】而非只看 manifest 区块：把详细规划写在正文「数据图表清单」一节、
    #    manifest 区块只留图名做机器对账，是完全合规的写法（信息没丢，只是分两处写）。
    #    只扫 manifest 会把这种写法误判成「没规划」而硬阻塞 —— 故用两遍扫描：
    #    第 1 遍全文收集「哪些图名在任何地方写过图型」，第 2 遍只对全文都没写过的报错。
    BARE_FIGS=$(awk '
        NR == FNR {
            if (match($0, /fig_[A-Za-z0-9_]+/)) {
                nm = substr($0, RSTART, RLENGTH)
                line = $0
                npipe = gsub(/\|/, "|", line)              # 表格行（>=3 竖线）视为带图型列
                rest = $0
                sub(/fig_[A-Za-z0-9_]+/, "", rest)         # 去掉图名
                gsub(/[[:space:]`*_—–\-:：,，.。()（）\[\]]/, "", rest)
                if (npipe >= 3 || length(rest) >= 6) has[nm] = 1
            }
            next
        }
        /<!-- BEGIN FIGURE_MANIFEST -->/ { inblk = 1; next }
        /<!-- END FIGURE_MANIFEST -->/   { inblk = 0; next }
        inblk && /^[[:space:]]*[-*][[:space:]]+[`*]*fig_/ {
            if (match($0, /fig_[A-Za-z0-9_]+/)) {
                nm = substr($0, RSTART, RLENGTH)
                if (!(nm in has)) print $0
            }
        }
    ' PROBLEM_ANALYSIS.md PROBLEM_ANALYSIS.md)
    if [ -n "$BARE_FIGS" ]; then
        echo "❌ 有图在【全文任何地方】都没写图型 — 之后作图时拿不到图型信息只能临场猜，"
        echo "   容易画成一堆单 panel 折线柱状。补法二选一（信息写在哪都行，不必挤进 manifest）："
        echo "     a) 在正文「数据图表清单」一节写全：图名 — 图型 (配方号) — 讲什么 — 章节"
        echo "     b) 或直接在 manifest 行内写全，例如："
        echo "        - fig_q1_snapshots — 多时刻位置快照 [4-panel] — 数据源: problem_1_results.json — 展示形态演化"
        echo "   以下图名全文都缺图型描述："
        echo "$BARE_FIGS" | sed 's/^/    · /'
        echo "   💡 建议顺带写上配方号（如 (advanced #1)），之后作图可用 get_recipe.py 直接取代码模板；"
        echo "      多 panel 的图标上 [2-panel]/[4-panel]（实测多 panel 是图表质量最大的加分项）。"
        PASS=false
    fi
    # 图数不证明机理论证完整；只检查用户主动指定的数据图最低数。
    DATA_COUNT=$(echo "$MANIFEST_CONTENT" | grep -oE 'DATA=[0-9]+' | head -1 | grep -oE '[0-9]+')
    if [ -z "$DATA_COUNT" ]; then
        DATA_COUNT=$(echo "$MANIFEST_CONTENT" | awk '
            /^\*\*数据图/ { f=1; next }
            /^\*\*/       { f=0 }
            f && /^[[:space:]]*-[[:space:]]+fig_/ { c++ }
            END { print c+0 }
        ')
    fi
    DATA_COUNT=${DATA_COUNT:-0}
    # 页数参考 PAGE_REF 与 MIN_FIGURES 来自 CLAUDE.md（上面 source 的 mm_flags.sh 已读入）
    if [ -n "$MIN_FIGURES" ] && [ "$MIN_FIGURES" -gt 0 ] 2>/dev/null && [ "$DATA_COUNT" -lt "$MIN_FIGURES" ]; then
        echo "❌ 数据图 $DATA_COUNT 张 < 用户明确要求 MIN_FIGURES=$MIN_FIGURES；按证据需要调整规划，不能编造数据凑数"
        PASS=false
    else
        echo "数据图 $DATA_COUNT 张（总图 $TOTAL_COUNT）；数量不作为推导完整性结论"
    fi
    # 图数预算（防范围膨胀）：清单里每张图都要花时间画、占正文。预算 = 页数参考 × 0.4（四舍五入），
    # 页数参考取 CLAUDE.md 的 MH_PAGE_REF（没写时美赛按 25 页、其余按 30 页）；用户指定的 MIN_FIGURES 更大时以它为准。超了只提醒，不阻塞。
    PAGE_REF=${PAGE_REF:-30}
    case "$PAGE_REF" in ''|*[!0-9]*) PAGE_REF=30 ;; esac
    FIG_BUDGET=$(( (PAGE_REF * 4 + 5) / 10 ))
    if [ -n "$MIN_FIGURES" ] && [ "$MIN_FIGURES" -gt "$FIG_BUDGET" ] 2>/dev/null; then FIG_BUDGET=$MIN_FIGURES; fi
    if [ "$DATA_COUNT" -gt "$FIG_BUDGET" ] 2>/dev/null; then
        echo "⚠ 数据图 $DATA_COUNT 张超过预算 $FIG_BUDGET 张（页数参考 $PAGE_REF 页 × 0.4）：每张都要花时间画、占正文篇幅。"
        echo "   先合并：同一组结果换图型重画的只留一张，同类对比并成多面板；每问数据图一般不超过 4 张；"
        echo "   只作交叉验证/备选的方法、optional 能力项不配专属图。确需超出，在「图表预规划」里逐张写明理由。"
    fi
else
    echo "❌ PROBLEM_ANALYSIS.md 缺少 FIGURE_MANIFEST 区块 — 必须按本 SKILL 「图表预规划」一节追加完整的 <!-- BEGIN/END FIGURE_MANIFEST --> 区块"
    PASS=false
fi

# 3. 题面转写稿冻结后未被改动（_extracted_check.md 末尾的 FROZEN 标记记录了 sha256）
for chk in user_data/*_extracted_check.md; do
    [ -f "$chk" ] || continue
    want=$(grep -oE 'FROZEN sha256=[0-9a-f]{64}' "$chk" | tail -1 | cut -d= -f2)
    ext="${chk%_check.md}.txt"
    [ -f "$ext" ] || ext="${chk%_check.md}.md"
    if [ -z "$want" ]; then
        echo "❌ $chk 还没冻结：逐条写完结论后运行 python _utils/prepare_problem.py freeze <题面名>"
        PASS=false
    elif [ -f "$ext" ] && [ "$(sha256sum "$ext" | cut -d' ' -f1)" != "$want" ]; then
        echo "❌ $ext 在冻结后被改动（sha256 不一致）：恢复原文件，或 merge --force 后重新核对并 freeze"
        PASS=false
    else
        echo "✅ $(basename "$ext") 已冻结且未改动"
    fi
done

# 通过时退出码为 0、未通过为 1
if [ "$PASS" != true ]; then echo "⛔ 验证未通过 — 必须修复后重新跑验证, 不要结束本步骤"; exit 1; fi
