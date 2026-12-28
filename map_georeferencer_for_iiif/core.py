"""IIIF, Georeference Annotation and QGIS .points handling.

Pure Python: nothing here imports QGIS, so it can be tested on its own.

Pixel coordinates in annotations refer to the full-size image, with y pointing
down. QGIS .points files refer to the downloaded image, with y negative.
"""
import csv
import html
import re
from dataclasses import dataclass, field
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

GEOREF_CONTEXT = "http://iiif.io/api/extension/georef/1/context.json"
PRESENTATION_CONTEXT = "http://iiif.io/api/presentation/3/context.json"
NOT_IIIF = ("This address did not return a IIIF document. "
            "On the library's page, look for the IIIF or manifest link.")

# Libraries where the address of the manifest follows from the address of the page.
PAGES = (
    (r"(digitalcommonwealth\.org/search/commonwealth:\w+)", "https://www.{}/manifest"),
    (r"(leventhalmap\.org/search/commonwealth:\w+)", "https://collections.{}/manifest"),
    (r"e-rara\.ch/(?:\w+/)?content/(?:titleinfo|structure)/(\d+)",
     "https://www.e-rara.ch/i3f/v20/{}/manifest"),
    (r"archive\.org/details/([^/?#]+)", "https://iiif.archive.org/iiif/{}/manifest.json"),
    (r"davidrumsey\.com/luna/servlet/(?:s/\w+/)?(?:detail|view/search/detail)/(\w+~\d+~\d+~\d+~\d+)",
     "https://www.davidrumsey.com/luna/servlet/iiif/m/{}/manifest"),
    (r"gallica\.bnf\.fr/ark:/12148/(\w+)",
     "https://openapi.bnf.fr/iiif/presentation/v3/ark:/12148/{}/manifest.json"),
    (r"digitale-sammlungen\.de/\w+/(?:view|details)/(bsb\d+)",
     "https://api.digitale-sammlungen.de/iiif/presentation/v2/{}/manifest"),
)

ALLMAPS_MAPS = "https://annotations.allmaps.org/maps/"
THUMBNAIL = 150  # pixels

# label -> (IIIF transformation, minimum number of points)
TRANSFORMATIONS = {
    "Polynomial 1": ({"type": "polynomial", "options": {"order": 1}}, 3),
    "Polynomial 2": ({"type": "polynomial", "options": {"order": 2}}, 6),
    "Polynomial 3": ({"type": "polynomial", "options": {"order": 3}}, 10),
    "Thin Plate Spline": ({"type": "thinPlateSpline"}, 3),
}


def manifest_of_page(url):
    """Address of the manifest, when the address of the page is enough to know it, or ''."""
    query = parse_qs(urlsplit(url).query)
    for name in ("manifest", "iiif-content"):  # as in the address of a viewer
        value = query.get(name, [""])[0]
        if value.startswith(("http://", "https://")):
            return value
    for pattern, manifest in PAGES:
        match = re.match(r"https?://(?:[\w-]+\.)?" + pattern, unquote(url))
        if match and not re.search(r"/manifest(\.json)?$", url):
            return manifest.format(match.group(1))
    return ""


def manifests_in_page(text, url):
    """Addresses of the IIIF manifests that a web page mentions, without repeating any."""
    text = html.unescape(text).replace("\\/", "/")
    found = []
    for tag in re.findall(r"<(?:a|link)\b[^>]*>", text, re.IGNORECASE):
        # rel="manifest" is about installing the site as an app.
        if not re.search(r"\brel\s*=\s*[\"']?manifest\b", tag, re.IGNORECASE):
            found += re.findall(r"\bhref\s*=\s*[\"']([^\"']+)", tag, re.IGNORECASE)
    found += re.findall(r"[\"'](https?://[^\"'\s<>]+)[\"']", text)  # settings of a viewer
    addresses = []
    for address in found:
        address = urljoin(url, address.strip())
        address = manifest_of_page(address) if "?" in address else address
        if (address.startswith(("http://", "https://"))
                and re.search(r"/manifest(\.json)?/?$", urlsplit(address).path)
                and address not in addresses):
            addresses.append(address)
    return addresses


