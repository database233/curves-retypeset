"""成品版面检查（读 main.pdf）：
1. 空白页：除封面后的扉页背面等有意留白外，正文不应出现无内容的页面；
2. 页码碰撞：页脚页码“• n •”不能与正文重叠；
3. 图序：图注编号按阅读顺序递增，每幅图都在本节标题之后、下一节标题之前（同原书）；
4. 节首缩进：每节标题后的第一行正文缩进两字（同原书）。

用法：python scripts/verify_layout.py [main.pdf]
"""
import os
import re
import sys

import pymupdf

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PROJECT_DIR, "main.pdf")
PAGE_MARK = re.compile(r"^[•·]?\s*([0-9]+|[IVXLC]+)\s*[•·]?$")
SEC_SIZE = 13.5  # 节标题字号下限（pt）
BODY = (9.5, 11.5)  # 正文字号范围（pt）


def page_lines(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            spans = [s for s in l["spans"] if s["text"].strip()]
            if not spans:
                continue
            txt = "".join(s["text"] for s in l["spans"]).strip()
            out.append((l["bbox"], max(s["size"] for s in spans), txt))
    out.sort(key=lambda r: (r[0][1], r[0][0]))
    return out


def main():
    doc = pymupdf.open(PDF_PATH)
    print(f"=== {PDF_PATH}：共 {len(doc)} 页 ===")
    pages = [page_lines(p) for p in doc]
    fails = 0

    # 1. 空白页
    blank = [i + 1 for i, p in enumerate(doc)
             if not p.get_text().strip() and not p.get_drawings() and not p.get_images()]
    print(f"1. 空白页：{len(blank)} 个 {blank if blank else ''}")

    # 2. 页码碰撞
    coll = []
    for i, lines in enumerate(pages):
        marks = [r for r in lines if PAGE_MARK.match(r[2])]
        if not marks:
            continue
        foot = max(marks, key=lambda r: r[0][1])
        others = [r for r in lines if r is not foot]
        if others and max(r[0][3] for r in others) > foot[0][1]:
            coll.append(i + 1)
    print(f"2. 页码碰撞：{len(coll)} 处 {coll if coll else ''}")
    fails += len(coll)

    # 3. 图序
    cur, last, bad, cross, nfig = 0, (0, 0), 0, 0, 0
    for i, lines in enumerate(pages):
        for bbox, size, txt in lines:
            m = re.match(r"^图\s*(\d+)\.(\d+)$", txt)
            if m:
                v = (int(m.group(1)), int(m.group(2)))
                nfig += 1
                if v < last:
                    print(f"   p.{i + 1} 图 {v[0]}.{v[1]} 排在图 {last[0]}.{last[1]} 之后（顺序乱）")
                    bad += 1
                if cur and v[0] != cur:
                    print(f"   p.{i + 1} 图 {v[0]}.{v[1]} 落在第 {cur} 节里（跨节）")
                    cross += 1
                last = max(last, v)
                continue
            m = re.match(r"^(\d+)\.\s*\S", txt)
            if m and size >= SEC_SIZE:
                cur = int(m.group(1))
    print(f"3. 图序：图注 {nfig} 个，顺序乱 {bad} 处，跨节 {cross} 处")
    fails += bad + cross

    # 4. 节首缩进
    total, noind = 0, []
    for i, lines in enumerate(pages):
        body = [r[0][0] for r in lines if BODY[0] < r[1] < BODY[1]]
        if not body:
            continue
        left = min(body)
        for k, (bbox, size, txt) in enumerate(lines):
            if size > SEC_SIZE and re.match(r"^\d+\.", txt):
                total += 1
                nxt = [r for r in lines[k + 1:] if BODY[0] < r[1] < BODY[1] and r[0][1] > bbox[1] + 5]
                if not nxt:
                    continue
                ny = min(r[0][1] for r in nxt)
                row = [r for r in nxt if abs(r[0][1] - ny) < 2]
                if min(r[0][0] for r in row) - left < 15:
                    noind.append((i + 1, txt[:12]))
    for p, t in noind:
        print(f"   p.{p} {t} → 首行未缩进")
    print(f"4. 节首缩进：节标题 {total} 个，首行未缩进 {len(noind)} 个")
    fails += len(noind)

    print("=== OVERALL: [PASS] ===" if fails == 0 else "=== OVERALL: [FAIL] ===")
    sys.exit(0 if fails == 0 else 1)


if __name__ == "__main__":
    main()
