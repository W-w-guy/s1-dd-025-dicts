# 会员空间平台 · 企业规模、发展阶段与融资阶段字典

三组企业属性字典（企业规模 5 档 / 发展阶段 5 档 / 融资阶段 8 档），交付 JSON（可解析、编码唯一）、xlsx（三个工作表）与 Markdown（正文内联，供不下载附件时逐行核对）三种同源同序产物，附 16 条自检断言脚本。

## 一条命令复跑

```
python tools/gen.py             # 由 pkg/dicts.py 重出 JSON / xlsx / Markdown 三份交付物
python tools/verify.py          # 逐条断言 AC（16 条），任何一条失败即非零退出
python -m pytest tests -v       # 同一批结论的标准 pytest 入口（17 个用例）
python tools/mutate.py          # 变异测试：改坏数据源 6 处，每处都必须让 verify 变红
python tools/inject.py          # 交付物注入：改坏已生成的产物 11 处，每处都必须让 verify 变红
python tools/build_docs.py      # 由实跑结果重生成 README / DATA_PROVENANCE / ACCEPTANCE
python tools/make_zip.py        # 打包 + SHA256SUMS
```

## 目录

| 路径 | 内容 |
| --- | --- |
| `pkg/dicts.py` | 三组字典的唯一数据源（编码/名称/判定口径/排序值），JSON 与 xlsx 与 Markdown 全部由它生成 |
| `data/s1dd025_dicts.json` | 程序可读交付物：dicts 三组，字段 code/name/rule/sort |
| `data/s1dd025_dicts.xlsx` | 人可读交付物：企业规模 / 发展阶段 / 融资阶段 三个工作表，表头冻结、自动筛选 |
| `data/s1dd025_dicts.md` | 正文内联版：与 JSON 逐行一致的 Markdown 表格（四列全等），供审核方不下载附件即核对 |
| `check_ac.py` | 16 条自检断言：项数、名称清单、一句话口径、编码唯一、xlsx 与 JSON 逐格一致、Markdown 与 JSON 逐行一致、PII 与客户名 |
| `tools/gen.py` | 生成器：一条命令重出全部交付物，幂等（重跑字节不变） |
| `tools/verify.py` | AC 断言器（16 条，非零退出可接 CI） |
| `tools/mutate.py` | 变异测试：改坏 `pkg/dicts.py` 规则 6 处 |
| `tools/inject.py` | 交付物注入：改坏 `data/` 产物 11 处 |
| `tools/build_docs.py` | 本文档与 ACCEPTANCE / DATA_PROVENANCE 的生成器 |
| `tools/make_zip.py` | 打包 + 写 SHA256SUMS（xlsx 进包但不入校验和） |
| `tests/test_dicts.py` | 标准 pytest 入口：17 个用例，从磁盘读产物比对硬编码期望 |

## 验收标准与断言对照

| AC | 原文 | 断言 |
| --- | --- | --- |
| AC1 | 三组字典分别不少于 5、5、8 项 | 见 ACCEPTANCE.md 中该条下的逐行输出 |
| AC2 | 发展阶段每项写明一句话判定口径 | 见 ACCEPTANCE.md 中该条下的逐行输出 |
| AC3 | JSON 可解析且编码唯一 | 见 ACCEPTANCE.md 中该条下的逐行输出 |

## 编码与排序约定

- 编码 = 组前缀（SC / ST / FN）+ 两位序号，序号从 01 起连续，全局唯一；
- 排序值 = 组内序号，从 1 起连续，与编码序号一一对应；
- 判定口径为一句话陈述，供业务人员在录入时判断该会员属于哪一档。

## 虚构声明

三组字典为行业通用分档口径，手工撰写；不含任何真实企业名、个人信息与客户名称。