def warp_transformation(transformation):
    """(name in TRANSFORMATIONS, whether it is the one asked for)."""
    transformation = transformation or {}
    kind = transformation.get("type")
    order = (transformation.get("options") or {}).get("order", 1)
    for name, (known, _) in TRANSFORMATIONS.items():
        if kind == known["type"] and (
                kind != "polynomial" or order == known["options"]["order"]):
            return name, True
    # Without a stated transformation, first order is the usual reading.
    return "Polynomial 1", not kind


class IiifError(Exception):
    """A problem to show to the user. The text is a key for i18n.tr."""

    def __init__(self, message, *args):
        super().__init__(message.format(*args) if args else message)
        self.message = message
        self.args_ = args
        self.status = None  # HTTP status, when a server answered with an error
        self.detail = ""  # technical text, shown apart from the message


@dataclass
class MapItem:
    """One image, with the control points of one georeferenced map, if any."""
    service: str
    label: str = ""
    width: int = 0
    height: int = 0
    service_type: str = "ImageService2"
    gcps: list = field(default_factory=list)  # [(px, py, lon, lat)]
    transformation: dict = None
    mask: list = None  # [(px, py)]
    allmaps_id: str = ""  # of a map that is stored in Allmaps
    thumbnail: str = ""  # address of a small image


@dataclass
class Collection:
    """A list of manifests, or of other collections, to choose from."""
    label: str
    entries: list  # [(label, address)]
    next_page: str = ""  # address of the rest of a long list


def _as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _id(obj):
    if isinstance(obj, str):
        return obj
    return (obj.get("id") or obj.get("@id") or "") if isinstance(obj, dict) else ""


def _type(obj):
    return str(obj.get("type") or obj.get("@type") or "") if isinstance(obj, dict) else ""


def label_text(value):
    """Plain text of a IIIF 2 or 3 label."""
    if isinstance(value, dict):
        if "@value" in value:
            return label_text(value["@value"])
        for key in ("pt", "pt-PT", "en", "none"):
            if value.get(key):
                return label_text(value[key])
        return label_text(next(iter(value.values()), ""))
    if isinstance(value, list):
        return label_text(value[0]) if value else ""
    text = re.sub(r"<[^>]+>", "", str(value or ""))
    return " ".join(html.unescape(text).split())


def _service_type(service):
    kind = _type(service)
    if kind.startswith("ImageService"):
        return kind
    text = "{} {}".format(service.get("@context", ""), service.get("profile", ""))
    if "image/3" in text or service.get("profile") in ("level0", "level1", "level2"):
        return "ImageService3"
    if "image/1" in text or "image-api/1" in text:
        return "ImageService1"
    return "ImageService2"


def _image_service(resource):
    """The image service of a IIIF image resource, or None."""
    if not isinstance(resource, dict):
        return None
    if _type(resource) in ("Choice", "oa:Choice"):
        first = resource.get("default") or (_as_list(resource.get("items")) or [None])[0]
        return _image_service(first)
    for service in _as_list(resource.get("service")):
        if not isinstance(service, dict):
            continue
        text = "{} {} {}".format(
            _type(service), service.get("@context", ""), service.get("profile", ""))
        if "ImageService" in text or "/image" in text or "level" in text:
            return service, resource
    return None


def _canvas_image(canvas):
    """(service, image resource) of a IIIF 2 or 3 canvas, or None."""
    resources = [i.get("resource") for i in _as_list(canvas.get("images")) if isinstance(i, dict)]
    for page in _as_list(canvas.get("items")):
        for anno in _as_list(page.get("items")) if isinstance(page, dict) else []:
            if isinstance(anno, dict):
                resources += _as_list(anno.get("body"))
    for resource in resources:
        found = _image_service(resource)
        if found:
            return found
    return None


