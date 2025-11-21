#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
simulation.py

微透鏡光線追蹤的核心模擬引擎。
實現蒙地卡羅光線追蹤演算法。
"""

import numpy as np
from geometry import spherical_cap_parameters
from raytracing import (
    sample_lambertian_directions,
    intersect_plane_z,
    intersect_sphere,
    snell_refraction,
    reflect_vector
)
from config import Materials, DEG2RAD


def simulate_microlens(height_um,
                       aperture_um,
                       num_rays=50000,
                       theta_forward_deg=20.0,
                       materials=None,
                       led_thickness=5.0,
                       led_size_x=20.0,
                       led_size_y=40.0,
                       wavelength_nm=460.0,
                       rng=None):
    """
    對一個微透鏡高度進行蒙地卡羅光線追蹤。

    參數
    ----------
    height_um : float
        微透鏡球冠的高度 h (μm)
    aperture_um : float
        微透鏡孔徑直徑 w (μm)
    num_rays : int
        要追蹤的蒙地卡羅光線數量
    theta_forward_deg : float
        「前向收集」的半角（度）
    materials : Materials
        折射率集合。如果為 None，則預設為 Materials()
    led_thickness : float
        LED 厚度 (μm)，發光面位於 z = led_thickness
    led_size_x : float
        LED x 方向尺寸 (μm)
    led_size_y : float
        LED y 方向尺寸 (μm)
    wavelength_nm : float
        波長 (nm)
    rng : numpy Generator
        用於可重現性的隨機數生成器

    返回
    -------
    theta_out : 1D 陣列（弧度）
        所有逃逸到空氣中的光線的輸出極角
    forward_fraction : float
        前向錐內逃逸光線的比例（<= theta_forward_deg）
    meta : dict
        額外的幾何和計數資訊
    """
    if materials is None:
        materials = Materials()

    if rng is None:
        rng = np.random.default_rng()

    # 根據波長計算折射率（色散模型）
    n_lens = materials.get_refractive_index('lens', wavelength_nm)
    n_air = materials.get_refractive_index('air', wavelength_nm)
    # 注意：在此簡化模型中，我們假設 LED 內部與透鏡折射率匹配，
    # 或者光線可以穿過 LED 到達基板。重點是基板的全反射。

    # 球冠微透鏡的幾何形狀
    R_um, zc_um = spherical_cap_parameters(height_um, aperture_um)

    # 生成朗伯方向（朝向 +z 半空間）
    dirs = sample_lambertian_directions(num_rays, rng)

    # 生成隨機發射位置（在 LED 頂面 z = led_thickness）
    x_emit = rng.uniform(-led_size_x/2, led_size_x/2, num_rays)
    y_emit = rng.uniform(-led_size_y/2, led_size_y/2, num_rays)
    z_emit_array = np.full(num_rays, led_thickness)

    # 發射位置陣列
    origins = np.column_stack([x_emit, y_emit, z_emit_array])

    theta_forward_rad = theta_forward_deg * DEG2RAD
    theta_list = []

    num_escaped = 0
    num_forward = 0

    center = np.array([0.0, 0.0, zc_um])
    
    # 最大反射次數
    max_bounces = 10

    for i in range(num_rays):
        origin = origins[i]
        d_current = dirs[i]
        n_current = n_lens
        
        # 稍微推離發射面以避免自交
        P_current = origin + 1e-3 * d_current
        
        for bounce in range(max_bounces):
            # 尋找最近的交點：球面或基板
            
            # 1. 球面交點
            hit_sphere, t_sphere = intersect_sphere(P_current, d_current, center, R_um)
            
            # 2. 基板交點 (z=0)
            # 只有當光線向下 (dz < 0) 時才可能撞擊基板
            hit_plane = None
            t_plane = float('inf')
            if d_current[2] < 0:
                hit_plane, t_plane = intersect_plane_z(P_current, d_current, z_plane=0.0)
            
            # 判斷哪個先發生
            # 如果兩者都無 (不應發生在封閉幾何中)，跳出
            if hit_sphere is None and hit_plane is None:
                break
                
            # 比較距離
            dist_sphere = t_sphere if t_sphere is not None else float('inf')
            dist_plane = t_plane if t_plane is not None else float('inf')
            
            if dist_sphere < dist_plane:
                # --- 撞擊透鏡球面 ---
                # 計算折射
                N_sphere = (hit_sphere - center)
                N_sphere /= np.linalg.norm(N_sphere)
                
                d_next = snell_refraction(d_current, N_sphere, n_lens, n_air)
                
                if d_next is not None:
                    # 折射逃逸
                    # 我們只關心傳播到 +z 半空間的光線
                    cos_theta = d_next[2]
                    if cos_theta > 0.0:
                        theta = np.arccos(np.clip(cos_theta, -1.0, 1.0))
                        theta_list.append(theta)
                        num_escaped += 1
                        if theta <= theta_forward_rad:
                            num_forward += 1
                    # 光線逃逸，結束此光線追蹤
                    break
                else:
                    # 全內反射 (TIR)
                    # 反射回透鏡內部
                    d_current = reflect_vector(d_current, N_sphere)
                    P_current = hit_sphere + 1e-3 * d_current
                    # 繼續下一次彈跳
            else:
                # --- 撞擊基板 (z=0) ---
                # 基板為全反射材質
                N_plane = np.array([0.0, 0.0, 1.0])
                d_current = reflect_vector(d_current, N_plane)
                P_current = hit_plane + 1e-3 * d_current
                # 繼續下一次彈跳

    if num_escaped == 0:
        # 避免除以零，但這在物理上不太可能（除非全反射陷阱）
        pass

    theta_out = np.array(theta_list)
    forward_fraction = num_forward / num_escaped if num_escaped > 0 else 0.0

    meta = {
        "height_um": height_um,
        "aperture_um": aperture_um,
        "aspect_ratio": height_um / aperture_um,
        "R_um": R_um,
        "z_center_um": zc_um,
        "num_rays_in": num_rays,
        "num_rays_escaped": num_escaped,
        "num_rays_forward": num_forward,
        "led_size_x": led_size_x,
        "led_size_y": led_size_y,
        "wavelength_nm": wavelength_nm,
    }

    return theta_out, forward_fraction, meta
