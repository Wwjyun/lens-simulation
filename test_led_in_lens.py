#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
test_led_in_lens.py

測試 LED 位於透鏡內部的情況
"""

import numpy as np
from config import SimulationConfig, Materials
from simulation import simulate_microlens

def test_led_positions():
    """測試不同 LED 位置的模擬"""
    
    print("=" * 60)
    print("測試 LED 位置功能")
    print("=" * 60)
    
    # 基本參數
    height_um = 45.0
    aperture_um = 80.0
    num_rays = 5000
    
    # 測試案例
    test_cases = [
        ("LED 在晶片內", -0.5),
        ("LED 在界面上", 0.0),
        ("LED 在透鏡內（靠近底部）", 10.0),
        ("LED 在透鏡內（中間）", 22.5),
        ("LED 在透鏡內（靠近頂部）", 40.0),
    ]
    
    materials = Materials()
    rng = np.random.default_rng(seed=12345)
    
    for test_name, z_emit in test_cases:
        print(f"\n{test_name} (z_emit = {z_emit:.1f} μm)")
        print("-" * 60)
        
        try:
            theta_out, fwd_frac, meta = simulate_microlens(
                height_um=height_um,
                aperture_um=aperture_um,
                num_rays=num_rays,
                theta_forward_deg=20.0,
                materials=materials,
                z_emit=z_emit,
                rng=rng
            )
            
            print(f"  ✓ 模擬成功")
            print(f"  逃逸光線數: {meta['num_rays_escaped']}")
            print(f"  前向比例: {fwd_frac:.4f}")
            print(f"  平均角度: {np.mean(theta_out) * 180/np.pi:.2f}°")
            
        except Exception as e:
            print(f"  ✗ 錯誤：{str(e)}")
    
    # 測試錯誤情況
    print(f"\n測試錯誤處理 (z_emit = 50.0 μm > h = {height_um} μm)")
    print("-" * 60)
    try:
        theta_out, fwd_frac, meta = simulate_microlens(
            height_um=height_um,
            aperture_um=aperture_um,
            num_rays=num_rays,
            theta_forward_deg=20.0,
            materials=materials,
            z_emit=50.0,
            rng=rng
        )
        print("  ✗ 應該拋出錯誤但沒有")
    except ValueError as e:
        print(f"  ✓ 正確拋出錯誤：{str(e)}")
    
    print("\n" + "=" * 60)
    print("測試完成！")
    print("=" * 60)


if __name__ == "__main__":
    test_led_positions()