def _item_from_canvas(canvas, label=""):
    found = _canvas_image(canvas)
    if not found:
        return None
    service, resource = found
    return MapItem(
        service=_id(service).rstrip("/"),
        label=label or label_text(canvas.get("label")),
        width=int(service.get("width") or resource.get("width") or 0),
        height=int(service.get("height") or resource.get("height") or 0),
        service_type=_service_type(service),
        thumbnail=_canvas_thumbnail(canvas) or thumbnail_url(service, resource),
    )


def _canvas_thumbnail(canvas):
    """The small image that the library chose, or ''."""
    for image in _as_list(canvas.get("thumbnail")):
        # Some libraries give the full image here, which is too much for a list.
        if not (isinstance(image, dict) and (image.get("width") or 0) > 1000):
            address = _id(image)
            if address.startswith(("http://", "https://")):
                return address
    return ""


def thumbnail_url(service, resource=None):
    """A small version of the image, or '' when the server cannot make one."""
    base = _id(service).rstrip("/")
    if not base or any("level0" in str(p) for p in _as_list(service.get("profile"))):
        return ""
    width = service.get("width") or (resource or {}).get("width")
    height = service.get("height") or (resource or {}).get("height")
    if not (width and height):
        return "{}/full/{},/0/{}.jpg".format(
            base, THUMBNAIL, "native" if _service_type(service) == "ImageService1" else "default")
    return image_url(dict(service, width=width, height=height), THUMBNAIL)


def parse_collection(data):
    """Collection from IIIF 2 (manifests, collections, members) or 3 (items)."""
    entries = []
    for key in ("items", "members", "collections", "manifests"):
        for entry in _as_list(data.get(key)):
            address = _id(entry)
            if address and _type(entry) in (
                    "", "Manifest", "sc:Manifest", "Collection", "sc:Collection"):
                entries.append((_label(entry), address))
    # A long list comes in pages. The first document may have only their addresses.
    next_page = _id(data.get("next")) or ("" if entries else _id(data.get("first")))
    if not entries and not next_page:
        raise IiifError("This collection has no manifests.")
    return Collection(_label(data), [(label or address, address) for label, address in entries],
                      next_page)


def _label(obj):
    # Visual Library, used by e-rara and others, writes @label in its collections.
    return label_text(obj.get("label") or obj.get("@label")) if isinstance(obj, dict) else ""


def parse_manifest(data):
    title = label_text(data.get("label"))
    canvases = _as_list(data.get("items"))
    for sequence in _as_list(data.get("sequences")):
        canvases += _as_list(sequence.get("canvases"))
    items = []
    for number, canvas in enumerate(canvases, 1):
        if not isinstance(canvas, dict):
            continue
        name = label_text(canvas.get("label")) or str(number)
        label = "{} – {}".format(title, name) if title and title != name else name
        item = _item_from_canvas(canvas, label)
        if item:
            items.append(item)
    if not items:
        raise IiifError("This manifest has no IIIF images.")
    return items


def _polygon(selector):
    value = selector.get("value", "") if isinstance(selector, dict) else ""
    match = re.search(r"<polygon[^>]*\bpoints\s*=\s*[\"']([^\"']+)", value)
    if not match:
        return None
    numbers = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", match.group(1))]
    points = list(zip(numbers[::2], numbers[1::2]))
    return points if len(points) >= 3 else None


