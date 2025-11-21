#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
structure_diagram.py

繪製微透鏡結構示意圖
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Rectangle, Wedge
from geometry import spherical_cap_parameters


def plot_structure_diagram(ax, config):
    """
    繪製微透鏡結構剖面圖（x-z 平面）
    風格：灰色基板 + 藍色 LED + 淺藍色半球透鏡
    
    參數：
        ax: matplotlib axes
        config: SimulationConfig 實例
    """
    # 清空畫布
    ax.clear()
    
    # 取得參數
    height_um = config.heights_um[0] if config.heights_um else 45.0
    aperture_um = config.aperture_um
    z_emit = config.z_emit
    led_x = config.led_size_x
    led_y = config.led_size_y
    wavelength = config.wavelength_nm
    
    # 計算球冠參數
    R_um, zc_um = spherical_cap_parameters(height_um, aperture_um)
    
    # 設定繪圖範圍
    x_max = max(aperture_um * 0.8, R_um * 1.2)
    z_max = height_um * 1.3
    base_z = -10 # 基板頂部位置
    
    # 調整 z_emit 顯示邏輯：
    # 如果 z_emit 在基板上，則以此為準。
    # 為了視覺美觀，我們假設基板在 z=z_emit - led_y/2
    # 或者固定基板位置，調整 LED 位置
    
    # 根據用戶參考圖，LED 應該坐在基板上
    # 我們將 LED 底部設為基板頂部
    led_bottom = z_emit - led_y/2
    
    # 為了讓圖好看，我們設定視圖範圍
    ax.set_xlim(-x_max, x_max)
    ax.set_ylim(led_bottom - 10, z_max)
    ax.set_aspect('equal')
    
    # 1. 繪製基板（灰色平面）
    # 基板從 LED 底部開始向下延伸
    base_rect = Rectangle(
        (-x_max * 1.5, led_bottom - 20),
        x_max * 3, 20,
        facecolor='#808080', # 灰色
        edgecolor='none',
        alpha=1.0,
        label='基板',
        zorder=1
    )
    ax.add_patch(base_rect)
    
    # 2. 繪製 LED 晶片（藍色）
    led_rect = Rectangle(
        (-led_x/2, led_bottom),
        led_x, led_y,
        facecolor='#2962FF', # 鮮豔藍色
        edgecolor='#0039CB',
        linewidth=1,
        label=f'LED ({led_x:.0f}x{led_y:.0f})',
        zorder=3
    )
    ax.add_patch(led_rect)
    
    # 3. 繪製透鏡（淺藍色半透明）
    # 計算角度
    theta_half = np.arcsin(aperture_um / (2 * R_um))
    theta1_deg = 90 - np.degrees(theta_half)
    theta2_deg = 90 + np.degrees(theta_half)
    
    # 填充
    lens_wedge = Wedge(
        (0, zc_um),
        R_um,
        theta1_deg, theta2_deg,
        facecolor='#E1F5FE', # 極淺藍色
        edgecolor='none',
        alpha=0.6,
        label='透鏡',
        zorder=4
    )
    ax.add_patch(lens_wedge)
    
    # 輪廓（稍微深一點的藍色）
    arc = Arc(
        (0, zc_um),
        2 * R_um, 2 * R_um,
        angle=0,
        theta1=theta1_deg,
        theta2=theta2_deg,
        color='#81D4FA',
        linewidth=2,
        zorder=5
    )
    ax.add_patch(arc)
    
    # 透鏡底部線
    ax.plot([-aperture_um/2, aperture_um/2], [0, 0], 
            color='#81D4FA', linewidth=2, zorder=5)
            
    # 4. 尺寸標註
    # 高度 h
    x_arrow = aperture_um/2 + 5
    ax.annotate('', xy=(x_arrow, height_um), xytext=(x_arrow, 0),
                arrowprops=dict(arrowstyle='<->', color='red', lw=1.5))
    ax.text(x_arrow + 2, height_um/2, f'h={height_um:.0f}', 
            color='red', rotation=90, va='center', fontsize=9)
            
    # 寬度 w
    z_arrow = led_bottom - 5
    # 由於基板是實心的，我們把寬度標註移到上方或內部，或者基板下方
    # 這裡放在基板內部（白色文字）
    ax.annotate('', xy=(aperture_um/2, z_arrow + 15), xytext=(-aperture_um/2, z_arrow + 15),
                arrowprops=dict(arrowstyle='<->', color='white', lw=1.5))
    ax.text(0, z_arrow + 12, f'w={aperture_um:.0f}', 
            color='white', ha='center', fontsize=9, fontweight='bold')

    # 5. 移除多餘的網格和坐標軸邊框，使其更像示意圖
    ax.axis('off')
    
    # 添加標題
    ax.set_title("微透鏡結構示意圖", fontsize=12, y=1.05)
    
    # 手動添加圖例
    # 因為 axis off 了，我們用 text 說明
    # ax.text(-x_max, z_max, f"λ={wavelength:.0f}nm", fontsize=10)
