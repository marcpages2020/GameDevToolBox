"""Delete generated Unreal project folders (Binaries, Intermediate, Saved/...)."""

from pathlib import Path
import os
import re
import shutil
import sys

# Make the shared theme.py (in the repository root) importable from any subfolder.
_here = Path(__file__).resolve().parent
sys.path.insert(0, str(next((p for p in _here.parents if (p / "theme.py").exists()), _here)))

from PySide6.QtCore import QProcess, QSettings, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QFileDialog,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QWidget,
)

import theme

paths_to_clean = ["Binaries", "Build", "Intermediate", "Saved/Autosaves", "Saved/Collections", "Saved/Cooked", "Saved/Crashes",
                  "Saved/Logs", "Saved/MaterialStats", "Saved/MaterialStatsDebug", "Saved/Shaders", "Saved/StagedBuilds", "Saved/Temp", "Saved/webcache_6613"]


def is_safe_relative(relative_path):
    path = Path(relative_path)
    return not (path.is_absolute() or ".." in path.parts or relative_path in ("", "."))


def find_version_selector():
    """Locate UnrealVersionSelector.exe, the tool behind "Generate Visual Studio project files"."""
    if sys.platform == "win32":
        import winreg

        # The .uproject right-click command registered by the Epic Games Launcher.
        try:
            command = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, r"Unreal.ProjectFile\shell\rungenproj\command")
        except OSError:
            command = ""
        match = re.match(r'\s*"([^"]+)"|\s*(\S+)', command)
        if match:
            exe = Path(match.group(1) or match.group(2))
            if exe.is_file():
                return exe

    for root in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
        if root:
            exe = Path(root) / "Epic Games/Launcher/Engine/Binaries/Win64/UnrealVersionSelector.exe"
            if exe.is_file():
                return exe
    return None