def parse_annotation(annotation):
    """MapItem from one Georeference Annotation, current or older dialect."""
    target = annotation.get("target")
    target = target[0] if isinstance(target, list) and target else target
    if not isinstance(target, dict):
        raise IiifError("This annotation does not say which image it belongs to.")
    source = target.get("source", target)
    scale_x = scale_y = 1.0

    if isinstance(source, dict) and _type(source) in ("Canvas", "sc:Canvas"):
        item = _item_from_canvas(source)
        if not item:
            raise IiifError("This annotation does not say which image it belongs to.")
        # On a canvas, coordinates use the size of the canvas, not of the image.
        if item.width and source.get("width"):
            scale_x = item.width / float(source["width"])
            scale_y = item.height / float(source["height"])
    else:
        services = _as_list(target.get("service"))
        service = source if isinstance(source, dict) else (services[0] if services else {})
        address = _id(service) or _id(source)
        address = re.sub(r"/(info\.json|full/.*)$", "", address).rstrip("/")
        if not address:
            raise IiifError("This annotation does not say which image it belongs to.")
        label = ""
        for part in _as_list(source.get("partOf")) if isinstance(source, dict) else []:
            label = label_text(part.get("label")) if isinstance(part, dict) else ""
            for parent in _as_list(part.get("partOf")) if isinstance(part, dict) else []:
                title = label_text(parent.get("label")) if isinstance(parent, dict) else ""
                label = " – ".join(t for t in (title, label) if t)
                break
            break
        size = source if isinstance(source, dict) else {}
        item = MapItem(address, label, int(size.get("width") or 0), int(size.get("height") or 0),
                       _service_type(service) if isinstance(service, dict) else "ImageService2")
        item.thumbnail = thumbnail_url(dict(service if isinstance(service, dict) else {},
                                            id=address, type=item.service_type), size)

    if _id(annotation).startswith(ALLMAPS_MAPS):
        # Without a version, which some addresses carry after an @.
        item.allmaps_id = re.match(r"\w*", _id(annotation)[len(ALLMAPS_MAPS):]).group()
    body = annotation.get("body") or {}
    for feature in _as_list(body.get("features")):
        props = feature.get("properties") or {}
        pixel = props.get("resourceCoords") or props.get("pixelCoords")
        geo = (feature.get("geometry") or {}).get("coordinates")
        if pixel and geo:
            item.gcps.append((float(pixel[0]) * scale_x, float(pixel[1]) * scale_y,
                              float(geo[0]), float(geo[1])))
    item.transformation = body.get("transformation")
    mask = _polygon(target.get("selector"))
    item.mask = [(x * scale_x, y * scale_y) for x, y in mask] if mask else None
    return item


def parse_resource(data):
    """List of MapItem, or a Collection, from any supported IIIF JSON document."""
    if isinstance(data, list):
        data = {"type": "AnnotationPage", "items": data}
    if not isinstance(data, dict):
        raise IiifError(NOT_IIIF)
    kind = _type(data)
    if kind == "Annotation":
        return [parse_annotation(data)]
    if kind == "AnnotationPage":
        items = [parse_annotation(a) for a in _as_list(data.get("items"))
                 if isinstance(a, dict) and "body" in a]
        if not items:
            raise IiifError("No georeferenced maps were found.")
        return items
    if kind in ("Manifest", "sc:Manifest"):
        return parse_manifest(data)
    if kind in ("Collection", "sc:Collection"):
        return parse_collection(data)
    if kind in ("Canvas", "sc:Canvas"):
        item = _item_from_canvas(data)
        if item:
            return [item]
    if data.get("width") and data.get("height") and _id(data):
        address = _id(data).rstrip("/")
        return [MapItem(address, address.rsplit("/", 1)[-1], int(data["width"]),
                        int(data["height"]), _service_type(data),
                        thumbnail=thumbnail_url(data))]
    raise IiifError(NOT_IIIF)


