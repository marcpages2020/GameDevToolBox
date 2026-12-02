import os
import sys
from pathlib import Path
import subprocess

from PySide6.QtWidgets import QApplication, QListWidget, QPushButton, QVBoxLayout, QWidget

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GameDevToolbox")
        
        layout = QVBoxLayout(self)
        self.file_list = QListWidget()
        self.file_list.addItems(self.list_files())
        
        run_button = QPushButton("Run")
        run_button.clicked.connect(self.run_selected_script)
        
        layout.addWidget(self.file_list)
        layout.addWidget(run_button)

    def list_files(self):
        os
        scripts_dir = Path(__file__).resolve().parent / "Scripts"
        return sorted(path.name for path in scripts_dir.iterdir() if path.is_file())

    def run_selected_script(self):
        selected_items = self.file_list.selectedItems()
        if not selected_items:
            return

        item = selected_items[0]
        path = Path(__file__).resolve().parent / "Scripts" / item.text()
        print(f"Running: {path}")
        
        result = subprocess.run(
            [sys.executable, str(path)],
            capture_output=True,
            text=True,
            )
        
        print(result.stdout)
        print(result.stderr)
        print("Exit code:", result.returncode)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = Window()
    window.show()

    sys.exit(app.exec())