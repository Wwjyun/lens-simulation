#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
main.py

微透鏡光線追蹤模擬的主程式入口。
可以在 GUI 模式或命令列模式下執行。
"""

import sys
import argparse
import numpy as np

from config import SimulationConfig
from simulation import simulate_microlens
from visualization import (
    compute_angular_histogram,
    plot_angular_distributions,
    plot_polar_angular_distribution,
    plot_forward_vs_aspect_ratio,
    save_histogram_csv,
    save_aspect_ratio_csv
)


def run_cli_simulation(config):
    """
    在命令列模式下執行模擬。
    
    參數
    ----------
    config : SimulationConfig
        模擬配置
    """
    print("=" * 60)
    print("微透鏡光線追蹤模擬")
    print("=" * 60)
    print(f"孔徑直徑: {config.aperture_um} μm")
    print(f"透鏡高度: {config.heights_um} μm")
    print(f"光線數量: {config.num_rays}")
    print(f"前向角度: {config.theta_forward_deg}°")
    print(f"材料: n_chip={config.materials.n_chip}, "
          f"n_lens={config.materials.n_lens}, n_air={config.materials.n_air}")
    print("=" * 60)
    
    rng = np.random.default_rng(seed=config.random_seed)
    
    results = []
    aspect_ratios = []
    forward_values = []
    
    for h_um in config.heights_um:
        print(f"\n模擬 h = {h_um:.1f} μm...")
        
        theta_out, fwd_frac, meta = simulate_microlens(
            height_um=h_um,
            aperture_um=config.aperture_um,
            num_rays=config.num_rays,
            theta_forward_deg=config.theta_forward_deg,
            materials=config.materials,
            led_thickness=config.led_thickness,
            rng=rng
        )
        
        aspect = meta["aspect_ratio"]
        aspect_ratios.append(aspect)
        forward_values.append(fwd_frac)
        
        print(f"  透鏡高度 h = {h_um:.1f} μm, h/w = {aspect:.3f}")
        print(f"  逃逸光線數      = {meta['num_rays_escaped']}")
        print(f"  前向比例  (θ <= {config.theta_forward_deg:.1f}°) = {fwd_frac:.4f}")
        print("-" * 50)
        
        centers_deg, intensity_norm = compute_angular_histogram(
            theta_out,
            max_theta_deg=config.max_theta_deg,
            bin_size_deg=config.bin_size_deg
        )
        
        results.append({
            'theta_out': theta_out,
            'forward_fraction': fwd_frac,
            'meta': meta,
            'centers_deg': centers_deg,
            'intensity_norm': intensity_norm
        })
        
        # 將直方圖儲存為 CSV
        csv_name = save_histogram_csv(centers_deg, intensity_norm, h_um)
        print(f"  角度直方圖已儲存至: {csv_name}")
    
    # 繪製角度分布
    plot_angular_distributions(results, "angular_distributions.png")
    print("\n角度分布圖已儲存至: angular_distributions.png")
    
    # 繪製極座標角度分布
    plot_polar_angular_distribution(results, "polar_angular_distribution.png")
    print("極座標角度分布圖已儲存至: polar_angular_distribution.png")
    
    # 繪製前向 vs 長寬比
    aspect_ratios = np.array(aspect_ratios)
    forward_values = np.array(forward_values)
    
    plot_forward_vs_aspect_ratio(
        aspect_ratios,
        forward_values,
        config.theta_forward_deg,
        "forward_vs_aspect_ratio.png"
    )
    print("前向 vs 長寬比圖已儲存至: forward_vs_aspect_ratio.png")
    
    # 將長寬比資料儲存為 CSV
    csv_file = save_aspect_ratio_csv(aspect_ratios, forward_values)
    print(f"前向 vs 長寬比資料已儲存至: {csv_file}")
    
    print("\n" + "=" * 60)
    print("模擬完成！")
    print("=" * 60)


def main():
    """主程式入口。"""
    parser = argparse.ArgumentParser(
        description="微透鏡光線追蹤模擬",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  # 執行 GUI 模式（預設）
  python main.py
  
  # 以預設參數執行 CLI 模式
  python main.py --cli
  
  # 以自訂參數執行 CLI 模式
  python main.py --cli --heights 20,40,60 --aperture 100 --rays 100000
        """
    )
    
    parser.add_argument(
        '--cli',
        action='store_true',
        help='以命令列模式執行（預設：GUI 模式）'
    )
    
    parser.add_argument(
        '--heights',
        type=str,
        default='25.0,45.0,75.0',
        help='以逗號分隔的透鏡高度（μm）（預設：25.0,45.0,75.0）'
    )
    
    parser.add_argument(
        '--aperture',
        type=float,
        default=80.0,
        help='透鏡孔徑直徑（μm）（預設：80.0）'
    )
    
    parser.add_argument(
        '--rays',
        type=int,
        default=80000,
        help='蒙地卡羅光線數量（預設：80000）'
    )
    
    parser.add_argument(
        '--forward-angle',
        type=float,
        default=20.0,
        help='前向收集半角（度）（預設：20.0）'
    )
    
    parser.add_argument(
        '--led-thickness',
        type=float,
        default=5.0,
        help='LED 厚度（μm）（預設：5.0）'
    )
    
    parser.add_argument(
        '--seed',
        type=int,
        default=12345,
        help='隨機種子以確保可重現性（預設：12345）'
    )
    
    args = parser.parse_args()
    
    if args.cli:
        # CLI 模式
        config = SimulationConfig()
        config.heights_um = [float(h.strip()) for h in args.heights.split(',')]
        config.aperture_um = args.aperture
        config.num_rays = args.rays
        config.theta_forward_deg = args.forward_angle
        config.led_thickness = args.led_thickness
        config.random_seed = args.seed
        
        run_cli_simulation(config)
    else:
        # GUI 模式
        try:
            from gui import run_gui
            run_gui()
        except ImportError as e:
            print(f"錯誤：無法匯入 GUI 模組：{e}")
            print("請安裝 PyQt6：pip install PyQt6")
            sys.exit(1)


if __name__ == "__main__":
    main()
