"""Rename files in a folder (and subfolders) by replacing part of their name."""

import os
import sys
from pathlib import Path

# Make the shared theme.py (in the repository root) importable from any subfolder.
_here = Path(__file__).resolve().parent
sys.path.insert(0, str(next((p for p in _here.parents if (p / "theme.py").exists()), _here)))

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLineEdit,
    QMessageBox,
    QWidget,
)

import theme


class Window(QWidget):
    def __init__(self):
        super().__init__()

        self.settings = QSettings("GameDevToolBox", "FindReplace")

        self.setWindowTitle("File Renamer")
        self.resize(560, 620)

        layout = theme.window_layout(self)

        # Folder
        self.folder_edit = QLineEdit(self.settings.value("folder", "", type=str))
        self.folder_edit.setPlaceholderText("Select a folder...")
        browse_button = theme.button("Browse...")
        browse_button.clicked.connect(self.choose_folder)

        folder_card = theme.Card("Folder")
        folder_card.add(theme.row(self.folder_edit, browse_button, stretch_index=0))
        folder_card.add(theme.label("All files in this folder and its subfolders are checked.", "hint"))

        # Names
        self.old_name_edit = QLineEdit(self.settings.value("old_name", "", type=str))
        self.old_name_edit.setPlaceholderText("Text to find")
        self.new_name_edit = QLineEdit(self.settings.value("new_name", "", type=str))
        self.new_name_edit.setPlaceholderText("Replace with")

        names_card = theme.Card("Rename")
        names_card.add(
            theme.row(
                theme.field("Find", self.old_name_edit),
                theme.field("Replace", self.new_name_edit),
                spacing=12,
            )
        )

        # Output
        self.log = theme.LogView("Preview or rename to see the affected files.")
        clear_button = theme.button("Clear", "ghost")
        clear_button.clicked.connect(self.log.clear)
        output_card = theme.Card()
        output_card.add(theme.row(theme.section_title("Output"), None, clear_button))
        output_card.add(self.log)

        # Actions
        self.status_label = theme.StatusLabel()
        preview_button = theme.button("Preview", tooltip="List matching files without renaming")
        rename_button = theme.button("Rename", "primary")
        preview_button.clicked.connect(self.preview)
        rename_button.clicked.connect(self.rename_files)

        layout.addWidget(theme.Header("File Renamer", "Find and replace text in file names."))
        layout.addWidget(folder_card)
        layout.addWidget(names_card)
        layout.addWidget(output_card, 1)
        layout.addLayout(theme.row(self.status_label, None, preview_button, rename_button))

        for edit, key in (
            (self.folder_edit, "folder"),
            (self.old_name_edit, "old_name"),
            (self.new_name_edit, "new_name"),
        ):
            edit.textChanged.connect(lambda text, key=key: self.settings.setValue(key, text))
            edit.textChanged.connect(lambda _text, edit=edit: theme.set_invalid(edit, False))
        self.old_name_edit.returnPressed.connect(self.preview)
        self.new_name_edit.returnPressed.connect(self.preview)

    def closeEvent(self, event):
        self.settings.setValue("folder", self.folder_edit.text())
        self.settings.setValue("old_name", self.old_name_edit.text())
        self.settings.setValue("new_name", self.new_name_edit.text())
        self.settings.sync()
        super().closeEvent(event)

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select folder", self.folder_edit.text())
        if folder:
            self.folder_edit.setText(folder)

    # ---------------------------------------------------------------- logic

    def validate(self):
        folder_path = self.folder_edit.text().strip()
        old_name = self.old_name_edit.text()
        if not os.path.isdir(folder_path):
            theme.set_invalid(self.folder_edit)
            self.status_label.set("error", "Select a valid folder.")
            return None
        if not old_name:
            theme.set_invalid(self.old_name_edit)
            self.status_label.set("error", "Enter the text to find.")
            return None
        return folder_path, old_name, self.new_name_edit.text()

    def find_matches(self, folder_path, old_name, new_name):
        matches = []
        for root, _dirs, files in os.walk(folder_path):
            for file in files:
                if old_name in file:
                    matches.append((root, file, file.replace(old_name, new_name)))
        return matches

    def preview(self):
        values = self.validate()
        if values is None:
            return
        matches = self.find_matches(*values)
        self.log.log(f"Preview: {len(matches)} file(s) match '{values[1]}'")
        for root, old, new in matches:
            self.log.log(f"{os.path.relpath(os.path.join(root, old), values[0])}  ->  {new}")
        state = "success" if matches else "warning"
        self.status_label.set(state, f"{len(matches)} file(s) would be renamed")

    def rename_files(self):
        values = self.validate()
        if values is None:
            return
        folder_path, old_name, new_name = values
        matches = self.find_matches(folder_path, old_name, new_name)
        if not matches:
            self.status_label.set("warning", "No files match.")
            self.log.log(f"No files contain '{old_name}'", "warning")
            return

        answer = QMessageBox.question(
            self,
            "Rename files",
            f"Rename {len(matches)} file(s), replacing '{old_name}' with '{new_name}'?",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        renamed = failed = 0
        for root, original_name, renamed_file in matches:
            old_path = os.path.join(root, original_name)
            new_path = os.path.join(root, renamed_file)
            try:
                if os.path.exists(new_path):
                    raise FileExistsError("a file with that name already exists")
                os.rename(old_path, new_path)
            except OSError as error:
                failed += 1
                self.log.log(f"Could not rename {original_name}: {error}", "error")
                continue
            renamed += 1
            self.log.log(f"Renamed {original_name}  ->  {renamed_file}", "success")

        if failed:
            self.status_label.set("warning", f"Renamed {renamed} file(s), {failed} failed")
        else:
            self.status_label.set("success", f"Renamed {renamed} file(s)")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    theme.apply(app)

    window = Window()
    window.show()

    sys.exit(app.exec())
