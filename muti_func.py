"""
PyQt5 多功能工具箱（单文件版本）
- 文件批量重命名
- 按后缀整理文件夹
- 备份文件夹（一次性复制）
- 扫描二维码（使用 qreader，无需 zbar）
- 生成二维码（qrcode）
- Markdown 转 PDF（依赖 pandoc，可选）
- PDF 合并（PyPDF4）
- 视频加文字水印（moviepy）
- TXT 转语音（gTTS）

如何使用：
1. 将本文件保存为 multi_toolbox.py
2. 创建并激活虚拟环境（推荐）
3. pip install -r requirements.txt （下面会给出 requirements 列表）
4. 运行：python multi_toolbox.py

注意：Markdown 转 PDF 需要系统安装 pandoc（https://pandoc.org/）。如果不需要该功能，可忽略。
"""

import sys
import os
import shutil
import threading
import subprocess
from datetime import datetime

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QFileDialog,
    QVBoxLayout, QTextEdit, QLabel, QHBoxLayout, QMessageBox, QLineEdit,
    QSizePolicy, QProgressBar
)
from PyQt5.QtCore import Qt

# 功能依赖
try:
    import qrcode
except Exception:
    qrcode = None

try:
    from qreader import QReader
    import cv2
except Exception:
    QReader = None
    cv2 = None

try:
    import moviepy.editor as mpy
except Exception:
    mpy = None

try:
    from gtts import gTTS
except Exception:
    gTTS = None

try:
    import pypandoc
except Exception:
    pypandoc = None

try:
    from PyPDF4 import PdfFileMerger
except Exception:
    PdfFileMerger = None

try:
    from PIL import Image
except Exception:
    Image = None


REQUIREMENTS = [
    "PyQt5",
    "qrcode",
    "qreader",
    "opencv-python",
    "moviepy",
    "gTTS",
    "pypandoc",
    "PyPDF4",
    "Pillow"
]


