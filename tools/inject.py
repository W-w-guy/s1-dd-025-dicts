# -*- coding: utf-8 -*-
"""交付物注入测试：把**已交付的产物**改坏，校验链必须变红。

与 mutate.py 的分工：
  mutate.py  改 pkg/dicts.py（数据源规则），改完先跑 gen 让产物跟上，再断言；
  inject.py  改 data/ 下**已经生成的交付物**，绝不跑 gen
             （跑了就把注入覆盖掉了，看起来像「断言太弱」实则注入被撤销）。

判据三条：
  1) 注入前先断言文件内容真的变了（没变 = INVALID，不算抓到）；
  2) 每次都在临时副本里做，交付树 sha256 前后必须一致；
  3) 注入后 verify 退出码非零，且 stdout 里必须有 [FAIL] 行（只有非零码没有 FAIL 行 = WEAK）。
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERIFY = os.path.join("tools", "verify.py")
BASE = "s1dd025_dicts"
J = "data/%s.json" % BASE
X = "data/%s.xlsx" % BASE
M = "data/%s.md" % BASE


def _copy(src, dst):
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(
        "__pycache__", "*.zip", "report", ".pytest_cache", ".git"))


def _tree_hash(root):
    h = hashlib.sha256()
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in ("__pycache__", ".git", ".pytest_cache", "report")]
        for f in sorted(fn):
            if f.endswith((".zip", ".pyc", ".log")):
                continue
            fp = os.path.join(dp, f)
            h.update(os.path.relpath(fp, root).replace(os.sep, "/").encode("utf-8"))
            h.update(open(fp, "rb").read())
    return h.hexdigest()


def _verify(cand):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    r = subprocess.run([sys.executable, VERIFY], cwd=cand, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    return r.returncode, [l for l in out.splitlines() if l.startswith("[FAIL]")], out


# ---- JSON 类注入：在 dict 上改，写回时保持与 gen.py 相同的格式 ----
def _load():
    return json.load(open(os.path.join(ROOT, J), encoding="utf-8"))


def _dump(cand, obj):
    open(os.path.join(cand, J), "w", encoding="utf-8", newline="\n").write(
        json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def inj_json_rule_empty(obj):
    obj["dicts"][1]["items"][4]["rule"] = ""
    return obj


def inj_json_drop_last(obj):
    obj["dicts"][2]["items"].pop()
    return obj


def inj_json_dup_fill(obj):
    """删掉一项再用另一项补位：条数仍是 18，只有内容错。"""
    it = obj["dicts"][2]["items"]
    it[7] = dict(it[0])
    return obj


def inj_json_dup_code(obj):
    obj["dicts"][2]["items"][2]["code"] = "FN-02"
    return obj


def inj_json_sort_one(obj):
    obj["dicts"][0]["items"][2]["sort"] = 1
    return obj


def inj_json_prefix(obj):
    for i in obj["dicts"][0]["items"]:
        i["code"] = i["code"].replace("SC-", "SG-")
    return obj


def _md_row(text, code):
    for l in text.splitlines():
        if l.startswith("| %s |" % code):
            return l
    raise SystemExit("[FAIL] 找不到 %s 行" % code)


def build_injections():
    md = open(os.path.join(ROOT, M), encoding="utf-8").read()
    return [
        # ---- JSON（9 项不变、值错）----
        ("I01 JSON 把「转型期」的判定口径清空（结构完整、内容空）", "json", inj_json_rule_empty),
        ("I02 JSON 删掉「不披露」（融资阶段 8 → 7）", "json", inj_json_drop_last),
        ("I03 JSON 删掉「不披露」后用「未融资」复制补位（条数仍 18，内容重复）", "json", inj_json_dup_fill),
        ("I04 JSON 把 FN-03 的编码改成 FN-02（编码不再唯一）", "json", inj_json_dup_code),
        ("I05 JSON 把 SC-03 的 sort 改成 1（排序值不连续）", "json", inj_json_sort_one),
        ("I06 JSON 把企业规模编码前缀 SC- 全改成 SG-", "json", inj_json_prefix),
        # ---- Markdown ----
        ("I07 Markdown 删掉 FN-05 那一行（18 → 17 行）", "text",
         (M, _md_row(md, "FN-05"), "")),
        ("I08 Markdown 把 ST-03 的名称改掉", "text",
         (M, _md_row(md, "ST-03"), _md_row(md, "ST-03").replace("增长期", "扩张期"))),
    ]


def main():
    base_sha = _tree_hash(ROOT)
    injs = build_injections()
    print("交付物注入：JSON %d 处 + Markdown %d 处 + xlsx 下方 3 处，注入后**不跑 gen**"
          % (sum(1 for x in injs if x[1] == "json"), sum(1 for x in injs if x[1] == "text")))
    caught = missed = invalid = weak = 0

    def run_case(name, mutate_fn):
        nonlocal caught, missed, invalid, weak
        tmp = tempfile.mkdtemp(prefix="inj2981_")
        cand = os.path.join(tmp, "c")
        _copy(ROOT, cand)
        before = _tree_hash(cand)
        try:
            mutate_fn(cand)
        except SystemExit as e:
            print("[INVALID] %s -> %s" % (name, e))
            invalid += 1
            return
        if _tree_hash(cand) == before:
            print("[INVALID] %s -> 注入后交付树没变，注入无效" % name)
            invalid += 1
            return
        rc, fails, out = _verify(cand)
        if rc != 0 and fails:
            print("[ OK ] %s -> 被抓到 %s" % (name, fails[0][:110]))
            caught += 1
        elif rc != 0:
            print("[ WEAK ] %s -> 退出码 %d 但没有 [FAIL] 行" % (name, rc))
            weak += 1
        else:
            print("[FAIL] %s -> 未被抓到（verify 仍全绿）" % name)
            missed += 1

    # JSON 类
    for name, kind, fn in injs:
        if kind != "json":
            continue
        def m(cand, fn=fn):
            obj = _load()
            _dump(cand, fn(obj))
        run_case(name, m)

    # 纯文本类
    for name, kind, spec in [x for x in injs if x[1] == "text"]:
        rel, old, new = spec
        def m(cand, rel=rel, old=old, new=new):
            fp = os.path.join(cand, rel.replace("/", os.sep))
            s = open(fp, encoding="utf-8").read()
            if old not in s:
                raise SystemExit("锚点没命中：%s" % rel)
            open(fp, "w", encoding="utf-8", newline="\n").write(s.replace(old, new, 1))
        run_case(name, m)

    # xlsx 类（值是手改的，所以只能改完立刻断言变了）
    def x_rule_empty(cand):
        from openpyxl import load_workbook
        fp = os.path.join(cand, X.replace("/", os.sep))
        wb = load_workbook(fp)
        wb["发展阶段"].cell(row=6, column=3).value = ""
        wb.save(fp)

    def x_drop_sheet(cand):
        from openpyxl import load_workbook
        fp = os.path.join(cand, X.replace("/", os.sep))
        wb = load_workbook(fp)
        del wb["融资阶段"]
        wb.save(fp)

    def x_head(cand):
        from openpyxl import load_workbook
        fp = os.path.join(cand, X.replace("/", os.sep))
        wb = load_workbook(fp)
        wb["企业规模"].cell(row=1, column=3).value = "说明"
        wb.save(fp)

    for name, fn in [("I09 xlsx 把「发展阶段」某项的判定口径清空（与 JSON 不再逐格相同）", x_rule_empty),
                     ("I10 xlsx 删掉「融资阶段」工作表（三表变两表）", x_drop_sheet),
                     ("I11 xlsx 把表头「判定口径」改成「说明」（表头不再固定）", x_head)]:
        run_case(name, fn)

    after = _tree_hash(ROOT)
    same = (base_sha == after)
    print("[%s] 交付树全程只读（sha256 %s）" % ("PASS" if same else "FAIL", "未变" if same else "变了！"))
    total = caught + missed + invalid + weak
    bad = missed + invalid + weak + (0 if same else 1)
    print("INJECT %s（抓到 %d/%d，未抓 %d，失效 %d%s）" % (
        "PASS" if bad == 0 else "FAIL", caught, total, missed, invalid,
        "" if weak == 0 else "，疑似崩溃 %d" % weak))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
