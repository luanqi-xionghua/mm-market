# -*- coding: utf-8 -*-
"""题面提取：取代 Modex workflow_engine 在 AI 介入前做的逐页视觉识别（Vision OCR）。

在赛题文件夹根目录运行：
  python _utils/prepare_problem.py inventory
      盘点 user_data/ → user_data/_inventory.md
  python _utils/prepare_problem.py render user_data/<题面>.pdf [--dpi 150] [--pages 2,5]
      页面图 → _pages/<题面>/page-N.png；PDF 文本层 → _tmp/ocr/<题面>/textlayer-N.txt
      加 --pages 时只把这几页按 --dpi 另存为 page-N-<dpi>dpi.png（看小字用），不动其他文件
  （逐页看图转写 → _tmp/ocr/<题面>/page-N.md，规则见技能 references/extraction.md）
  python _utils/prepare_problem.py merge <题面> [--force]
      合并逐页转写稿 → user_data/<题面>_extracted.txt；与 PDF 文本层逐页比对数字
      → user_data/<题面>_extracted_check.md（重跑时保留已写的结论）
  python _utils/prepare_problem.py freeze <题面>
      核对清单每条都写了结论 → 清单末尾写 FROZEN 标记（记录 _extracted.txt 的 sha256）
  python _utils/prepare_problem.py docx user_data/<题面>.docx
      Word 题面 → user_data/<题面>_extracted.md（pandoc；没有 pandoc 时用 python-docx 兜底）
  python _utils/prepare_problem.py status
      列出 user_data/ 顶层每个 PDF / Word 的提取进度

退出码：0 = 成功（merge：没有待核对项）；2 = merge 有待核对项 / freeze 时还有条目没写结论；1 = 出错。

格式约定（facts_audit.py 依赖，勿改）：转写稿与 PDF 同目录、主名为 <PDF 主名>_extracted；
每页以独占一行的 "## 第 N 页" 开头，第一个分页标题之前的说明不算原文；UTF-8 无 BOM、LF 换行。
页面图与中间文件放在 user_data/ 之外，避免被 data_profile.py 当成数据。
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

USER_DATA = Path("user_data")
PAGES_DIR = Path("_pages")
OCR_DIR = Path("_tmp") / "ocr"
FROZEN_RE = re.compile(r"<!--\s*FROZEN sha256=([0-9a-f]{64})[^>]*-->")
PAGE_HEADER_RE = re.compile(r"(?m)^## 第 \d+ 页\s*$")
ITEM_RE = re.compile(r"^- \[(P\d+-\d+)\] (.+)$")
CONCLUSION_RE = re.compile(r"^\s+结论：(.*)$")
NO_TEXT_LAYER_CHARS = 20

try:  # 与 facts_audit.py 用同一个数字口径
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from facts_audit import NUM_RE  # noqa: E402
except Exception:  # facts_audit 不在同目录时的兜底（与其 L73 相同）
    NUM_RE = re.compile(r'(?<![A-Za-z0-9_.])(?<![A-Za-z_][-−])([-+−]?(?:\d+\.\d+|\d+)(?:[eE][-+]?\d+)?)(?![.\d]|[eE][-+]?\d)')

FULLWIDTH = str.maketrans("０１２３４５６７８９．－＋", "0123456789.-+")
THOUSANDS_RE = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
SUP_RE = re.compile(r"(\d+(?:\.\d+)?)\s*\^\s*\{?\s*([-−]?\d+)\s*\}?")
SUB_RE = re.compile(r"_\s*\{[^{}]*\}|_\s*[A-Za-z0-9]")


def _now() -> str:
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def _die(msg: str, code: int = 1) -> int:
    print(f"⛔ {msg}")
    return code


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _canon(tok: str) -> str:
    t = tok.replace("−", "-").lstrip("+")
    if "e" in t.lower():
        return t.lower()
    if "." in t:
        t = t.rstrip("0").rstrip(".")
    neg = t.startswith("-")
    core = re.sub(r"^0+(?=\d)", "", t[1:] if neg else t) or "0"
    return ("-" if neg and core != "0" else "") + core


def _norm(text: str) -> str:
    return THOUSANDS_RE.sub("", text.translate(FULLWIDTH))


def _numbers(text: str) -> Counter:
    return Counter(_canon(x) for x in NUM_RE.findall(_norm(text)))


def _transcript_numbers(text: str):
    """转写稿的数字；下标（多为编号）不参与比对；记下 a^b 供识别"文本层把上标读成连写"。"""
    t = SUB_RE.sub(" ", _norm(text))
    sups = []
    for m in SUP_RE.finditer(t):
        base, exp = _canon(m.group(1)), _canon(m.group(2))
        sups.append((base, exp, _canon(m.group(1) + m.group(2).replace("−", "").replace("-", "")), m.group(0)))
    return Counter(_canon(x) for x in NUM_RE.findall(t)), sups


# ---------------------------------------------------------------- inventory
def cmd_inventory() -> int:
    if not USER_DATA.is_dir():
        return _die("当前目录没有 user_data/：请在赛题文件夹根目录运行，并把题面和附件放进 user_data/")
    rows = []
    skip_names = {"_inventory.md"}
    for p in sorted(USER_DATA.rglob("*")):
        rel = p.relative_to(USER_DATA)
        if not p.is_file() or p.name in skip_names:
            continue
        if any(part.startswith(".") or part.endswith("_media") for part in rel.parts[:-1]):
            continue
        stem = p.stem
        if stem.endswith("_extracted") or stem.endswith("_extracted_check"):
            continue
        size_kb = p.stat().st_size / 1024
        suf = p.suffix.lower()
        note = ""
        if suf == ".pdf":
            try:
                import fitz
                with fitz.open(str(p)) as doc:
                    n = doc.page_count
                    no_text = [i + 1 for i, pg in enumerate(doc)
                               if len((pg.get_text() or "").strip()) < NO_TEXT_LAYER_CHARS]
                note = f"PDF，{n} 页" + (f"；无文本层的页：{'、'.join(map(str, no_text))}" if no_text else "；每页都有文本层")
            except Exception as e:  # noqa: BLE001
                note = f"PDF（读取失败：{e}）"
        elif suf == ".docx":
            try:
                import docx
                d = docx.Document(str(p))
                note = f"Word，{len(d.paragraphs)} 段，{len(d.tables)} 个表格，{len(d.inline_shapes)} 张嵌入图"
            except Exception as e:  # noqa: BLE001
                note = f"Word（读取失败：{e}）"
        elif suf == ".doc":
            note = "旧版 Word（.doc）：请另存为 .docx 后再提取"
        elif suf in (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff"):
            note = "图片"
        elif suf in (".csv", ".xlsx", ".xls", ".xlsm"):
            note = "表格数据（由 data_profile.py 建档）"
        elif p.name == "PROBLEM_STATEMENT.md":
            note = "用户手输的题面与补充说明"
        rows.append(f"| {rel.as_posix()} | {size_kb:,.1f} | {note} |")
    extracted = sorted(q.relative_to(USER_DATA).as_posix() for q in USER_DATA.rglob("*_extracted.*"))
    text = ("# 材料清单（prepare_problem.py inventory 生成）\n\n"
            f"生成时间：{_now()}\n\n"
            "| 文件 | 大小 (KB) | 说明 |\n|---|---:|---|\n" + ("\n".join(rows) or "| （空） | | |") + "\n\n"
            "已有的题面提取结果：" + ("、".join(extracted) if extracted else "无") + "\n")
    _write(USER_DATA / "_inventory.md", text)
    print(text)
    return 0


# ---------------------------------------------------------------- render
def _parse_pages(spec: str | None, n: int) -> list[int]:
    if not spec:
        return list(range(1, n + 1))
    out = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            out.update(range(int(a), int(b) + 1))
        elif part:
            out.add(int(part))
    bad = [x for x in out if not 1 <= x <= n]
    if bad:
        raise ValueError(f"页码超出范围（共 {n} 页）：{bad}")
    return sorted(out)


def cmd_render(pdf: str, dpi: int, pages: str | None) -> int:
    src = Path(pdf)
    if not src.is_file() or src.suffix.lower() != ".pdf":
        return _die(f"找不到 PDF：{pdf}")
    if src.resolve().parent != USER_DATA.resolve():
        return _die(f"题面 PDF 须放在 user_data/ 顶层（facts_audit.py 按同目录配对原 PDF）：请先复制到 user_data/{src.name} 再运行")
    try:
        import fitz
    except ImportError:
        return _die("缺 PyMuPDF：请运行 pip install pymupdf")
    stem = src.stem
    page_dir, ocr_dir = PAGES_DIR / stem, OCR_DIR / stem
    page_dir.mkdir(parents=True, exist_ok=True)
    ocr_dir.mkdir(parents=True, exist_ok=True)
    with fitz.open(str(src)) as doc:
        n = doc.page_count
        try:
            todo = _parse_pages(pages, n)
        except ValueError as e:
            return _die(str(e))
        no_text = []
        for i in todo:
            pg = doc[i - 1]
            pix = pg.get_pixmap(dpi=dpi)
            name = f"page-{i}-{dpi}dpi.png" if pages else f"page-{i}.png"
            pix.save(str(page_dir / name))
            if not pages:
                txt = pg.get_text() or ""
                _write(ocr_dir / f"textlayer-{i}.txt", txt)
                if len(txt.strip()) < NO_TEXT_LAYER_CHARS:
                    no_text.append(i)
    if pages:
        print(f"✅ 已按 {dpi} dpi 另存第 {'、'.join(map(str, todo))} 页 → {page_dir.as_posix()}/page-N-{dpi}dpi.png")
        return 0
    meta = {"pdf": src.as_posix(), "stem": stem, "pages": n, "dpi": dpi,
            "no_text_layer_pages": no_text, "rendered_at": _now()}
    _write(ocr_dir / "meta.json", json.dumps(meta, ensure_ascii=False, indent=2))
    print(f"✅ {src.as_posix()}：共 {n} 页")
    print(f"   页面图 → {page_dir.as_posix()}/page-1.png … page-{n}.png（{dpi} dpi）")
    print(f"   文本层 → {ocr_dir.as_posix()}/textlayer-N.txt")
    print("   无文本层的页：" + ("、".join(map(str, no_text)) if no_text else "无"))
    print(f"   下一步：逐页看图转写到 {ocr_dir.as_posix()}/page-N.md，再运行 merge {stem}")
    return 0


# ---------------------------------------------------------------- merge
def _load_meta(stem: str):
    meta_path = OCR_DIR / stem / "meta.json"
    if not meta_path.is_file():
        return None
    return json.loads(meta_path.read_text(encoding="utf-8"))


def _old_conclusions(check_path: Path) -> dict:
    """旧清单里已写的结论：键 = (页码, 条目说明)。"""
    out = {}
    if not check_path.is_file():
        return out
    lines = check_path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        m = ITEM_RE.match(line)
        if m and i + 1 < len(lines):
            c = CONCLUSION_RE.match(lines[i + 1])
            if c and c.group(1).strip():
                page = m.group(1).split("-")[0]
                out[(page, m.group(2).strip())] = c.group(1).strip()
    return out


def _page_items(n: int, transcript: str, layer: str | None, total: int) -> list[str]:
    items = []
    q = transcript.count("[?]")
    if layer is None:
        items.append("无文本层：无法与文本层交叉比对，请对照页面图逐个抽查本页数字")
    else:
        t_nums, sups = _transcript_numbers(transcript)
        l_nums = _numbers(layer)
        only_t, only_l = t_nums - l_nums, l_nums - t_nums
        sup_hits = []
        for base, exp, concat, raw in sups:
            if only_l.get(concat, 0) > 0:
                only_l[concat] -= 1
                for k in (base, exp):
                    if only_t.get(k, 0) > 0:
                        only_t[k] -= 1
                sup_hits.append(f"`{raw.strip()}`↔{concat}")
        for k in (str(n), str(total)):        # 页脚页码
            only_l.pop(k, None)
        only_t, only_l = +only_t, +only_l
        if sup_hits:
            items.append("疑似上下标丢失（文本层把上标读成连写数字，通常以转写稿为准，抽查确认）：" + "；".join(sup_hits))
        if only_t:
            items.append("只在转写稿中出现：" + "、".join(sorted(only_t.elements(), key=_sort_key)))
        if only_l:
            items.append("只在文本层中出现：" + "、".join(sorted(only_l.elements(), key=_sort_key)))
    if q:
        items.append(f"看不清标记 [?] 共 {q} 处")
    conflicts = transcript.count("[文本层:")
    if conflicts:
        items.append(f"转写时与文本层冲突、已按图片转写 {conflicts} 处（[文本层: …] 标注）")
    return items


def _sort_key(s: str):
    try:
        return (0, float(s))
    except ValueError:
        return (1, s)


def cmd_merge(stem: str, force: bool) -> int:
    meta = _load_meta(stem)
    if meta is None:
        return _die(f"没有 {OCR_DIR.as_posix()}/{stem}/meta.json：先运行 render user_data/{stem}.pdf")
    n, pdf = meta["pages"], Path(meta["pdf"])
    out_path = pdf.with_name(f"{stem}_extracted.txt")
    check_path = pdf.with_name(f"{stem}_extracted_check.md")
    if check_path.is_file() and FROZEN_RE.search(check_path.read_text(encoding="utf-8")) and not force:
        return _die(f"{check_path.as_posix()} 已冻结，不能再改转写稿。确需返工：加 --force（会清除冻结，之后必须重新核对并 freeze）")
    ocr_dir = OCR_DIR / stem
    missing = [i for i in range(1, n + 1) if not (ocr_dir / f"page-{i}.md").is_file()]
    if missing:
        return _die(f"缺逐页转写稿：{'、'.join(f'page-{i}.md' for i in missing)}（目录 {ocr_dir.as_posix()}）")
    old = _old_conclusions(check_path)
    body, sections, clean_pages, bad_header = [], [], [], []
    no_text, q_total, q_pages, diff_pages = [], 0, [], []
    for i in range(1, n + 1):
        tr = (ocr_dir / f"page-{i}.md").read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip()
        if PAGE_HEADER_RE.search(tr):
            bad_header.append(i)
            tr = PAGE_HEADER_RE.sub("", tr).strip()
        body.append(f"## 第 {i} 页\n\n{tr}\n")
        lp = ocr_dir / f"textlayer-{i}.txt"
        layer = lp.read_text(encoding="utf-8") if lp.is_file() else ""
        has_layer = len(layer.strip()) >= NO_TEXT_LAYER_CHARS
        if not has_layer:
            no_text.append(i)
        q = tr.count("[?]")
        if q:
            q_total += q
            q_pages.append(i)
        items = _page_items(i, tr, layer if has_layer else None, n)
        if not items:
            clean_pages.append(i)
            continue
        if has_layer and any(not it.startswith("看不清") and not it.startswith("转写时") for it in items):
            diff_pages.append(i)
        lines = [f"## 第 {i} 页（{(PAGES_DIR / stem / f'page-{i}.png').as_posix()}）", ""]
        for k, it in enumerate(items, 1):
            concl = old.get((f"P{i}", it), "")
            lines.append(f"- [P{i}-{k}] {it}")
            lines.append(f"  结论：{concl}")
        sections.append("\n".join(lines) + "\n")
    n_items = sum(s.count("\n- [P") + s.startswith("- [P") for s in sections)
    compared = n - len(no_text)
    header = [
        f"（Vision OCR：Claude 逐页看图转写，公式为 LaTeX，共 {n} 页；源文件 {pdf.as_posix()}）",
        "转写方式：逐页看图转写（主会话或子代理）；PDF 文本层仅用于辨认模糊字",
        f"与 PDF 文本层逐页比对数字：一致 {len([p for p in range(1, n + 1) if p not in diff_pages and p not in no_text])} 页，"
        f"有差异 {len(diff_pages)} 页" + (f"（第 {'、'.join(map(str, diff_pages))} 页）" if diff_pages else "")
        + f"，见 {check_path.name}" + ("" if compared else "（没有可比对的文本层）"),
        "无文本层的页：" + ("第 " + "、".join(map(str, no_text)) + " 页" if no_text else "无"),
        f"看不清标记 [?]：共 {q_total} 处" + (f"（第 {'、'.join(map(str, q_pages))} 页）" if q_pages else ""),
        f"生成时间：{_now()}",
        "",
    ]
    _write(out_path, "\n".join(header) + "\n" + "\n".join(body))
    check = [
        f"# {stem} 转写核对清单",
        "",
        f"- 源文件：{pdf.as_posix()}（共 {n} 页）",
        f"- 转写稿：{out_path.as_posix()}",
        f"- 生成时间：{_now()}",
        "",
        "逐条打开页面图核对，在每条的「结论：」后面写明结论，例如：「转写正确，文本层丢了上标」"
        "「转写有误：3800 应为 3600，已改页稿并重新 merge」「页眉页脚数字，忽略」。",
        f"全部写完后运行：python _utils/prepare_problem.py freeze {stem}",
        f"冻结后不要再修改 {out_path.as_posix()}（包括用编辑器打开后另存）。",
        "",
    ]
    check += sections if sections else ["（没有待核对项）", ""]
    if clean_pages:
        check += ["## 无差异的页", "", "第 " + "、".join(map(str, clean_pages)) + " 页", ""]
    _write(check_path, "\n".join(check))
    print(f"✅ 已合并 {n} 页 → {out_path.as_posix()}")
    print(f"   核对清单 → {check_path.as_posix()}：待核对 {n_items} 条" + (f"（已沿用旧结论 {len(old)} 条）" if old else ""))
    if bad_header:
        print(f"⚠ 第 {'、'.join(map(str, bad_header))} 页的页稿里自带了「## 第 N 页」标题，已去掉（页标题由 merge 统一加）")
    if n_items:
        print(f"   下一步：逐条核对清单并填写结论，然后运行 freeze {stem}")
        return 2
    print(f"   没有待核对项，可以直接运行 freeze {stem}")
    return 0


# ---------------------------------------------------------------- freeze
def _find_check(stem: str) -> Path | None:
    meta = _load_meta(stem)
    if meta:
        return Path(meta["pdf"]).with_name(f"{stem}_extracted_check.md")
    cand = USER_DATA / f"{stem}_extracted_check.md"
    return cand if cand.is_file() else None


def cmd_freeze(stem: str) -> int:
    check_path = _find_check(stem)
    if check_path is None or not check_path.is_file():
        return _die(f"没有核对清单 {stem}_extracted_check.md：先运行 merge {stem}")
    extracted = check_path.with_name(f"{stem}_extracted.txt")
    if not extracted.is_file():
        return _die(f"没有转写稿 {extracted.as_posix()}")
    text = check_path.read_text(encoding="utf-8")
    if FROZEN_RE.search(text):
        m = FROZEN_RE.search(text)
        same = m.group(1) == _sha256(extracted)
        print(("✅ 已冻结，转写稿未改动" if same else "⛔ 已冻结，但转写稿的 sha256 与冻结时不一致（被改过或另存过）"))
        return 0 if same else 1
    lines = text.splitlines()
    pending = []
    for i, line in enumerate(lines):
        m = ITEM_RE.match(line)
        if m:
            c = CONCLUSION_RE.match(lines[i + 1]) if i + 1 < len(lines) else None
            if not c or not c.group(1).strip():
                pending.append(f"{m.group(1)} {m.group(2)}")
    if pending:
        print(f"⚠ 还有 {len(pending)} 条没写结论，不能冻结：")
        for p in pending:
            print(f"    · {p}")
        return 2
    digest = _sha256(extracted)
    _write(check_path, text.rstrip("\n") + f"\n\n<!-- FROZEN sha256={digest} at={_now()} -->\n")
    print(f"✅ 已冻结 {extracted.as_posix()}（sha256={digest[:12]}…）。此后不要再修改这个文件。")
    return 0


# ---------------------------------------------------------------- docx
def cmd_docx(path: str) -> int:
    src = Path(path)
    if not src.is_file() or src.suffix.lower() != ".docx":
        return _die(f"找不到 .docx 文件：{path}（旧版 .doc 请先另存为 .docx）")
    out = src.with_name(f"{src.stem}_extracted.md")
    media = src.with_name(f"{src.stem}_media")
    if shutil.which("pandoc"):
        tmp = out.with_name("." + out.name + ".tmp")
        r = subprocess.run(["pandoc", str(src), "-t", "gfm", "--wrap=none",
                            f"--extract-media={media.as_posix()}", "-o", str(tmp)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0 or not tmp.is_file():
            return _die("pandoc 转换失败：" + (r.stderr or "").strip()[:500])
        body = tmp.read_text(encoding="utf-8")
        tmp.unlink()
        head = f"（pandoc 转换：文字、公式、表格基本保真；以图片嵌入的公式和示意图见 {media.name}/ 目录）"
    else:
        try:
            import docx
        except ImportError:
            return _die("既没有 pandoc 也没有 python-docx：请安装其一")
        d = docx.Document(str(src))
        parts = [p.text for p in d.paragraphs]
        for t in d.tables:
            rows = [[c.text.strip().replace("\n", " ") for c in row.cells] for row in t.rows]
            if rows:
                parts.append("| " + " | ".join(rows[0]) + " |")
                parts.append("|" + "---|" * len(rows[0]))
                parts += ["| " + " | ".join(r) + " |" for r in rows[1:]]
        body = "\n\n".join(parts)
        head = "（python-docx 兜底：公式已丢失，关键数字与公式以原文件为准）"
    _write(out, head + "\n\n" + body.replace("\r\n", "\n"))
    print(f"✅ {src.as_posix()} → {out.as_posix()}")
    print("   " + head)
    return 0


# ---------------------------------------------------------------- status
def cmd_status() -> int:
    if not USER_DATA.is_dir():
        return _die("当前目录没有 user_data/")
    docs = sorted(p for p in USER_DATA.iterdir() if p.is_file() and p.suffix.lower() in (".pdf", ".docx", ".doc"))
    if not docs:
        print("user_data/ 顶层没有 PDF / Word 文件")
        return 0
    for p in docs:
        stem = p.stem
        if p.suffix.lower() == ".pdf":
            meta = _load_meta(stem)
            ext = p.with_name(f"{stem}_extracted.txt")
            chk = p.with_name(f"{stem}_extracted_check.md")
            if ext.is_file() and chk.is_file():
                m = FROZEN_RE.search(chk.read_text(encoding="utf-8"))
                if m:
                    state = "已冻结" if m.group(1) == _sha256(ext) else "⛔ 冻结后被改动"
                else:
                    state = "已合并，待核对后 freeze"
            elif meta:
                done = sum((OCR_DIR / stem / f"page-{i}.md").is_file() for i in range(1, meta["pages"] + 1))
                state = f"已渲染 {meta['pages']} 页，已转写 {done} 页"
            else:
                state = "未处理"
        elif p.suffix.lower() == ".docx":
            state = "已提取" if p.with_name(f"{stem}_extracted.md").is_file() else "未处理"
        else:
            state = "旧版 .doc：请另存为 .docx"
        print(f"- {p.as_posix()}：{state}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="题面提取（页面图 / 文本层 / 合并转写 / 数字核对 / 冻结）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("inventory")
    r = sub.add_parser("render")
    r.add_argument("pdf")
    r.add_argument("--dpi", type=int, default=150)
    r.add_argument("--pages")
    m = sub.add_parser("merge")
    m.add_argument("stem")
    m.add_argument("--force", action="store_true")
    f = sub.add_parser("freeze")
    f.add_argument("stem")
    d = sub.add_parser("docx")
    d.add_argument("path")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    if a.cmd == "inventory":
        return cmd_inventory()
    if a.cmd == "render":
        return cmd_render(a.pdf, a.dpi, a.pages)
    if a.cmd == "merge":
        return cmd_merge(a.stem, a.force)
    if a.cmd == "freeze":
        return cmd_freeze(a.stem)
    if a.cmd == "docx":
        return cmd_docx(a.path)
    return cmd_status()


if __name__ == "__main__":
    raise SystemExit(main())
