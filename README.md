# Upkie 双足轮腿机器人 实验0

本仓库是《双足轮腿机器人仿真入门》实验0的提交材料：在 PyBullet 中运行 Upkie 轮腿机器人，修改平衡控制参数，记录状态曲线并对比。

## 1. 实验环境

- Windows 11
- Miniforge3（conda 26.9.4）
- Python 3.12.16
- upkie 13.2.0、pybullet 3.25、gymnasium 1.3.0、matplotlib 3.11.2
- numpy 2.5.5、scipy 1.18.1
- BLAS 后端：OpenBLAS（不要用 MKL，见第 6 节）

### 安装

在 Miniforge Prompt 中执行：

```bat
cd /d C:\Users\25563\Documents\机器人
conda env create -f environment.yml
conda activate upkie
python fix_upkie_windows.py
```

如果环境已经存在，只更新依赖：

```bat
conda activate upkie
conda env update -n upkie -f environment.yml --prune
python fix_upkie_windows.py
```

## 2. 运行实验

生成四组对比数据、曲线和对比图：

```bat
python exp0_balance.py --sweep --duration 8
```

输出在 `results/`：

- `baseline_states.csv` / `baseline_states.png`
- `kp16_states.csv` / `kp16_states.png`
- `kd0_states.csv` / `kd0_states.png`
- `freq100_states.csv` / `freq100_states.png`
- `compare_states.png`

## 3. 控制律与参数

轮式倒立摆的 PD 控制：

```text
action = kp * pitch
       + k_position * ground_position
       + kd * pitch_rate
       + k_velocity * ground_velocity
```

`action` 是期望地面速度，最后裁剪到 `[-0.99, 0.99]` m/s。

| 参数 | 含义 | baseline |
| --- | --- | --- |
| `frequency` | 仿真/控制频率（Hz） | 200 |
| `kp` | 俯仰角增益 | 10.0 |
| `k_position` | 地面位置增益 | 1.0 |
| `kd` | 俯仰角速度增益 | 0.1 |
| `k_velocity` | 地面速度增益 | 0.1 |

每组只改一个参数，其余保持 baseline；仿真 8 秒，随机种子 42。

## 4. 实验结果

| 组别 | frequency (Hz) | kp | kd | max\|pitch\| (deg) | RMS(pitch) (deg) | 基座高度 (m) | 是否摔倒 |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| baseline | 200 | 10 | 0.1 | 0.92 | 0.27 | 0.557–0.600 | 否 |
| kp16 | 200 | 16 | 0.1 | 0.91 | 0.20 | 0.557–0.600 | 否 |
| kd0 | 200 | 10 | 0 | 0.91 | 0.33 | 0.557–0.600 | 否 |
| freq100 | 100 | 10 | 0.1 | 0.87 | 0.25 | 0.557–0.599 | 否 |

结论：

- `kp` 从 10 增大到 16 后，俯仰角 RMS 从 0.27° 降到 0.20°，姿态更稳。
- 去掉俯仰角速度阻尼（`kd=0`）后，RMS 从 0.27° 升到 0.33°，摆动更明显。
- 控制频率从 200 Hz 降到 100 Hz 后仍能保持平衡，但响应和曲线细节有变化。
- 四组在 8 秒内都没有摔倒；差异主要体现在俯仰角波动和恢复过程，适合用曲线对比。

## 5. 文件说明

| 文件 | 说明 |
| --- | --- |
| `exp0_balance.py` | 平衡仿真主程序；支持 `--gui`、`--sweep`、单参数覆盖 |
| `fix_upkie_windows.py` | 修复 Upkie 在 Windows 上缺少 `fcntl` 的问题 |
| `environment.yml` | conda 环境定义（含 OpenBLAS 后端） |

## 6. Windows 兼容性说明

1. Upkie 的 `upkie/utils/joystick.py` 默认导入 Linux 专用的 `fcntl`。在 Windows 上会报：

   ```text
   ModuleNotFoundError: No module named 'fcntl'
   ```

   `fix_upkie_windows.py` 会给该文件打一个幂等的兼容补丁；补丁后 `import upkie` 正常。

2. conda 默认可能选择 MKL 版 BLAS，在本机执行 `numpy` 矩阵乘法时会以 `0xC06D007F` 崩溃。`environment.yml` 已固定 `libblas/libcblas/liblapack` 为 OpenBLAS 变体；如果旧环境仍有问题，执行：

   ```bat
   conda install -n upkie -c conda-forge "libblas=*=*openblas" "libcblas=*=*openblas" "liblapack=*=*openblas" -y
   ```

3. 运行官方示例时如遇 `UnicodeEncodeError`（GBK 编码），先执行：

   ```bat
   set PYTHONUTF8=1
   ```


