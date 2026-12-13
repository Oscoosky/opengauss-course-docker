# -*- coding: utf-8 -*-
"""按成员拆分：生成三份个人版实验报告（第 4、5 章只保留本人撰写的小节）。"""
import re
import shutil
from pathlib import Path

import docx
from docx.oxml.ns import qn

ROOT = Path(r"D:\college\00study\大三上学期\数据库原理（双语）")
MASTER = ROOT / "00-05-01-组号-计24X-学号-姓名-实验报告1v2026.docx"

KEEP = {
    "国林泉": {"4": ["4.1", "4.3"], "5": ["5.1", "5.3", "5.5"]},
    "李欣瑶": {"4": ["4.2"], "5": ["5.2"]},
    "孙东民": {"4": ["4.4"], "5": ["5.4"]},
}

# 每一章的范围：起始标题正则、结束标题正则
CHAPTERS = {
    "4": (r"^4、项目的", r"^5、项目的"),
    "5": (r"^5、项目的", r"^6、项目的"),
}

PNUM = re.compile(r"^([45])\.(\d+)(\.[\d]+)?\s")


def para_text(el):
    if not el.tag.endswith("}p"):
        return ""
    return "".join(t.text or "" for t in el.iter(qn("w:t"))).strip()


def set_para_text(el, text):
    runs = [r for r in el.findall(qn("w:r")) if r.find(qn("w:t")) is not None]
    if not runs:
        return
    first = runs[0]
    for extra in runs[1:]:
        el.remove(extra)
    t = first.find(qn("w:t"))
    t.text = text
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


def find_range(children, start_pat, end_pat):
    start = next(i for i, el in enumerate(children) if re.match(start_pat, para_text(el)))
    end = next((i for i, el in enumerate(children)
                if i > start and re.match(end_pat, para_text(el))), len(children))
    return start, end


def strip_sections(body, ch, keep_nums):
    children = list(body)
    s0, s1 = find_range(children, *CHAPTERS[ch])
    sections = []
    for i in range(s0 + 1, s1):
        m = PNUM.match(para_text(children[i]))
        if m and m.group(1) == ch and not m.group(3):
            sections.append([i, None, para_text(children[i]).split()[0]])
    for k, sec in enumerate(sections):
        sec[1] = sections[k + 1][0] if k + 1 < len(sections) else s1
    for sec in reversed(sections):
        if sec[2] not in keep_nums:
            for el in children[sec[0]:sec[1]]:
                body.remove(el)


def renumber_sections(body, name):
    mapping = {}
    for ch in ("4", "5"):
        children = list(body)
        s0, s1 = find_range(children, *CHAPTERS[ch])
        kept = [(i, para_text(children[i]).split()[0]) for i in range(s0 + 1, s1)
                if PNUM.match(para_text(children[i]))
                and PNUM.match(para_text(children[i])).group(1) == ch
                and not PNUM.match(para_text(children[i])).group(3)]
        for new_idx, (idx, old) in enumerate(kept, start=1):
            mapping[old] = f"{ch}.{new_idx}"
            txt = para_text(children[idx])
            set_para_text(children[idx], f"{ch}.{new_idx}{txt[len(old):]}")
        for i in range(s0 + 1, s1):
            t = para_text(children[i])
            m = re.match(rf"^{ch}\.(\d+)(\.\d+)\s+(.*)$", t)
            if m:
                new_main = mapping.get(f"{ch}.{m.group(1)}")
                if new_main:
                    set_para_text(children[i], f"{new_main}{m.group(2)} {m.group(3)}")
        for i in range(s0 + 1, s1):
            if para_text(children[i]).startswith("（本章分工"):
                set_para_text(children[i], f"（负责人：{name}）")
                break
    return mapping


def renumber_figures_tables(doc):
    """把“表 N / 图 N”按出现顺序重排为连续编号，标题与正文引用一次改完。"""
    body = doc.element.body
    for prefix in ("表", "图"):
        caps = []
        for el in list(body):
            m = re.match(rf"^{prefix} (\d+) ", para_text(el))
            if m:
                caps.append(int(m.group(1)))
        mapping = {str(old): str(i) for i, old in enumerate(caps, start=1)}
        if not mapping:
            continue

        def repl(m):
            return f"{prefix} {mapping.get(m.group(1), m.group(1))}"

        pattern = re.compile(rf"{prefix} (\d+)(?![\d])")
        for el in list(body):
            t = para_text(el)
            if not t or prefix not in t:
                continue
            new = pattern.sub(repl, t)
            if new != t:
                set_para_text(el, new)


def fix_table2(doc):
    """个人版里第 4、5 章已重排编号，把分工表的表头注明为“组内编号”，避免对不上。"""
    for t in doc.tables:
        hdr = [c.text.strip() for c in t.rows[0].cells]
        if "姓名" not in hdr:
            continue
        for i, h in enumerate(hdr):
            if "对应章节" in h:
                cell = t.rows[0].cells[i]
                for extra in cell.paragraphs[1:]:
                    extra._p.getparent().remove(extra._p)
                set_para_text(cell.paragraphs[0]._p, "主要工作（组内编号）")
                return


def build(name, keep_map):
    out = ROOT / f"00-05-01-组号-计24X-学号-姓名-实验报告1_{name}.docx"
    shutil.copy2(MASTER, out)
    doc = docx.Document(str(out))
    body = doc.element.body

    for ch in ("4", "5"):
        strip_sections(body, ch, keep_map[ch])

    mapping = renumber_sections(body, name)

    # 正文交叉引用（4.x / 5.x）
    for el in list(body):
        t = para_text(el)
        if not t or PNUM.match(t):
            continue
        new = t
        for old in sorted(mapping, key=len, reverse=True):
            if mapping[old] == old:
                continue
            new = re.sub(rf"(?<![\d.]){re.escape(old)}(?![\d])", mapping[old], new)
        if new != t:
            set_para_text(el, new)

    renumber_figures_tables(doc)
    fix_table2(doc)
    doc.save(str(out))
    return out


def main():
    for name, keep in KEEP.items():
        path = build(name, keep)
        d = docx.Document(str(path))
        heads = [p.text.strip() for p in d.paragraphs if re.match(r"^[45]\.\d+ ", p.text.strip())]
        chs = [p.text.strip() for p in d.paragraphs
               if p.style.name in ("Heading 1", "Heading 2") and re.match(r"^[1-8]、", p.text.strip())]
        tabs = [p.text.strip().split()[1] for p in d.paragraphs if re.match(r"^表 \d+ ", p.text.strip())]
        figs = [p.text.strip().split()[1] for p in d.paragraphs if re.match(r"^图 \d+ ", p.text.strip())]
        print(f"{name}: 表格 {len(d.tables)}，图片 {len(d.inline_shapes)}")
        print("   章节:", " ".join(chs))
        print("   小节:", " | ".join(heads))
        print("   表号:", ",".join(tabs))
        print("   图号:", ",".join(figs))


if __name__ == "__main__":
    main()
