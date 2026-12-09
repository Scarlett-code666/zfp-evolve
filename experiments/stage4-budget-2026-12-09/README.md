# Stage 4 四种模型调度的等预算试验

四组均在首轮找到 `avx2unroll`。冻结后一次性在新字段 V48、W48 上测试这份实现，四个工况相对已有融合解码器 `phase1_rows` 的几何平均加速为 **1.0066×**。Sol→Terra 以本轮最低模型成本达到同一结果。模型只在离线搜索时运行。

## 搜索与历史

沿用已有 x86 内核库中的 13 个候选，让模型在四条链上根据开发集计时继续选择。每组 3 个模型调用、12 次尝试，四条链在每轮同一提示中批量提案。3 轮分别采用 Sol/Sol/Sol、Astra/Astra/Astra、Astra/Sol/Sol、Sol/Terra/Terra。模型与档位、字段、计时、门槛和选择规则见[测前协议](protocol.md)。同一首轮的 Sol 或 Astra 返回值共享，每组完整计入该次调用。实际共发出 10 次成功调用。标准化[历史提示](history.txt)包括主线的位平面加速、等误差体积优化，以及 Stage 3 直接重建避免重复解码的经验。后续调用只增加本组链的 TC48 反馈。本轮没有设置去掉历史的对照。

每条链保留实测较好的父代，全部策略共享同一次训练内核测量，避免不同机器负载改变候选排名。这是有限候选库上的小规模选择实验，只有一次搜索重复。论文的 SFPG 允许模型写新程序并进行数百次尝试。此处四组第一次提案即命中训练最优项，后续两轮没有额外收益。[论文第 7.3 节](https://arxiv.org/html/2612.04951v1#S7.SS3)

## 搜索成本

| 调度 | 完整轮次 token | 标准化模型成本单位 | 不同候选数 | 所选不同候选的 TC 计时合计 |
| --- | ---: | ---: | ---: | ---: |
| Sol 全程 | 55,764 | 32,617.6 | 12 | 17.86 s |
| Astra 全程 | 56,241 | 346,849.6 | 8 | 11.86 s |
| Astra→Sol | 56,331 | 67,380.0 | 10 | 14.85 s |
| Sol→Terra | 52,783 | 21,303.0 | 10 | 14.85 s |

Token 包含 CLI 记录的完整输入和输出。另作价格加权分析，以 Terra 的一个未缓存输入 token 为一单位，Sol、Astra 的模型倍率为 2、8；各自缓存读取倍率 0.05，写入 1.25，输出 5。四组共用输入提示，但缓存命中不同，例如 Astra 全程的后两轮未命中缓存。单位用于按公开 Standard 相对价格估算成本，实际订阅费用未知。[Sol 和 Astra 费率](https://developers.openai.com/api/docs/models/compare?model=gpt-6.2-astra&model=gpt-6.2-sol) · [Terra 费率](https://developers.openai.com/api/docs/models/gpt-6.1-terra) · [逐调用用量与实际提案](raw/calls.json)

- **等候选数**。各 12 次尝试，四组得到同一内核。Sol→Terra 比 Sol 全程少用约 34.7% 的价格加权单位。
- **等 token 上限**。上限为最少一组的总量 52,783，只取预算以内的完整轮次。前三组各完成两轮，Sol→Terra 完成三轮，四组仍得到同一内核。
- **等价格加权上限**。以 21,303 单位作补充分析，Sol 全程可完成两轮，Sol→Terra 可完成三轮，均得到该内核。两组以 Astra 开局的首轮都超出上限，按规则返回基线；此预算处无法观测 Astra 完成一次调用后的表现。[冻结结果](raw/frozen.json)

表中 TC 秒数是从共享训练 CSV 汇总的候选解码时间，按组内唯一候选计算。全库训练构建 8.84 s，尾块和两个 TC 工况合计约 29.86 s。留出阶段构建 2.48 s，四个新工况合计约 23.73 s。这里的构建时间覆盖候选和基准链接，上游静态库复用。首轮通过独立 CLI 命令采集，无独立墙钟计时；其余各调用用时见 calls.json。模型成本、离线评测时间和实际解码时间分别报告。

## 新数据与正确性

Isabel 第 48 时次的完整 V、W 分量各有 2500 万个 FP32，以对应字段极差乘相对误差界得到绝对上限。每个工况随机交错测九轮，表中毫秒为中位数。压缩比使用原始字节数除以含 64 字节校正头的完整包大小。所有调度读取相同的压缩包；各轮校正输出与通过误差和守恒门槛的参考逐位相同。

| 字段 | 相对误差界 | 基线 / 胜者解码 ms | 加速 | 压缩比 | 实测最大绝对误差 / 上限 |
| --- | ---: | ---: | ---: | ---: | ---: |
| V48 | 1e-3 | 139.75 / 137.42 | 1.0170× | 6.478× | 0.016975 / 0.093700 |
| V48 | 1e-4 | 183.15 / 186.24 | 0.9834× | 4.108× | 0.002194 / 0.009370 |
| W48 | 1e-3 | 142.16 / 140.28 | 1.0134× | 5.380× | 0.002246 / 0.016574 |
| W48 | 1e-4 | 180.88 / 178.53 | 1.0131× | 3.618× | 0.000287 / 0.001657 |

新字段逐点超界数为 0，最坏归一化和漂移约 9.66e-10，平方和漂移约 5.74e-9，均低于 1e-7。全部 303 条计时通过校验，其中新字段 108 条。相同内核共享留出计时，避免将一次执行当作四次独立重复。[测试成绩与输入摘要](raw/test.json) · [逐次计时与质量指标](raw)

## 复核与复跑

使用 Windows x86-64、MinGW GCC 16.1.0、AVX2、Release、单线程 zfp，编译标志为 `-O3 -march=native -ffp-contract=off`。使用 Python 3.11+。另行检出[前次 Stage 4 的代码](https://github.com/Scarlett-code666/zfp-evolve/tree/5eb60f53b66b36fb23685acb3e2fe4400fd662d2)作为 PREVIOUS，检出 LLNL/zfp 的 f40868a6a1c190c802e7d8b5987064f044bf7812 作为 SOURCE。用 CMake/Ninja 将其单线程静态 Release 库构建至 BUILD/zfp（目标 zfp，关闭 BUILD_SHARED_LIBS 和 ZFP_WITH_OPENMP，Release C 标志同上）。DATA 内放置 TCf48.bin.f32、Vf48.bin.f32、Wf48.bin.f32。以下命令在本实验目录执行，OUT 和 PRIVATE 使用新的目录。

```sh
python measure.py train --previous PREVIOUS --source SOURCE --build BUILD --data DATA --out OUT
python search.py OUT PRIVATE
python measure.py test --previous PREVIOUS --source SOURCE --build BUILD --data DATA --out OUT
```

第二步调用已登录的 Codex CLI 进行新搜索。仅复跑已冻结的留出内核时，将 raw/frozen.json 复制到 OUT 后直接执行第三步。固定输入的完整精度误差和压缩包大小见各 .quality 文件，时间与模型提案允许跨运行变化。
