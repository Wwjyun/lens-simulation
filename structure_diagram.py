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
    # z_emit 已被 led_thickness 取代，發光面位於 z = led_thickness
    led_thickness = getattr(config, 'led_thickness', 5.0)
    led_x = config.led_size_x
    led_y = config.led_size_y
    wavelength = config.wavelength_nm
    
    # 計算球冠參數
    R_um, zc_um = spherical_cap_parameters(height_um, aperture_um)
    
    # 設定繪圖範圍
    x_max = max(aperture_um * 0.8, R_um * 1.2)
    z_max = height_um * 1.3
    
    # 根據用戶描述：
    # 1. LED 晶片表面定義為 z=0 (底面與基板切齊)
    # 2. LED 厚度為 led_thickness，頂面在 z = led_thickness
    # 3. 透明基板位於 z <= 0 (全反射材質)
    # 4. 透鏡包埋整個 LED (z > 0)
    
    # 設定 LED 位置
    led_bottom = 0
    led_top = led_thickness
    
    # 設定基板位置
    substrate_top = 0
    substrate_height = 20
    substrate_bottom = substrate_top - substrate_height
    
    # 為了讓圖好看，我們設定視圖範圍
    ax.set_xlim(-x_max, x_max)
    ax.set_ylim(substrate_bottom - 10, z_max)
    ax.set_aspect('equal')
    
    # 1. 繪製基板（灰色平面）
    base_rect = Rectangle(
        (-x_max * 1.5, substrate_bottom),
        x_max * 3, substrate_height,
        facecolor='#808080', # 灰色
        edgecolor='none',
        alpha=1.0,
        label='基板 (全反射)',
        zorder=1
    )
    ax.add_patch(base_rect)
    
    # 2. 繪製 LED 晶片（藍色）
    # LED 位於 (-led_x/2, 0) 到 (led_x/2, led_thickness)
    led_rect = Rectangle(
        (-led_x/2, led_bottom),
        led_x, led_thickness,
        facecolor='#2962FF', # 鮮豔藍色
        edgecolor='#0039CB',
        linewidth=1,
        label=f'LED ({led_x:.0f}x{led_thickness:.0f})',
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
    
    # 透鏡底部線 (z=0)
    ax.plot([-aperture_um/2, aperture_um/2], [0, 0], 
            color='#81D4FA', linewidth=2, zorder=5)
            
    # 4. 尺寸標註
    # 高度 h
    x_arrow = aperture_um/2 + 5
    ax.annotate('', xy=(x_arrow, height_um), xytext=(x_arrow, 0),
                arrowprops=dict(arrowstyle='<->', color='red', lw=1.5))
    ax.text(x_arrow + 2, height_um/2, f'h={height_um:.0f}', 
            color='red', rotation=90, va='center', fontsize=9)
            
    # 寬度 w (標註在基板下方)
    z_w_arrow = substrate_bottom - 5
    ax.annotate('', xy=(aperture_um/2, z_w_arrow), xytext=(-aperture_um/2, z_w_arrow),
                arrowprops=dict(arrowstyle='<->', color='white', lw=1.5))
    ax.text(0, z_w_arrow - 2, f'w={aperture_um:.0f}', 
            color='white', ha='center', va='top', fontsize=9, fontweight='bold')

    # LED 厚度 t
    x_t_arrow = -led_x/2 - 5
    ax.annotate('', xy=(x_t_arrow, led_thickness), xytext=(x_t_arrow, 0),
                arrowprops=dict(arrowstyle='<->', color='yellow', lw=1.5))
    ax.text(x_t_arrow - 2, led_thickness/2, f't={led_thickness:.1f}', 
            color='yellow', rotation=90, va='center', fontsize=9)

    # 5. 添加 z=0 和 發光面 標示
    # z=0 虛線 (基板頂面)
    ax.axhline(y=0, color='black', linestyle='--', linewidth=0.8, alpha=0.5)
    ax.text(x_max * 0.8, 2, 'z=0 (Substrate)', color='black', fontsize=8)
    
    # 發光面 (LED 頂面)
    ax.plot([-led_x/2, led_x/2], [led_thickness, led_thickness], 
            color='yellow', linestyle=':', linewidth=2, label='發光面')
    ax.text(led_x/2 + 2, led_thickness, 'Emission', color='yellow', fontsize=8, va='center')

    # 6. 移除多餘的網格和坐標軸邊框
    ax.axis('off')
    
    # 添加標題
    ax.set_title("包埋式 LED 結構示意圖", fontsize=12, y=1.05)
