import sys
from pathlib import Path
import subprocess

from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Game Dev Toolbox")
        self.resize(520, 460)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("Game Dev Toolbox")
        title.setObjectName("title")

        subtitle = QLabel("Choose a utility and run it in the Scripts folder.")
        subtitle.setObjectName("subtitle")

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search utilities...")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.textChanged.connect(self.filter_files)

        self.file_list = QListWidget()
        self.file_list.addItems(self.list_files())
        self.file_list.itemDoubleClicked.connect(lambda _item: self.run_selected_script())

        run_button = QPushButton("Run")
        run_button.clicked.connect(self.run_selected_script)
        run_button.setObjectName("runButton")

        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("status")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.search_box)
        layout.addWidget(self.file_list)
        layout.addWidget(run_button)
        layout.addWidget(self.status_label)

    def list_files(self):
        scripts_dir = Path(__file__).resolve().parent / "Scripts"
        return sorted(path.name for path in scripts_dir.iterdir() if path.is_file())

    def filter_files(self, text):
        query = text.strip().lower()
        for index in range(self.file_list.count()):
            item = self.file_list.item(index)
            item.setHidden(query not in item.text().lower())

    def run_selected_script(self):
        selected_items = self.file_list.selectedItems()
        if not selected_items:
            self.status_label.setText("Select a utility to run.")
            return

        item = selected_items[0]
        path = Path(__file__).resolve().parent / "Scripts" / item.text()
        self.status_label.setText(f"Running {item.text()}...")

        result = subprocess.run(
            [sys.executable, str(path)],
            capture_output=True,
            text=True,
        )

        print(result.stdout)
        print(result.stderr)
        print("Exit code:", result.returncode)
        if result.returncode == 0:
            self.status_label.setText(f"{item.text()} completed successfully")
        else:
            self.status_label.setText(f"{item.text()} failed (exit code {result.returncode})")


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = Window()
    window.show()

    sys.exit(app.exec())