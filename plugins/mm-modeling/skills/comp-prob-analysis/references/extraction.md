# 题面提取流程（第 0 步 0.5）

目标：产出与 Modex 入口预处理同格式的 `user_data/<题面>_extracted.txt`（逐页、公式为 LaTeX）和 `user_data/<题面>_extracted_check.md`（数字核对清单），核对后冻结。后面的 `facts_audit.py` 靠这两个文件抓"抄错 / 虚构参数"，所以转写必须忠实、核对必须留痕。

## 0. 先判断要提取哪些文件

- 看 `user_data/_inventory.md`。**题面**（含赛题说明的 PDF / Word / 图片）必须提取；以 PDF 给出、且题目要用其中数字或公式的附件（参数表、说明文档）也要提取；纯数据表（csv / xlsx）不提取，由 `data_profile.py` 建档。
- 题面 PDF 必须在 `user_data/` 顶层（`facts_audit.py` 按"同目录、同主名"配对原 PDF）；在子目录里的，先复制一份到顶层。
- 一份 PDF 含多道题（A/B/C…）时整份转写，页码保持连续；选题在 Step 0 读题时处理。
- 只有 `PROBLEM_STATEMENT.md`（用户手输）时，本步跳过。

## 1. PDF 题面

### 1.1 渲染页面图与文本层

```bash
python _utils/prepare_problem.py render user_data/<题面>.pdf
```

产出 `_pages/<题面>/page-N.png`（150 dpi）和 `_tmp/ocr/<题面>/textlayer-N.txt`，并提示哪些页没有文本层。页面图和中间文件故意放在 `user_data/` 之外，免得被 `data_profile.py` 当成数据。小字或复杂公式看不清时，另存高清页：

```bash
python _utils/prepare_problem.py render user_data/<题面>.pdf --pages 3,5 --dpi 300
```

（产出 `page-N-300dpi.png`，不影响其他文件。）

### 1.2 逐页看图转写

- **页数 ≤ 6**：主会话自己转写。逐页用 Read 打开 `_pages/<题面>/page-N.png`，按下面的转写规则，用 Write 写成 `_tmp/ocr/<题面>/page-N.md`（一页一个文件）。
- **页数 > 6**：按每批 3–5 页，在**同一条消息里并行**派出多个子代理（Agent 工具），每个用下面的提示词模板（把 `<题面>`、`<a>`、`<b>` 换成实际值）。子代理有独立上下文，转写不受你对题目已有理解的影响，这正是"独立识别"的意义：**不要先读题再转写**。
- 全部页稿到齐后确认：`ls _tmp/ocr/<题面>/page-*.md | wc -l` 等于总页数。

**转写规则**（主会话与子代理相同）：

1. 逐字转写正文，保留段落、编号（问题一 / (1) / a)）和标点。
2. 公式一律写 LaTeX：行内 `$...$`，独立公式 `$$...$$`；上下标、希腊字母、分式不能丢（10 的 7 次方写成 `$10^{7}$`）。
3. 表格写成 Markdown 表格，保留表头、单位和空单元格；合并单元格在表下用一句话说明。
4. 图片或示意图写一行 `[图：图题或简述]`，图中可读的数字和标注照抄。
5. 看不清的字符写 `[?]`，整段看不清写 `[此处无法辨认]`，不要猜。
6. 数字、单位、小数点一字不改，不换算单位。
7. 页眉、页脚、页码可省略。
8. 页稿里不要写「## 第 N 页」标题（merge 时统一加）。

**子代理提示词模板**：

