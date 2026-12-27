"""Downloads through QGIS, so its proxy and certificate settings apply."""
import json
import os

from qgis.core import QgsBlockingNetworkRequest
from qgis.PyQt.QtCore import QUrl
from qgis.PyQt.QtNetwork import QNetworkReply, QNetworkRequest

from .core import NOT_IIIF, IiifError

REFUSED = ("{} does not let QGIS open this address. If it opens in your browser, save the page "
           "there as a .json file and choose it with File….")
WEB_PAGE = ("{} answered with a web page and not with a IIIF document. Look for the IIIF or "
            "manifest link. If that link opens in your browser, save it there as a .json file "
            "and choose it with File….")
UNTRUSTED = ("The security certificate of {} could not be verified, so nothing was opened. "
             "Only the library can correct this.")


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
        untrusted = (blocking.reply().error()
                     == QNetworkReply.NetworkError.SslHandshakeFailedError)
        error = IiifError(UNTRUSTED if untrusted else _explain(status), address.host())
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
    data = get(url, feedback)
    try:
        return json.loads(data.decode("utf-8-sig"))
    except ValueError:
        error = IiifError(NOT_IIIF)
        error.web_page = data.lstrip()[:1] == b"<"  # also what a check for robots looks like
        raise error


def read_file(path):
    """JSON of a document that the user saved from the browser."""
    try:
        with open(path, encoding="utf-8-sig") as handle:
            return json.load(handle)
    except ValueError:
        raise IiifError("This file is not a IIIF document. In the browser, save the manifest "
                        "itself and not the page that shows the map.")


def get_iiif(url, feedback=None):
    """JSON at url, or in a file. Also accepts the base address of an image service."""
    if os.path.isfile(url):
        return read_file(url)
    try:
        return get_json(url, feedback)
    except IiifError as error:
        if url.startswith(("http://", "https://")) and not url.endswith(".json"):
            try:
                return get_json(url.rstrip("/") + "/info.json", feedback)
            except IiifError:
                pass
        # The person may still be able to open the document in the browser.
        text = (REFUSED if error.status in (401, 403)
                else WEB_PAGE if getattr(error, "web_page", False) else None)
        if text is None:
            raise
        advice = IiifError(text, QUrl(url).host())
        advice.status, advice.detail = error.status, error.detail
        raise advice
