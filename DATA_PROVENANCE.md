# DATA_PROVENANCE — 数据来源与可复核性

本交付包**不含任何真实个人信息或企业信息**。三组字典为行业通用分档口径，可完整重放。

| 项 | 值 |
| --- | --- |
| 数据来源 | 三组字典的编码 / 名称 / 判定口径由 `pkg/dicts.py` 手工撰写，JSON 与 xlsx 与 Markdown 三份产物全部由 `tools/gen.py` 从它生成，不引入外部数据源 |
| 数据源脚本 | `pkg/dicts.py` |
| 数据源脚本 sha256 | `8ecbebf16f71fa12663988e31e5203d33e0af18590475e2357a44f66c05dd7a0` |
| 生成脚本 | `tools/gen.py` |
| 生成脚本 sha256 | `91f1c4f2a04e4fd243a98bebce26e70e79bf4a31a6e4a9f9beed228c55425944` |
| 随机性 | **无随机**。三组字典是手写固定常量，无随机数、不读系统时间、不联网；同一脚本在任何机器重跑，JSON 与 Markdown 字节级一致 |
| 种子 | 不适用（无随机数生成器） |
| 重跑命令 | `python tools/gen.py` |
| 产出规模 | 三组字典共 18 项（5/5/8）；JSON 18 条记录 × 4 字段；xlsx 3 个工作表 × 19 行 × 4 列；Markdown 18 行表格；16 条自检断言 |
| PII 扫描 | `python tools/pii_scan.py` → `scanned=21 hits=0`（手机号 / 邮箱 / 身份证 / 银行卡四类正则） |
| xlsx 与校验和 | xlsx 是 zip 容器（内部条目带本地时间与 create_system），同一台机器连跑两次字节都不同，故**不列入 SHA256SUMS**；跨平台与跨运行比对的是单元格值（check_ac.py 的 V14 逐格比对） |

## 虚构声明

三组字典为行业通用分档口径，手工撰写；不含任何真实企业名、个人信息与客户名称。
