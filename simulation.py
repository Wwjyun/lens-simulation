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
    snell_refraction
)
from config import Materials, DEG2RAD


def simulate_microlens(height_um,
                       aperture_um,
                       num_rays=50000,
                       theta_forward_deg=20.0,
                       materials=None,
                       z_emit=-0.5,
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
    z_emit : float
        LED 位置 (μm)：z < 0 為晶片內，0 ≤ z < h 為透鏡內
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
    n_chip = materials.get_refractive_index('chip', wavelength_nm)
    n_lens = materials.get_refractive_index('lens', wavelength_nm)
    n_air = materials.get_refractive_index('air', wavelength_nm)

    # 球冠微透鏡的幾何形狀
    R_um, zc_um = spherical_cap_parameters(height_um, aperture_um)

    # 判斷 LED 位置並設定初始介質
    if z_emit < 0:
        # LED 在晶片內
        initial_n = n_chip
        in_lens = False
    elif 0 <= z_emit < height_um:
        # LED 在透鏡內
        initial_n = n_lens
        in_lens = True
    else:
        # LED 位置不合理
        raise ValueError(
            f"LED 位置 z_emit={z_emit:.2f} μm 必須小於透鏡高度 h={height_um:.2f} μm"
        )

    # 生成朗伯方向（朝向 +z 半空間）
    dirs = sample_lambertian_directions(num_rays, rng)

    # 生成隨機發射位置（在 LED 表面）
    x_emit = rng.uniform(-led_size_x/2, led_size_x/2, num_rays)
    y_emit = rng.uniform(-led_size_y/2, led_size_y/2, num_rays)
    z_emit_array = np.full(num_rays, z_emit)

    # 發射位置陣列
    origins = np.column_stack([x_emit, y_emit, z_emit_array])

    theta_forward_rad = theta_forward_deg * DEG2RAD
    theta_list = []

    num_escaped = 0
    num_forward = 0

    center = np.array([0.0, 0.0, zc_um])

    for i in range(num_rays):
        origin = origins[i]  # 每條光線有不同的起始位置
        d_current = dirs[i]  # 當前方向
        
        if in_lens:
            # LED 在透鏡內：直接從透鏡內部開始
            P_current = origin
            n_current = n_lens
        else:
            # LED 在晶片內：需要先折射到透鏡
            # 1) 與平面晶片/透鏡界面 z = 0 的交點
            hit_plane, t_plane = intersect_plane_z(origin, d_current, z_plane=0.0)
            if hit_plane is None:
                continue

            # 2) 折射：晶片 (n_chip) -> 透鏡 (n_lens)
            # 對於水平平面 z=0，法向量可以是 ±z；snell_refraction 會處理符號
            N_plane = np.array([0.0, 0.0, 1.0])
            d_current = snell_refraction(d_current, N_plane, n_chip, n_lens)
            if d_current is None:
                # 晶片/透鏡界面的全內反射（在此簡單模型中忽略）
                continue

            # 稍微移入透鏡以避免數值自交
            P_current = hit_plane + 1e-3 * d_current
            n_current = n_lens

        # 3) 與球形微透鏡表面的交點（兩種情況都需要）
        hit_sphere, t_sphere = intersect_sphere(P_current, d_current, center, R_um)
        if hit_sphere is None:
            continue

        # 4) 折射：透鏡 (n_lens) -> 空氣 (n_air)
        # 球面的表面法向量（從中心向外）
        N_sphere = (hit_sphere - center)
        N_sphere /= np.linalg.norm(N_sphere)

        d3 = snell_refraction(d_current, N_sphere, n_lens, n_air)
        if d3 is None:
            # 光線在透鏡內全內反射；不再追蹤
            continue

        # 我們只關心傳播到 +z 半空間的光線
        cos_theta = d3[2] / np.linalg.norm(d3)
        if cos_theta <= 0.0:
            continue

        theta = np.arccos(np.clip(cos_theta, -1.0, 1.0))  # [0, pi/2]
        theta_list.append(theta)

        num_escaped += 1
        if theta <= theta_forward_rad:
            num_forward += 1

    if num_escaped == 0:
        raise RuntimeError("沒有光線逃逸到空氣中；請檢查參數。")

    theta_out = np.array(theta_list)
    forward_fraction = num_forward / num_escaped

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
