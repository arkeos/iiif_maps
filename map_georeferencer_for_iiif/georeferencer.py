"""Opens an image in the Georeferencer of QGIS.

QGIS has no function for this. What it has, in every version from 3.28, is that an image
file can be dropped on the window of the Georeferencer, so this does the same.
"""
from qgis.PyQt.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from qgis.PyQt.QtGui import QDragEnterEvent, QDropEvent
from qgis.PyQt.QtWidgets import QAction, QApplication, QMainWindow


class Georeferencer:
    def __init__(self, iface):
        self.main_window = iface.mainWindow()

    def open(self, path):
        """Show path in the Georeferencer. False when this QGIS does not allow it."""
        action = self.main_window.findChild(QAction, "mActionShowGeoreferencer")
        if action is None:  # QGIS can be built without the Georeferencer
            return False
        action.trigger()
        window = self.main_window.findChild(QMainWindow, "QgsGeorefPluginGuiBase")
        if window is None:
            return False
        window.raise_()
        window.activateWindow()
        files = QMimeData()
        files.setUrls([QUrl.fromLocalFile(path)])
        how = (Qt.DropAction.CopyAction, files, Qt.MouseButton.LeftButton,
               Qt.KeyboardModifier.NoModifier)
        # Qt only delivers a drop to a window that a drag has entered before.
        enter = QDragEnterEvent(QPoint(5, 5), *how)
        enter.ignore()
        QApplication.sendEvent(window, enter)
        if not enter.isAccepted():
            return False
        drop = QDropEvent(QPointF(5, 5), *how)
        drop.ignore()
        QApplication.sendEvent(window, drop)
        return drop.isAccepted()
