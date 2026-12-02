import os
import sys

from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QLineEdit,
    QWidget,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QFileDialog
)

from PySide6.QtCore import QSettings

class Window(QWidget):
    def __init__(self):
        super().__init__()

        self.settings = QSettings("GameDevToolBox", "FindReplace")

        self.setWindowTitle("File Renamer")
        self.resize(400, 600)

        self.folder_edit = QLineEdit()
        self.folder_edit.setPlaceholderText("Select a folder...")
        browse_button = QPushButton("Browse...")

        folder_row = QHBoxLayout()
        folder_row.addWidget(self.folder_edit)
        folder_row.addWidget(browse_button)
        self.folder_edit.setText(self.settings.value("folder", "", type=str))

        names_row = QHBoxLayout()
        
        self.old_name_edit = QLineEdit()
        self.old_name_edit.setPlaceholderText("Old name")
        self.old_name_edit.setText(self.settings.value("old_name", "", type=str))
        
        self.new_name_edit = QLineEdit()
        self.new_name_edit.setPlaceholderText("New name")
        self.new_name_edit.setText(self.settings.value("new_name", "", type=str))
        
        names_row.addWidget(self.old_name_edit)
        names_row.addWidget(self.new_name_edit)

        rename_row = QHBoxLayout()
        rename_button = QPushButton("Rename...")
        rename_row.addWidget(rename_button)

        layout = QVBoxLayout()
        layout.addLayout(folder_row)
        layout.addLayout(names_row)
        layout.addLayout(rename_row)
        self.setLayout(layout)

        browse_button.clicked.connect(self.choose_folder)
        rename_button.clicked.connect(self.rename_files)
        
        self.folder_edit.textChanged.connect(
            lambda text: self.settings.setValue("folder", text)
        )
        self.old_name_edit.textChanged.connect(
            lambda text: self.settings.setValue("old_name", text)
        )
        self.new_name_edit.textChanged.connect(
            lambda text: self.settings.setValue("new_name", text)
        )

    def closeEvent(self, event):
        self.settings.setValue("folder", self.folder_edit.text())
        self.settings.setValue("old_name", self.old_name_edit.text())
        self.settings.setValue("new_name", self.new_name_edit.text())
        self.settings.sync()
        super().closeEvent(event)

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select folder")
        if folder:
            self.folder_edit.setText(folder)

    def rename_files(self):
        folder_path = self.folder_edit.text()
        old_name = self.old_name_edit.text()
        new_name = self.new_name_edit.text()

        for root, dirs, files in os.walk(folder_path):
            print(folder_path)
            for file in files:
                if old_name and old_name in file:
                    original_name = file
                    renamed_file = file.replace(old_name, new_name)

                    old_path = os.path.join(root, original_name)
                    new_path = os.path.join(root, renamed_file)

                    os.rename(old_path, new_path)

                    print("Replaced: " + original_name + " with: " + renamed_file)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    window = Window()
    window.show()

    sys.exit(app.exec())
