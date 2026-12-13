#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Upkie 实验0：PyBullet 平衡仿真、参数对比与状态曲线。

运行示例：
    python exp0_balance.py --gui --tag baseline --duration 8
    python exp0_balance.py --sweep

输出：
    results/<tag>_states.csv    每个控制周期的状态数据
    results/<tag>_states.png    俯仰角、基座高度、俯仰角速度、控制量曲线
    results/compare_states.png  扫参对比图（--sweep）
"""

from __future__ import annotations

import argparse
import csv
import os
from dataclasses import dataclass
from pathlib import Path

# 把 matplotlib 字体缓存放到脚本目录，避免写入用户目录时被权限拦截
os.environ.setdefault(
    "MPLCONFIGDIR", str(Path(__file__).resolve().parent / ".matplotlib")
)

import gymnasium as gym
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pybullet

import upkie.envs

upkie.envs.register()

# 让图中的中文正常显示（Windows 自带微软雅黑）
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


@dataclass
class Config:
    tag: str
    frequency: float = 200.0
    kp: float = 10.0
    k_position: float = 1.0
    kd: float = 0.1
    k_velocity: float = 0.1
    duration: float = 8.0
    seed: int = 42


def run_once(cfg: Config, gui: bool = False, outdir: Path = Path("results")):
    """跑一次仿真，返回记录数据和是否摔倒。"""
    outdir.mkdir(parents=True, exist_ok=True)
    n_steps = int(cfg.duration * cfg.frequency)
    data = {
        "time_s": [],
        "pitch_deg": [],
        "height_m": [],
        "pitch_rate_deg_s": [],
        "ground_position_m": [],
        "ground_velocity_m_s": [],
        "action_m_s": [],
    }
    fell = False

    with gym.make(
        "Upkie-PyBullet-Pendulum",
        frequency=cfg.frequency,
        gui=gui,
    ) as env:
        observation, info = env.reset(seed=cfg.seed)

        for step in range(n_steps):
            pitch, ground_position, pitch_rate, ground_velocity = map(
                float, observation
            )

            # 轮式倒立摆的 PD 控制：动作 = 期望地面速度
            action = (
                cfg.kp * pitch
                + cfg.k_position * ground_position
                + cfg.kd * pitch_rate
                + cfg.k_velocity * ground_velocity
            )
            action = float(np.clip(action, -0.99, 0.99))

            observation, _, terminated, truncated, info = env.step(
                np.array([action], dtype=np.float64)
            )

            # spine_observation 不含基座高度，直接向 PyBullet 查询基座位姿
            base_position, _ = pybullet.getBasePositionAndOrientation(
                env.unwrapped.backend.robot_id
            )
            height = float(base_position[2])

            data["time_s"].append((step + 1) / cfg.frequency)
            data["pitch_deg"].append(np.degrees(pitch))
            data["height_m"].append(height)
            data["pitch_rate_deg_s"].append(np.degrees(pitch_rate))
            data["ground_position_m"].append(ground_position)
            data["ground_velocity_m_s"].append(ground_velocity)
            data["action_m_s"].append(action)

            if terminated or truncated:
                fell = bool(terminated)
                break

    save_csv(data, outdir / f"{cfg.tag}_states.csv")
    plot_single(data, cfg, outdir / f"{cfg.tag}_states.png", fell)
    print(summarize(data, cfg, fell))
    return data, fell


def save_csv(data: dict, path: Path) -> None:
    keys = list(data.keys())
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(keys)
        writer.writerows(zip(*(data[key] for key in keys)))


def summarize(data: dict, cfg: Config, fell: bool) -> str:
    if not data["time_s"]:
        return f"[{cfg.tag}] 没有记录到数据"
    pitch = np.asarray(data["pitch_deg"], dtype=float)
    height = np.asarray(data["height_m"], dtype=float)
    duration = data["time_s"][-1]
    return (
        f"[{cfg.tag}] f={cfg.frequency:g} Hz, kp={cfg.kp:g}, "
        f"kd={cfg.kd:g} | duration={duration:.2f}s, fell={fell}, "
        f"max|pitch|={np.max(np.abs(pitch)):.2f} deg, "
        f"RMS(pitch)={np.sqrt(np.mean(pitch**2)):.2f} deg, "
        f"height=[{np.nanmin(height):.3f}, {np.nanmax(height):.3f}] m"
    )


def plot_single(data: dict, cfg: Config, path: Path, fell: bool) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), sharex=True)
    t = data["time_s"]

    axes[0, 0].plot(t, data["pitch_deg"], label="俯仰角")
    axes[0, 0].axhline(0.0, color="0.7", linewidth=0.8)
    axes[0, 0].set_ylabel("俯仰角 (deg)")
    axes[0, 0].legend()

    axes[0, 1].plot(t, data["height_m"], label="基座高度")
    axes[0, 1].set_ylabel("基座高度 (m)")
    axes[0, 1].legend()

    axes[1, 0].plot(t, data["pitch_rate_deg_s"], label="俯仰角速度")
    axes[1, 0].axhline(0.0, color="0.7", linewidth=0.8)
    axes[1, 0].set_ylabel("俯仰角速度 (deg/s)")
    axes[1, 0].set_xlabel("时间 (s)")
    axes[1, 0].legend()

    axes[1, 1].plot(t, data["action_m_s"], label="控制量（期望地面速度）")
    axes[1, 1].set_ylabel("控制量 (m/s)")
    axes[1, 1].set_xlabel("时间 (s)")
    axes[1, 1].legend()

    for axis in axes.ravel():
        axis.grid(alpha=0.3)

    title = (
        f"Upkie 实验0 | {cfg.tag} | {cfg.frequency:g} Hz, "
        f"kp={cfg.kp:g}, kd={cfg.kd:g}"
    )
    if fell:
        title += "（曲线在摔倒处结束）"
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_sweep(results: list, path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6), sharex=True)
    panels = [
        ("pitch_deg", "俯仰角 (deg)"),
        ("height_m", "基座高度 (m)"),
        ("pitch_rate_deg_s", "俯仰角速度 (deg/s)"),
    ]

    for tag, data, fell in results:
        label = f"{tag}（摔倒）" if fell else tag
        for axis, (key, _) in zip(axes, panels):
            axis.plot(data["time_s"], data[key], label=label)

    for axis, (_, ylabel) in zip(axes, panels):
        axis.set_xlabel("时间 (s)")
        axis.set_ylabel(ylabel)
        axis.grid(alpha=0.3)
        axis.legend(fontsize=8)

    fig.suptitle("Upkie 实验0：单参数对比（baseline vs 只改一个参数）")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Upkie 实验0 平衡仿真")
    parser.add_argument("--tag", default="baseline", help="本次运行的标签")
    parser.add_argument("--frequency", type=float, default=200.0, help="仿真频率 Hz")
    parser.add_argument("--kp", type=float, default=10.0, help="俯仰角增益")
    parser.add_argument(
        "--k-position", type=float, default=1.0, help="地面位置增益"
    )
    parser.add_argument("--kd", type=float, default=0.1, help="俯仰角速度增益")
    parser.add_argument(
        "--k-velocity", type=float, default=0.1, help="地面速度增益"
    )
    parser.add_argument("--duration", type=float, default=8.0, help="仿真时长 s")
    parser.add_argument("--gui", action="store_true", help="打开 PyBullet 窗口")
    parser.add_argument(
        "--sweep",
        action="store_true",
        help="跑 baseline/kp16/kd0/freq100 四组并画对比图",
    )
    parser.add_argument("--outdir", default="results", help="输出目录")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    outdir = Path(args.outdir)

    if args.sweep:
        configs = [
            Config("baseline", 200.0, 10.0, 1.0, 0.1, 0.1, args.duration),
            Config("kp16", 200.0, 16.0, 1.0, 0.1, 0.1, args.duration),
            Config("kd0", 200.0, 10.0, 1.0, 0.0, 0.1, args.duration),
            Config("freq100", 100.0, 10.0, 1.0, 0.1, 0.1, args.duration),
        ]
        results = []
        for cfg in configs:
            data, fell = run_once(cfg, gui=False, outdir=outdir)
            results.append((cfg.tag, data, fell))
        comparison = outdir / "compare_states.png"
        plot_sweep(results, comparison)
        print(f"\nComparison figure saved: {comparison.resolve()}")
        return

    cfg = Config(
        tag=args.tag,
        frequency=args.frequency,
        kp=args.kp,
        k_position=args.k_position,
        kd=args.kd,
        k_velocity=args.k_velocity,
        duration=args.duration,
    )
    run_once(cfg, gui=args.gui, outdir=outdir)


if __name__ == "__main__":
    main()
