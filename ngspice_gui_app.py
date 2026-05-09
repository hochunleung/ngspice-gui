from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QScrollArea, QPlainTextEdit, 
                             QFrame, QLabel, QMenu, QProgressBar)
from PySide6.QtCore import Qt, QTimer, QThread, Signal
from PySide6.QtGui import QFont, QAction
import os, json
from ngspice_engine import NgspiceEngine
from analysis_dialog import AnalysisDialog

class NgspiceGUI(QMainWindow):
    command_requested = Signal(str)

    def __init__(self, netlist):
        super().__init__()
        self.setWindowTitle(f"ngspice-gui Pro - {netlist}")
        self.resize(1100, 800)
        
        self.netlist_name = os.path.basename(netlist)
        self.base_name = os.path.splitext(self.netlist_name)[0]
        
        self.load_config()
        self.added_analyses = []
        
        # 初始化引擎與後台執行緒
        self.engine_thread = QThread()
        self.engine = NgspiceEngine(netlist)
        self.engine.moveToThread(self.engine_thread)
        
        # 連結跨執行緒信號
        self.engine.output_received.connect(self.write_log)
        self.engine.progress_received.connect(self.update_simulation_progress)
        self.command_requested.connect(self.engine.send_command)
        
        # 啟動後台執行緒
        self.engine_thread.start()
        
        self.setup_ui()
        # 使用定時器延遲啟動，確保 GUI 視窗先顯示出來
        QTimer.singleShot(100, self.engine.start)

    def load_config(self):
        config_path = os.path.join(os.path.dirname(__file__), 'analysis_config.json')
        with open(config_path, 'r') as f:
            self.analysis_config = json.load(f)
        for cfg in self.analysis_config:
            cfg['default_file'] = cfg['default_file_template'].format(base_name=self.base_name)

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central) # 改為垂直佈局，讓 Log 在底部

        # 上方：分析管理區域
        top_content = QWidget()
        top_layout = QHBoxLayout(top_content)
        top_layout.setContentsMargins(0, 0, 0, 0)

        # 左側控制區
        self.left_panel = QFrame()
        self.left_panel.setFixedWidth(450)
        left_layout = QVBoxLayout(self.left_panel)
        
        btn_layout = QHBoxLayout()
        self.add_btn = QPushButton("🚀 Add Analysis")
        self.add_btn.setFixedHeight(50)
        self.add_btn.clicked.connect(self.show_add_dialog)
        
        self.run_all_btn = QPushButton("☄️ Run All")
        self.run_all_btn.setFixedHeight(50)
        self.run_all_btn.setEnabled(False)
        self.run_all_btn.clicked.connect(self.run_all_simulations)

        btn_layout.addWidget(self.add_btn)
        btn_layout.addWidget(self.run_all_btn)
        left_layout.addLayout(btn_layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.list_container)
        left_layout.addWidget(self.scroll)

        top_layout.addWidget(self.left_panel)
        top_layout.addStretch() # 保持面板靠左

        # 底部 Log 區 (縮小面積)
        self.log_area = QPlainTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setFont(QFont("Consolas", 10))
        self.log_area.setStyleSheet("background-color: #1e1e1e; color: #d4d4d4;")
        self.log_area.setFixedHeight(100) # 約 3-4 行的高度

        main_layout.addWidget(top_content)
        main_layout.addWidget(self.progress_bar)
        main_layout.addWidget(self.log_area)

    def show_add_dialog(self, edit_index=None):
        cfg = self.analysis_config
        # 確保 edit_index 是整數（防止被訊號傳來的 bool 值干擾）
        if edit_index is not None and not isinstance(edit_index, bool):
            initial_data = self.added_analyses[edit_index]
            cfg = [c for c in self.analysis_config if c['id'] == initial_data['id']]
            dialog = AnalysisDialog(self, cfg, self.on_dialog_save, initial_data, edit_index)
        else:
            dialog = AnalysisDialog(self, self.analysis_config, self.on_dialog_save, None, None)
        dialog.exec()

    def on_dialog_save(self, data, edit_index):
        if edit_index is None: self.added_analyses.append(data)
        else: self.added_analyses[edit_index] = data
        self.refresh_analysis_list()

    def run_all_simulations(self):
        for analysis in self.added_analyses: self.execute_simulation(analysis)

    def refresh_analysis_list(self):
        self.run_all_btn.setEnabled(len(self.added_analyses) > 0)
        while self.list_layout.count():
            child = self.list_layout.takeAt(0)
            if child.widget(): child.widget().deleteLater()
        for i, analysis in enumerate(self.added_analyses): self.create_analysis_item(i, analysis)

    def create_analysis_item(self, index, data):
        item = QFrame()
        item.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Raised)
        item.setStyleSheet("QFrame { background-color: #2d2d2d; border-radius: 8px; margin: 2px; }")
        layout = QVBoxLayout(item)
        
        header = QHBoxLayout()
        title = QLabel(data['title'])
        title.setStyleSheet("font-weight: bold; color: #3a7ebf; font-size: 14px;")
        header.addWidget(title)
        
        header.addStretch()
        for txt, d in [("Edit", None), ("⏫", "top"), ("🔼", "up"), ("🔽", "down"), ("⏬", "bottom")]:
            btn = QPushButton(txt)
            btn.setFixedSize(40 if txt != "Edit" else 60, 24)
            if txt == "Edit": btn.clicked.connect(lambda: self.show_add_dialog(index))
            else: btn.clicked.connect(lambda checked, idx=index, dr=d: self.move_analysis(idx, dr))
            header.addWidget(btn)
            
        sim_btn = QPushButton("▶ Simulate")
        sim_btn.clicked.connect(lambda: self.execute_simulation(data))
        header.addWidget(sim_btn)
        layout.addLayout(header)
        
        preview = QLabel(" | ".join(data['commands']))
        preview.setStyleSheet("color: #888888; font-family: Consolas; font-size: 10px;")
        layout.addWidget(preview)
        
        item.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        item.customContextMenuRequested.connect(lambda pos, idx=index: self.show_context_menu(pos, idx))
        self.list_layout.addWidget(item)

    def move_analysis(self, index, direction):
        item = self.added_analyses.pop(index)
        if direction == "top": self.added_analyses.insert(0, item)
        elif direction == "up": self.added_analyses.insert(max(0, index-1), item)
        elif direction == "down": self.added_analyses.insert(min(len(self.added_analyses), index+1), item)
        else: self.added_analyses.append(item)
        self.refresh_analysis_list()

    def show_context_menu(self, pos, index):
        menu = QMenu()
        delete_action = QAction("🗑️ Delete", self)
        delete_action.triggered.connect(lambda: (self.added_analyses.pop(index), self.refresh_analysis_list()))
        menu.addAction(delete_action)
        menu.exec(self.sender().mapToGlobal(pos))

    def execute_simulation(self, data):
        for cmd in data['commands']: self.engine.send_command(cmd)

    def update_simulation_progress(self, text):
        """解析來自 ngspice 的進度字符串 (例如 "tran: 25.4%")"""
        if "%" in text:
            try:
                # 提取百分比數值
                parts = text.split(":")
                if len(parts) > 1:
                    val_str = parts[1].replace("%", "").strip()
                    progress_val = int(float(val_str))
                    self.progress_bar.setVisible(True)
                    self.progress_bar.setValue(progress_val)
                    if progress_val >= 100:
                        self.progress_bar.setVisible(False)
            except Exception:
                pass

    def write_log(self, text):
        self.log_area.appendPlainText(text)
        self.log_area.verticalScrollBar().setValue(self.log_area.verticalScrollBar().maximum())

    def closeEvent(self, event):
        """當視窗關閉時，確保 ngspice 引擎停止運行"""
        self.engine.stop()
        self.engine_thread.quit()
        self.engine_thread.wait()
        event.accept()