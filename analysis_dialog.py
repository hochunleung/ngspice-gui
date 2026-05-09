from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, 
                             QWidget, QLabel, QLineEdit, QCheckBox, 
                             QPushButton, QComboBox, QTextEdit, QFormLayout)
from PySide6.QtCore import Qt

class AnalysisDialog(QDialog):
    def __init__(self, parent, configs, save_callback, initial_data=None, edit_index=None):
        super().__init__(parent)
        self.setWindowTitle("Select/Edit Analysis")
        self.resize(550, 750)
        self.configs = configs
        self.save_callback = save_callback
        self.edit_index = edit_index
        
        self.layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.layout.addWidget(self.tabs)
        
        self.tab_data = {}
        for cfg in configs:
            tab = QWidget()
            self.tabs.addTab(tab, cfg['title'])
            self.tab_data[cfg['title']] = self.setup_tab(tab, cfg, initial_data)

        if initial_data:
            for i in range(self.tabs.count()):
                if self.tabs.tabText(i) == initial_data['title']:
                    self.tabs.setCurrentIndex(i)
                    break

        # 操作按鈕
        btn_layout = QHBoxLayout()
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        self.save_btn = QPushButton("Update" if edit_index is not None else "Add")
        self.save_btn.setDefault(True)
        self.save_btn.clicked.connect(self.on_save)
        
        btn_layout.addStretch()
        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addWidget(self.save_btn)
        self.layout.addLayout(btn_layout)

    def setup_tab(self, tab, cfg, initial_data):
        layout = QVBoxLayout(tab)
        form = QFormLayout()
        
        field_widgets = {}
        is_this_tab = initial_data and initial_data['id'] == cfg['id']

        for i, field in enumerate(cfg['fields']):
            name, default = field[0], field[1]
            val = initial_data['field_values'][name] if is_this_tab else default
            
            if len(field) > 2: # Dropdown
                widget = QComboBox()
                widget.addItems(field[2])
                widget.setCurrentText(val)
                widget.currentTextChanged.connect(lambda: self.update_preview(cfg['title']))
            else:
                widget = QLineEdit(val)
                widget.textChanged.connect(lambda: self.update_preview(cfg['title']))
            
            form.addRow(name, widget)
            field_widgets[name] = widget

        layout.addLayout(form)

        # 保存設置
        save_chk = QCheckBox("Save result?")
        save_chk.setChecked(initial_data['save'] if is_this_tab else True)
        save_chk.toggled.connect(lambda: self.update_preview(cfg['title']))
        layout.addWidget(save_chk)

        file_layout = QHBoxLayout()
        file_layout.addWidget(QLabel("Raw File:"))
        file_edit = QLineEdit(initial_data['file'] if is_this_tab else cfg['default_file'])
        file_edit.textChanged.connect(lambda: self.update_preview(cfg['title']))
        file_layout.addWidget(file_edit)
        layout.addLayout(file_layout)

        opt_layout = QHBoxLayout()
        rem_chk = QCheckBox("remzerovec")
        rem_chk.setChecked(initial_data['remzerovec'] if is_this_tab else True)
        rem_chk.toggled.connect(lambda: self.update_preview(cfg['title']))
        app_chk = QCheckBox("append")
        app_chk.setChecked(initial_data['append'] if is_this_tab else False)
        app_chk.toggled.connect(lambda: self.update_preview(cfg['title']))
        opt_layout.addWidget(rem_chk)
        opt_layout.addWidget(app_chk)
        layout.addLayout(opt_layout)

        layout.addWidget(QLabel("Command Preview (Editable):"))
        preview = QTextEdit()
        preview.setFontFamily("Consolas")
        layout.addWidget(preview)

        self.tab_data[cfg['title']] = {
            "cfg": cfg, "fields": field_widgets, "save": save_chk,
            "file": file_edit, "rem": rem_chk, "app": app_chk, "preview": preview
        }
        
        self.update_preview(cfg['title'])
        return self.tab_data[cfg['title']]

    def update_preview(self, tab_name):
        d = self.tab_data[tab_name]
        params = {k: (w.currentText() if isinstance(w, QComboBox) else w.text()) 
                 for k, w in d['fields'].items()}
        try:
            sim_cmd = d['cfg']['cmd_template'].format(**params)
        except: sim_cmd = "ERROR in params"
        
        all_cmds = [sim_cmd]
        if d['save'].isChecked():
            if d['rem'].isChecked(): all_cmds.append("remzerovec")
            if d['app'].isChecked(): all_cmds.append("set appendwrite")
            else: all_cmds.append("unset appendwrite")
            all_cmds.append(f"write {d['file'].text()}")
        
        d['preview'].setPlainText("\n".join(all_cmds))

    def on_save(self):
        tab_title = self.tabs.tabText(self.tabs.currentIndex())
        d = self.tab_data[tab_title]
        
        commands = [l.strip() for l in d['preview'].toPlainText().split('\n') if l.strip()]

        self.save_callback({
            "id": d['cfg']['id'],
            "title": d['cfg']['title'],
            "cmd_template": d['cfg']['cmd_template'],
            "field_values": {k: (w.currentText() if isinstance(w, QComboBox) else w.text()) 
                           for k, w in d['fields'].items()},
            "save": d['save'].isChecked(),
            "file": d['file'].text(),
            "remzerovec": d['rem'].isChecked(),
            "append": d['app'].isChecked(),
            "commands": commands
        }, self.edit_index)
        self.accept()