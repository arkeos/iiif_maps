import os
import unicodedata

from qgis.core import (
    Qgis, QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsFeedback,
    QgsProject, QgsRasterLayer, QgsRectangle, QgsSettings, QgsTask)
from qgis.gui import QgsFileWidget
from qgis.PyQt.QtCore import QEvent, QLocale, QSize, Qt, pyqtSignal
from qgis.PyQt.QtGui import QTextOption
from qgis.PyQt.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QPlainTextEdit, QProgressBar, QPushButton, QScrollArea,
    QSizePolicy, QSpinBox, QTabWidget, QVBoxLayout, QWidget)

from . import core, workflow
from .core import IiifError
from .i18n import tr
from .thumbnails import Thumbnails

COLOURS = {
    Qgis.MessageLevel.Info: "#dcecf9",
    Qgis.MessageLevel.Success: "#dcf1d8",
    Qgis.MessageLevel.Warning: "#fdecc4",
    Qgis.MessageLevel.Critical: "#f8d3cf",
}
FOLDER_KEY = "map_georeferencer_for_iiif/folder"
MUCH_MEMORY = 10 ** 9  # bytes
LONG_LIST = 10  # rows, from which the list can be filtered


def _plain(text):
    """text without accents or capitals, to compare names."""
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold())
                   if not unicodedata.combining(c))


class Feedback(QgsFeedback):
    """Also tells which step is running, with a key for i18n.tr."""
    stage = pyqtSignal(str)


class Job(QgsTask):
    """Runs a function in the background, then calls done in the main thread."""

    def __init__(self, function, args, done, failed):
        super().__init__("Map Georeferencer for IIIF", QgsTask.Flag.CanCancel)
        self.function, self.args = function, args
        self.done, self.failed = done, failed
        self.feedback = Feedback()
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
            # Stopping a download looks like a network error; say what it was.
            self.failed(None if self.feedback.isCanceled() else self.error)


