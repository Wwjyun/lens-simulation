#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
config.py

微透鏡光線追蹤模擬的配置參數。
所有使用者可配置的參數都集中在這裡。
"""

from dataclasses import dataclass
import numpy as np


# ----------------------------------------------------------------------
# 常數
# ----------------------------------------------------------------------

DEG2RAD = np.pi / 180.0
RAD2DEG = 180.0 / np.pi


# ----------------------------------------------------------------------
# 材料屬性
# ----------------------------------------------------------------------

@dataclass
class Materials:
    """三種介質的折射率。"""
    n_chip: float = 2.45   # GaN，藍光區域（近似值）
    n_lens: float = 1.60   # 矽膠微透鏡
    n_air: float = 1.00    # 環境空氣
    
    def get_refractive_index(self, material: str, wavelength_nm: float) -> float:
        """
        根據波長計算折射率（簡化的色散模型）。
        
        參數：
            material: 'chip', 'lens', 或 'air'
            wavelength_nm: 波長 (nm)
        
        返回：
            折射率
        """
        if material == 'chip':
            # GaN 的簡化色散關係
            # 參考波長 460 nm 時 n ≈ 2.45
            n0 = self.n_chip
            # 簡化線性色散：短波長折射率較高
            dn_dlambda = -0.0002  # 每 nm 的折射率變化
            return n0 + dn_dlambda * (wavelength_nm - 460.0)
            
        elif material == 'lens':
            # 矽膠的簡化色散關係
            n0 = self.n_lens
            dn_dlambda = -0.0001
            return n0 + dn_dlambda * (wavelength_nm - 460.0)
            
        elif material == 'air':
            # 空氣折射率幾乎不隨波長變化
            return self.n_air
        else:
            raise ValueError(f"未知材料：{material}")


# ----------------------------------------------------------------------
# 模擬參數
# ----------------------------------------------------------------------

@dataclass
class SimulationConfig:
    """光線追蹤模擬的配置。"""
    
    # 幾何參數（單位：微米）
    heights_um: list = None          # 透鏡高度 h (μm)
    aperture_um: float = 80.0        # 透鏡孔徑直徑 w (μm)
    
    # 光線追蹤參數
    num_rays: int = 80000            # 每個透鏡高度的蒙地卡羅光線數
    theta_forward_deg: float = 20.0  # "前向收集"半角（度）
    
    # 發射器位置
    z_emit: float = -0.5             # LED 位置 (μm)：z < 0 為晶片內，0 ≤ z < h 為透鏡內
    
    # LED 參數
    led_size_x: float = 20.0         # LED x 方向尺寸 (μm)
    led_size_y: float = 40.0         # LED y 方向尺寸 (μm)
    wavelength_nm: float = 460.0     # 波長 (nm)
    
    # 隨機種子以確保可重現性
    random_seed: int = 12345
    
    # 材料屬性
    materials: Materials = None
    
    # 直方圖參數
    max_theta_deg: float = 90.0      # 直方圖的最大角度
    bin_size_deg: float = 1.0        # 角度直方圖的分組大小
    
    def __post_init__(self):
        """初始化預設值。"""
        if self.heights_um is None:
            self.heights_um = [25.0, 45.0, 75.0]
        if self.materials is None:
            self.materials = Materials()


# ----------------------------------------------------------------------
# 預設配置
# ----------------------------------------------------------------------

def get_default_config():
    """返回預設的模擬配置。"""
    return SimulationConfig()
