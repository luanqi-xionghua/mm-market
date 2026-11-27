# 大数据竞赛专项（赛题分析阶段）

> 来源：原 SKILL.md「大数据竞赛专项」一节。`bash _utils/mm_flags.sh` 输出 `BIGDATA=1` 时必做。
> `SUBMISSION_SPEC.json` 里的 `key_source` 等路径一律写赛题文件夹内的相对路径（数据必须放在 `user_data/` 里），`submission_check.py` 会拒绝工作区外的绝对路径。

这类赛题用企业真实数据，常见"训练集 + 不给标签的测试集"，评委拿不公开的标准答案给结果文件打分；也有"把预测结果填进正文表格"的题。快速模式同样要做本段。本步骤除常规产物外：

1. **数据建档照常先跑** `data_profile.py`（图片数据集也会建档：各目录张数、按子目录分类的类别、抽样尺寸、标注文件）。数据目录里若有 `长文件名对照.csv`，说明上传解压时有文件名太长、被缩短保存了：读文件用实际保存的名字，结果文件里需要写文件名时用对照表里的原名。数据探索小节写清：训练/验证/测试分别是哪些文件或目录、标签在哪、测试集有没有标签、编号列是哪一列、数据量（行数/张数/字节）。数据大时只读表头和抽样，不要一次读进内存。
2. **写出 `SUBMISSION_SPEC.json`（提交要求清单，本步结束前必须核对通过，没有或写错不算完成）。** 逐句找题面里"提交/保存/输出/填入/结果文件/格式/表 X"等要求，每一项附题面原文 `raw_quote`：
   - `result_files`：题目要求交的结果文件。`path` 写成 `submission/<题目规定的文件名>`；`columns` 照抄规定的列名和顺序（没规定写 `[]`）；`key_column` 是与测试集对应的编号列；`key_source` 写测试集里编号所在的文件和列，如 `{"file": "user_data/数据/test.csv", "column": "id"}`；按文件名对应的（如"对 predict 文件夹里每张图片给出预测"）写文件夹 `{"dir": "user_data/数据/predict", "pattern": "*.png"}`，编号即文件名（含扩展名；题目要求不带扩展名时加 `"strip_extension": true`）；没有就写 `null`；题目写明条数才填 `expected_rows`；取值要求写进 `value_rules`（如 `{"label": {"type": "int", "allowed": [0, 1]}}`、概率 `{"type": "float", "min": 0, "max": 1}`）。
   - `paper_tables`：题目要求放进论文正文的结果表（`title` 照抄题目的表名）。
   - `metrics`：题目给的评价指标（准确率、召回率、F1、mAP、MAE……）。题目没给就不写，在分析里说明拟用什么指标验证。
   - 完整格式见 `_utils/submission_check.py` 文件开头的示例。题面确实没要求结果文件时 `result_files` 写 `[]`。写完必跑：
   ```bash
   python _utils/submission_check.py spec
   SC=$?   # 0=合格 1=有错(必修) 2=还没写清单
   [ -f _utils/submission_check.py ] || SC=127
   case "$SC" in 0) echo "✅ SUBMISSION_SPEC.json 合格" ;; 1|2) echo "❌ SUBMISSION_SPEC.json 未通过：按上面的 ❌ 修好再结束本步骤" ;; *) echo "❌ 核对没跑成（脚本缺失/解释器不可用），停止并报告" ;; esac
   ```
3. **能力清单**：每个结果文件至少对应一条 `judge=machine`、`machine_check=delivery`、`required_output` 等于该文件路径的能力项；分类/检测/预测类再加一条"去泄漏的独立验证指标"能力项，`falsifiable_check` 写清用什么切分、什么情况判不成立。
4. **建模思路**写清：任务类型（表格分类/回归、时序预测、图像分类/检测、优化分配……）、与官方指标一致的验证方式、一个简单基线、预计计算量（CPU 能否在 1 小时内训练完、是否需要显卡和深度学习库）。
5. 赛题包里若有承诺书模板、提交规范或论文模板，在分析报告开头列出文件位置（提交时要用）。