def image_url(info, max_edge):
    """URL of the whole image, no longer than max_edge, within the server's limits."""
    base = _id(info).rstrip("/")
    width, height = int(info["width"]), int(info["height"])
    kind = _service_type(info)
    v3 = kind == "ImageService3"
    quality = "native" if kind == "ImageService1" else "default"

    profile = _as_list(info.get("profile"))
    limits = dict(info)
    for part in profile:
        if isinstance(part, dict):
            limits.update({k: v for k, v in part.items() if k.startswith("max")})
    level0 = any(isinstance(p, str) and re.search(r"level0", p) for p in profile)

    scale = min(1.0, max_edge / max(width, height))
    max_w = limits.get("maxWidth")
    max_h = limits.get("maxHeight") or max_w
    if max_w:
        scale = min(scale, max_w / width, max_h / height)
    if limits.get("maxArea"):
        scale = min(scale, (limits["maxArea"] / (width * height)) ** 0.5)

    if level0:
        # Only the listed sizes exist on such a server.
        sizes = [s for s in _as_list(info.get("sizes"))
                 if max(s["width"], s["height"]) <= max_edge]
        if sizes and scale < 1:
            best = max(sizes, key=lambda s: s["width"])
            size = "{},{}".format(best["width"], best["height"] if v3 else "")
        else:
            size = "max" if v3 else "full"
    elif scale >= 1:
        size = "max" if v3 else "full"
    else:
        new_w = max(1, int(width * scale))
        new_h = max(1, round(new_w * height / width))
        size = "{},{}".format(new_w, new_h if v3 else "")
    return "{}/full/{}/0/{}.jpg".format(base, size, quality)


def safe_name(text, fallback="map"):
    """A short file name that is valid on every system."""
    name = re.sub(r"[^\w\-]+", "_", text, flags=re.UNICODE).strip("_")[:60].strip("_")
    return name or fallback


def write_points(path, gcps, factor_x, factor_y, crs_wkt, to_map):
    """Write a QGIS .points file. to_map turns lon, lat into map x, y."""
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("#CRS: {}\n".format(" ".join(crs_wkt.split())))
        handle.write("mapX,mapY,sourceX,sourceY,enable,dX,dY,residual\n")
        for px, py, lon, lat in gcps:
            x, y = to_map(lon, lat)
            handle.write("{!r},{!r},{!r},{!r},1,0,0,0\n".format(
                x, y, px * factor_x, -py * factor_y))


def read_points(path):
    """(CRS definition or '', points, their numbers), enabled points only.

    A point is (map x, map y, source x, source y). Its number is the ID that the
    Georeferencer shows, which starts at 0 and counts disabled points too.
    """
    with open(path, encoding="utf-8-sig") as handle:
        lines = handle.read().splitlines()
    crs = ""
    if lines and lines[0].startswith("#CRS:"):
        crs = lines.pop(0)[5:].strip()
    points, numbers = [], []
    for number, row in enumerate(r for r in csv.reader(lines[1:]) if r):
        try:
            if len(row) > 4 and int(float(row[4])) == 0:
                continue
            map_x, map_y, source_x, source_y = (float(v) for v in row[:4])
            points.append((map_x, map_y, source_x, source_y))
            numbers.append(number)
        except ValueError:
            raise IiifError("The points file could not be read.")
    return crs, points, numbers


def build_annotation(item, gcps, transformation):
    """Georeference Annotation (IIIF extension 1.0). gcps: [(px, py, lon, lat)]"""
    w, h = item.width, item.height
    mask = item.mask or [(0, 0), (w, 0), (w, h), (0, h)]
    svg = '<svg width="{}" height="{}"><polygon points="{}" /></svg>'.format(
        w, h, " ".join("{:.10g},{:.10g}".format(round(x, 1), round(y, 1)) for x, y in mask))
    return {
        "@context": [GEOREF_CONTEXT, PRESENTATION_CONTEXT],
        "type": "Annotation",
        "motivation": "georeferencing",
        "target": {
            "type": "SpecificResource",
            "source": {"id": item.service, "type": item.service_type, "width": w, "height": h},
            "selector": {"type": "SvgSelector", "value": svg},
        },
        "body": {
            "type": "FeatureCollection",
            "transformation": transformation,
            "features": [{
                "type": "Feature",
                "properties": {"resourceCoords": [round(px, 2), round(py, 2)]},
                "geometry": {"type": "Point", "coordinates": [round(lon, 8), round(lat, 8)]},
            } for px, py, lon, lat in gcps],
        },
    }
