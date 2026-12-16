import ast
import os
import sys
from pathlib import Path

from PySide6.QtCore import QProcess, QProcessEnvironment, Qt
from PySide6.QtWidgets import (
    QApplication,
    QLineEdit,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QTreeWidgetItemIterator,
    QWidget,
)

import theme

# In a PyInstaller build, __file__ points into the temporary unpack folder, so look for
# the Scripts folder next to the .exe instead. That keeps the scripts editable on disk.
FROZEN = getattr(sys, "frozen", False)
ROOT_DIR = Path(sys.executable if FROZEN else __file__).resolve().parent
SCRIPTS_DIR = ROOT_DIR / "Scripts"
RUN_SCRIPT_FLAG = "--run-script"


def script_info(path):
    """Return (display name, one-line description) for a script file."""
    name = path.stem.replace("_", " ").title()
    description = ""
    try:
        docstring = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8")))
        if docstring:
            description = docstring.strip().splitlines()[0]
    except (OSError, SyntaxError, UnicodeDecodeError):
        pass
    return name, description


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Game Dev Toolbox")
        self.resize(620, 640)
        self.processes = []

        layout = theme.window_layout(self)

        header = theme.Header(
            "Game Dev Toolbox",
            "Pick a utility and launch it. Double-click or press Enter to run.",
        )

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search utilities...")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.textChanged.connect(self.filter_files)
        self.search_box.returnPressed.connect(self.run_selected_script)

        self.file_list = QTreeWidget()
        self.file_list.setHeaderHidden(True)
        self.file_list.setWordWrap(True)
        self.file_list.setIndentation(16)
        self.file_list.setExpandsOnDoubleClick(False)
        self.file_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.script_count = self.populate(SCRIPTS_DIR, self.file_list.invisibleRootItem())
        self.file_list.itemActivated.connect(self.on_item_activated)

        tools_card = theme.Card("Utilities")
        tools_card.add(self.search_box)
        tools_card.add(self.file_list)

        self.log = theme.LogView("Script output will appear here.")
        clear_button = theme.button("Clear", "ghost")
        clear_button.clicked.connect(self.log.clear)

        output_card = theme.Card()
        output_card.add(theme.row(theme.section_title("Output"), None, clear_button))
        output_card.add(self.log)

        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(theme.SPACING)
        splitter.addWidget(tools_card)
        splitter.addWidget(output_card)
        splitter.setSizes([380, 200])

        self.status_label = theme.StatusLabel(f"{self.script_count} utilities available")
        if not SCRIPTS_DIR.is_dir():
            self.status_label.set("warning", f"Scripts folder not found: {SCRIPTS_DIR}")
        self.run_button = theme.button("Run", "primary")
        self.run_button.clicked.connect(self.run_selected_script)

        layout.addWidget(header)
        layout.addWidget(splitter, 1)
        layout.addLayout(theme.row(self.status_label, None, self.run_button))

        first = self.first_visible_script()
        if first:
            self.file_list.setCurrentItem(first)
        self.search_box.setFocus()

    # ---------------------------------------------------------------- list

    def populate(self, directory, parent):
        """Add the scripts in directory under parent, one dropdown per subfolder.

        Returns the number of scripts added, including those in subfolders.
        """
        if not directory.is_dir():
            return 0
        entries = [p for p in directory.iterdir() if not p.name.startswith(("_", "."))]
        folders = sorted((p for p in entries if p.is_dir()), key=lambda p: p.name.lower())
        scripts = sorted(
            (p for p in entries if p.is_file() and p.suffix == ".py"),
            key=lambda p: p.name.lower(),
        )

        count = 0
        for folder in folders:
            folder_item = QTreeWidgetItem([folder.name])
            font = folder_item.font(0)
            font.setBold(True)
            folder_item.setFont(0, font)
            folder_count = self.populate(folder, folder_item)
            if folder_count:
                folder_item.setToolTip(0, str(folder.relative_to(SCRIPTS_DIR)))
                parent.addChild(folder_item)
                folder_item.setExpanded(True)
                count += folder_count

        for path in scripts:
            name, description = script_info(path)
            item = QTreeWidgetItem([f"{name}\n{description}" if description else name])
            item.setData(0, Qt.ItemDataRole.UserRole, str(path))
            item.setToolTip(0, str(path.relative_to(SCRIPTS_DIR)))
            parent.addChild(item)
            count += 1
        return count

    @staticmethod
    def is_script(item):
        return item is not None and item.data(0, Qt.ItemDataRole.UserRole) is not None

    def first_visible_script(self):
        iterator = QTreeWidgetItemIterator(self.file_list)
        while iterator.value():
            item = iterator.value()
            if self.is_script(item) and not item.isHidden() and not self.has_hidden_ancestor(item):
                return item
            iterator += 1
        return None

    @staticmethod
    def has_hidden_ancestor(item):
        parent = item.parent()
        while parent is not None:
            if parent.isHidden():
                return True
            parent = parent.parent()
        return False

    def filter_files(self, text):
        query = text.strip().lower()
        self.filter_item(self.file_list.invisibleRootItem(), query)

        current = self.file_list.currentItem()
        if not self.is_script(current) or current.isHidden() or self.has_hidden_ancestor(current):
            first = self.first_visible_script()
            if first:
                self.file_list.setCurrentItem(first)

    def filter_item(self, parent, query):
        """Hide non-matching scripts and empty folders. Returns True if anything is visible."""
        any_visible = False
        for index in range(parent.childCount()):
            child = parent.child(index)
            if self.is_script(child):
                visible = query in child.text(0).lower() or query in child.toolTip(0).lower()
            else:
                folder_matches = bool(query) and query in child.text(0).lower()
                visible = self.filter_item(child, "" if folder_matches else query)
                if visible and query:
                    child.setExpanded(True)
            child.setHidden(not visible)
            any_visible = any_visible or visible
        return any_visible

    def on_item_activated(self, item, _column):
        if self.is_script(item):
            self.run_selected_script()
        else:
            item.setExpanded(not item.isExpanded())

    # ---------------------------------------------------------------- running

    def run_selected_script(self):
        item = self.file_list.currentItem()
        if not self.is_script(item) or item.isHidden() or self.has_hidden_ancestor(item):
            self.status_label.set("warning", "Select a utility to run.")
            return

        path = Path(item.data(0, Qt.ItemDataRole.UserRole))
        name = item.text(0).splitlines()[0]

        process = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONUNBUFFERED", "1")
        env.insert("PYTHONPATH", str(ROOT_DIR) + os.pathsep + env.value("PYTHONPATH", ""))
        process.setProcessEnvironment(env)
        process.setWorkingDirectory(str(path.parent))
        process.readyReadStandardOutput.connect(lambda: self.read_output(process, name, "info"))
        process.readyReadStandardError.connect(lambda: self.read_output(process, name, "error"))
        process.finished.connect(lambda code, _status: self.on_finished(process, name, code))
        process.errorOccurred.connect(lambda error: self.on_error(process, name, error))

        self.processes.append(process)
        if FROZEN:
            # The bundled exe has no separate python.exe: it runs the script itself.
            process.start(sys.executable, [RUN_SCRIPT_FLAG, str(path)])
        else:
            process.start(sys.executable, [str(path)])
        self.log.log(f"Launched {name}")
        self.update_running_status()

    def read_output(self, process, name, level):
        if level == "error":
            data = process.readAllStandardError()
        else:
            data = process.readAllStandardOutput()
        text = bytes(data).decode(errors="replace")
        for line in text.splitlines():
            if line.strip():
                self.log.log(f"[{name}] {line}", level)

    def on_finished(self, process, name, code):
        self.forget(process)
        if code == 0:
            self.log.log(f"{name} closed", "success")
            if not self.processes:
                self.status_label.set("success", f"{name} finished")
        else:
            self.log.log(f"{name} exited with code {code}", "error")
            self.status_label.set("error", f"{name} failed (exit code {code})")
            return
        self.update_running_status()

    def on_error(self, process, name, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.forget(process)
            self.log.log(f"Could not start {name}", "error")
            self.status_label.set("error", f"Could not start {name}")

    def forget(self, process):
        if process in self.processes:
            self.processes.remove(process)
        process.deleteLater()

    def update_running_status(self):
        count = len(self.processes)
        if count:
            plural = "utility" if count == 1 else "utilities"
            self.status_label.set("busy", f"{count} {plural} running")


def _attach_std_streams():
    """A windowed PyInstaller exe starts with sys.stdout/stderr set to None.

    Reconnect them to the pipes the launcher gave this process, so print() works and
    tracebacks show up in the launcher's Output panel.
    """
    if sys.platform != "win32":
        return
    import ctypes
    import msvcrt

    kernel32 = ctypes.windll.kernel32
    kernel32.GetStdHandle.restype = ctypes.c_void_p
    for name, handle_id in (("stdout", -11), ("stderr", -12)):
        if getattr(sys, name) is not None:
            continue
        handle = kernel32.GetStdHandle(handle_id)
        stream = None
        if handle and handle != ctypes.c_void_p(-1).value:
            try:
                fd = msvcrt.open_osfhandle(handle, os.O_WRONLY)
                stream = open(fd, "w", encoding="utf-8", errors="replace", buffering=1)
            except OSError:
                stream = None
        setattr(sys, name, stream or open(os.devnull, "w"))


def run_script(path):
    """Run a toolbox script inside this process (used by the bundled exe)."""
    import runpy

    _attach_std_streams()
    path = Path(path).resolve()
    sys.argv = [str(path)]
    sys.path.insert(0, str(path.parent))
    os.chdir(path.parent)
    runpy.run_path(str(path), run_name="__main__")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == RUN_SCRIPT_FLAG:
        run_script(sys.argv[2])
        sys.exit(0)

    app = QApplication(sys.argv)
    theme.apply(app)

    window = Window()
    window.show()

    sys.exit(app.exec())
