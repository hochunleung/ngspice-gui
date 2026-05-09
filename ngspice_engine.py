from PySide6.QtCore import QObject, Signal, Slot
from PySpice.Spice.NgSpice.Shared import NgSpiceShared, NgSpiceCommandError
import os

class NgSpiceHandler(NgSpiceShared):
    """繼承 NgSpiceShared 以實現回調函數"""
    def __init__(self, emitter, **kwargs):
        super().__init__(**kwargs)
        self.emitter = emitter

    def send_char(self, message, spice_id):
        """日誌輸出回調"""
        try:
            # 處理 Python 3.14/CFFI 可能直接傳回 str 的情況
            msg = message.decode('utf-8', errors='ignore') if hasattr(message, 'decode') else str(message)
            if msg.strip():
                self.emitter.output_received.emit(msg)
        except Exception:
            pass
        return 0

    def send_stat(self, message, spice_id):
        """進度/統計信息回調 (核心：獲取進度)"""
        try:
            msg = message.decode('utf-8', errors='ignore') if hasattr(message, 'decode') else str(message)
            self.emitter.progress_received.emit(msg)
        except Exception:
            pass
        return 0

class NgspiceEngine(QObject):
    """負責與 ngspice 共享庫交互的核心引擎"""
    output_received = Signal(str)
    progress_received = Signal(str)
    process_finished = Signal(int)

    def __init__(self, netlist_path):
        super().__init__()
        self.abs_path = os.path.abspath(netlist_path)
        self.work_dir = os.path.dirname(self.abs_path)
        
        # 設置環境變量以獲取進度
        os.environ["NGSPICE_MEAS_RAWFILE"] = "1"
        # 初始化 PySpice 處理器
        try:
            self._ngspice = NgSpiceHandler(self)
        except Exception:
            pass

    @Slot()
    def start(self):
        try:
            # 載入網表
            os.chdir(self.work_dir)
            self._ngspice.exec_command(f'source {self.abs_path}')
        except NgSpiceCommandError:
            self.output_received.emit("Note: Netlist sourced. Check log for ngspice messages.\n")
        except Exception as e:
            self.output_received.emit(f"Engine Error: {str(e)}\n")

    @Slot(str)
    def send_command(self, cmd):
        try:
            self._ngspice.exec_command(cmd.strip())
            return True
        except Exception as e:
            self.output_received.emit(f"Command Error: {str(e)}\n")
            return False

    @Slot()
    def stop(self):
        try:
            self._ngspice.exec_command('stop')
        except:
            pass