```text
你是题面转写员。把指定页面图逐页转写成 Markdown，用 Write 工具写入指定文件（UTF-8）。只转写，不解释、不总结、不纠错。

工作目录是赛题文件夹根目录。
输入：用 Read 打开 _pages/<题面>/page-<a>.png 至 page-<b>.png；
     可参考 _tmp/ocr/<题面>/textlayer-N.txt，仅用于辨认模糊字。与图片冲突时以图片为准，并在该处写 [文本层: 原文]。
规则：
1. 逐字转写正文，保留段落、编号（问题一 / (1) / a)）和标点。
2. 公式一律写 LaTeX：行内 $...$，独立公式 $$...$$；上下标、希腊字母、分式不能丢（10 的 7 次方写成 $10^{7}$）。
3. 表格写成 Markdown 表格，保留表头、单位和空单元格；合并单元格在表下用一句话说明。
4. 图片或示意图写一行 [图：图题或简述]，图中可读的数字和标注照抄。
5. 看不清的字符写 [?]，整段看不清写 [此处无法辨认]，不要猜。
6. 数字、单位、小数点一字不改，不换算单位。
7. 页眉、页脚、页码可省略。
输出：每页一个文件 _tmp/ocr/<题面>/page-N.md，文件里不要写页标题。不要用 Bash 写文件。
完成后只回复：转写了哪些页、每页有几个 [?]。
```

### 1.3 合并与数字核对

```bash
python _utils/prepare_problem.py merge <题面>
```

退出码 0 = 没有待核对项；2 = 有待核对项（常见情况）；1 = 出错（缺页稿等，按提示补）。产出 `user_data/<题面>_extracted.txt`（第一行 `（Vision OCR：Claude 逐页看图转写……）`，第 2–6 行摘要，之后每页以 `## 第 N 页` 开头）和 `user_data/<题面>_extracted_check.md`。

### 1.4 逐条核对

打开 `_extracted_check.md`，对每一条：用 Read 打开对应页面图（必要时另存 300 dpi 高清页）确认真实内容，再用 Edit 在该条的「结论：」后面写结论：

- 转写正确 → 写明原因，如"转写正确，文本层把上标读成了连写数字""页眉页脚数字，忽略""文本层乱码"。
- 转写有误 → 改 `_tmp/ocr/<题面>/page-N.md` 里的对应内容，重跑 `merge`（已写的结论会保留，修好的条目会消失），再继续核对。
- `[?]` → 看高清页能辨认就改页稿并重跑 merge；确实无法辨认就写"原页模糊，无法辨认，建模时作为待定参数处理"。
- 无文本层的页 → 对照页面图逐个抽查本页数字，写"已逐个核对 N 个数字，无误"之类的结论。

⛔ 不要直接编辑 `_extracted.txt`：所有修正都改页稿再 merge，保证转写稿与核对清单一致。

### 1.5 冻结

```bash
python _utils/prepare_problem.py freeze <题面>
```

退出码 0 = 已冻结；2 = 还有没写结论的条目（按列表补）。冻结后 `_extracted.txt` 不能再动（包括用编辑器打开后另存）；`pa_final_check.sh` 会核对 sha256。

## 2. Word 题面

```bash
python _utils/prepare_problem.py docx user_data/<题面>.docx
```

产出 `user_data/<题面>_extracted.md`（第一行注明"pandoc 转换"或"python-docx 兜底"）。以图片嵌入的公式与示意图在 `user_data/<题面>_media/` 里，用到时用 Read 打开图片核对。旧版 `.doc` 请用户另存为 `.docx`。Word 题面不需要 freeze（没有文本层可交叉比对），但建立 PROBLEM_FACTS.json 之后同样不要再改动它。

## 3. 图片题面（截图、扫描件）

用 Read 逐张打开，按同一套转写规则，用 Write 写成 `user_data/<题面>_extracted.txt`：

- 第一行：`（Vision OCR：Claude 看图转写，公式为 LaTeX，共 N 张图；源文件 user_data/…）`
- 第 2–6 行：摘要（"无 PDF 文本层可交叉比对"、`[?]` 数量、生成时间等）
- 每张图一节，标题独占一行写成 `## 第 N 页`（N 按图片顺序）

没有文本层可交叉比对，关键数字在 PROBLEM_FACTS.json 的 `_meta.verification_notes` 里注明"已对照原图逐个核对"。

## 4. 完成标志

`python _utils/prepare_problem.py status` 里题面 PDF 都显示"已冻结"、Word 都显示"已提取"。然后回到 SKILL.md 第 0 步的 0.6。