class BridgeDialog(QDialog):
    def __init__(self, parent=None, canvas=None, georeferencer=None):
        super().__init__(parent)
        self.canvas = canvas
        self.georeferencer = georeferencer
        self.setWindowTitle("Map Georeferencer for IIIF")
        self.resize(680, 680)
        self.items = []
        self.collection = None  # shown in the list, instead of maps
        self.parents = []  # [(address, Collection, row)] that led to the list
        self.job = None

        self.status = QLabel(self)
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        self.status.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.TextSelectableByKeyboard)
        self.status.hide()
        self.details_button = QPushButton(tr("Technical details"))
        self.details_button.setCheckable(True)
        self.details_button.setAutoDefault(False)
        self.details_button.hide()
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setTabChangesFocus(True)
        self.details.setWordWrapMode(QTextOption.WrapMode.WrapAnywhere)
        self.details.setMaximumHeight(60)
        self.details.setAccessibleName(tr("Technical details"))
        self.details.hide()
        self.details_button.toggled.connect(self.details.setVisible)
        self.tabs = QTabWidget(self)
        self.tabs.addTab(self._open_tab(), tr("1. Open a map"))
        self.tabs.addTab(self._export_tab(), tr("2. Export points"))
        self.work = QWidget(self)
        self.stage = QLabel()
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.cancel_button = QPushButton(tr("Cancel"))
        self.cancel_button.setAutoDefault(False)
        self.cancel_button.clicked.connect(self.cancel)
        row = QHBoxLayout(self.work)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.stage)
        row.addWidget(self.progress, 1)
        row.addWidget(self.cancel_button)
        self.work.hide()
        layout = QVBoxLayout(self)
        layout.addWidget(self.status)
        layout.addWidget(self.details_button, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.details)
        layout.addWidget(self.tabs, 1)
        layout.addWidget(self.work)
        self.url.setFocus()

    # -- layout

    def _open_tab(self):
        self.url = QLineEdit()
        self.url.setPlaceholderText(tr("Manifest, info.json or Georeference Annotation"))
        self.load_button = QPushButton(tr("Load"))
        # Enter loads only from the address, or it would throw away the list.
        self.load_button.setAutoDefault(False)
        self.url.returnPressed.connect(self.load)
        self.load_button.clicked.connect(self.load)
        self.file_button = QPushButton(tr("File…"))
        self.file_button.setToolTip(tr("Open a manifest saved from the browser."))
        self.file_button.setAutoDefault(False)
        self.file_button.clicked.connect(self._choose_file)
        row = QHBoxLayout()
        row.addWidget(self.url)
        row.addWidget(self.load_button)
        row.addWidget(self.file_button)

        self.list = QListWidget()
        self.list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setIconSize(QSize(56, 56))
        self.list.setMinimumHeight(125)  # two maps
        self.thumbnails = Thumbnails(self.list)
        self.list.currentRowChanged.connect(self._update_buttons)
        self.list.itemActivated.connect(self._open_entry)
        self.list_label = self._label("Maps", self.list)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText(tr("Filter by name"))
        self.filter.setAccessibleName(tr("Filter by name"))
        self.filter.setClearButtonEnabled(True)
        self.filter.hide()
        self.filter.textChanged.connect(self._filter)
        self.open_button = QPushButton(tr("Open"))
        self.open_button.setAutoDefault(False)
        self.open_button.hide()
        self.open_button.clicked.connect(self._open_entry)
        self.back_button = QPushButton(tr("Back to the collection"))
        self.back_button.setAutoDefault(False)
        self.back_button.hide()
        self.back_button.clicked.connect(self._back)
        self.search_button = QPushButton(tr("Search Allmaps for existing points"))
        notice = QLabel(
            tr("The search sends the addresses in the list to annotations.allmaps.org. "
               "View online needs no folder and gets its images from allmaps.xyz."))
        notice.setWordWrap(True)
        self.only_points = QCheckBox(tr("Only with points"))
        self.only_points.hide()
        self.only_points.toggled.connect(self._filter)
        self.search_button.setAutoDefault(False)
        self.search_button.clicked.connect(self.search)
        browse = QHBoxLayout()
        browse.addWidget(self.back_button)
        browse.addWidget(self.open_button)
        browse.addWidget(self.only_points)
        browse.addWidget(self.filter, 1)

        self.folder = QgsFileWidget()
        self.folder.setStorageMode(QgsFileWidget.StorageMode.GetDirectory)
        self.folder.lineEdit().setAccessibleName(tr("Folder"))
        self.folder.setFilePath(QgsSettings().value(FOLDER_KEY, "") or "")
        self.edge = QSpinBox()
        self.edge.setRange(500, 30000)
        self.edge.setSingleStep(500)
        self.edge.setValue(5000)
        self.edge.setSuffix(tr(" px"))
        self.original = QLabel()
        size = QHBoxLayout()
        size.addWidget(self.edge, 1)
        size.addWidget(self.original)
        self.memory = QLabel()
        self.memory.setWordWrap(True)
        self.memory.hide()
        self.edge.valueChanged.connect(self._update_memory)
        self.download_button = QPushButton(tr("Download map"))
        self.download_button.setAutoDefault(False)
        self.download_button.clicked.connect(self.download)
        self.add_button = QPushButton(tr("Add to project"))
        self.add_button.setToolTip(
            tr("Only for maps that already have points. Search Allmaps to find them."))
        self.add_button.setAutoDefault(False)
        self.add_button.clicked.connect(self.add_to_project)
        self.online_button = QPushButton(tr("View online"))
        self.online_button.setToolTip(
            tr("Only for maps stored in Allmaps. Search Allmaps to find them."))
        self.online_button.setAutoDefault(False)
        self.online_button.clicked.connect(self.view_online)
        actions = QHBoxLayout()
        actions.addWidget(self.download_button)
        actions.addWidget(self.add_button)
        allmaps = QHBoxLayout()
        allmaps.addWidget(self.search_button, 1)
        allmaps.addWidget(self.online_button)

        page = QWidget()
        form = QFormLayout(page)
        form.addRow(self._label("IIIF address", self.url), row)
        form.addRow("", browse)
        form.addRow(self.list_label, self.list)
        form.addRow("", allmaps)
        form.addRow("", notice)
        form.addRow(tr("Folder"), self.folder)
        form.addRow(self._label("Longest side", self.edge), size)
        form.addRow("", self.memory)
        form.addRow("", actions)
        self._update_buttons()
        return self._scrolling(page)

    @staticmethod
    def _scrolling(page):
        """page in an area that scrolls when the screen is too small for it."""
        scroll = QScrollArea()
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setWidget(page)
        page.setAutoFillBackground(False)
        scroll.viewport().setAutoFillBackground(False)
        return scroll

    @staticmethod
    def _label(text, field):
        """A label tied to its field, for rows where the field is inside a layout."""
        label = QLabel(tr(text))
        label.setBuddy(field)
        return label

    def _export_tab(self):
        note = QLabel(tr("1. Open the map in the Georeferencer. "
                         "Points that came with the map load on their own.\n"
                         "2. Place or correct the points.\n"
                         "3. Use File > Save GCP Points as, and keep the suggested name.\n"
                         "4. Export the annotation here."))
        note.setWordWrap(True)
        self.image = QComboBox()  # the maps used since the window was made
        self.image.setPlaceholderText(tr("Download a map first"))
        self.image.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.image.setEnabled(False)
        self.image.currentIndexChanged.connect(self._image_chosen)
        self.georef_button = QPushButton(tr("Open in the Georeferencer"))
        self.georef_button.setAutoDefault(False)
        self.georef_button.setEnabled(False)
        self.georef_button.clicked.connect(self._open_in_georeferencer)
        image = QHBoxLayout()
        image.addWidget(self.image, 1)
        image.addWidget(self.georef_button)
        self.points = QgsFileWidget()
        self.points.setFilter("GCP (*.points)")
        self.points.setDialogTitle(tr("Points saved in the Georeferencer"))
        self.points.lineEdit().setAccessibleName(tr("Points file"))
        self.points.fileChanged.connect(self._points_changed)
        self.transformation = QComboBox()
        for name in core.TRANSFORMATIONS:
            self.transformation.addItem(tr(name), name)
        self.map_transformation = None  # the one that the map came with
        self.replaced = QLabel()
        self.replaced.setWordWrap(True)
        self.replaced.hide()
        self.quality = QLabel()
        self.quality.setWordWrap(True)
        self.quality.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.transformation.currentIndexChanged.connect(self._update_quality)
        self.export_button = QPushButton(tr("Export annotation…"))
        self.export_button.setAutoDefault(False)
        self.export_button.clicked.connect(self.export)
        page = QWidget()
        form = QFormLayout(page)
        form.addRow(note)
        form.addRow(self._label("Downloaded map", self.image), image)
        form.addRow(tr("Points file"), self.points)
        form.addRow(tr("Transformation"), self.transformation)
        form.addRow("", self.replaced)
        form.addRow(tr("Error of the points"), self.quality)
        form.addRow("", self.export_button)
        return self._scrolling(page)

    def _update_buttons(self, *_):
        self.search_button.setEnabled(bool(self.items))
        row = self.list.currentRow()
        item = self.items[row] if 0 <= row < len(self.items) else None
        self.open_button.setEnabled(row >= 0)
        self.download_button.setEnabled(item is not None)
        self.online_button.setEnabled(bool(item and item.allmaps_id))
        self.add_button.setEnabled(bool(item and item.gcps))
        self.original.setText(tr("Original: {} × {} px", item.width, item.height)
                              if item and item.width and item.height else "")
        self._update_memory()

    def _update_memory(self, *_):
        row = self.list.currentRow()
        needed = (workflow.memory_needed(self.items[row], self.edge.value())
                  if 0 <= row < len(self.items) and self.items[row].gcps else 0)
        self.memory.setText(tr("Add to project needs about {} GB of memory at this size.",
                               QLocale().toString(needed / 10 ** 9, "f", 1)))
        self.memory.setVisible(needed > MUCH_MEMORY)

    # -- background work

    def _run(self, function, args, done, failed=None):
        if self.job:
            return
        self._clear_message()
        focused = QApplication.focusWidget()
        self.tabs.setEnabled(False)
        self._stage("Working…")
        self.cancel_button.setEnabled(True)
        self.work.show()
        self.cancel_button.setFocus()

        def finish(callback):
            def inner(value):
                self.job = None
                self.tabs.setEnabled(True)
                self.work.hide()
                if focused is not None and self.isAncestorOf(focused):
                    focused.setFocus()
                callback(value)
            return inner
        self.job = Job(function, args, finish(done), finish(failed or self._failed))
        self.job.feedback.stage.connect(self._stage)
        self.job.feedback.progressChanged.connect(self._progress)
        QgsApplication.taskManager().addTask(self.job)

    def _stage(self, text):
        self.stage.setText(tr(text))
        self.progress.setRange(0, 0)  # busy, until a percentage arrives

    def _progress(self, percent):
        self.progress.setRange(0, 100)
        self.progress.setValue(int(percent))

    def cancel(self):
        if self.job:
            self._stage("Cancelling…")
            self.cancel_button.setEnabled(False)
            self.job.cancel()

    def reject(self):
        """Escape stops the work first, and closes the window when there is none."""
        if self.job:
            self.cancel()
        else:
            super().reject()

    def closeEvent(self, event):
        # Nothing may be added to the project after the window is gone.
        self.cancel()
        event.accept()

    def _failed(self, error):
        if error is None or getattr(error, "message", "") == "Cancelled.":
            self._message(tr("Cancelled."), Qgis.MessageLevel.Info)
        elif isinstance(error, IiifError):
            self._message(tr(error.message, *error.args_), Qgis.MessageLevel.Warning,
                          error.detail)
        elif isinstance(error, OSError):
            self._message(tr("The file could not be read or saved. Check that the folder "
                             "exists, has free space and lets you write to it."),
                          Qgis.MessageLevel.Critical, str(error))
        else:
            self._message(tr("Something unexpected went wrong. The technical details help "
                             "to report it."), Qgis.MessageLevel.Critical,
                          "{}: {}".format(type(error).__name__, error))

    def _message(self, text, level=Qgis.MessageLevel.Success, detail=""):
        self._clear_message()
        self.status.setStyleSheet(
            "padding: 8px; color: #222; background: {};".format(COLOURS[level]))
        self.status.setText(text)
        self.status.show()
        self.details.setPlainText(detail)
        self.details_button.setVisible(bool(detail))

    def _clear_message(self):
        self.status.hide()
        self.details_button.setChecked(False)
        self.details_button.hide()

    def shutdown(self):
        if self.job:
            self.job.done = self.job.failed = lambda *_: None
        self.close()
        self.deleteLater()

    # -- actions

    def _show_collection(self, collection, row=0):
        self.items, self.collection = [], collection
        self.list_label.setText(tr("Collection"))
        self.thumbnails.clear()
        self.list.clear()
        self.list.addItems([label for label, _ in collection.entries])
        if collection.next_page:
            self.list.addItem(tr("Next page…"))
        self.list.setCurrentRow(row)
        self.only_points.hide()
        self.only_points.setChecked(False)
        self.open_button.show()
        self.back_button.setVisible(bool(self.parents))
        self._filter()
        self._update_buttons()

    def _open_entry(self, *_):
        row = self.list.currentRow()
        if self.collection is None or row < 0 or self.job:
            return
        self.list.setFocus()  # the button will be gone
        parent = (self.url.text(), self.collection, row)
        entries = self.collection.entries
        address = entries[row][1] if row < len(entries) else self.collection.next_page
        self._load(address, self.parents + [parent])

    def _back(self):
        address, collection, row = self.parents.pop()
        self.url.setText(address)
        self._clear_message()
        self.filter.clear()
        self._show_collection(collection, row)
        self.list.setFocus()

    def _fill(self, items, selected=None):
        """Show items. selected is the address of the image to keep selected."""
        self.items, self.collection = items, None
        self.list_label.setText(tr("Maps"))
        self.open_button.hide()
        self.back_button.setVisible(bool(self.parents))
        self.thumbnails.clear()
        self.list.clear()
        services = [item.service for item in items]
        for number, item in enumerate(items):
            label = item.label or item.service
            count = services.count(item.service)
            if count > 1:  # several maps drawn on the same image
                label = tr("{} · map {} of {}", label,
                           services[:number + 1].count(item.service), count)
            self.list.addItem(tr("{} ({} points)", label, len(item.gcps)) if item.gcps else label)
            self.list.item(number).setToolTip(self.list.item(number).text())
        if items:
            self.list.setCurrentRow(services.index(selected) if selected in services else 0)
        with_points = sum(bool(item.gcps) for item in items)
        self.only_points.setVisible(0 < with_points < len(items))
        self.only_points.setChecked(False)
        self.thumbnails.show([item.thumbnail for item in items])
        self._filter()
        self._update_buttons()

    def _filter(self, *_):
        self.filter.setVisible(self.list.count() > LONG_LIST)
        words = _plain(self.filter.text()).split()
        only_points = self.only_points.isChecked()
        shown = []
        for row in range(self.list.count()):
            name = _plain(self.list.item(row).text())
            next_page = self.collection is not None and row == len(self.collection.entries)
            hidden = not next_page and (not all(word in name for word in words)
                                        or only_points and not self.items[row].gcps)
            self.list.item(row).setHidden(hidden)
            if not hidden:
                shown.append(row)
        if self.list.currentRow() not in shown:
            self.list.setCurrentRow(shown[0] if shown else -1)
        self.list.scrollToItem(self.list.currentItem())
        self.thumbnails.schedule()

    def _choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Open a manifest saved from the browser."), "", "IIIF (*.json *.jsonld);;* (*)")
        if path:
            self._load(path, [])

    def load(self):
        self._load(self.url.text(), [])

    def _load(self, address, parents):
        def done(items):
            self.parents = parents
            self.url.setText(address)
            self.filter.clear()
            if isinstance(items, core.Collection):
                self._show_collection(items)
                text = tr("This is a collection with {} entries. Open one to see its maps.",
                          len(items.entries))
                if items.next_page:
                    text = tr("This page of the collection has {} entries. The last row opens "
                              "the next page.", len(items.entries))
                self._message(text, Qgis.MessageLevel.Info)
                return
            self._fill(items)
            self._message(tr("1 map found.") if len(items) == 1
                          else tr("{} maps found.", len(items)), Qgis.MessageLevel.Info)

        def failed(error):
            self._failed(error)
            if self.list.count():
                self.status.setText(self.status.text() + " " + tr(
                    "The list still shows what was opened before."))
        self._run(workflow.load, (address,), done, failed)

    def search(self):
        row = self.list.currentRow()
        selected = self.items[row].service if row >= 0 else None

        def done(result):
            if result.found:
                self._fill(result.items, selected)
            text = (tr("Allmaps has no points for these maps.") if not result.found
                    else tr("Allmaps has 1 map with points.") if result.found == 1
                    else tr("Allmaps has {} maps with points.", result.found))
            if result.answered == result.total:
                self._message(text, Qgis.MessageLevel.Info)
                return
            if not result.found:
                text = tr("No points were found so far.")
            self._message(
                text + " " + tr("The search is incomplete: only {} of {} images were checked. "
                                "Search again to check them all.", result.answered, result.total),
                Qgis.MessageLevel.Warning, result.detail)
        self._run(workflow.search_allmaps, (list(self.items),), done)

    def _choice(self):
        """(map, folder) chosen in the window, or None after telling what is missing."""
        folder = self.folder.filePath()
        row = self.list.currentRow()
        if not folder:
            self._message(tr("Choose a folder first."), Qgis.MessageLevel.Warning)
            self.folder.lineEdit().setFocus()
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
            path, exact, size = result
            layer = QgsRasterLayer(path, item.label or os.path.basename(path))
            if not layer.isValid():
                self._message(tr("The map could not be georeferenced with these points."),
                              Qgis.MessageLevel.Warning)
                return
            QgsProject.instance().addMapLayer(layer)
            self._zoom_to(layer)
            if exact:
                self._message(tr("Map added to the project.") + self._size_text(size))
            else:
                self._message(tr("Map added to the project. QGIS does not have the "
                                 "transformation chosen in Allmaps, so Polynomial 1 was used.")
                              + self._size_text(size), Qgis.MessageLevel.Warning)
        self._run(workflow.add_to_project, (item, folder, self.edge.value()), done)

    @staticmethod
    def _size_text(size):
        width, height, limited = size
        return " " + (tr("The library only sent {} × {} px, less than you asked for.",
                         width, height) if limited
                      else tr("Size: {} × {} px.", width, height))

    def view_online(self):
        item = self.items[self.list.currentRow()]

        def done(result):
            address, bounds = result
            layer = QgsRasterLayer(address, item.label or item.allmaps_id, "wms")
            if not layer.isValid():
                self._message(tr("Allmaps cannot show this map online."),
                              Qgis.MessageLevel.Warning)
                return
            repeated = any(other.source() == layer.source()
                           for other in QgsProject.instance().mapLayers().values())
            if not repeated:
                QgsProject.instance().addMapLayer(layer)
            self._zoom(QgsRectangle(*bounds), QgsCoordinateReferenceSystem("EPSG:4326"))
            if repeated:
                self._message(tr("This online map was already in the project."),
                              Qgis.MessageLevel.Info)
            else:
                self._message(tr("Online map added to the project. It needs an internet "
                                 "connection."))
        self._run(workflow.online_layer, (item,), done)

    def _zoom_to(self, layer):
        self._zoom(layer.extent(), layer.crs())

    def _zoom(self, extent, crs):
        if self.canvas is None:
            return
        target = self.canvas.mapSettings().destinationCrs()
        if target.isValid():
            extent = QgsCoordinateTransform(
                crs, target, QgsProject.instance()).transformBoundingBox(extent)
        self.canvas.setExtent(extent)
        self.canvas.refresh()

    def download(self):
        choice = self._choice()
        if not choice:
            return
        item, folder = choice
        edge = self.edge.value()

        def done(result):
            path, size = result
            before = self.image.currentText()
            self.points.setFilePath(path + ".points")
            self._message(
                (tr("Map saved, with {} points.", len(item.gcps)) if item.gcps
                 else tr("Map saved.")) + self._size_text(size) + " "
                + (tr("The Export points tab now shows this map. To go back to {}, choose it "
                      "there.", before) if before
                   else tr("The next steps are in the Export points tab.")))

        def work(feedback):
            path = workflow.download(item, folder, edge, feedback)
            return path, workflow.saved_size(path, edge)
        self._run(work, (), done)

    def _open_in_georeferencer(self):
        path = self.image.currentData()
        if not os.path.isfile(path):
            self._message(tr("The image is no longer in its folder. Download the map again."),
                          Qgis.MessageLevel.Warning)
        elif self.georeferencer and self.georeferencer.open(path):
            self._clear_message()
        else:
            QgsApplication.clipboard().setText(path)
            self._message(tr("The Georeferencer could not be opened from here. The path of the "
                             "map was copied: open Layer > Georeferencer and paste it in "
                             "Open Raster."), Qgis.MessageLevel.Warning)

    def _image_chosen(self, index):
        self.points.setFilePath(self.image.itemData(index) + ".points")

    def _points_changed(self, path):
        """Show the map of these points, and start from the transformation it came with."""
        try:
            self._show_map_of(path)
        finally:
            self._update_quality()

    def changeEvent(self, event):
        # The points may have been saved again in the Georeferencer.
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
            self._update_quality()
        super().changeEvent(event)

    def _update_quality(self, *_):
        path, name = self.points.filePath(), self.transformation.currentData()
        self._update_replaced(name)
        # Thin Plate Spline goes through every point, so it cannot show mistakes.
        spline = name == "Thin Plate Spline"
        if not os.path.isfile(path):
            self.quality.setText(tr("Save the points in the Georeferencer to see their error."))
            return
        try:
            fit = workflow.fit(path, "Polynomial 1" if spline else name)
        except IiifError as error:
            self.quality.setText(tr(error.message, *error.args_))
            return
        if fit is None:
            self.quality.setText(
                tr("Add more points to see their error. With so few, the transformation goes "
                   "through all of them."))
            return
        self.quality.setText((tr("Checked with Polynomial 1, because Thin Plate Spline goes "
                                 "through every point.") + " " if spline else "") + tr(
            "{} on average. Largest: {}. The numbers are the IDs in the Georeferencer.",
            self._metres(fit.mean),
            ", ".join(tr("point {} ({})", number, self._metres(error))
                      for number, error in fit.worst[:3])))

    def _update_replaced(self, name):
        """Tell when the export will not use the transformation that the map came with."""
        original, exact = core.warp_transformation(self.map_transformation)
        self.replaced.setText(
            tr("The map came with {}, but the export will use {}.", tr(original), tr(name))
            if exact else
            tr("The map came with a transformation that QGIS does not have. The export will "
               "use {}.", tr(name)))
        self.replaced.setVisible(
            bool(self.map_transformation) and (original != name or not exact))

    @staticmethod
    def _metres(value):
        return "{} m".format(QLocale().toString(value, "f", 0 if value >= 10 else 1))

    def _show_map_of(self, path):
        self.map_transformation = None
        try:
            item, _ = workflow.read_sidecar(path)
        except IiifError:
            self._select_image(-1)
            self.georef_button.setEnabled(False)
            return
        image = os.path.normpath(path[:-len(".points")] if path.endswith(".points") else path)
        index = self.image.findData(image)
        if index < 0:
            index = self.image.count()
            self.image.blockSignals(True)
            self.image.addItem(os.path.basename(image), image)
            self.image.blockSignals(False)
            self.image.setItemData(index, image, Qt.ItemDataRole.ToolTipRole)
            self.image.setEnabled(True)
        self._select_image(index)
        self.georef_button.setEnabled(True)
        self.map_transformation = item.transformation
        name, _ = core.warp_transformation(item.transformation)
        self.transformation.setCurrentIndex(self.transformation.findData(name))

    def _select_image(self, index):
        self.image.blockSignals(True)
        self.image.setCurrentIndex(index)
        self.image.blockSignals(False)

    def export(self):
        source = self.points.filePath()
        if not source:
            self._message(tr("Choose the points file first."), Qgis.MessageLevel.Warning)
            self.points.lineEdit().setFocus()
            return
        try:
            content, count = workflow.annotation(source, self.transformation.currentData())
        except Exception as error:
            self._failed(error)
            return
        base = source[:-len(".jpg.points")] if source.endswith(".jpg.points") else source
        target, _ = QFileDialog.getSaveFileName(
            self, tr("Export annotation…"), base + ".annotation.json", "JSON (*.json)")
        if not target:
            return
        try:
            workflow.write_annotation(content, target)
        except OSError as error:
            self._failed(error)
            return
        self._message(tr("Annotation saved with {} points. To see it in Allmaps, open "
                         "viewer.allmaps.org and drag the file to the address box.", count))
