from pathlib import Path
import shutil
import sys

from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QLineEdit,
    QWidget,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QFileDialog,
    QListWidget,
    QListWidgetItem
)

from PySide6.QtCore import QSettings
from PySide6.QtCore import Qt

paths_to_clean =["Binaries", "Build", "Intermediate", "Saved/Autosaves", "Saved/Collections", "Saved/Cooked", "Saved/Crashes",
                 "Saved/Logs", "Saved/MaterialStats", "Saved/MaterialStatsDebug", "Saved/Shaders", "Saved/StagedBuilds", "Saved/Temp", "Saved/webcache_6613"]

class Window(QWidget):
    def __init__(self):
        super().__init__()
        
        self.settings = QSettings("GameDevToolBox", "UnrealCleaner")
        
        self.setWindowTitle("Unreal Cleaner")
        self.resize(800, 900)
        
        folder_text = QLabel("Project Root Folder:")
        self.folder_edit = QLineEdit()
        self.folder_edit.setPlaceholderText("Folder Root...")
        browse_button = QPushButton("Browse...")
        
        folder_row = QHBoxLayout()
        folder_row.addWidget(folder_text)
        folder_row.addWidget(self.folder_edit)
        folder_row.addWidget(browse_button)
        self.folder_edit.setText(self.settings.value("folder", "", type=str))
        self.folder_edit.textChanged.connect(lambda text: self.settings.setValue("folder", text))
        
        browse_button.clicked.connect(self.choose_folder)
        
        clean_row = QHBoxLayout()
        clean_button = QPushButton("Clean")
        clean_row.addWidget(clean_button)
        
        clean_button.clicked.connect(self.clean_project)

        self.paths_list = QListWidget()
        saved_paths = self.settings.value("paths_to_clean", paths_to_clean)
        if isinstance(saved_paths, str):
            saved_paths = [saved_paths]
        for relative_path in saved_paths:
            if relative_path:
                self.add_path_item(str(relative_path))

        self.paths_list.itemChanged.connect(self.save_paths)

        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Relative path...")

        add_button = QPushButton("Add")
        remove_button = QPushButton("Remove")

        path_row = QHBoxLayout()
        path_row.addWidget(self.path_edit)
        path_row.addWidget(add_button)
        path_row.addWidget(remove_button)

        add_button.clicked.connect(lambda: self.add_path(self.path_edit.text()))
        self.path_edit.returnPressed.connect(lambda: self.add_path(self.path_edit.text()))
        remove_button.clicked.connect(self.remove_selected_path)
        
        layout = QVBoxLayout()
        layout.addLayout(folder_row)
        layout.addWidget(self.paths_list)
        layout.addLayout(path_row)
        layout.addLayout(clean_row)
        self.setLayout(layout)

    def add_path_item(self, relative_path):
        item = QListWidgetItem(relative_path)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
        self.paths_list.addItem(item)

    def add_path(self, relative_path):
        relative_path = relative_path.strip().replace("\\", "/")
        if not relative_path:
            return

        path = Path(relative_path)
        if path.is_absolute() or ".." in path.parts or relative_path == ".":
            print("Only relative paths inside the project folder are allowed")
            return

        self.add_path_item(relative_path)
        self.save_paths()
        self.path_edit.clear()

    def remove_selected_path(self):
        for item in self.paths_list.selectedItems():
            self.paths_list.takeItem(self.paths_list.row(item))
        self.save_paths()

    def save_paths(self, _item=None):
        paths = [
            self.paths_list.item(index).text().strip().replace("\\", "/")
            for index in range(self.paths_list.count())
            if self.paths_list.item(index).text().strip()
        ]
        self.settings.setValue("paths_to_clean", paths)

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select folder")
        if folder:
            self.folder_edit.setText(folder)
            self.settings.setValue("folder", folder)

    def clean_project(self):
        project_root = Path(self.folder_edit.text())
        if not project_root.is_dir():
            print("Please select a valid project folder")
            return

        resolved_project_root = project_root.resolve()

        for index in range(self.paths_list.count()):
            relative_path = self.paths_list.item(index).text().strip()
            if not relative_path:
                continue

            relative_path_object = Path(relative_path)
            if (
                relative_path_object.is_absolute()
                or ".." in relative_path_object.parts
                or relative_path == "."
            ):
                print("Skipped unsafe path: " + relative_path)
                continue

            path = (resolved_project_root / relative_path_object).resolve()
            try:
                path.relative_to(resolved_project_root)
            except ValueError:
                print("Skipped unsafe path: " + relative_path)
                continue

            print("Deleting: " + str(path))
            if path.exists():
                try:
                    if path.is_dir():
                        shutil.rmtree(path)
                    else:
                        path.unlink()
                except OSError as error:
                    print("Could not delete " + str(path) + ": " + str(error))


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = Window()
    window.show()

    sys.exit(app.exec())   