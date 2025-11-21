#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
visualization.py

模擬結果的視覺化和後處理工具。
處理角度直方圖計算和繪圖。
"""

import numpy as np
import matplotlib.pyplot as plt
from config import DEG2RAD, RAD2DEG

# 配置 matplotlib 中文字體
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False  # 正常顯示負號


def compute_angular_histogram(theta_out,
                              max_theta_deg=90.0,
                              bin_size_deg=1.0):
    """
    將輸出極角（弧度）轉換為歸一化的角度直方圖。

    參數
    ----------
    theta_out : ndarray
        輸出極角（弧度）
    max_theta_deg : float
        直方圖的最大角度（度）
    bin_size_deg : float
        直方圖的分組大小（度）

    返回
    -------
    centers_deg : ndarray
        分組中心角度（度）
    intensity_norm : ndarray
        歸一化計數（最大值 = 1）
    """
    max_theta_rad = max_theta_deg * DEG2RAD
    bins_deg = np.arange(0.0, max_theta_deg + bin_size_deg, bin_size_deg)
    bins_rad = bins_deg * DEG2RAD

    hist, edges = np.histogram(theta_out, bins=bins_rad)
    
    # 計算分組中心（弧度）
    centers_rad = 0.5 * (edges[:-1] + edges[1:])
    centers_deg = centers_rad * RAD2DEG
    
    # 立體角修正：除以 sin(theta)
    # I(theta) ~ N(theta) / sin(theta)
    # 避免除以零（雖然 centers_rad[0] > 0，但為了安全）
    sin_theta = np.sin(centers_rad)
    sin_theta = np.maximum(sin_theta, 1e-6)  # 防止除以零
    
    hist_corrected = hist / sin_theta
    
    if hist_corrected.max() > 0:
        intensity_norm = hist_corrected / hist_corrected.max()
    else:
        intensity_norm = hist_corrected

    return centers_deg, intensity_norm


def plot_angular_distributions(results_list, output_file="angular_distributions.png"):
    """
    繪製多個透鏡高度的角度強度分布。

    參數
    ----------
    results_list : list of dict
        每個字典包含 'theta_out'、'meta'、'centers_deg'、'intensity_norm'
    output_file : str
        圖表的輸出檔名
    """
    plt.figure(figsize=(10, 6))
    colormap = ["tab:green", "tab:blue", "tab:red", "tab:orange", "tab:purple"]

    for idx, result in enumerate(results_list):
        h_um = result['meta']['height_um']
        aspect = result['meta']['aspect_ratio']
        centers_deg = result['centers_deg']
        intensity_norm = result['intensity_norm']

        plt.plot(centers_deg,
                 intensity_norm,
                 label=f"h = {h_um:.0f} μm (h/w = {aspect:.2f})",
                 color=colormap[idx % len(colormap)])

    plt.xlabel("極角 θ (度)", fontsize=12)
    plt.ylabel("歸一化強度 (a.u.)", fontsize=12)
    plt.title("不同微透鏡高度的角度強度分布", fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_file, dpi=300)
    plt.close()


def plot_forward_vs_aspect_ratio(aspect_ratios, forward_values, theta_forward_deg,
                                 output_file="forward_vs_aspect_ratio.png"):
    """
    繪製歸一化前向強度與長寬比的關係。

    參數
    ----------
    aspect_ratios : ndarray
        長寬比陣列 (h/w)
    forward_values : ndarray
        前向比例陣列
    theta_forward_deg : float
        前向收集半角（度）
    output_file : str
        圖表的輸出檔名
    """
    # 歸一化到最小長寬比
    forward_norm = forward_values / forward_values.min()

    plt.figure(figsize=(8, 6))
    plt.plot(aspect_ratios, forward_norm, "o-", linewidth=1.5, markersize=8)
    plt.xlabel("微透鏡長寬比 h/w", fontsize=12)
    plt.ylabel("歸一化前向強度 (a.u.)", fontsize=12)
    plt.title(f"前向收集 vs. 長寬比 (θ <= {theta_forward_deg:.1f}°)", fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_file, dpi=300)
    plt.close()


def save_histogram_csv(centers_deg, intensity_norm, height_um, output_dir="."):
    """
    將角度直方圖儲存為 CSV 檔案。

    參數
    ----------
    centers_deg : ndarray
        分組中心角度（度）
    intensity_norm : ndarray
        歸一化強度值
    height_um : float
        透鏡高度 (μm)
    output_dir : str
        CSV 檔案的輸出目錄
    """
    import os
    data = np.column_stack((centers_deg, intensity_norm))
    csv_name = os.path.join(output_dir, f"theta_hist_h{int(height_um)}um.csv")
    np.savetxt(csv_name,
               data,
               delimiter=",",
               header="theta_deg,normalized_intensity",
               comments="")
    return csv_name


def save_aspect_ratio_csv(aspect_ratios, forward_values, output_file="forward_vs_aspect_ratio.csv"):
    """
    將長寬比 vs 前向強度資料儲存為 CSV。

    參數
    ----------
    aspect_ratios : ndarray
        長寬比陣列 (h/w)
    forward_values : ndarray
        前向比例陣列
    output_file : str
        CSV 的輸出檔名
    """
    forward_norm = forward_values / forward_values.min()
    data = np.column_stack((aspect_ratios, forward_values, forward_norm))
    np.savetxt(output_file,
               data,
               delimiter=",",
               header="h_over_w,forward_fraction,forward_norm",
               comments="")
    return output_file


def plot_polar_angular_distribution(results_list, output_file="polar_angular_distribution.png"):
    """
    以極座標繪製角度強度分布（極化圖）。
    
    這會創建一個極化圖，顯示視角分布，
    其中角度代表從光軸的極角 θ，
    半徑代表歸一化強度。
    
    參數
    ----------
    results_list : list of dict
        每個字典包含 'theta_out'、'meta'、'centers_deg'、'intensity_norm'
    output_file : str
        圖表的輸出檔名
    """
    fig = plt.figure(figsize=(10, 10))
    ax = fig.add_subplot(111, projection='polar')
    
    colormap = ["tab:green", "tab:blue", "tab:red", "tab:orange", "tab:purple"]
    
    for idx, result in enumerate(results_list):
        h_um = result['meta']['height_um']
        aspect = result['meta']['aspect_ratio']
        centers_deg = result['centers_deg']
        intensity_norm = result['intensity_norm']
        
        # 將度數轉換為弧度以用於極化圖
        theta_rad = centers_deg * DEG2RAD
        
        # 繪製完整圓形（圍繞光軸對稱）
        # 通過鏡像資料創建 360 度模式
        theta_full = np.concatenate([theta_rad, np.pi - theta_rad[::-1], 
                                     np.pi + theta_rad, 2*np.pi - theta_rad[::-1]])
        intensity_full = np.concatenate([intensity_norm, intensity_norm[::-1],
                                        intensity_norm, intensity_norm[::-1]])
        
        ax.plot(theta_full, intensity_full,
                label=f"h = {h_um:.0f} μm (h/w = {aspect:.2f})",
                color=colormap[idx % len(colormap)],
                linewidth=2)
    
    # 配置極化圖
    ax.set_theta_zero_location('N')  # 0° 在頂部（光軸）
    ax.set_theta_direction(-1)  # 順時針
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("歸一化強度 (a.u.)", fontsize=12, labelpad=30)
    ax.set_title("極座標角度強度分布\n(視角模式)", 
                 fontsize=14, pad=20)
    ax.grid(True, alpha=0.3)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()


def plot_experimental_polar_plot(ax, results_list):
    """
    繪製類似實驗結果的極化圖（0-180度半圓，歸一化強度）。
    
    參數
    ----------
    ax : matplotlib axes (projection='polar')
        極座標軸
    results_list : list of dict
        模擬結果列表
    """
    print("Debug: Starting plot_experimental_polar_plot")
    
    # 設定極座標樣式
    ax.set_theta_zero_location("E")  # 0度在東（右）
    ax.set_theta_direction(1)        # 逆時針
    
    # 嘗試設定角度範圍（某些版本可能不支援，或需要特定順序）
    try:
        ax.set_thetamin(0)
        ax.set_thetamax(180)
    except Exception as e:
        print(f"Debug: Failed to set theta limits: {e}")
    
    # 設定網格和標籤
    ax.grid(True, linestyle='--', alpha=0.5)
    ax.set_rlabel_position(22.5)  # 徑向標籤位置
    ax.set_rmax(1.1)  # 固定徑向範圍
    ax.set_rticks([0.2, 0.4, 0.6, 0.8, 1.0])
    
    # 繪製 Lambertian 參考線 (cos θ)
    # 在此座標系中，90度是法線。Lambertian I = I0 * cos(theta - 90) = I0 * sin(theta)
    theta_ref = np.linspace(0, np.pi, 200)
    intensity_lambertian = np.sin(theta_ref)
    
    print(f"Debug: Plotting Lambertian line. Max intensity: {intensity_lambertian.max()}")
    ax.plot(theta_ref, intensity_lambertian, '--', color='orange', label='Lambertian', linewidth=2)
    
    # 繪製模擬結果
    colormap = ["tab:red", "tab:blue", "tab:green", "tab:purple", "tab:brown"]
    
    if not results_list:
        print("Debug: results_list is empty!")
    
    for idx, result in enumerate(results_list):
        h_um = result['meta']['height_um']
        centers_deg = result['centers_deg']
        intensity_norm = result['intensity_norm']
        
        print(f"Debug: Processing result {idx}, h={h_um}, data points={len(centers_deg)}")
        
        # 模擬角度 centers_deg 是從法線 (0度) 開始的夾角
        # 在此圖中，法線是 90度
        # 右半邊: 90 - theta
        # 左半邊: 90 + theta
        
        theta_sim_rad = centers_deg * DEG2RAD
        
        # 右半邊 (0 to 90 in simulation -> 90 to 0 in plot)
        theta_right = np.pi/2 - theta_sim_rad
        # 左半邊 (0 to 90 in simulation -> 90 to 180 in plot)
        theta_left = np.pi/2 + theta_sim_rad
        
        # 合併數據
        theta_combined = np.concatenate([theta_left[::-1], theta_right])
        intensity_combined = np.concatenate([intensity_norm[::-1], intensity_norm])
        
        # 過濾
        mask = (theta_combined >= 0) & (theta_combined <= np.pi)
        
        ax.plot(theta_combined[mask], intensity_combined[mask], 
                label=f'h = {h_um:.0f} μm', 
                color=colormap[idx % len(colormap)],
                linewidth=2)
    
    # 設定標題和圖例
    ax.set_title("角度強度分布 (歸一化)", y=1.08, fontsize=12)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=9)
