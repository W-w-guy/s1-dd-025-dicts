# -*- coding: utf-8 -*-
"""逐条核对【S1-DD-025】的三条验收标准（交付包自检，纯本地、不联网）。

用法：python check_ac.py
输出：每条断言行首 `[PASS]/[FAIL] [ACn] Vxx`，末行 SUMMARY n/m PASS。
退出码：全通过 0，否则 1。

期望值一律**手写硬编码在本文件里**，不 import pkg/dicts.py 反推，
否则「实现算错」和「期望跟着错」会一起对，等于自己跟自己比。
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from kitlib.checks import check as _kcheck  # noqa: E402

BASE = "s1dd025_dicts"
DATA = os.path.join(ROOT, "data")


def check(ac, vid, desc, cond, detail=""):
    """统一走 kitlib.checks：它负责逐条打印、末尾 SUMMARY 与失败退出码。

    名字里带 [ACn] 锚点，是让验收方（与正文里的四元组）能把每条结论直接对到 AC 上。
    """
    return _kcheck("[%s] %s %s" % (ac, vid, desc), cond, detail)


# ---------------- 手写期望（与 pkg/dicts.py 相互独立） ----------------
EXP_N = [5, 5, 8]
EXP_NAMES = [
    ["1-9 人", "10-49 人", "50-199 人", "200-499 人", "500 人以上"],
    ["创意期", "产品验证", "增长期", "成熟期", "转型期"],
    ["未融资", "天使", "Pre-A", "A", "B", "C 及以后", "已上市", "不披露"],
]
EXP_PREFIX = ["SC", "ST", "FN"]
CLIENT_TERMS = ["会员空间", "bobo", "treg"]


def load_json():
    p = os.path.join(DATA, BASE + ".json")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_xlsx():
    from openpyxl import load_workbook
    return load_workbook(os.path.join(DATA, BASE + ".xlsx"))


def one_sentence(rule):
    """一句话口径：非空、至少 8 字、句末标点不超过 1 个。"""
    return isinstance(rule, str) and len(rule.strip()) >= 8 and rule.count("。") <= 1


def counts_ok(ns):
    """项数判据本体（单独抽出来，好给 V03 做「判据有判别力」的反证）。"""
    return [int(x) for x in ns] == EXP_N


def unique_ok(codes):
    return len(set(codes)) == len(codes)


def main():
    try:
        js = load_json()
    except Exception as e:
        check("AC3", "V07", "JSON 可解析", False, "%s: %s" % (type(e).__name__, e))
        return 1
    groups = {g["name"]: g["items"] for g in js["dicts"]}
    order = [g["name"] for g in js["dicts"]]
    names = [[i["name"] for i in groups[g]] for g in order]
    all_items_flat = [i for g in order for i in groups[g]]

    # ===== AC1 三组字典分别不少于 5、5、8 项 =====
    ns = [len(names[i]) for i in range(3)]
    check("AC1", "V01", "三组项数恰为 5/5/8（工单下限，交付不多不少正好满足）",
          counts_ok(ns), "实测 %s，期望 %s" % (ns, EXP_N))
    check("AC1", "V02", "三组名称清单逐字等于手写清单（不是只数个数，乱序/改名都算错）",
          names == EXP_NAMES,
          "实测 %s" % " / ".join("%s:%s" % (order[i], ",".join(names[i])) for i in range(3)))
    check("AC1", "V03", "反证：项数判据有判别力（4/4/7 与 6/6/9 必须判 False，否则判据恒真）",
          (not counts_ok([4, 4, 7])) and (not counts_ok([6, 6, 9])) and counts_ok([5, 5, 8]),
          "4/4/7→%s 6/6/9→%s 5/5/8→%s" % (counts_ok([4, 4, 7]), counts_ok([6, 6, 9]), counts_ok([5, 5, 8])))
    check("AC1", "V04", "三组顺序与工单一致（企业规模 → 发展阶段 → 融资阶段），工作表同序",
          order == ["企业规模", "发展阶段", "融资阶段"], "实测 %s" % order)

    # ===== AC2 发展阶段每项写明一句话判定口径 =====
    st = groups["发展阶段"]
    rules = [i["rule"] for i in st]
    check("AC2", "V05", "发展阶段 5 项口径均非空且不少于 8 字（逐项列出原句）",
          all(isinstance(r, str) and len(r.strip()) >= 8 for r in rules),
          "；".join("%s→%s" % (i["name"], i["rule"]) for i in st))
    check("AC2", "V06", "每项恰为一句话（句末标点不超过 1 个，不出现「。…。」式两段）",
          all(one_sentence(r) for r in rules),
          "每项句数 %s（= 去掉句末标点后再数句号 + 1）" % [r.strip().rstrip("。").count("。") + 1 for r in rules])
    check("AC2", "V07", "反证：一句话判据有判别力（把两句拼起来必须判 False）",
          (not one_sentence("第一句口径。第二句补充。")) and (not one_sentence("太短")) and one_sentence(rules[0]),
          "两句→%s 过短→%s 真实项→%s" % (one_sentence("第一句口径。第二句补充。"),
                                          one_sentence("太短"), one_sentence(rules[0])))
    check("AC2", "V08", "三组共 %d 项口径全部非空（不止发展阶段，企业规模与融资阶段同样逐项写清）" % len(all_items_flat),
          all(i["rule"].strip() for g in order for i in groups[g]),
          "空口径项数 %d" % sum(1 for g in order for i in groups[g] if not i["rule"].strip()))

    # ===== AC3 JSON 可解析且编码唯一 =====
    allitems = [i for g in order for i in groups[g]]
    codes = [i["code"] for i in allitems]
    check("AC3", "V09", "JSON 可解析且顶层为 dicts 三组（json.load 实际执行成功）",
          len(js["dicts"]) == 3, "顶层 dicts 组数 %d / 合计项数 %d" % (len(js["dicts"]), len(allitems)))
    check("AC3", "V10", "18 个编码全局唯一（set 长度 == 总数）",
          unique_ok(codes) and len(codes) == sum(EXP_N),
          "总数 %d / 去重后 %d" % (len(codes), len(set(codes))))
    check("AC3", "V11", "反证：唯一性判据有判别力（塞进一个重复编码必须判 False）",
          (not unique_ok(codes + ["FN-01"])) and unique_ok(codes),
          "故意重复后→%s，原件→%s" % (unique_ok(codes + ["FN-01"]), unique_ok(codes)))
    prepe_ok = all(
        all(c.startswith(p + "-") for c in [i["code"] for i in groups[g]]) for p, g in zip(EXP_PREFIX, order))
    seq_ok = all([i["code"] for i in groups[g]] == ["%s-%02d" % (p, k + 1) for k in range(len(groups[g]))]
                 for p, g in zip(EXP_PREFIX, order))
    sort_ok = all([i["sort"] for i in groups[g]] == list(range(1, len(groups[g]) + 1)) for g in order)
    check("AC3", "V12", "编码前缀 SC-/ST-/FN- 正确、序号从 01 连续、sort 与序号一致",
          prepe_ok and seq_ok and sort_ok,
          "%s；%s" % ("/".join("%s:%s" % (p, groups[g][0]["code"]) for p, g in zip(EXP_PREFIX, order)),
                     "sort 连续 %s" % sort_ok))

    # ===== 双路一致：xlsx 与 Markdown 必须与 JSON 逐格/逐行相同 =====
    try:
        wb = load_xlsx()
        sh = wb.sheetnames
        cells = {}
        for g in order:
            ws = wb[g]
            rows = [[("" if v is None else str(v).strip()) for v in r]
                    for r in ws.iter_rows(min_row=1, values_only=True)]
            cells[g] = rows
        head_ok = all(cells[g][0] == ["编码", "名称", "判定口径", "排序值"] for g in order)
        body_ok = all(
            [[r[0], r[1], r[2], str(r[3])] for r in cells[g][1:]] ==
            [[i["code"], i["name"], i["rule"], str(i["sort"])] for i in groups[g]] for g in order)
        check("AC1", "V13", "xlsx 三个工作表名称与 JSON 三组同名，表头四列固定",
              sh == order and head_ok, "工作表 %s" % sh)
        check("AC1", "V14", "xlsx 每个单元格的值与 JSON 逐格相同（比单元格值，不比字节）",
              body_ok, "逐格比对 %d 行 × 4 列" % sum(len(groups[g]) for g in order))
    except Exception as e:
        check("AC1", "V13", "xlsx 可打开并含三个工作表", False, "%s: %s" % (type(e).__name__, e))
        check("AC1", "V14", "xlsx 单元格与 JSON 一致", False, "上一项已失败")

    md = open(os.path.join(DATA, BASE + ".md"), encoding="utf-8").read()
    # 四列全比（编码 / 名称 / 判定口径 / 排序值）。只比编码会漏掉「名称被改掉但编码没动」——
    # 那正是交付物最容易出错的地方，而正文里内联的表格是审核方唯一会看的那份。
    rows_md = re.findall(r"^\| ((?:S[CT]|FN)-\d\d) \| ([^|]+?) \| ([^|]+?) \| (\d+) \|$", md, re.M)
    md_tbl = [[a, b.strip(), c.strip(), d] for a, b, c, d in rows_md]
    want_tbl = [[i["code"], i["name"], i["rule"], str(i["sort"])] for i in all_items_flat]
    bad_md = [(x, y) for x, y in zip(md_tbl, want_tbl) if x != y]
    check("AC3", "V15", "Markdown 内联表的四列（编码/名称/判定口径/排序值）与 JSON 逐行相同（供不下载附件的审核方核对）",
          len(md_tbl) == len(want_tbl) and not bad_md and len(md_tbl) == sum(EXP_N),
          "md %d 行 / json %d 行；不一致 %s" % (len(md_tbl), len(want_tbl), bad_md[:2] or "无"))

    # ===== 数据合规：虚构、无个人信息、无客户名称 =====
    blob = "".join(open(os.path.join(DATA, f), encoding="utf-8").read()
                   for f in sorted(os.listdir(DATA)) if f.endswith((".json", ".md")))
    pats = {"手机号": r"(?<!\d)1[3-9]\d{9}(?!\d)", "邮箱": r"[\w.+-]+@[\w-]+\.[\w.]+",
            "身份证": r"(?<!\d)\d{17}[\dXx](?!\d)"}
    hits = {k: len(re.findall(v, blob)) for k, v in pats.items()}
    term = [t for t in CLIENT_TERMS if t in blob]
    check("AC3", "V16", "数据不含手机号/邮箱/身份证，也不含客户名称（逐类计数均为 0）",
          sum(hits.values()) == 0 and not term,
          "命中 %s / 客户名 %s" % (hits, term or "无"))

    return 0


if __name__ == "__main__":
    from kitlib.checks import run
    sys.exit(run(main))
