# zfp-evolve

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
