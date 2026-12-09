# FastEvolve 块形状搜索

本次试验从主线已经选出的 `4×24×24` 块形状出发，考察固定误差上限下还能节省多少完整文件字节。六个新形状的开发集总字节数都高于种子。保留种子并增加一个互补形状后，原留出区再省 0.303%，新区域再省 0.275%，对应编码耗时分别增加 19.0% 和 18.3%。

## 方法与结果

原实验使用 Windows x86-64、GCC 16.1、Release 版 zfp 1.0.1（关闭 OpenMP）、Python 3.14.6、NumPy 2.5.5 和 [FastEvolve 0.8.3 的固定修订](https://github.com/tiagomonteiro0715/fastevolve/tree/8713884fc225f19442eb56acec0eb86912e95bc1)。FastEvolve 控制器采样父代并评估候选，当前 Codex 会话通过标准输入提交六组块尺寸。回放使用保存的提案，无需模型服务。

输入为 Miranda 密度、SCALE-LETKF 温度和 Hurricane Isabel 气压。实验校验三个输入文件的 SHA-256，各区域分别测试数据极差的 10⁻³、10⁻⁴ 和 10⁻⁵。Nyx 的原始密度文件当时未能下载，本地 log10 数据没有参与。每个工况都以通过用户误差界的原生 zfp 参考码流的**实测最大绝对误差**作为自适应编码的上限。[数据来源、摘要与裁剪坐标](pilot-01/manifest.json)

1. **单形状搜索。** 固定布局、预测器和容差搜索参数，只改变块尺寸。九个开发工况中，种子共 2,061,832 B。最接近的候选 `4×20×24` 仍多 648 B，所以留出评估沿用种子。[提案顺序](pilot-01/proposals.json) · [逐候选开发结果](pilot-01/history.json) · [单形状留出结果](pilot-01/holdout.csv)
2. **双形状试压。** 对每个开发工况取种子和一个候选中较小的文件，再按总字节数选出第二个形状 `4×48×48`。组合开发总量为 2,058,448 B。冻结后，在原留出区及沿 x 轴与开发区、原留出区均无重叠的同尺寸新区域评测。编码端用两个线程试压，输出较短的完整码流。[冻结策略](paired-01/frozen.json) · [评测区域](paired-01/manifest.json)

| 区域（各 9 个工况） | 单形状 | 双形状 | 额外节省 | 变小工况 | 单形状 / 双形状编码耗时 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 原留出区 | 2,269,816 B | 2,262,944 B | 6,872 B（0.303%） | 4/9 | 2.622 / 3.121 s（+19.0%） |
| 新区域 | 2,100,768 B | 2,094,984 B | 5,784 B（0.275%） | 3/9 | 2.363 / 2.795 s（+18.3%） |

同一工况的两种策略交错运行三次。表中耗时为九个工况各自取中位数后求和，覆盖已准备好原生参考码流后的自适应编码。108 条记录均通过解码误差和完整文件大小检查。这些百分比以主线自适应策略为基线，仓库首页的 7.12% 以原生 zfp 为基线。[逐次计时、文件大小与误差](paired-01/timings.csv)

## 复跑

在仓库根目录执行。准备好 Python 3.12+、zfp 1.0.1 共享库和清单中的三个 SDRBench 文件。将数据文件放在同一目录，或保留 `SDRBENCH-*/*/文件名` 的解压结构。把命令中的 `DATA_DIR` 和 `ZFP_LIBRARY` 换成实际路径。Windows 使用 `libzfp.dll`，Linux 使用 `libzfp.so`，macOS 使用 `libzfp.dylib`。

```sh
python -m pip install "numpy==2.5.5" "fastevolve @ git+https://github.com/tiagomonteiro0715/fastevolve.git@8713884fc225f19442eb56acec0eb86912e95bc1"
python experiments/fastevolve-size-2026-12-09/trial.py --data DATA_DIR --library ZFP_LIBRARY --replay experiments/fastevolve-size-2026-12-09/pilot-01/proposals.json --output replay-pilot
python experiments/fastevolve-size-2026-12-09/paired.py replay-pilot replay-paired --library ZFP_LIBRARY
```

每次使用新的输出目录。第二条命令会核验三个文件并生成含本机路径的运行清单；第三条命令读取新生成的清单。归档中的清单保留文件名、摘要、来源和区域坐标。可用开发集字节数、冻结形状、留出区及新区域字节数核对回放结果，耗时取决于机器与负载。
