"""从原书扫描 PDF 渲染 300 DPI 参考页到 _ref_pages/（供 build_compare_cards.py 对照用）。

用法：python scripts/prepare_pages.py [扫描PDF路径] [--rebuild-index]

- 不给路径时，依次在仓库根目录和上一级目录找扫描件
  “31_形形色色的曲线_蒋声_上海教育出版社_1985.pdf”（扫描件有版权，不入库，需自备）。
- sections_index.json（各节对应的扫描页）已人工核对过，默认不动；
  只有加 --rebuild-index 时才按扫描 PDF 的书签重建，重建后须人工核对。
"""
import json
import os
import sys

import pymupdf

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAN_NAMES = ["31_形形色色的曲线_蒋声_上海教育出版社_1985.pdf", "形形色色的曲线__蒋声-中学生文库.pdf"]
REF_DIR = os.path.join(PROJECT_DIR, "_ref_pages")


def find_scan():
    for d in (PROJECT_DIR, os.path.dirname(PROJECT_DIR)):
        for n in SCAN_NAMES:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    return None


def rebuild_index(doc):
    toc = doc.get_toc()
    entries = []
    for level, title, page in toc:
        try:
            title = title.encode("latin1").decode("gbk")
        except Exception:
            pass
        entries.append((title, page))
    meta = []
    for i, (title, start) in enumerate(entries):
        end = entries[i + 1][1] if i + 1 < len(entries) else len(doc)
        meta.append({"index": i + 1, "title": title, "start_pdf_page": start, "end_pdf_page": end})
    path = os.path.join(PROJECT_DIR, "sections_index.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"已按书签重建 {path}（{len(meta)} 条），请人工核对")


def main():
    args = [a for a in sys.argv[1:] if a != "--rebuild-index"]
    pdf = args[0] if args else find_scan()
    if not pdf or not os.path.exists(pdf):
        sys.exit("找不到原书扫描 PDF：请把路径作为参数传入")
    doc = pymupdf.open(pdf)
    print(f"扫描 PDF：{pdf}，共 {len(doc)} 页")
    if "--rebuild-index" in sys.argv:
        rebuild_index(doc)

    os.makedirs(REF_DIR, exist_ok=True)
    rendered = 0
    for i in range(len(doc)):
        out = os.path.join(REF_DIR, f"page_{i + 1:03d}.png")
        if not os.path.exists(out):  # 已有的跳过，可断点续跑
            doc[i].get_pixmap(dpi=300).save(out)
            rendered += 1
    print(f"新渲染 {rendered} 页（共 {len(doc)} 页）到 {REF_DIR}")


if __name__ == "__main__":
    main()
