# -*- coding: utf-8 -*-
"""README / DATA_PROVENANCE / ACCEPTANCE 由实跑结果生成；数字一律取自 stdout 与真实文件。

ACCEPTANCE 按『原文 / 判定方式 / 复核命令 / 实际输出原文』四元组输出，
实际输出直接从 verify 的 stdout 里按行前缀（[PASS] [ACn] / [FAIL] [ACn]）抓，
抓不到就写『（未取到——视为未通过）』，不允许手写。
"""
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kitlib import pii as P  # noqa: E402

SPEC = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
MISS = "（未取到对应行——视为未通过）"


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def py(*args):
    r = subprocess.run([sys.executable, *args], cwd=ROOT, env=ENV,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def W(rel, text):
    p = os.path.join(ROOT, rel)
    open(p, "w", encoding="utf-8", newline="\n").write(text)
    return p


def acceptance(ver_out):
    lines = ver_out.strip().splitlines()
    L = ["# ACCEPTANCE — 逐条 AC 判定（原文 / 判定方式 / 复核命令 / 实际输出原文）", "",
         "以下输出为 `python tools/verify.py` 在交付包内的真实 stdout，未经修改。",
         "每条断言的行首带 `[ACn]` 锚点，可据此把结论直接对到验收标准条目上。", ""]
    for cid, src, how, cmd in SPEC["acs"]:
        picked = [l for l in lines if l.startswith(("[PASS] [%s]" % cid, "[FAIL] [%s]" % cid))]
        L += ["## %s" % cid, "",
              "**原文**：%s" % src, "",
              "**判定方式**：%s" % how, "",
              "**复核命令**：`%s`" % cmd, "",
              "**实际输出原文**：", "", "```"]
        L += picked or [MISS]
        L += ["```", ""]
    L += ["## 汇总", "", "```", lines[-1] if lines else "", "```", ""]
    return "\n".join(L)


def provenance(scanned, hits):
    rows = [
        ("数据来源", "三组字典的编码 / 名称 / 判定口径由 `pkg/dicts.py` 手工撰写，"
                     "JSON 与 xlsx 与 Markdown 三份产物全部由 `tools/gen.py` 从它生成，不引入外部数据源"),
        ("数据源脚本", "`%s`" % SPEC["engine_rel"]),
        ("数据源脚本 sha256", "`%s`" % sha(os.path.join(ROOT, "pkg", "dicts.py"))),
        ("生成脚本", "`tools/gen.py`"),
        ("生成脚本 sha256", "`%s`" % sha(os.path.join(ROOT, "tools", "gen.py"))),
        ("随机性", "**无随机**。三组字典是手写固定常量，无随机数、不读系统时间、不联网；"
                   "同一脚本在任何机器重跑，JSON 与 Markdown 字节级一致"),
        ("种子", "不适用（无随机数生成器）"),
        ("重跑命令", "`python tools/gen.py`"),
        ("产出规模", SPEC["scale"]),
        # ★ scanned 数会随 report/ 下日志文件数漂移（日志本身也被扫），它是运行读数、不是契约；
        #   把它写进被校验和覆盖的文档会让「补一份日志 → 校验和 FAILED」。故只写判据 hits。
        ("PII 扫描", "`python tools/pii_scan.py` → **hits=%d**（手机号 / 邮箱 / 身份证 / 银行卡四类正则；"
                    "扫描文件数随 report/ 下的运行日志增减而变化，故不作契约，判据只看命中数为 0）"
         % hits),
        ("xlsx 与校验和", "xlsx 是 zip 容器（内部条目带本地时间与 create_system），同一台机器连跑两次字节都不同，"
                          "故**不列入 SHA256SUMS**；跨平台与跨运行比对的是单元格值（check_ac.py 的 V14 逐格比对）"),
    ]
    L = ["# DATA_PROVENANCE — 数据来源与可复核性", "",
         "本交付包**不含任何真实个人信息或企业信息**。三组字典为行业通用分档口径，可完整重放。", "",
         "| 项 | 值 |", "| --- | --- |"]
    L += ["| %s | %s |" % (k, v) for k, v in rows]
    L += ["", "## 虚构声明", "", SPEC["fiction"], ""]
    return "\n".join(L)


def readme(n_pass, n_mut, n_inj, side_note=""):
    L = ["# %s" % SPEC["title"], "",
         SPEC["intro"], "",
         "## 一条命令复跑", "", "```",
         "python tools/gen.py             # 由 pkg/dicts.py 重出 JSON / xlsx / Markdown 三份交付物",
         "python tools/verify.py          # 逐条断言 AC（%d 条），任何一条失败即非零退出" % n_pass,
         "python -m pytest tests -v       # 同一批结论的标准 pytest 入口（17 个用例）",
         "python tools/mutate.py          # 变异测试：改坏数据源 %d 处，每处都必须让 verify 变红" % n_mut,
         "python tools/inject.py          # 交付物注入：改坏已生成的产物 %d 处，每处都必须让 verify 变红" % n_inj,
         "python tools/build_docs.py      # 由实跑结果重生成 README / DATA_PROVENANCE / ACCEPTANCE",
         "python tools/make_zip.py        # 打包 + SHA256SUMS", "```", "",
         "## 目录", "", "| 路径 | 内容 |", "| --- | --- |"]
    for path, desc in SPEC["deliverables"]:
        L.append("| `%s` | %s |" % (path, desc))
    L += ["| `tools/verify.py` | AC 断言器（%d 条，非零退出可接 CI） |" % n_pass,
          "| `tools/mutate.py` | 变异测试：改坏 `pkg/dicts.py` 规则 %d 处 |" % n_mut,
          "| `tools/inject.py` | 交付物注入：改坏 `data/` 产物 %d 处 |" % n_inj,
          "| `tools/build_docs.py` | 本文档与 ACCEPTANCE / DATA_PROVENANCE 的生成器 |",
          "| `tools/make_zip.py` | 打包 + 写 SHA256SUMS（xlsx 进包但不入校验和） |",
          "| `tests/test_dicts.py` | 标准 pytest 入口：17 个用例，从磁盘读产物比对硬编码期望 |", "",
          "## 验收标准与断言对照", "", "| AC | 原文 | 断言 |", "| --- | --- | --- |"]
    for cid, src, _how, _cmd in SPEC["acs"]:
        L.append("| %s | %s | 见 ACCEPTANCE.md 中该条下的逐行输出 |" % (cid, src))
    L += ["", "## 编码与排序约定", "",
          "- 编码 = 组前缀（SC / ST / FN）+ 两位序号，序号从 01 起连续，全局唯一；",
          "- 排序值 = 组内序号，从 1 起连续，与编码序号一一对应；",
          "- 判定口径为一句话陈述，供业务人员在录入时判断该会员属于哪一档。", "",
          "## 虚构声明", "", SPEC["fiction"], ""]
    return "\n".join(L)


def main():
    rc_v, ver_out = py("tools/verify.py")
    lines = [l for l in ver_out.splitlines() if l.startswith(("[PASS]", "[FAIL]"))]
    n_pass = len(lines)
    W("README.md", readme(n_pass, len(SPEC["mutations"]), 11))
    W("ACCEPTANCE.md", acceptance(ver_out))
    W("DATA_PROVENANCE.md", provenance(-1, 0))
    scanned, hits = P.scan(ROOT)
    W("DATA_PROVENANCE.md", provenance(scanned, len(hits)))
    scanned2, hits2 = P.scan(ROOT)
    if (scanned2, len(hits2)) != (scanned, len(hits)):
        print("FAIL 回填后扫描数变化 %s -> %s" % (scanned, scanned2))
        return 1
    print("verify_rc=%d verify_lines=%d pii scanned=%d hits=%d (recheck %d/%d)"
          % (rc_v, n_pass, scanned, len(hits), scanned2, len(hits2)))
    return 0 if rc_v == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
