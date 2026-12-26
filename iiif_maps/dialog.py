import os

from qgis.core import (
    Qgis, QgsApplication, QgsCoordinateTransform, QgsFeedback, QgsProject, QgsRasterLayer,
    QgsSettings, QgsTask)
from qgis.gui import QgsFileWidget
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QProgressBar, QPushButton, QSizePolicy, QSpinBox, QTabWidget,
    QVBoxLayout, QWidget)

from . import core, workflow
from .core import IiifError
from .i18n import tr

COLOURS = {
    Qgis.MessageLevel.Info: "#dcecf9",
    Qgis.MessageLevel.Success: "#dcf1d8",
    Qgis.MessageLevel.Warning: "#fdecc4",
    Qgis.MessageLevel.Critical: "#f8d3cf",
}
FOLDER_KEY = "iiif_maps/folder"


class Job(QgsTask):
    """Runs a function in the background, then calls done in the main thread."""

    def __init__(self, function, args, done, failed):
        super().__init__("IIIF Maps", QgsTask.Flag.CanCancel)
        self.function, self.args = function, args
        self.done, self.failed = done, failed
        self.feedback = QgsFeedback()
        self.result = self.error = None

    def run(self):
        try:
            self.result = self.function(*self.args, self.feedback)
            return True
        except Exception as error:  # shown to the user in finished()
            self.error = error
            return False

    def cancel(self):
        self.feedback.cancel()
        super().cancel()

    def finished(self, ok):
        if ok:
            self.done(self.result)
        else:
            self.failed(self.error)


