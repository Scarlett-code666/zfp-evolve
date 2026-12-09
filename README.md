# zfp-evolve

本仓库用候选生成、编译和实测筛选来优化科学数据压缩器 zfp。主分支包含三维编码补丁、自适应压缩器和 FastEvolve 试验；统计量守恒与多模型实验的代码和原始计时保存在表中链接的实验分支提交。

## 各阶段进展

| 阶段 | 做了什么 | 对照结果 |
| --- | --- | --- |
| 主线 · 编码吞吐 | 用 ARM NEON 提取三维块的位平面，跳过逐位扫描。 | M1 上 16 个留出工况，相对 zfp 1.0.1 原版吞吐提升 **45.5%**，相对 NEON 种子再提升 **13.1%**，码流逐字节一致。[原版对照](results/holdout-vs-upstream.csv) · [种子对照](results/holdout-vs-seed.csv) |
| 主线 · 等误差体积 | 逐块选择预测方式、布局和容差，解码检查后保留最短表示。 | 相对原生 zfp，12 个留出工况的完整文件合计减少 **7.12%**，9 组变小，3 组回退原生格式。编码需要多次试压。[逐组大小与误差](results/size-holdout.csv) |
| Stage 3 · 统计量守恒编码 | `direct_recon` 在编码过程中直接重建数据，省去计算校正参数所需的一次解码，同时校验逐点误差、总和与平方和漂移。 | M1 新数据相对 `fast_fit` 的编码加速为 **1.2266×**、往返加速为 **1.1642×**，24/24 次校正输出逐位一致。六个 Isabel 工况均提速，Nyx 两档为 0.9727× 和 1.0390×。[消融实验](https://github.com/Scarlett-code666/zfp-evolve/tree/7dee1d3/experiments/stage3-m1-encode-2026-12-08) · [新数据复测](https://github.com/Scarlett-code666/zfp-evolve/blob/d217c2a/experiments/m1-fresh-data-2026-12-09/REPORT.txt) |
| Stage 4 · M1 反馈对照 | 让 Sol 在有、无训练计时反馈的条件下选择校正解码内核，并验证显式 NEON 实现。 | 三组配对试验中，两臂各组选中同一内核。显式 NEON 相对分开解码和校正快 **5.45%**，相对已有融合基线 `phase1_rows` 为 **0.99917×**。[M1 报告](https://github.com/Scarlett-code666/zfp-evolve/blob/960d382/experiments/stage4-m1-llm-neon-2026-12-08/REPORT.txt) |
| Stage 4 · x86 多模型 | 比较 Astra、Sol、Luna 独立提案，以及 Astra→Sol、Astra→Luna 接力提案。 | Astra 在温度训练场胜出；Sol 相对 `phase1_rows` 在气压留出场及追加风速场分别达到 **1.0337×、1.0133×**，在温度场为 0.9577×。371 条计时记录通过逐位校验；每组仅采样一个提案。[五组结果与原始计时](https://github.com/Scarlett-code666/zfp-evolve/tree/5eb60f53b66b36fb23685acb3e2fe4400fd662d2/experiments/stage4-astra-luna-x86-2026-12-09) |
| FastEvolve · 块形状搜索 | 从主线自适应策略出发，评估六个新块形状，再选一个互补形状做双路试压。 | 单形状保留原种子。双形状在三个数据集的原留出区、新区域分别额外省 **0.303%、0.275%**，编码耗时增加 **19.0%、18.3%**。默认仍用单形状。[方法、原始数据与复跑命令](experiments/fastevolve-size-2026-12-09/README.md) |

吞吐、文件体积、守恒编码和校正解码分别使用各自的基线。表中加速比大于 1 表示更快，各阶段的百分比应独立解读。

### 下一轮拟验证：相同搜索成本下，模型接力是否值得？

Stage 4 的每组模型只提出一个候选。下一轮可借鉴 Strong-First Parallel Greedy Search：开几条独立搜索链，每条链都从本链通过校验且实测最快的版本继续修改。先比较同一模型的单链与多链，再固定链数比较 Sol 全程、Astra 全程、Astra→Sol 和 Sol→Luna；将 FastEvolve 加入同一评测器作为进化搜索对照。每组从同一内核出发，使用相同的训练字段和多个随机种子。

分别按尝试数和模型成本绘制最佳训练速度曲线，记录输入、缓存与输出 token、失败调用和编译评测耗时；用独立字段复测预算内选出的冻结版本，比较相对 `phase1_rows` 的解码速度和逐位正确性。原论文在四条链中各用强模型完成前 30 次尝试，再交给较低成本模型；zfp 的切换点需在开发集上确定。这是待验证的设计。[论文第 7.3 节](https://arxiv.org/html/2612.04951v1#S7.SS3)

## 等误差下减少存储体积

第二轮 AlphaEvolve 风格的本地搜索以文件字节数为目标。开发集选出的策略按 `4×24×24` 切块，对每块比较原值、减去中心值和减去局部仿射趋势三种输入，以及 3D、三种方向的 2D 切片和 1D 布局。编码时尝试不同的 zfp 容差并逐块解码检查，保存通过检查的最短表示。自适应文件由 `adaptive.py` 解码。若整份自适应文件更大或有块未通过误差检查，则输出原生 zfp 文件。

验证使用 Miranda、Nyx、SCALE-LETKF 和 Hurricane Isabel 的四个 SDRBench 三维留出区域，每个区域测试极差的 `10⁻³`、`10⁻⁴` 和 `10⁻⁵` 三个绝对误差上限。每组先在六档设置中选出满足上限且文件最小的原生 zfp，再将其**实测最大绝对误差**作为自适应版的上限。比较包含文件头、块记录和预测参数的实际完整字节数。

12 组文件从 **3,250,544** 字节降到 **3,019,055** 字节，总体减少 **7.12%**。9 组变小，另外 3 组保留原生 zfp 文件。各组节省 0%–31.06%，最大的收益出现在 SCALE-LETKF 温度场的 `10⁻³` 设置。所有自适应结果的最大绝对误差都在对应原生结果的实测上限内。编码需要多次试压和解压检查。

[逐组结果](results/size-holdout.csv) · [开发集候选与得分](results/size-search.json)

在完成下方的 zfp 构建后，使用一个三维 `float32` 或 `float64` NumPy 数组进行压缩和解压。Linux 构建用 `libzfp.so`。

```sh
python adaptive.py --library build/lib/libzfp.dylib compress field.npy field.zfa --abs-error 0.001
python adaptive.py --library build/lib/libzfp.dylib decompress field.zfa restored.npy
python verify_adaptive.py build/lib/libzfp.dylib
python evolve_size.py --library build/lib/libzfp.dylib --manifest /path/to/data/sdrbench.json --output size-run
```

## 三维压缩吞吐优化

加速 zfp 1.0.1 三维块的位平面编码。最终补丁保留了种子版按 16 个系数分组的 AArch64 NEON 位平面提取，并用尾零计数跳过逐位扫描。对每个非零组，一次写入组标志和随后的一元码。限码率路径按剩余预算截断，最后一个系数的隐式位沿用 zfp 的规则。

开发过程采用 AlphaEvolve 风格的候选生成、自动评估和选择。Codex 编写了候选变换和本地搜索器，搜索器编译并测量不同的 NEON 分组宽度和批量写入路径。开发集用于选择和复测，留出集只用于验证选定版本。本实验使用本地搜索器执行。[AlphaEvolve 论文](https://arxiv.org/abs/2506.13131)

## 结果

Apple M1 上使用 Apple Clang 17 和 Release 构建。在 Nyx、Miranda、SCALE-LETKF 和 Hurricane Isabel 的四个留出区域上，分别测试固定绝对误差、固定码率、固定精度和无损模式。每组交替测量两个版本各 51 次，取压缩时间中位数。吞吐为未压缩字节数除以压缩时间，读取数据和解压在计时之外。

| 对照版本 | 16 组吞吐提升的几何平均 | 单组范围 |
| --- | ---: | ---: |
| zfp 1.0.1 原版 | 45.5% | 16.0%–60.4% |
| NEON 种子版 | 13.1% | 0.1%–23.3% |

两组对照中，压缩码流逐字节一致，交叉解压结果一致。固定绝对误差测试使用各区域数据极差的 0.001 倍作为上限，全部实测误差均在上限内。默认 64 位码流构建和 8 位码流构建各通过 520 组整数截断对照，涵盖部分块、稀疏数据和每块 1–130 位的预算。

[搜索记录](results/search.json) · [原版对照](results/holdout-vs-upstream.csv) · [种子对照](results/holdout-vs-seed.csv)

## 构建

从 [LLNL zfp 1.0.1](https://github.com/LLNL/zfp/releases/tag/1.0.1) 下载并解压源码。以下命令在本仓库根目录执行。

```sh
cp -R zfp-1.0.1 zfp-optimized
patch -p1 -d zfp-optimized < optimized.patch
cmake -S zfp-optimized -B build -DCMAKE_BUILD_TYPE=Release -DZFP_WITH_OPENMP=OFF
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

## 重跑搜索

需要 Python 和 NumPy。将 `sdrbench.json` 放到四个数据文件的目录。清单记录每个文件的公开下载地址、校验值、原始形状和裁剪坐标。

```sh
python evolve.py --source zfp-1.0.1 --manifest /path/to/data/sdrbench.json --output run
```

搜索输出包含选中补丁、开发集评分和留出集对照。也可以直接对两份共享库重跑整数截断测试。

```sh
python verify_rates.py /path/to/upstream/libzfp.dylib /path/to/optimized/libzfp.dylib
```

zfp 补丁基于 LLNL 的 BSD 3-Clause 授权源码，见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
