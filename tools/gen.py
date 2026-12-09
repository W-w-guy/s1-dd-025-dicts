# -*- coding: utf-8 -*-
"""由 pkg/dicts.py 生成三份交付物：JSON / xlsx（三个工作表）/ Markdown。

三份产物同源同序，内容互相对齐：
  JSON   供程序读，字段 code/name/rule/sort；
  xlsx   供人看与下载，三个工作表与三组字典一一对应；
  Markdown 供 platform_only 的交付正文内联（审核方不下载附件也能逐行核对）。

幂等：所有文本文件显式 newline="\n"，同一台机器重跑字节级一致。
xlsx 是 zip 容器（内部带时间戳），字节不可复现，故不进 SHA256SUMS，
跨平台比对的是单元格值（见 check_ac.py 的 V11）。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkg import dicts as D  # noqa: E402

DATA = os.path.join(ROOT, "data")
# 交付件文件名一律 ASCII（中文放内容里）：Linux 下 unzip 中文名会乱码，#2582 踩过
BASE = "s1dd025_dicts"
COLS = ["编码", "名称", "判定口径", "排序值"]
SPEC = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))


def write_text(name, text):
    p = os.path.join(DATA, name)
    open(p, "w", encoding="utf-8", newline="\n").write(text)
    return p


def gen_json():
    # 键顺序固定、缩进 1、ensure_ascii=False：字节由代码决定，可进校验和
    return write_text(BASE + ".json",
                      json.dumps(D.payload(), ensure_ascii=False, indent=1) + "\n")


def gen_md():
    L = ["# 2981 企业规模、发展阶段与融资阶段字典", "",
         "三组字典共 %d 项：企业规模 %d 项、发展阶段 %d 项、融资阶段 %d 项。" % (
             len(D.all_items()), len(D.items(D.GROUPS[0])), len(D.items(D.GROUPS[1])),
             len(D.items(D.GROUPS[2]))), ""]
    for g in D.GROUPS:
        rows = D.items(g)
        L += ["## %s（%d 项，编码前缀 %s-）" % (g[0], len(rows), g[1]), "",
              "| " + " | ".join(COLS) + " |", "|" + "---|" * len(COLS)]
        for c, n, r, s in rows:
            L.append("| %s | %s | %s | %d |" % (c, n, r, s))
        L.append("")
    return write_text(BASE + ".md", "\n".join(L) + "\n")


def gen_xlsx():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    head_fill = PatternFill("solid", fgColor="DDEBF7")
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for g in D.GROUPS:
        ws = wb.create_sheet(g[0])
        ws.append(COLS)
        for c, n, r, s in D.items(g):
            ws.append([c, n, r, s])
        for j, w in enumerate([10, 18, 62, 10], start=1):
            ws.column_dimensions[get_column_letter(j)].width = w
        for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=len(COLS)):
            for cell in row:
                cell.border = border
                cell.alignment = Alignment(vertical="center", wrap_text=(cell.column == 3))
                if cell.row == 1:
                    cell.font = Font(bold=True)
                    cell.fill = head_fill
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(COLS)), ws.max_row)
    p = os.path.join(DATA, BASE + ".xlsx")
    wb.save(p)
    return p


def main():
    ps = [gen_json(), gen_md(), gen_xlsx()]
    for p in ps:
        print("[GEN] %s %d B" % (os.path.relpath(p, ROOT).replace(os.sep, "/"),
                                 os.path.getsize(p)))
    tot = len(D.all_items())
    print("[GEN] 三组项数 %s，合计 %d 项，编码 %s … %s" % (
        "/".join(str(len(D.items(g))) for g in D.GROUPS), tot,
        D.all_items()[0][0], D.all_items()[-1][0]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
