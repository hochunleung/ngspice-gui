import sys
from PySide6.QtWidgets import QApplication
from ngspice_gui_app import NgspiceGUI

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python ngspice-gui.py <netlist>")
        sys.exit(1)
    
    qt_app = QApplication(sys.argv)
    gui = NgspiceGUI(sys.argv[1])
    gui.show()
    sys.exit(qt_app.exec())