class MultiToolBox(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("多功能文件工具箱")
        self.resize(1000, 700)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # 文件选择与路径输入
        top_layout = QHBoxLayout()
        self.input_paths = QLineEdit()
        self.input_paths.setPlaceholderText("可输入文件/文件夹路径，或点击选择按钮选择多个文件（以分号分隔）")
        top_layout.addWidget(self.input_paths)

        btn_choose = QPushButton("选择文件/文件夹")
        btn_choose.clicked.connect(self.choose_files)
        top_layout.addWidget(btn_choose)

        layout.addLayout(top_layout)

        # 功能按钮
        btn_layout = QHBoxLayout()
        buttons = [
            ("批量重命名", self.batch_rename),
            ("按后缀整理", self.sort_by_extension),
            ("备份文件夹", self.backup_folder),
            ("扫描二维码", self.scan_qr),
            ("生成二维码", self.generate_qr),
            ("Markdown→PDF", self.md_to_pdf),
            ("PDF 合并", self.merge_pdf),
            ("视频加水印", self.video_watermark),
            ("TXT→语音", self.txt_to_speech),
        ]
        for text, fn in buttons:
            b = QPushButton(text)
            b.clicked.connect(fn)
            b.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
            btn_layout.addWidget(b)

        layout.addLayout(btn_layout)

        # 日志输出与进度
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        layout.addWidget(self.log, stretch=1)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

    # ---------------------- 工具函数 ----------------------
    def append_log(self, text):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.log.append(f"[{now}] {text}")
        print(text)

    def choose_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "选择文件（可多选）")
        if files:
            self.input_paths.setText(';'.join(files))
            self.append_log(f"已选择 {len(files)} 个文件")

    def get_paths(self):
        raw = self.input_paths.text().strip()
        if not raw:
            return []
        parts = [p.strip() for p in raw.split(';') if p.strip()]
        return parts

    def run_in_thread(self, fn, *args, **kwargs):
        t = threading.Thread(target=fn, args=args, kwargs=kwargs, daemon=True)
        t.start()

    # ---------------------- 功能实现 ----------------------
    def batch_rename(self):
        paths = self.get_paths()
        if not paths:
            QMessageBox.warning(self, "提示", "请先选择文件或输入路径")
            return
        def task():
            for i, p in enumerate(paths, 1):
                if not os.path.isfile(p):
                    self.append_log(f"跳过（非文件）：{p}")
                    continue
                d, name = os.path.split(p)
                ext = os.path.splitext(name)[1]
                new = os.path.join(d, f"renamed_{i}{ext}")
                try:
                    os.rename(p, new)
                    self.append_log(f"重命名：{name} → {os.path.basename(new)}")
                except Exception as e:
                    self.append_log(f"重命名失败：{p} 错误：{e}")
        self.run_in_thread(task)

    def sort_by_extension(self):
        paths = self.get_paths()
        if not paths:
            QMessageBox.warning(self, "提示", "请先选择文件或输入路径")
            return
        def task():
            for p in paths:
                if os.path.isdir(p):
                    for root, _, files in os.walk(p):
                        for f in files:
                            src = os.path.join(root, f)
                            ext = os.path.splitext(f)[1].lower().lstrip('.') or 'no_ext'
                            dst_dir = os.path.join(root, ext)
                            os.makedirs(dst_dir, exist_ok=True)
                            try:
                                shutil.move(src, os.path.join(dst_dir, f))
                                self.append_log(f"移动：{f} → {dst_dir}")
                            except Exception as e:
                                self.append_log(f"移动失败：{src} 错误：{e}")
                elif os.path.isfile(p):
                    d, f = os.path.split(p)
                    ext = os.path.splitext(f)[1].lower().lstrip('.') or 'no_ext'
                    dst_dir = os.path.join(d, ext)
                    os.makedirs(dst_dir, exist_ok=True)
                    try:
                        shutil.move(p, os.path.join(dst_dir, f))
                        self.append_log(f"移动：{f} → {dst_dir}")
                    except Exception as e:
                        self.append_log(f"移动失败：{p} 错误：{e}")
        self.run_in_thread(task)

    def backup_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择要备份的文件夹")
        if not folder:
            return
        def task():
            base = os.path.basename(folder.rstrip('\\/'))
            dst = os.path.join(os.path.dirname(folder), base + '_backup_' + datetime.now().strftime('%Y%m%d_%H%M%S'))
            try:
                shutil.copytree(folder, dst)
                self.append_log(f"已备份：{folder} → {dst}")
            except Exception as e:
                self.append_log(f"备份失败：{e}")
        self.run_in_thread(task)

    def scan_qr(self):
        paths = self.get_paths()
        if not paths:
            QMessageBox.warning(self, "提示", "请先选择图片文件")
            return
        if QReader is None or cv2 is None:
            QMessageBox.warning(self, "依赖缺失", "qreader 或 opencv-python 未安装，请先 pip install qreader opencv-python")
            return
        def task():
            reader = QReader()
            for p in paths:
                if not os.path.isfile(p):
                    self.append_log(f"跳过：{p}")
                    continue
                try:
                    img = cv2.imread(p)
                    if img is None:
                        self.append_log(f"无法读取图像：{p}")
                        continue
                    res = reader.detect_and_decode(img)
                    if res:
                        self.append_log(f"{os.path.basename(p)} -> {res}")
                    else:
                        self.append_log(f"{os.path.basename(p)} -> 未检测到二维码")
                except Exception as e:
                    self.append_log(f"扫描失败：{p} 错误：{e}")
        self.run_in_thread(task)

    def generate_qr(self):
        paths = self.get_paths()
        if not paths:
            QMessageBox.warning(self, "提示", "请先输入文本或选择包含文本的文件路径（单个路径表示要生成二维码的文本/文件）")
            return
        if qrcode is None:
            QMessageBox.warning(self, "依赖缺失", "qrcode 未安装，请 pip install qrcode[pil]")
            return
        def task():
            for idx, p in enumerate(paths, 1):
                # 如果路径是文件则读取内容，否则将文本作为内容
                content = ''
                if os.path.isfile(p):
                    try:
                        with open(p, 'r', encoding='utf-8') as f:
                            content = f.read()
                    except Exception:
                        content = os.path.basename(p)
                else:
                    content = p
                img = qrcode.make(content)
                out = os.path.join(os.getcwd(), f'qr_{idx}.png')
                img.save(out)
                self.append_log(f"生成二维码：{out}")
        self.run_in_thread(task)

    def md_to_pdf(self):
        paths = self.get_paths()
        if not paths:
            QMessageBox.warning(self, "提示", "请先选择 Markdown 文件")
            return
        if pypandoc is None:
            QMessageBox.warning(self, "依赖缺失", "pypandoc 未安装或 pandoc 未就绪。请 pip install pypandoc 并安装系统 pandoc（https://pandoc.org/）。")
            return
        def task():
            for p in paths:
                if not os.path.isfile(p):
                    self.append_log(f"跳过（非文件）：{p}")
                    continue
                base = os.path.splitext(p)[0]
                out = base + '.pdf'
                try:
                    pypandoc.convert_file(p, 'pdf', outputfile=out)
                    self.append_log(f"转换成功：{out}")
                except Exception as e:
                    self.append_log(f"转换失败：{p} 错误：{e}")
        self.run_in_thread(task)

    def merge_pdf(self):
        paths = self.get_paths()
        if not paths:
            QMessageBox.warning(self, "提示", "请先选择要合并的 PDF 文件（按顺序填写或选择）")
            return
        if PdfFileMerger is None:
            QMessageBox.warning(self, "依赖缺失", "PyPDF4 未安装，请 pip install PyPDF4")
            return
        def task():
            merger = PdfFileMerger()
            for p in paths:
                if not os.path.isfile(p):
                    self.append_log(f"跳过：{p}")
                    continue
                try:
                    merger.append(p)
                    self.append_log(f"添加：{os.path.basename(p)}")
                except Exception as e:
                    self.append_log(f"添加失败：{p} 错误：{e}")
            out = os.path.join(os.getcwd(), 'merged_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '.pdf')
            try:
                merger.write(out)
                merger.close()
                self.append_log(f"合并完成：{out}")
            except Exception as e:
                self.append_log(f"合并失败：{e}")
        self.run_in_thread(task)

    def video_watermark(self):
        paths = self.get_paths()
        if not paths:
            QMessageBox.warning(self, "提示", "请先选择视频文件")
            return
        if mpy is None:
            QMessageBox.warning(self, "依赖缺失", "moviepy 未安装，请 pip install moviepy")
            return
        def task():
            for p in paths:
                if not os.path.isfile(p):
                    self.append_log(f"跳过：{p}")
                    continue
                try:
                    clip = mpy.VideoFileClip(p)
                    txt = mpy.TextClip(os.path.basename(p), fontsize=24, color='white', stroke_color='black', stroke_width=1)
                    txt = txt.set_pos(('right','bottom')).set_duration(clip.duration)
                    out_path = os.path.splitext(p)[0] + '_watermarked.mp4'
                    final = mpy.CompositeVideoClip([clip, txt])
                    final.write_videofile(out_path, codec='libx264', audio_codec='aac')
                    self.append_log(f"水印完成：{out_path}")
                except Exception as e:
                    self.append_log(f"视频处理失败：{p} 错误：{e}")
        self.run_in_thread(task)

    def txt_to_speech(self):
        paths = self.get_paths()
        if not paths:
            QMessageBox.warning(self, "提示", "请先选择 TXT 文件")
            return
        if gTTS is None:
            QMessageBox.warning(self, "依赖缺失", "gTTS 未安装，请 pip install gTTS")
            return
        def task():
            for p in paths:
                if not os.path.isfile(p):
                    self.append_log(f"跳过：{p}")
                    continue
                try:
                    with open(p, 'r', encoding='utf-8') as f:
                        txt = f.read()
                    tts = gTTS(txt, lang='zh-cn')
                    out = os.path.splitext(p)[0] + '.mp3'
                    tts.save(out)
                    self.append_log(f"生成语音：{out}")
                except Exception as e:
                    self.append_log(f"生成失败：{p} 错误：{e}")
        self.run_in_thread(task)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = MultiToolBox()
    win.show()
    sys.exit(app.exec_())