class Window(QWidget):
    def __init__(self):
        super().__init__()

        self.settings = QSettings("GameDevToolBox", "UnrealCleaner")

        self.setWindowTitle("Unreal Cleaner")
        self.resize(640, 760)

        layout = theme.window_layout(self)

        # Project folder
        self.folder_edit = QLineEdit(self.settings.value("folder", "", type=str))
        self.folder_edit.setPlaceholderText("Folder containing the .uproject...")
        self.folder_edit.textChanged.connect(self.on_folder_changed)
        browse_button = theme.button("Browse...")
        browse_button.clicked.connect(self.choose_folder)

        self.project_hint = theme.label("", "hint")

        folder_card = theme.Card("Project root")
        folder_card.add(theme.row(self.folder_edit, browse_button, stretch_index=0))
        folder_card.add(self.project_hint)

        # Paths to delete
        self.paths_list = QListWidget()
        self.paths_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.paths_list.setMinimumHeight(160)
        saved_paths = self.settings.value("paths_to_clean", paths_to_clean)
        if isinstance(saved_paths, str):
            saved_paths = [saved_paths]
        for relative_path in saved_paths:
            if relative_path:
                self.add_path_item(str(relative_path))
        self.paths_list.itemChanged.connect(self.save_paths)

        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Add a relative path, e.g. Saved/Logs")
        self.path_edit.textChanged.connect(lambda _text: theme.set_invalid(self.path_edit, False))
        add_button = theme.button("Add")
        remove_button = theme.button("Remove", tooltip="Remove the selected paths from the list")
        reset_button = theme.button("Reset", "ghost", tooltip="Restore the default list")

        add_button.clicked.connect(lambda: self.add_path(self.path_edit.text()))
        self.path_edit.returnPressed.connect(lambda: self.add_path(self.path_edit.text()))
        remove_button.clicked.connect(self.remove_selected_path)
        reset_button.clicked.connect(self.reset_paths)

        paths_card = theme.Card()
        paths_card.add(theme.row(theme.section_title("Folders to delete"), None, reset_button))
        paths_card.add(self.paths_list)
        paths_card.add(theme.row(self.path_edit, add_button, remove_button, stretch_index=0))
        paths_card.add(theme.label("Double-click a path to edit it. Paths are relative to the project root.", "hint"))

        # Output
        self.log = theme.LogView("Deleted folders will be listed here.")
        clear_button = theme.button("Clear", "ghost")
        clear_button.clicked.connect(self.log.clear)
        output_card = theme.Card()
        output_card.add(theme.row(theme.section_title("Output"), None, clear_button))
        output_card.add(self.log)

        # Actions
        self.status_label = theme.StatusLabel()
        self.generate_checkbox = QCheckBox("Generate Visual Studio project files")
        self.generate_checkbox.setToolTip("After cleaning, regenerate the .sln like right-clicking the .uproject does")
        self.generate_checkbox.setChecked(self.settings.value("generate_project_files", False, type=bool))
        self.generate_checkbox.toggled.connect(lambda checked: self.settings.setValue("generate_project_files", checked))
        self.clean_button = theme.button("Clean project", "danger")
        self.clean_button.clicked.connect(self.clean_project)
        self.generate_process = None

        layout.addWidget(theme.Header("Unreal Cleaner", "Remove generated folders to shrink a project or force a clean rebuild."))
        layout.addWidget(folder_card)
        layout.addWidget(paths_card, 3)
        layout.addWidget(output_card, 2)
        layout.addLayout(theme.row(self.status_label, None, self.generate_checkbox, self.clean_button))

        self.on_folder_changed(self.folder_edit.text())

    # ---------------------------------------------------------------- folder

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select folder", self.folder_edit.text())
        if folder:
            self.folder_edit.setText(folder)

    def on_folder_changed(self, text):
        self.settings.setValue("folder", text)
        theme.set_invalid(self.folder_edit, False)
        folder = Path(text.strip()) if text.strip() else None
        if folder is None:
            self.project_hint.setText("Select the folder that contains your .uproject file.")
        elif not folder.is_dir():
            self.project_hint.setText("Folder not found.")
        else:
            projects = list(folder.glob("*.uproject"))
            if projects:
                self.project_hint.setText(f"Unreal project: {projects[0].stem}")
            else:
                self.project_hint.setText("No .uproject file found in this folder.")

    # ---------------------------------------------------------------- path list

    def add_path_item(self, relative_path):
        item = QListWidgetItem(relative_path)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
        self.paths_list.addItem(item)

    def add_path(self, relative_path):
        relative_path = relative_path.strip().replace("\\", "/")
        if not relative_path:
            return

        if not is_safe_relative(relative_path):
            theme.set_invalid(self.path_edit)
            self.status_label.set("error", "Only relative paths inside the project folder are allowed.")
            return

        self.add_path_item(relative_path)
        self.save_paths()
        self.path_edit.clear()
        self.status_label.set("idle", f"Added {relative_path}")

    def remove_selected_path(self):
        for item in self.paths_list.selectedItems():
            self.paths_list.takeItem(self.paths_list.row(item))
        self.save_paths()

    def reset_paths(self):
        self.paths_list.blockSignals(True)
        self.paths_list.clear()
        for relative_path in paths_to_clean:
            self.add_path_item(relative_path)
        self.paths_list.blockSignals(False)
        self.save_paths()
        self.status_label.set("idle", "Restored the default list")

    def save_paths(self, _item=None):
        paths = [
            self.paths_list.item(index).text().strip().replace("\\", "/")
            for index in range(self.paths_list.count())
            if self.paths_list.item(index).text().strip()
        ]
        self.settings.setValue("paths_to_clean", paths)

    # ---------------------------------------------------------------- clean

    def clean_project(self):
        project_root = Path(self.folder_edit.text().strip())
        if not self.folder_edit.text().strip() or not project_root.is_dir():
            theme.set_invalid(self.folder_edit)
            self.status_label.set("error", "Please select a valid project folder.")
            return

        resolved_project_root = project_root.resolve()

        targets = []
        for index in range(self.paths_list.count()):
            relative_path = self.paths_list.item(index).text().strip()
            if not relative_path:
                continue

            if not is_safe_relative(relative_path):
                self.log.log(f"Skipped unsafe path: {relative_path}", "warning")
                continue

            path = (resolved_project_root / relative_path).resolve()
            try:
                path.relative_to(resolved_project_root)
            except ValueError:
                self.log.log(f"Skipped unsafe path: {relative_path}", "warning")
                continue

            if path.exists():
                targets.append((relative_path, path))

        if not targets:
            self.status_label.set("success", "Nothing to clean.")
            self.log.log("None of the listed folders exist. Project is already clean.", "success")
            if self.generate_checkbox.isChecked():
                self.generate_project_files(resolved_project_root)
            return

        listing = "\n".join(f"  •  {relative}" for relative, _ in targets)
        answer = QMessageBox.warning(
            self,
            "Clean project",
            f"Permanently delete these {len(targets)} item(s) from\n{resolved_project_root}?\n\n{listing}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            self.status_label.set("idle", "Clean cancelled")
            return

        deleted = failed = 0
        for relative_path, path in targets:
            try:
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
            except OSError as error:
                failed += 1
                self.log.log(f"Could not delete {relative_path}: {error}", "error")
                continue
            deleted += 1
            self.log.log(f"Deleted {relative_path}", "success")

        if failed:
            self.status_label.set("warning", f"Deleted {deleted} item(s), {failed} failed")
        else:
            self.status_label.set("success", f"Deleted {deleted} item(s)")

        if self.generate_checkbox.isChecked():
            self.generate_project_files(resolved_project_root)

    # ---------------------------------------------------------------- project files

    def generate_project_files(self, project_root):
        projects = sorted(project_root.glob("*.uproject"))
        if not projects:
            self.log.log("Skipped project file generation: no .uproject found.", "warning")
            return

        selector = find_version_selector()
        if selector is None:
            self.log.log("Could not find UnrealVersionSelector.exe. Is the Epic Games Launcher installed?", "error")
            self.status_label.set("error", "Project file generation failed")
            return

        uproject = projects[0]
        self.log.log(f"Generating Visual Studio project files for {uproject.name}...")
        self.status_label.set("busy", "Generating project files...")
        self.clean_button.setEnabled(False)

        process = QProcess(self)
        process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        process.finished.connect(self.on_generate_finished)
        process.errorOccurred.connect(self.on_generate_error)
        self.generate_process = process
        process.start(str(selector), ["/projectfiles", str(uproject)])

    def on_generate_finished(self, exit_code, _exit_status):
        output = bytes(self.generate_process.readAll()).decode(errors="replace").strip()
        for line in output.splitlines():
            self.log.log(line)
        if exit_code == 0:
            self.log.log("Visual Studio project files generated.", "success")
            self.status_label.set("success", "Project files generated")
        else:
            self.log.log(f"Project file generation failed (exit code {exit_code}).", "error")
            self.status_label.set("error", "Project file generation failed")
        self.clean_button.setEnabled(True)
        self.generate_process = None

    def on_generate_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.log.log(f"Could not start UnrealVersionSelector: {self.generate_process.errorString()}", "error")
            self.status_label.set("error", "Project file generation failed")
            self.clean_button.setEnabled(True)
            self.generate_process = None


if __name__ == "__main__":
    app = QApplication(sys.argv)
    theme.apply(app)

    window = Window()
    window.show()

    sys.exit(app.exec())
