"""Small images for the list of maps, asked for only when their row is in view."""
from qgis.core import QgsNetworkAccessManager
from qgis.PyQt.QtCore import QObject, QTimer, QUrl, Qt
from qgis.PyQt.QtGui import QIcon, QImage, QPainter, QPixmap
from qgis.PyQt.QtNetwork import QNetworkReply, QNetworkRequest

LARGEST = 5 * 10 ** 6  # bytes; anything bigger is not a thumbnail


class Thumbnails(QObject):
    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.addresses = []
        self.icons = {}  # address -> QIcon, blank while there is no image
        self.replies = {}  # address -> QNetworkReply still running
        blank = QPixmap(view.iconSize())
        blank.fill(Qt.GlobalColor.transparent)
        self.blank = QIcon(blank)
        # Scrolling past a row must not ask for its image.
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self._ask)
        view.verticalScrollBar().valueChanged.connect(self.schedule)
        view.verticalScrollBar().rangeChanged.connect(self.schedule)

    def show(self, addresses):
        """addresses has one for each row, or '' for none."""
        self.addresses = addresses
        for row, address in enumerate(addresses):
            self.view.item(row).setIcon(self.icons.get(address, self.blank))
        self.schedule()

    def clear(self):
        self.addresses = []
        self.timer.stop()
        for reply in list(self.replies.values()):
            reply.abort()

    def schedule(self, *_):
        self.timer.start()

    def _ask(self):
        area = self.view.viewport().rect()
        for row, address in enumerate(self.addresses):
            item = self.view.item(row)
            if (not address or address in self.icons or address in self.replies
                    or item.isHidden() or not self.view.visualItemRect(item).intersects(area)):
                continue
            reply = QgsNetworkAccessManager.instance().get(QNetworkRequest(QUrl(address)))
            self.replies[address] = reply
            reply.finished.connect(lambda address=address: self._received(address))

    def _received(self, address):
        reply = self.replies.pop(address)
        reply.deleteLater()
        if reply.error() == QNetworkReply.NetworkError.OperationCanceledError:
            return
        icon = self.blank  # a map without an image still works, so nothing is said
        if reply.error() == QNetworkReply.NetworkError.NoError and reply.bytesAvailable() < LARGEST:
            image = QImage.fromData(reply.readAll())
            if not image.isNull():
                size = self.view.iconSize()
                image = image.scaled(size, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
                square = QPixmap(size)  # so that the names stay aligned
                square.fill(Qt.GlobalColor.transparent)
                painter = QPainter(square)
                painter.drawImage((size.width() - image.width()) // 2,
                                  (size.height() - image.height()) // 2, image)
                painter.end()
                icon = QIcon(square)
        self.icons[address] = icon
        for row, other in enumerate(self.addresses):
            if other == address:
                self.view.item(row).setIcon(icon)