class BridgeDialog(QDialog):
    def __init__(self, parent=None, canvas=None):
        super().__init__(parent)
        self.canvas = canvas
        self.setWindowTitle("IIIF Maps")
        self.resize(620, 480)
        self.items = []
        self.job = None

        self.status = QLabel(self)
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        self.status.hide()
        self.tabs = QTabWidget(self)
        self.tabs.addTab(self._open_tab(), tr("1. Open a map"))
        self.tabs.addTab(self._export_tab(), tr("2. Export points"))
        self.progress = QProgressBar(self)
        self.progress.setRange(0, 0)
        self.progress.setFormat(tr("Working…"))
        self.progress.hide()
        layout = QVBoxLayout(self)
        layout.addWidget(self.status)
        layout.addWidget(self.tabs)
        layout.addWidget(self.progress)

    # -- layout

    def _open_tab(self):
        self.url = QLineEdit()
        self.url.setPlaceholderText(tr("Manifest, info.json or Georeference Annotation"))
        self.load_button = QPushButton(tr("Load"))
        self.load_button.setDefault(True)
        self.load_button.clicked.connect(self.load)
        row = QHBoxLayout()
        row.addWidget(self.url)
        row.addWidget(self.load_button)

        self.list = QListWidget()
        self.list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.list.currentRowChanged.connect(self._update_buttons)
        self.search_button = QPushButton(tr("Search Allmaps for existing points"))
        self.search_button.setToolTip(
            tr("Sends the IIIF addresses of the listed maps to annotations.allmaps.org"))
        self.search_button.setAutoDefault(False)
        self.search_button.clicked.connect(self.search)

        self.folder = QgsFileWidget()
        self.folder.setStorageMode(QgsFileWidget.StorageMode.GetDirectory)
        self.folder.setFilePath(QgsSettings().value(FOLDER_KEY, "") or "")
        self.edge = QSpinBox()
        self.edge.setRange(500, 30000)
        self.edge.setSingleStep(500)
        self.edge.setValue(5000)
        self.edge.setSuffix(tr(" px"))
        self.download_button = QPushButton(tr("Download map"))
        self.download_button.setAutoDefault(False)
        self.download_button.clicked.connect(self.download)
        self.add_button = QPushButton(tr("Add to project"))
        self.add_button.setToolTip(
            tr("Only for maps that already have points. Search Allmaps to find them."))
        self.add_button.setAutoDefault(False)
        self.add_button.clicked.connect(self.add_to_project)
        actions = QHBoxLayout()
        actions.addWidget(self.download_button)
        actions.addWidget(self.add_button)

        page = QWidget()
        form = QFormLayout(page)
        form.addRow(tr("IIIF address"), row)
        form.addRow(tr("Maps"), self.list)
        form.addRow("", self.search_button)
        form.addRow(tr("Folder"), self.folder)
        form.addRow(tr("Longest side"), self.edge)
        form.addRow("", actions)
        self._update_buttons()
        return page

    def _export_tab(self):
        note = QLabel(tr("In the Georeferencer, use File > Save GCP Points as, "
                         "and keep the suggested name."))
        note.setWordWrap(True)
        self.points = QgsFileWidget()
        self.points.setFilter("GCP (*.points)")
        self.points.setDialogTitle(tr("Points saved in the Georeferencer"))
        self.points.fileChanged.connect(self._guess_transformation)
        self.transformation = QComboBox()
        for name in core.TRANSFORMATIONS:
            self.transformation.addItem(tr(name), name)
        self.export_button = QPushButton(tr("Export annotation…"))
        self.export_button.setAutoDefault(False)
        self.export_button.clicked.connect(self.export)
        page = QWidget()
        form = QFormLayout(page)
        form.addRow(note)
        form.addRow(tr("Points file"), self.points)
        form.addRow(tr("Transformation"), self.transformation)
        form.addRow("", self.export_button)
        return page

    def _update_buttons(self, *_):
        self.search_button.setEnabled(bool(self.items))
        row = self.list.currentRow()
        self.download_button.setEnabled(row >= 0)
        self.add_button.setEnabled(0 <= row < len(self.items) and bool(self.items[row].gcps))

    # -- background work

    def _run(self, function, args, done):
        if self.job:
            return
        self.status.hide()
        self.tabs.setEnabled(False)
        self.progress.show()

        def finish(callback):
            def inner(value):
                self.job = None
                self.tabs.setEnabled(True)
                self.progress.hide()
                callback(value)
            return inner
        self.job = Job(function, args, finish(done), finish(self._failed))
        QgsApplication.taskManager().addTask(self.job)

    def _failed(self, error):
        if isinstance(error, IiifError):
            self._message(tr(error.message, *error.args_), Qgis.MessageLevel.Warning)
        elif error is not None:
            self._message("{}: {}".format(type(error).__name__, error),
                          Qgis.MessageLevel.Critical)

    def _message(self, text, level=Qgis.MessageLevel.Success):
        self.status.setStyleSheet(
            "padding: 8px; color: #222; background: {};".format(COLOURS[level]))
        self.status.setText(text)
        self.status.show()

    def shutdown(self):
        if self.job:
            self.job.done = self.job.failed = lambda *_: None
            self.job.cancel()
        self.close()
        self.deleteLater()

    # -- actions

    def _fill(self, items):
        self.items = items
        self.list.clear()
        for item in items:
            label = item.label or item.service
            self.list.addItem(tr("{} ({} points)", label, len(item.gcps)) if item.gcps else label)
        self.list.setCurrentRow(0 if items else -1)
        self._update_buttons()

    def load(self):
        def done(items):
            self._fill(items)
            self._message(tr("1 map found.") if len(items) == 1
                          else tr("{} maps found.", len(items)), Qgis.MessageLevel.Info)
        self._run(workflow.load, (self.url.text(),), done)

    def search(self):
        def done(items):
            if items:
                self._fill(items)
                self._message(tr("1 map found.") if len(items) == 1
                              else tr("{} maps found.", len(items)), Qgis.MessageLevel.Info)
            else:
                self._message(tr("Allmaps has no points for these maps."),
                              Qgis.MessageLevel.Info)
        self._run(workflow.search_allmaps, (list(self.items),), done)

    def _choice(self):
        """(map, folder) chosen in the window, or None after telling what is missing."""
        folder = self.folder.filePath()
        row = self.list.currentRow()
        if not folder:
            self._message(tr("Choose a folder first."), Qgis.MessageLevel.Warning)
            return None
        if row < 0:
            self._message(tr("Choose a map from the list."), Qgis.MessageLevel.Warning)
            return None
        QgsSettings().setValue(FOLDER_KEY, folder)
        return self.items[row], folder

    def add_to_project(self):
        choice = self._choice()
        if not choice:
            return
        item, folder = choice

        def done(result):
            path, exact = result
            layer = QgsRasterLayer(path, item.label or os.path.basename(path))
            if not layer.isValid():
                self._message(tr("The map could not be georeferenced with these points."),
                              Qgis.MessageLevel.Warning)
                return
            QgsProject.instance().addMapLayer(layer)
            self._zoom_to(layer)
            if exact:
                self._message(tr("Map added to the project."))
            else:
                self._message(tr("Map added to the project. QGIS does not have the "
                                 "transformation chosen in Allmaps, so Polynomial 1 was used."),
                              Qgis.MessageLevel.Warning)
        self._run(workflow.add_to_project, (item, folder, self.edge.value()), done)

    def _zoom_to(self, layer):
        if self.canvas is None:
            return
        target = self.canvas.mapSettings().destinationCrs()
        extent = layer.extent()
        if target.isValid():
            extent = QgsCoordinateTransform(
                layer.crs(), target, QgsProject.instance()).transformBoundingBox(extent)
        self.canvas.setExtent(extent)
        self.canvas.refresh()

    def download(self):
        choice = self._choice()
        if not choice:
            return
        item, folder = choice

        def done(path):
            QgsApplication.clipboard().setText(os.path.normpath(path))
            self.points.setFilePath(path + ".points")
            self._message(
                tr("Map saved, with {} points. Its path was copied. Open it in Layer > "
                   "Georeferencer; the points load on their own.", len(item.gcps))
                if item.gcps else
                tr("Map saved. Its path was copied. Open it in Layer > Georeferencer."))
        self._run(workflow.download, (item, folder, self.edge.value()), done)

    def _guess_transformation(self, path):
        """Start from the transformation that came with the map."""
        try:
            wanted = workflow.read_sidecar(path)[0].transformation or {}
        except IiifError:
            return
        for name, (transformation, _) in core.TRANSFORMATIONS.items():
            if wanted.get("type") == transformation["type"] and (
                    (wanted.get("options") or {}).get("order", 1)
                    == transformation.get("options", {}).get("order", 1)):
                self.transformation.setCurrentIndex(self.transformation.findData(name))

    def export(self):
        source = self.points.filePath()
        base = source[:-len(".jpg.points")] if source.endswith(".jpg.points") else source
        target, _ = QFileDialog.getSaveFileName(
            self, tr("Export annotation…"), base + ".annotation.json", "JSON (*.json)")
        if not target:
            return
        try:
            count = workflow.export(source, self.transformation.currentData(), target)
        except Exception as error:
            self._failed(error)
            return
        self._message(tr("Annotation saved with {} points.", count))
