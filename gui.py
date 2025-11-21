#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
gui.py

微透鏡光線追蹤模擬的 Qt6 GUI。
提供互動式參數調整和視覺化功能。
"""

import sys
import os
import numpy as np
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QGroupBox,
    QFormLayout, QProgressBar, QFileDialog, QTabWidget, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QFont
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# 配置 matplotlib 中文字體
import matplotlib.pyplot as plt
matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False  # 正常顯示負號

from config import SimulationConfig, Materials
from simulation import simulate_microlens
from structure_diagram import plot_structure_diagram
from visualization import (
    compute_angular_histogram,
    save_histogram_csv,
    save_aspect_ratio_csv,
    plot_polar_angular_distribution,
    plot_experimental_polar_plot
)


class SimulationWorker(QThread):
    """用於執行模擬而不阻塞 GUI 的工作執行緒。"""
    
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(list)
    error = pyqtSignal(str)
    
    def __init__(self, config):
        super().__init__()
        self.config = config
    
    def run(self):
        try:
            results = []
            total = len(self.config.heights_um)
            
            rng = np.random.default_rng(seed=self.config.random_seed)
            
            for idx, h_um in enumerate(self.config.heights_um):
                self.progress.emit(
                    int((idx / total) * 100),
                    f"正在模擬 h = {h_um:.1f} μm..."
                )
                
                theta_out, fwd_frac, meta = simulate_microlens(
                    height_um=h_um,
                    aperture_um=self.config.aperture_um,
                    num_rays=self.config.num_rays,
                    theta_forward_deg=self.config.theta_forward_deg,
                    materials=self.config.materials,
                    led_thickness=self.config.led_thickness,
                    led_size_x=self.config.led_size_x,
                    led_size_y=self.config.led_size_y,
                    wavelength_nm=self.config.wavelength_nm,
                    rng=rng
                )
                
                centers_deg, intensity_norm = compute_angular_histogram(
                    theta_out,
                    max_theta_deg=self.config.max_theta_deg,
                    bin_size_deg=self.config.bin_size_deg
                )
                
                results.append({
                    'theta_out': theta_out,
                    'forward_fraction': fwd_frac,
                    'meta': meta,
                    'centers_deg': centers_deg,
                    'intensity_norm': intensity_norm
                })
            
            self.progress.emit(100, "模擬完成！")
            self.finished.emit(results)
            
        except Exception as e:
            self.error.emit(str(e))


class MplCanvas(FigureCanvas):
    """用於嵌入 Qt 的 Matplotlib 畫布。"""
    
    def __init__(self, parent=None, width=8, height=6, dpi=100, polar=False):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        if polar:
            self.axes = self.fig.add_subplot(111, projection='polar')
        else:
            self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)


class MicrolensSimulationGUI(QMainWindow):
    """微透鏡模擬的主 GUI 視窗。"""
    
    def __init__(self):
        super().__init__()
        self.config = SimulationConfig()
        self.results = None
        self.init_ui()
    
    def init_ui(self):
        """初始化使用者介面。"""
        self.setWindowTitle("微透鏡光線追蹤模擬")
        self.setGeometry(100, 100, 1200, 800)
        
        # 中央元件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主佈局
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)
        
        # 左側面板 - 參數
        left_panel = self.create_parameter_panel()
        main_layout.addWidget(left_panel, 1)
        
        # 右側面板 - 視覺化
        right_panel = self.create_visualization_panel()
        main_layout.addWidget(right_panel, 2)
        
        # 繪製初始結構圖
        self.update_structure_diagram()
    
    def create_parameter_panel(self):
        """創建參數輸入面板。"""
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)
        
        # 標題
        title = QLabel("模擬參數")
        title.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # 幾何參數
        geo_group = QGroupBox("幾何參數 (μm)")
        geo_layout = QFormLayout()
        
        self.heights_input = QLineEdit("25.0, 45.0, 75.0")
        geo_layout.addRow("透鏡高度 (h):", self.heights_input)
        
        self.aperture_input = QLineEdit(str(self.config.aperture_um))
        geo_layout.addRow("孔徑直徑 (w):", self.aperture_input)
        
        self.led_thickness_input = QLineEdit(str(getattr(self.config, 'led_thickness', 5.0)))
        geo_layout.addRow("LED 厚度 (μm):", self.led_thickness_input)
        
        # 添加提示標籤
        thickness_hint = QLabel("提示：發光面位於 z = 厚度")
        thickness_hint.setStyleSheet("color: gray; font-size: 10px;")
        geo_layout.addRow("", thickness_hint)
        
        geo_group.setLayout(geo_layout)
        layout.addWidget(geo_group)
        
        # 材料參數
        mat_group = QGroupBox("材料屬性")
        mat_layout = QFormLayout()
        
        self.n_chip_input = QLineEdit(str(self.config.materials.n_chip))
        mat_layout.addRow("n_chip (GaN):", self.n_chip_input)
        
        self.n_lens_input = QLineEdit(str(self.config.materials.n_lens))
        mat_layout.addRow("n_lens (矽膠):", self.n_lens_input)
        
        self.n_air_input = QLineEdit(str(self.config.materials.n_air))
        mat_layout.addRow("n_air:", self.n_air_input)
        
        mat_group.setLayout(mat_layout)
        layout.addWidget(mat_group)
        
        # 模擬參數
        sim_group = QGroupBox("模擬設定")
        sim_layout = QFormLayout()
        
        self.num_rays_input = QLineEdit(str(self.config.num_rays))
        sim_layout.addRow("光線數量:", self.num_rays_input)
        
        self.theta_forward_input = QLineEdit(str(self.config.theta_forward_deg))
        sim_layout.addRow("前向角度 (°):", self.theta_forward_input)
        
        self.seed_input = QLineEdit(str(self.config.random_seed))
        sim_layout.addRow("隨機種子:", self.seed_input)
        
        sim_group.setLayout(sim_layout)
        layout.addWidget(sim_group)
        
        # 直方圖參數
        hist_group = QGroupBox("直方圖設定")
        hist_layout = QFormLayout()
        
        self.max_theta_input = QLineEdit(str(self.config.max_theta_deg))
        hist_layout.addRow("最大角度 (°):", self.max_theta_input)
        
        self.bin_size_input = QLineEdit(str(self.config.bin_size_deg))
        hist_layout.addRow("分組大小 (°):", self.bin_size_input)
        
        hist_group.setLayout(hist_layout)
        layout.addWidget(hist_group)
        
        # LED 參數
        led_group = QGroupBox("LED 參數")
        led_layout = QFormLayout()
        
        self.led_size_x_input = QLineEdit(str(self.config.led_size_x))
        led_layout.addRow("LED 尺寸 X (μm):", self.led_size_x_input)
        
        self.led_size_y_input = QLineEdit(str(self.config.led_size_y))
        led_layout.addRow("LED 尺寸 Y (μm):", self.led_size_y_input)
        
        self.wavelength_input = QLineEdit(str(self.config.wavelength_nm))
        led_layout.addRow("波長 (nm):", self.wavelength_input)
        
        # 添加提示標籤
        wavelength_hint = QLabel("提示：460 nm = 藍光，520 nm = 綠光，630 nm = 紅光")
        wavelength_hint.setStyleSheet("color: gray; font-size: 10px;")
        led_layout.addRow("", wavelength_hint)
        
        led_group.setLayout(led_layout)
        layout.addWidget(led_group)
        
        # 連接即時更新信號（參數改變時自動更新結構圖）
        self.heights_input.textChanged.connect(self.on_parameter_changed)
        self.aperture_input.textChanged.connect(self.on_parameter_changed)
        self.led_thickness_input.textChanged.connect(self.on_parameter_changed)
        self.led_size_x_input.textChanged.connect(self.on_parameter_changed)
        self.led_size_y_input.textChanged.connect(self.on_parameter_changed)
        self.wavelength_input.textChanged.connect(self.on_parameter_changed)
        
        # 執行按鈕
        self.run_button = QPushButton("執行模擬")
        self.run_button.setStyleSheet("background-color: #4CAF50; color: white; font-size: 14px; padding: 10px;")
        self.run_button.clicked.connect(self.run_simulation)
        layout.addWidget(self.run_button)
        
        # 匯出按鈕
        self.export_button = QPushButton("匯出結果")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_results)
        layout.addWidget(self.export_button)
        
        # 進度條
        self.progress_bar = QProgressBar()
        layout.addWidget(self.progress_bar)
        
        # 狀態文字
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        self.status_text.setMaximumHeight(150)
        layout.addWidget(QLabel("狀態:"))
        layout.addWidget(self.status_text)
        
        layout.addStretch()
        
        return panel
    
    def create_visualization_panel(self):
        """創建包含分頁的視覺化面板。"""
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)
        
        # 分頁元件
        self.tabs = QTabWidget()
        
        # 結構示意圖（新增）⭐
        self.structure_canvas = MplCanvas(self, width=8, height=8)
        self.tabs.addTab(self.structure_canvas, "結構示意圖")
        
        # 角度分布圖
        self.angular_canvas = MplCanvas(self, width=8, height=6)
        self.tabs.addTab(self.angular_canvas, "角度分布")
        
        # 極座標圖（視角模式）
        self.polar_canvas = MplCanvas(self, width=8, height=8, polar=True)
        self.tabs.addTab(self.polar_canvas, "極座標視角")
        
        # 前向 vs 長寬比圖
        self.aspect_canvas = MplCanvas(self, width=8, height=6)
        self.tabs.addTab(self.aspect_canvas, "前向 vs 長寬比")
        
        layout.addWidget(self.tabs)
        
        return panel
    
    def read_parameters(self):
        """從 GUI 輸入讀取參數。"""
        try:
            # 解析高度
            heights_str = self.heights_input.text()
            heights = [float(x.strip()) for x in heights_str.split(',')]
            
            # 更新配置
            self.config.heights_um = heights
            self.config.aperture_um = float(self.aperture_input.text())
            self.config.num_rays = int(self.num_rays_input.text())
            self.config.theta_forward_deg = float(self.theta_forward_input.text())
            self.config.random_seed = int(self.seed_input.text())
            
            # 更新材料
            self.config.materials.n_chip = float(self.n_chip_input.text())
            self.config.materials.n_lens = float(self.n_lens_input.text())
            self.config.materials.n_air = float(self.n_air_input.text())
            
            # 更新其他參數
            self.config.led_thickness = float(self.led_thickness_input.text())
            self.config.max_theta_deg = float(self.max_theta_input.text())
            self.config.bin_size_deg = float(self.bin_size_input.text())
            
            # 更新 LED 參數
            self.config.led_size_x = float(self.led_size_x_input.text())
            self.config.led_size_y = float(self.led_size_y_input.text())
            self.config.wavelength_nm = float(self.wavelength_input.text())
            
            # 更新結構示意圖
            self.update_structure_diagram()
            
            return True
        except Exception as e:
            QMessageBox.critical(self, "輸入錯誤", f"無效的參數：{str(e)}")
            return False
    
    def run_simulation(self):
        """在工作執行緒中啟動模擬。"""
        if not self.read_parameters():
            return
        
        self.run_button.setEnabled(False)
        self.export_button.setEnabled(False)
        self.status_text.append("正在啟動模擬...")
        
        # 創建並啟動工作執行緒
        self.worker = SimulationWorker(self.config)
        self.worker.progress.connect(self.update_progress)
        self.worker.finished.connect(self.simulation_finished)
        self.worker.error.connect(self.simulation_error)
        self.worker.start()
    
    def update_progress(self, value, message):
        """更新進度條和狀態。"""
        self.progress_bar.setValue(value)
        self.status_text.append(message)
    
    def simulation_finished(self, results):
        """處理模擬完成。"""
        self.results = results
        self.run_button.setEnabled(True)
        self.export_button.setEnabled(True)
        
        # 顯示結果
        self.display_results()
        self.status_text.append("\n=== 模擬結果 ===")
        
        for result in results:
            meta = result['meta']
            fwd_frac = result['forward_fraction']
            self.status_text.append(
                f"h = {meta['height_um']:.1f} μm, h/w = {meta['aspect_ratio']:.3f}\n"
                f"  逃逸光線數: {meta['num_rays_escaped']}\n"
                f"  前向比例 (θ <= {self.config.theta_forward_deg:.1f}°): {fwd_frac:.4f}\n"
            )
    
    def simulation_error(self, error_msg):
        """處理模擬錯誤。"""
        self.run_button.setEnabled(True)
        QMessageBox.critical(self, "模擬錯誤", error_msg)
        self.status_text.append(f"錯誤：{error_msg}")
    
    def display_results(self):
        """在圖表中顯示模擬結果。"""
        if not self.results:
            return
        
        from config import DEG2RAD
        colormap = ["tab:green", "tab:blue", "tab:red", "tab:orange", "tab:purple"]
        
        # 繪製角度分布
        self.angular_canvas.axes.clear()
        
        for idx, result in enumerate(self.results):
            h_um = result['meta']['height_um']
            aspect = result['meta']['aspect_ratio']
            centers_deg = result['centers_deg']
            intensity_norm = result['intensity_norm']
            
            self.angular_canvas.axes.plot(
                centers_deg,
                intensity_norm,
                label=f"h = {h_um:.0f} μm (h/w = {aspect:.2f})",
                color=colormap[idx % len(colormap)]
            )
        
        self.angular_canvas.axes.set_xlabel("極角 θ (度)", fontsize=12)
        self.angular_canvas.axes.set_ylabel("歸一化強度 (a.u.)", fontsize=12)
        self.angular_canvas.axes.set_title("角度強度分布", fontsize=14)
        self.angular_canvas.axes.legend()
        self.angular_canvas.fig.tight_layout()
        self.angular_canvas.draw()
        
        # 繪製極座標圖（實驗風格）
        print("Debug: Calling plot_experimental_polar_plot from GUI")
        try:
            self.polar_canvas.axes.clear()
            plot_experimental_polar_plot(self.polar_canvas.axes, self.results)
            self.polar_canvas.draw()
            print("Debug: Polar plot finished successfully")
        except Exception as e:
            print(f"Debug: Error in polar plot: {e}")
            import traceback
            traceback.print_exc()
        
        # 繪製前向 vs 長寬比
        aspect_ratios = np.array([r['meta']['aspect_ratio'] for r in self.results])
        forward_values = np.array([r['forward_fraction'] for r in self.results])
        forward_norm = forward_values / forward_values.min()
        
        self.aspect_canvas.axes.clear()
        self.aspect_canvas.axes.plot(aspect_ratios, forward_norm, "o-", linewidth=1.5, markersize=8)
        self.aspect_canvas.axes.set_xlabel("微透鏡長寬比 h/w", fontsize=12)
        self.aspect_canvas.axes.set_ylabel("歸一化前向強度 (a.u.)", fontsize=12)
        self.aspect_canvas.axes.set_title(
            f"前向收集 vs. 長寬比 (θ <= {self.config.theta_forward_deg:.1f}°)",
            fontsize=14
        )
        self.aspect_canvas.axes.grid(True, alpha=0.3)
        self.aspect_canvas.fig.tight_layout()
        self.aspect_canvas.draw()
    
    def export_results(self):
        """將模擬結果匯出到檔案。"""
        if not self.results:
            return
        
        # 詢問輸出目錄
        output_dir = QFileDialog.getExistingDirectory(self, "選擇輸出目錄")
        if not output_dir:
            return
        
        try:
            # 儲存直方圖
            for result in self.results:
                csv_file = save_histogram_csv(
                    result['centers_deg'],
                    result['intensity_norm'],
                    result['meta']['height_um'],
                    output_dir
                )
                self.status_text.append(f"已儲存：{csv_file}")
            
            # 儲存長寬比資料
            aspect_ratios = np.array([r['meta']['aspect_ratio'] for r in self.results])
            forward_values = np.array([r['forward_fraction'] for r in self.results])
            csv_file = save_aspect_ratio_csv(
                aspect_ratios,
                forward_values,
                os.path.join(output_dir, "forward_vs_aspect_ratio.csv")
            )
            self.status_text.append(f"已儲存：{csv_file}")
            
            # 儲存圖表
            self.angular_canvas.fig.savefig(
                os.path.join(output_dir, "angular_distributions.png"),
                dpi=300
            )
            self.polar_canvas.fig.savefig(
                os.path.join(output_dir, "polar_angular_distribution.png"),
                dpi=300,
                bbox_inches='tight'
            )
            self.aspect_canvas.fig.savefig(
                os.path.join(output_dir, "forward_vs_aspect_ratio.png"),
                dpi=300
            )
            
            self.status_text.append("\n所有結果已成功匯出！")
            QMessageBox.information(self, "匯出完成", "結果已成功匯出！")
            
        except Exception as e:
            QMessageBox.critical(self, "匯出錯誤", f"匯出失敗：{str(e)}")
    
    def on_parameter_changed(self):
        """參數改變時的處理函數（即時更新結構圖）"""
        try:
            # 嘗試讀取參數（不顯示錯誤訊息）
            heights_text = self.heights_input.text().strip()
            if ',' in heights_text:
                heights = [float(h.strip()) for h in heights_text.split(',')]
            else:
                heights = [float(heights_text)]
            
            # 更新配置（只更新結構圖相關參數）
            self.config.heights_um = heights
            self.config.aperture_um = float(self.aperture_input.text())
            self.config.led_thickness = float(self.led_thickness_input.text())
            self.config.led_size_x = float(self.led_size_x_input.text())
            self.config.led_size_y = float(self.led_size_y_input.text())
            self.config.wavelength_nm = float(self.wavelength_input.text())
            
            # 更新結構示意圖
            self.update_structure_diagram()
        except:
            # 忽略輸入錯誤（用戶可能正在輸入中）
            pass
    
    def update_structure_diagram(self):
        """更新結構示意圖"""
        try:
            plot_structure_diagram(self.structure_canvas.axes, self.config)
            self.structure_canvas.draw()
        except Exception as e:
            print(f"繪製結構圖時發生錯誤：{e}")



def run_gui():
    """啟動 GUI 應用程式。"""
    app = QApplication(sys.argv)
    window = MicrolensSimulationGUI()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_gui()
