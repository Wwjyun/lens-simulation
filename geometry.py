#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
geometry.py

微透鏡光線追蹤模擬的幾何工具。
處理球冠計算和基本幾何運算。
"""

import numpy as np


def spherical_cap_parameters(height_um: float, aperture_um: float):
    """
    給定透鏡高度 h 和孔徑直徑 w（均以 μm 為單位），
    計算位於平面 z=0 上的球冠的半徑 R 和球心位置 z_c（以 μm 為單位）。

    基圓位於 z=0，半徑為 a = w/2。
    頂點位於 z = h。
    
    參數
    ----------
    height_um : float
        透鏡高度 h (μm)
    aperture_um : float
        透鏡孔徑直徑 w (μm)
    
    返回
    -------
    R : float
        生成球冠的球體半徑 (μm)
    z_c : float
        球心的 z 座標 (μm)
    """
    h = float(height_um)
    a = float(aperture_um) / 2.0

    # 生成球冠的球體半徑
    # R = (h^2 + a^2) / (2h)
    R = (h * h + a * a) / (2.0 * h)

    # 球心的 z 座標 (0, 0, z_c)
    # 頂點在 z = h 滿足：h = z_c + R  =>  z_c = h - R
    z_c = h - R

    return R, z_c
