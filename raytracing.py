#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
raytracing.py

微透鏡模擬的光線追蹤工具。
處理光線生成、交點計算和斯涅爾定律折射。
"""

import numpy as np


# ----------------------------------------------------------------------
# 光線生成
# ----------------------------------------------------------------------

def sample_lambertian_directions(num_rays: int, rng=None):
    """
    在 +z 半球上生成朗伯分布的方向。
    
    參數
    ----------
    num_rays : int
        要生成的光線數量
    rng : numpy.random.Generator, 可選
        用於可重現性的隨機數生成器
    
    返回
    -------
    directions : ndarray
        形狀為 (num_rays, 3) 的陣列，包含單位方向向量
    """
    if rng is None:
        rng = np.random.default_rng()

    u = rng.random(num_rays)
    v = rng.random(num_rays)

    # 對於朗伯分布：CDF F(θ) = sin^2 θ  => θ = asin(sqrt(u))
    theta = np.arcsin(np.sqrt(u))          # 從 +z 的極角
    phi = 2.0 * np.pi * v                  # 方位角

    sin_theta = np.sin(theta)
    cos_theta = np.cos(theta)

    directions = np.zeros((num_rays, 3))
    directions[:, 0] = sin_theta * np.cos(phi)   # x
    directions[:, 1] = sin_theta * np.sin(phi)   # y
    directions[:, 2] = cos_theta                 # z (總是 ≥ 0)

    return directions


# ----------------------------------------------------------------------
# 交點計算
# ----------------------------------------------------------------------

def intersect_plane_z(origin, direction, z_plane=0.0, eps=1e-9):
    """
    計算光線與水平平面 z = z_plane 的交點。
    
    參數
    ----------
    origin : ndarray
        光線起點（3D 向量）
    direction : ndarray
        光線方向（3D 向量）
    z_plane : float
        平面的 z 座標
    eps : float
        數值容差
    
    返回
    -------
    point : ndarray 或 None
        如果 t > 0 則為交點，否則為 None
    t : float 或 None
        如果 t > 0 則為交點處的光線參數，否則為 None
    """
    dz = direction[2]
    if np.abs(dz) < eps:
        return None, None

    t = (z_plane - origin[2]) / dz
    if t <= eps:
        return None, None

    point = origin + t * direction
    return point, t


def intersect_sphere(origin, direction, center, radius, eps=1e-9):
    """
    計算光線與球體 (x - cx)^2 + (y - cy)^2 + (z - cz)^2 = R^2 的交點。
    
    參數
    ----------
    origin : ndarray
        光線起點（3D 向量）
    direction : ndarray
        光線方向（3D 向量）
    center : ndarray
        球心（3D 向量）
    radius : float
        球體半徑
    eps : float
        數值容差
    
    返回
    -------
    point : ndarray 或 None
        最小正 t 值的交點，否則為 None
    t : float 或 None
        如果 t > 0 則為交點處的光線參數，否則為 None
    """
    oc = origin - center
    a = np.dot(direction, direction)        # 對於歸一化方向應為 1
    b = 2.0 * np.dot(direction, oc)
    c = np.dot(oc, oc) - radius * radius

    disc = b * b - 4.0 * a * c
    if disc <= 0.0:
        return None, None

    sqrt_disc = np.sqrt(disc)
    t1 = (-b - sqrt_disc) / (2.0 * a)
    t2 = (-b + sqrt_disc) / (2.0 * a)

    t_candidates = [t for t in (t1, t2) if t > eps]
    if not t_candidates:
        return None, None

    t_min = min(t_candidates)
    point = origin + t_min * direction
    return point, t_min


# ----------------------------------------------------------------------
# 折射與反射
# ----------------------------------------------------------------------

def snell_refraction(incident, normal, n1, n2, eps=1e-12):
    """
    使用向量形式的斯涅爾定律計算折射方向。

    參數
    ----------
    incident : ndarray
        從介質 n1 指向界面的 3D 單位向量
    normal : ndarray
        3D 單位向量（任意方向）；函數會處理符號
    n1 : float
        入射介質的折射率
    n2 : float
        透射介質的折射率
    eps : float
        數值容差

    返回
    -------
    transmitted : ndarray 或 None
        如果發生折射則為 3D 單位向量，如果全內反射（TIR）則為 None
    """
    I = incident / np.linalg.norm(incident)
    N = normal / np.linalg.norm(normal)

    dotIN = np.dot(I, N)
    cos_i = np.abs(dotIN)
    sin_i2 = max(0.0, 1.0 - cos_i * cos_i)

    if sin_i2 < eps:
        # 垂直入射
        sin_t = 0.0
    else:
        sin_i = np.sqrt(sin_i2)
        sin_t = (n1 / n2) * sin_i

    # 檢查全內反射
    if sin_t > 1.0:
        return None

    sin_t2 = sin_t * sin_t
    cos_t = np.sqrt(max(0.0, 1.0 - sin_t2))

    # 切線方向（在界面平面內）
    if sin_i2 > eps:
        t_hat = (I - dotIN * N) / np.sqrt(sin_i2)  # 切平面內的單位向量
        T_tan = sin_t * t_hat
    else:
        T_tan = np.zeros(3)

    # 透射光線的法向分量：保持與入射相同的符號
    sign_s = 1.0 if dotIN >= 0.0 else -1.0
    T_norm = sign_s * cos_t * N

    T = T_tan + T_norm
    T /= np.linalg.norm(T)
    return T


def reflect_vector(incident, normal):
    """
    計算反射向量。
    R = I - 2(I . N)N
    
    參數
    ----------
    incident : ndarray
        入射向量
    normal : ndarray
        法向量
        
    返回
    -------
    reflected : ndarray
        反射向量
    """
    I = incident / np.linalg.norm(incident)
    N = normal / np.linalg.norm(normal)
    return I - 2.0 * np.dot(I, N) * N
