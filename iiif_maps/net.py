"""Downloads through QGIS, so its proxy and certificate settings apply."""
import json

from qgis.core import QgsBlockingNetworkRequest
from qgis.PyQt.QtCore import QUrl
from qgis.PyQt.QtNetwork import QNetworkRequest

from .core import NOT_IIIF, IiifError


def get(url, feedback=None):
    address = QUrl(url)
    if address.scheme() not in ("http", "https") or not address.host():
        raise IiifError("Enter an address that starts with http:// or https://.")
    request = QNetworkRequest(address)
    blocking = QgsBlockingNetworkRequest()
    result = blocking.get(request, False, feedback)
    if result != QgsBlockingNetworkRequest.ErrorCode.NoError:
        status = blocking.reply().attribute(
            QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        error = IiifError(_explain(status), address.host())
        error.status = status
        error.detail = "{}\n{}".format(url, blocking.errorMessage())
        raise error
    return bytes(blocking.reply().content())


def _explain(status):
    if status in (401, 403):
        return "{} does not allow access to this address."
    if status in (404, 410):
        return "{} has nothing at this address. Check that it is complete."
    if status == 429 or (status and status >= 500):
        return "{} is not able to answer now. Try again later."
    if status and status >= 400:
        return "{} refused this request."
    return "Could not reach {}. Check the address and your internet connection."


def get_json(url, feedback=None):
    try:
        return json.loads(get(url, feedback).decode("utf-8-sig"))
    except ValueError:
        raise IiifError(NOT_IIIF)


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
