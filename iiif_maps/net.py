"""Downloads through QGIS, so its proxy and certificate settings apply."""
import json

from qgis.core import QgsBlockingNetworkRequest
from qgis.PyQt.QtCore import QUrl
from qgis.PyQt.QtNetwork import QNetworkRequest

from .core import IiifError


def get(url, feedback=None):
    address = QUrl(url)
    if address.scheme() not in ("http", "https") or not address.host():
        raise IiifError("Enter an address that starts with http:// or https://.")
    request = QNetworkRequest(address)
    blocking = QgsBlockingNetworkRequest()
    result = blocking.get(request, False, feedback)
    if result != QgsBlockingNetworkRequest.ErrorCode.NoError:
        error = IiifError("Could not open {}: {}", url, blocking.errorMessage())
        error.status = blocking.reply().attribute(
            QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        raise error
    return bytes(blocking.reply().content())


def get_json(url, feedback=None):
    try:
        return json.loads(get(url, feedback).decode("utf-8-sig"))
    except ValueError:
        raise IiifError("This address did not return a IIIF document.")


def get_iiif(url, feedback=None):
    """JSON at url. Also accepts the base address of an image service."""
    try:
        return get_json(url, feedback)
    except IiifError:
        if url.startswith(("http://", "https://")) and not url.endswith(".json"):
            try:
                return get_json(url.rstrip("/") + "/info.json", feedback)
            except IiifError:
                pass
        raise
