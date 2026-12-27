import os

from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction

from .i18n import tr

MENU = "Map Georeferencer for IIIF"


class MapGeoreferencer:
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.dialog = None

    def initGui(self):
        icon = QIcon(os.path.join(os.path.dirname(__file__), "icon.svg"))
        self.action = QAction(icon, tr("Open IIIF map…"), self.iface.mainWindow())
        self.action.triggered.connect(self.show)
        self.iface.addPluginToRasterMenu(MENU, self.action)
        self.iface.addRasterToolBarIcon(self.action)

    def unload(self):
        self.iface.removePluginRasterMenu(MENU, self.action)
        self.iface.removeRasterToolBarIcon(self.action)
        self.action.deleteLater()
        if self.dialog:
            self.dialog.shutdown()
            self.dialog = None

    def show(self):
        if self.dialog is None:
            from .dialog import BridgeDialog
            from .georeferencer import Georeferencer
            self.dialog = BridgeDialog(
                self.iface.mainWindow(), self.iface.mapCanvas(), Georeferencer(self.iface))
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
