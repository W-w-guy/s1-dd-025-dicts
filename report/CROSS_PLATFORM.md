# CROSS_PLATFORM — Windows 与 Ubuntu 双平台实跑对照

本文件是**运行记录快照**，数字全部取自两侧真实 stdout（见同目录 windows_run.log / ubuntu_run.log 与 *_win.log / *_ubuntu.log）。
包内文档一律不写自身 zip 的 sha256 —— 打包一次就变，写在包里必然自相矛盾。

## 环境

| | Windows | Ubuntu |
| --- | --- | --- |
| 版本 | Windows 10 (10.0.22631) | Linux 7.0.0-38-generic |
| Python | 3.11.7 | 3.12.3 |

## 读数对照（同一份交付件，两侧各自独立执行）

| 项 | Windows | Ubuntu | 判据 |
| --- | --- | --- | --- |
| SHA256SUMS 逐条复核 | 23/23 OK | 23/23 OK | 全 OK，0 条 FAILED |
| `tools/gen.py` | rc=0 | rc=0 | 退出码 0 |
| **gen 重跑后校验和** | **23/23 OK** | **23/23 OK** | **幂等：重跑生成器不改字节** |
| `tools/verify.py` | 16/16 PASS | 16/16 PASS | 逐条 AC 断言全绿 |
| `pytest tests` | 17 passed | 17 passed | 标准 pytest 入口，用例数相同 |
| `tools/mutate.py` | 6/6 被抓到 | 6/6 被抓到 | 改坏数据源 6 处，每处必须变红 |
| `tools/inject.py` | 11/11 被抓到 | 11/11 被抓到 | 改坏已生成产物 11 处，每处必须变红 |
| 注入后交付树只读 | sha256 未变 | sha256 未变 | 注入只在临时副本里做 |
| PII 扫描 | hits=0 | hits=0 | 判据是 0 命中（scanned 数随 report/ 产物增减而漂移，不作契约） |

## 跨平台一致性怎么比

**比规范化内容，不比 zip 字节。** zip 是容器，同一份源码在不同 zlib 实现下 deflate 结果不同，
跨平台 zip sha256 必然不同，拿它判「两边一致」是 100% 假阴性。

实际做法是两侧各跑一遍 `sha256sum -c`（等价于 `kitlib/pack.py::verify_sums`），
比的是**包内每个文件的 sha256 记录值与实际值是否全部对上**。这一项两侧都是 23/23 OK。

另有一条比 zip 字节更硬的证据：**重跑 `tools/gen.py` 之后校验和仍然 23/23 OK**，
说明生成器是幂等的、产物字节由代码决定，而不是靠「打包一次就固定」。

## 已知的平台差异（都不影响结论）

1. **xlsx 不在校验和里**：openpyxl 写出的 xlsx 是 zip 容器，内部条目带本地时间与
   create_system，同机连跑两次字节都不同。xlsx 完整打进交付包供人看，
   跨平台比对的是**单元格值**（check_ac.py 的 V14 逐格比对 JSON 与 xlsx）。
2. **PII scanned 数**：两侧 report/ 下的日志文件数不同（本文件与日志本身也被计入），
   判据是 `hits=0`，不是 scanned 数相等。
3. **文件名一律 ASCII**：JSON / xlsx / Markdown 交付件用 `s1dd025_dicts.*` 命名，
   中文只在内容里。Linux 下 unzip 中文文件名会乱码，这一点在打包时由
   `kitlib/pack.py` 的 ASCII 检查拦住（非 ASCII 文件名直接拒绝打包，rc=2）。

## 复现命令

```
python tools/gen.py            # 由 pkg/dicts.py 重出 JSON / xlsx / Markdown
python tools/verify.py         # 16 条 AC 断言
python -m pytest tests -v      # 17 个 pytest 用例
python tools/mutate.py         # 改坏数据源 6 处
python tools/inject.py         # 改坏已生成产物 11 处
python tools/make_zip.py       # 打包 + SHA256SUMS
```
