"""Small images for the list of maps, asked for only when their row is in view."""
from qgis.core import QgsNetworkAccessManager
from qgis.PyQt.QtCore import QObject, QTimer, QUrl, Qt
from qgis.PyQt.QtGui import QColor, QIcon, QImage, QPainter, QPixmap
from qgis.PyQt.QtNetwork import QNetworkReply, QNetworkRequest

LARGEST = 5 * 10 ** 6  # bytes; anything bigger is not a thumbnail


class Thumbnails(QObject):
    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.addresses = []
        self.icons = {}  # address -> QIcon, of the images already received
        self.failed = set()  # addresses, asked for again when the list is shown again
        self.replies = {}  # address -> QNetworkReply still running
        blank = QPixmap(view.iconSize())
        blank.fill(Qt.GlobalColor.transparent)
        self.blank = QIcon(blank)  # while the image is on its way
        self.missing = QIcon(self._crossed_out(blank))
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
        self.failed.clear()
        for row, address in enumerate(addresses):
            self.view.item(row).setIcon(
                self.icons.get(address, self.blank) if address else self.missing)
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
                    or address in self.failed or item.isHidden()
                    or not self.view.visualItemRect(item).intersects(area)):
                continue
            reply = QgsNetworkAccessManager.instance().get(QNetworkRequest(QUrl(address)))
            self.replies[address] = reply
            reply.finished.connect(lambda address=address: self._received(address))

    def _received(self, address):
        reply = self.replies.pop(address)
        reply.deleteLater()
        if reply.error() == QNetworkReply.NetworkError.OperationCanceledError:
            return
        icon = None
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
        if icon:
            self.icons[address] = icon
        else:  # the map still works, so there is no message
            self.failed.add(address)
        for row, other in enumerate(self.addresses):
            if other == address:
                self.view.item(row).setIcon(icon or self.missing)

    @staticmethod
    def _crossed_out(blank):
        """An empty frame with a line across: there is no image."""
        picture = QPixmap(blank)
        painter = QPainter(picture)
        painter.setPen(QColor(128, 128, 128))
        frame = picture.rect().adjusted(8, 8, -9, -9)
        painter.drawRect(frame)
        painter.drawLine(frame.bottomLeft(), frame.topRight())
        painter.end()
        return picture
