# -*- coding: utf-8 -*-
"""pytest 用例：从磁盘读三份已交付产物，用硬编码期望逐条断言。

与 check_ac.py 的分工：
  check_ac.py  跑在交付包根目录，证据形态是 [PASS] [ACn] Vxx（供 ACCEPTANCE.md 抓行）；
  tests/       标准 pytest 入口，买家可以 `python -m pytest tests` 直接复跑。

两者期望值各自手写、都不 import pkg/dicts.py 反推，否则实现算错时期望会跟着错，
那不是验证、是自证自话。
"""
import json
import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "s1dd025_dicts"
DATA = os.path.join(ROOT, "data")

# ---------------- 手写期望（与 pkg/dicts.py 相互独立） ----------------
EXP_N = {"企业规模": 5, "发展阶段": 5, "融资阶段": 8}
EXP_NAMES = {
    "企业规模": ["1-9 人", "10-49 人", "50-199 人", "200-499 人", "500 人以上"],
    "发展阶段": ["创意期", "产品验证", "增长期", "成熟期", "转型期"],
    "融资阶段": ["未融资", "天使", "Pre-A", "A", "B", "C 及以后", "已上市", "不披露"],
}
EXP_PREFIX = {"企业规模": "SC", "发展阶段": "ST", "融资阶段": "FN"}


@pytest.fixture(scope="module")
def js():
    with open(os.path.join(DATA, BASE + ".json"), encoding="utf-8") as f:
        return json.load(f)


def test_json_parsable_and_three_groups(js):
    assert isinstance(js, dict) and "dicts" in js
    assert len(js["dicts"]) == 3


@pytest.mark.parametrize("gname", ["企业规模", "发展阶段", "融资阶段"],
                         ids=["scale", "stage", "finance"])
def test_group_item_count(js, gname):
    g = next(x for x in js["dicts"] if x["name"] == gname)
    assert len(g["items"]) == EXP_N[gname]


@pytest.mark.parametrize("gname", ["企业规模", "发展阶段", "融资阶段"],
                         ids=["scale", "stage", "finance"])
def test_group_names_in_order(js, gname):
    g = next(x for x in js["dicts"] if x["name"] == gname)
    assert [i["name"] for i in g["items"]] == EXP_NAMES[gname]


def test_group_order(js):
    assert [x["name"] for x in js["dicts"]] == ["企业规模", "发展阶段", "融资阶段"]


@pytest.mark.parametrize("gname", ["企业规模", "发展阶段", "融资阶段"],
                         ids=["scale", "stage", "finance"])
def test_codes_unique_continuous_and_prefixed(js, gname):
    g = next(x for x in js["dicts"] if x["name"] == gname)
    codes = [i["code"] for i in g["items"]]
    assert codes == ["%s-%02d" % (EXP_PREFIX[gname], k + 1) for k in range(len(g["items"]))]
    assert [i["sort"] for i in g["items"]] == list(range(1, len(g["items"]) + 1))


def test_codes_globally_unique(js):
    codes = [i["code"] for x in js["dicts"] for i in x["items"]]
    assert len(codes) == sum(EXP_N.values()) == 18
    assert len(set(codes)) == len(codes)


def test_stage_rule_is_one_sentence(js):
    """发展阶段每项一句话：非空、至少 8 字、去掉句末标点后不再有句号。"""
    st = next(x for x in js["dicts"] if x["name"] == "发展阶段")
    for it in st["items"]:
        r = it["rule"]
        assert isinstance(r, str) and len(r.strip()) >= 8, it["code"]
        assert r.strip().rstrip("。").count("。") == 0, it["code"]


def test_all_rules_non_empty(js):
    empty = [i["code"] for x in js["dicts"] for i in x["items"] if not i["rule"].strip()]
    assert empty == []


def test_markdown_table_matches_json(js):
    """Markdown 四列必须与 JSON 逐行相同（审核方不下载附件时看的就是这张表）。"""
    md = open(os.path.join(DATA, BASE + ".md"), encoding="utf-8").read()
    rows = re.findall(r"^\| ((?:S[CT]|FN)-\d\d) \| ([^|]+?) \| ([^|]+?) \| (\d+) \|$", md, re.M)
    md_tbl = [[a, b.strip(), c.strip(), d] for a, b, c, d in rows]
    j_tbl = [[i["code"], i["name"], i["rule"], str(i["sort"])]
             for x in js["dicts"] for i in x["items"]]
    assert md_tbl == j_tbl


def test_xlsx_cells_match_json(js):
    """xlsx 比单元格值，不比字节（zip 容器带本地时间，字节不可复现）。"""
    from openpyxl import load_workbook
    wb = load_workbook(os.path.join(DATA, BASE + ".xlsx"))
    assert wb.sheetnames == ["企业规模", "发展阶段", "融资阶段"]
    for x in js["dicts"]:
        ws = wb[x["name"]]
        rows = [[("" if v is None else str(v).strip()) for v in r]
                for r in ws.iter_rows(min_row=1, values_only=True)]
        assert rows[0] == ["编码", "名称", "判定口径", "排序值"]
        assert rows[1:] == [[i["code"], i["name"], i["rule"], str(i["sort"])] for i in x["items"]]


def test_no_pii_and_no_client_name():
    blob = ""
    for f in sorted(os.listdir(DATA)):
        if f.endswith((".json", ".md")):
            blob += open(os.path.join(DATA, f), encoding="utf-8").read()
    assert re.search(r"(?<!\d)1[3-9]\d{9}(?!\d)", blob) is None
    assert re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", blob) is None
    assert re.search(r"(?<!\d)\d{17}[\dXx](?!\d)", blob) is None
    for term in ("会员空间", "bobo", "treg"):
        assert term not in blob
