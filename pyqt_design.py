# pyqt_design.py
# -----------------------------
# Power Analysis GUI (PyQt5)
# 集成 analysis.py 与 plot_view.py
# -----------------------------

import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QComboBox, QLineEdit, QTextEdit, QVBoxLayout, QHBoxLayout,
    QMessageBox, QGroupBox, QFormLayout
)
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import Qt

# 导入自定义模块
from analysis import (
    get_power_usage,
    generate_single_month_report,
    generate_quarterly_report
)
from plot_view import plot_monthly_comparison  # ✅ 新绘图模块

# 数据与输出路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FOLDER = os.path.join(BASE_DIR, "data")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "output")
os.makedirs(DATA_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)


class PowerAnalysisGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Power Analysis System (PyQt5)")
        self.resize(1000, 750)
        self.setWindowIcon(QIcon())

        # 主布局
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        # ===== 顶部标题 =====
        title_label = QLabel("电力耗能分析系统 (Power Analysis GUI)")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet(
            "font-size:22px; font-weight:bold; color:#2C3E50; margin:10px;"
        )
        main_layout.addWidget(title_label)

        # ===== 参数输入区 =====
        form_box = QGroupBox("参数输入")
        form_layout = QFormLayout()

        self.month_combo = QComboBox()
        self.refresh_month_list()

        self.time_input = QLineEdit()
        self.time_input.setPlaceholderText("请输入时间（0.0 ~ 23.5）")

        form_layout.addRow("选择月份:", self.month_combo)
        form_layout.addRow("输入时间(小时):", self.time_input)
        form_box.setLayout(form_layout)
        main_layout.addWidget(form_box)

        # ===== 按钮区 =====
        btn_layout = QHBoxLayout()
        self.btn_query = QPushButton("查询耗电量")
        self.btn_month_chart = QPushButton("生成单月图表")
        self.btn_quarter_chart = QPushButton("生成季度图表")
        self.btn_advanced_chart = QPushButton("生成月度对比图表")  # ✅ 新功能按钮

        btn_layout.addWidget(self.btn_query)
        btn_layout.addWidget(self.btn_month_chart)
        btn_layout.addWidget(self.btn_quarter_chart)
        btn_layout.addWidget(self.btn_advanced_chart)
        main_layout.addLayout(btn_layout)

        # 按钮绑定事件
        self.btn_query.clicked.connect(self.query_power)
        self.btn_month_chart.clicked.connect(self.create_month_chart)
        self.btn_quarter_chart.clicked.connect(self.create_quarter_chart)
        self.btn_advanced_chart.clicked.connect(self.create_advanced_charts)

        # ===== 输出文本框 =====
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setPlaceholderText("运行信息将在这里显示...")
        main_layout.addWidget(self.output_text, stretch=2)

        # ===== 图像显示区 =====
        self.image_label = QLabel("图表预览区域")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("border:1px solid gray; background-color:#fafafa;")
        main_layout.addWidget(self.image_label, stretch=4)

        # 状态栏
        self.statusBar().showMessage("系统启动完成")

    # ==================== 基础函数 ====================

    def refresh_month_list(self):
        """扫描 data 文件夹中的月份"""
        self.month_combo.clear()
        if not os.path.exists(DATA_FOLDER):
            return
        months = sorted({
            f.split("_")[-1].split(".")[0]
            for f in os.listdir(DATA_FOLDER)
            if f.endswith(".csv")
        })
        if months:
            self.month_combo.addItems(months)
        else:
            self.month_combo.addItem("无数据")

    def show_message(self, text):
        """显示日志文本"""
        self.output_text.append(text)
        print(text)

    # ==================== 功能函数 ====================

    def query_power(self):
        """查询某个时间点的耗电量"""
        month = self.month_combo.currentText()
        if month == "无数据":
            QMessageBox.warning(self, "提示", "没有可用数据文件。")
            return

        try:
            time_val = float(self.time_input.text().strip())
        except ValueError:
            QMessageBox.warning(self, "输入错误", "请输入有效数字（0.0~23.5）")
            return

        if time_val < 0 or time_val > 23.5:
            QMessageBox.warning(self, "输入错误", "时间范围应在 0.0~23.5 之间。")
            return

        interval = int(time_val * 2)
        usage = get_power_usage(DATA_FOLDER, month, interval)
        if usage is None:
            QMessageBox.warning(self, "结果", "未找到数据。")
            return

        msg = f"月份：{month}\n时间：{time_val:.1f} 小时\n耗电量：{usage:.3f} kWh"
        QMessageBox.information(self, "查询结果", msg)
        self.show_message("🔍 " + msg)
        self.statusBar().showMessage("查询完成")

    def create_month_chart(self):
        """生成单月图表"""
        month = self.month_combo.currentText()
        if month == "无数据":
            QMessageBox.warning(self, "提示", "没有数据可生成图表。")
            return
        self.show_message(f"🧾 正在生成 {month} 图表...")
        path = generate_single_month_report(DATA_FOLDER, month, OUTPUT_FOLDER)
        if not path or not os.path.exists(path):
            QMessageBox.critical(self, "错误", "生成失败。")
            return
        self.show_message(f"✅ 图表已生成：{path}")
        self.display_image(path)

    def create_quarter_chart(self):
        """生成季度图表"""
        self.show_message("📊 正在生成季度报告...")
        generate_quarterly_report(DATA_FOLDER, OUTPUT_FOLDER)
        path = os.path.join(OUTPUT_FOLDER, "quarterly_usage.png")
        if not os.path.exists(path):
            QMessageBox.critical(self, "错误", "季度图表生成失败。")
            return
        self.show_message(f"✅ 季度图表已生成：{path}")
        self.display_image(path)

    def create_advanced_charts(self):
        """生成月度对比图（折线+饼图）"""
        month = self.month_combo.currentText()
        if month == "无数据":
            QMessageBox.warning(self, "提示", "没有数据文件。")
            return
        self.show_message(f"📈 正在生成 {month} 的对比图表...")
        try:
            line_path, pie_path = plot_monthly_comparison(DATA_FOLDER, month, OUTPUT_FOLDER)
            self.show_message(f"✅ 对比图生成成功：\n{line_path}\n{pie_path}")
            self.display_image(line_path)
            self.statusBar().showMessage("对比图生成完成")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"生成图表失败：{e}")
            self.show_message(f"❌ 错误：{e}")

    # ==================== 工具函数 ====================

    def display_image(self, path):
        """显示图片"""
        pix = QPixmap(path)
        if pix.isNull():
            self.image_label.setText("无法加载图片。")
            return
        scaled = pix.scaled(self.image_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image_label.setPixmap(scaled)
        self.statusBar().showMessage(f"图像加载完成: {os.path.basename(path)}")

    def resizeEvent(self, event):
        """窗口缩放时自动调整图片大小"""
        if self.image_label.pixmap():
            pix = self.image_label.pixmap()
            scaled = pix.scaled(self.image_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.image_label.setPixmap(scaled)
        super().resizeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = PowerAnalysisGUI()
    win.show()
    sys.exit(app.exec_())
