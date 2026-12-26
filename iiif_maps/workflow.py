"""The plugin's actions, without any user interface."""
import json
import math
import os
from dataclasses import asdict, dataclass

from osgeo import gdal, ogr, osr
from qgis.core import (
    Qgis, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsPointXY, QgsProject)
from qgis.PyQt.QtCore import QUrl

from . import core, net
from .core import NOT_IIIF, IiifError, MapItem

ALLMAPS = "https://annotations.allmaps.org/?url="
TILES = "https://allmaps.xyz/maps/{}/tiles.json"
SIDECAR = ".iiif.json"
GEOREF = ".georef.tif"
# Allmaps fits its transformations in Web Mercator, so points are written in it.
POINTS_CRS = "EPSG:3857"
# A server that fails this many times in a row is not asked again.
MAX_FAILURES = 5


@dataclass
class Search:
    """What a search in Allmaps found, and how much of the list it covered."""
    items: list
    found: int  # maps with points
    answered: int  # images that Allmaps gave an answer for
    total: int
    detail: str = ""


@dataclass
class Fit:
    """How well a transformation follows the points, in metres on the ground."""
    mean: float  # root mean square
    worst: list  # [(number of the point, error)], largest first


def _stage(feedback, text):
    if feedback and hasattr(feedback, "stage"):
        feedback.stage.emit(text)


def _cancelled(feedback):
    return bool(feedback and feedback.isCanceled())


def load(url, feedback=None):
    return core.parse_resource(net.get_iiif(url.strip(), feedback))


def search_allmaps(items, feedback=None):
    """Look in Allmaps for the images in items.

    The list keeps every image: the ones Allmaps knows are replaced by their maps.
    Cancelling keeps what was found until then.
    """
    found, last_error, answered, failures = {}, None, 0, 0
    labels = {}
    for item in items:
        labels.setdefault(item.service, item.label)
    for number, service in enumerate(labels):
        if _cancelled(feedback) or failures == MAX_FAILURES:
            break
        if feedback:
            feedback.setProgress(100 * number / len(labels))
        address = ALLMAPS + bytes(QUrl.toPercentEncoding(service)).decode()
        try:
            maps = core.parse_resource(net.get_json(address, feedback))
        except IiifError as error:
            # Allmaps answers 404 or an empty page for images it does not know.
            if error.status == 404 or error.message.startswith("No georeferenced"):
                answered += 1
                failures = 0
            elif not _cancelled(feedback):
                last_error = error
                failures += 1
            continue
        answered += 1
        failures = 0
        for item in maps:
            item.label = _best_label(labels[service], item)
        found[service] = maps
    if last_error and not answered:
        raise last_error
    return Search(_merge(items, found), sum(len(maps) for maps in found.values()),
                  answered, len(labels), last_error.detail if last_error else "")


def _merge(items, found):
    """items in the same order, with the maps in found in the place of their image."""
    merged, placed = [], set()
    for item in items:
        maps = found.get(item.service)
        if maps and item.service not in placed:
            placed.add(item.service)
            merged += maps
        # Points that came from somewhere else are not thrown away.
        if not maps or (item.gcps and not any(_same_map(item, m) for m in maps)):
            merged.append(item)
    return merged


def _same_map(one, other):
    return (one.gcps, one.transformation, one.mask) == (
        other.gcps, other.transformation, other.mask)


def _best_label(label, item):
    """The label of the list, unless it is only the identifier of the image."""
    if not label or label == item.service.rsplit("/", 1)[-1]:
        return item.label or label
    return label


def _unused_path(folder, name):
    number, path = 1, os.path.join(folder, name + ".jpg")
    while any(os.path.exists(path + end) for end in ("", ".points", SIDECAR, GEOREF)):
        number += 1
        path = os.path.join(folder, "{}_{}.jpg".format(name, number))
    return path


def download(item, folder, max_edge, feedback=None):
    """Save the image and what is needed to export later. Returns the image path."""
    _stage(feedback, "Downloading the image…")
    info = net.get_json(item.service + "/info.json", feedback)
    if not (isinstance(info, dict) and info.get("width") and info.get("height")):
        raise IiifError(NOT_IIIF)
    full_w, full_h = int(info["width"]), int(info["height"])
    # Points may have been placed on another declared size of the same image.
    sx = full_w / item.width if item.width else 1.0
    sy = full_h / item.height if item.height else 1.0
    gcps = [(x * sx, y * sy, lon, lat) for x, y, lon, lat in item.gcps]
    mask = [(x * sx, y * sy) for x, y in item.mask] if item.mask else None
    info.setdefault("@id" if "@id" in info else "id", item.service)
    data = net.get(core.image_url(info, max_edge), feedback)
    if _cancelled(feedback):
        raise IiifError("Cancelled.")

    os.makedirs(folder, exist_ok=True)
    path = _unused_path(folder, core.safe_name(item.label))
    try:
        _save(path, data, item, info, gcps, mask)
    except Exception:
        remove_download(path)
        raise
    return path


def memory_needed(item, max_edge):
    """Bytes that add_to_project() needs for the image, which it opens as RGBA."""
    longest = max(item.width, item.height)
    if not longest:
        return 4 * max_edge * max_edge
    scale = min(1.0, max_edge / longest)
    return int(4 * item.width * scale * item.height * scale)


def online_layer(item, feedback=None):
    """(QGIS address of the map tiles made by Allmaps, bounds in degrees)."""
    data = net.get_json(TILES.format(item.allmaps_id), feedback)
    try:
        tiles = data["tiles"][0]
        bounds = [float(v) for v in data["bounds"]]
        highest = int(data.get("maxzoom", 22))
        if not tiles.startswith("https://") or len(bounds) != 4:
            raise ValueError
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        raise IiifError("Allmaps cannot show this map online.")
    # The server makes both, and some QGIS packages come without WebP.
    tiles = tiles.replace("{y}.webp", "{y}.png")
    address = bytes(QUrl.toPercentEncoding(tiles, b"{}:/")).decode()
    return "type=xyz&zmin=0&zmax={}&url={}".format(highest, address), bounds


def remove_download(path):
    """Remove the files that download() made."""
    for end in ("", ".points", SIDECAR, ".aux.xml"):
        if os.path.exists(path + end):
            os.remove(path + end)


def _save(path, data, item, info, gcps, mask):
    full_w, full_h = int(info["width"]), int(info["height"])
    with open(path, "wb") as handle:
        handle.write(data)
    try:
        dataset = gdal.Open(path)
    except RuntimeError:
        dataset = None
    if dataset is None:
        raise IiifError("The downloaded file is not an image that QGIS can read.")
    # The server may send another size than the one asked for, so measure it.
    width, height = dataset.RasterXSize, dataset.RasterYSize
    dataset = None

    saved = MapItem(item.service, item.label, full_w, full_h, core._service_type(info),
                    gcps, item.transformation, mask)
    with open(path + SIDECAR, "w", encoding="utf-8") as handle:
        json.dump({"map": asdict(saved), "image": {"width": width, "height": height}},
                  handle, ensure_ascii=False, indent=1)
    if gcps:
        crs = QgsCoordinateReferenceSystem(POINTS_CRS)
        convert = _transform(QgsCoordinateReferenceSystem("EPSG:4326"), crs)
        core.write_points(path + ".points", gcps, width / full_w, height / full_h,
                          crs.toWkt(Qgis.CrsWktVariant.Preferred)
                          if hasattr(Qgis, "CrsWktVariant")
                          else crs.toWkt(QgsCoordinateReferenceSystem.WKT_PREFERRED), convert)


def saved_size(path, max_edge):
    """(width, height, whether the library sent less than was asked for)."""
    item, image = read_sidecar(path)
    wanted = min(max_edge, max(item.width, item.height))
    longest = max(image["width"], image["height"])
    return image["width"], image["height"], longest < wanted - 2  # servers round sizes


def add_to_project(item, folder, max_edge, feedback=None):
    """Download a map that has points and warp it.

    Returns (GeoTIFF path, exact, saved_size() of the image).

    exact is False when the transformation of the annotation had to be replaced.
    Runs in the background, so the layer itself is added by the dialog.
    """
    name, exact = core.warp_transformation(item.transformation)
    minimum = core.TRANSFORMATIONS[name][1]
    if len(item.gcps) < minimum:
        raise IiifError("This transformation needs at least {} points; the map has {}.",
                        minimum, len(item.gcps))
    path = download(item, folder, max_edge, feedback)
    try:
        _stage(feedback, "Georeferencing the map…")
        return georeference(path, name, feedback), exact, saved_size(path, max_edge)
    except Exception:
        remove_download(path)  # or every new try would leave another copy
        raise


def georeference(image_path, transformation_name, feedback=None):
    """Warp a downloaded image with its points and mask. Returns the GeoTIFF path."""
    item, _ = read_sidecar(image_path)
    points = core.read_points(image_path + ".points")[1]
    output = os.path.splitext(image_path)[0] + GEOREF
    if _cancelled(feedback):
        raise IiifError("Cancelled.")

    def progress(done, *_):
        if feedback:
            feedback.setProgress(100 * done)
        return 0 if _cancelled(feedback) else 1

    try:
        source = _masked_copy(image_path, item)
        source.SetGCPs([gdal.GCP(x, y, 0, px, -py) for x, y, px, py in points],
                       _mercator().ExportToWkt())
        order = core.TRANSFORMATIONS[transformation_name][0].get("options", {}).get("order")
        method = {"polynomialOrder": order} if order else {"tps": True}
        result = gdal.Warp(
            output, source, dstSRS=POINTS_CRS, resampleAlg="bilinear", multithread=True,
            creationOptions=["TILED=YES", "COMPRESS=DEFLATE", "BIGTIFF=IF_SAFER"],
            callback=progress, **method)
        if result is not None:
            result.BuildOverviews("AVERAGE", [2, 4, 8, 16])
    except RuntimeError:
        result = None
    done = result is not None
    result = None  # closes the file
    if not done or _cancelled(feedback):
        if os.path.exists(output):
            os.remove(output)
        raise IiifError("Cancelled." if _cancelled(feedback)
                        else "The map could not be georeferenced with these points.")
    return output


def _mercator():
    system = osr.SpatialReference()
    system.ImportFromEPSG(int(POINTS_CRS.split(":")[1]))
    return system


def _masked_copy(image_path, item):
    """The image in memory as RGBA, transparent outside the mask of the map.

    It has no geotransform on purpose: GDAL would use it instead of the points.
    """
    image = gdal.Open(image_path)
    if image is None:
        raise IiifError("The downloaded file is not an image that QGIS can read.")
    width, height = image.RasterXSize, image.RasterYSize
    copy = gdal.GetDriverByName("MEM").Create("", width, height, 4, gdal.GDT_Byte)
    for band in range(1, 4):  # a grey image repeats its only band
        data = image.GetRasterBand(band if image.RasterCount >= 3 else 1)
        copy.GetRasterBand(band).WriteRaster(
            0, 0, width, height, data.ReadRaster(0, 0, width, height, buf_type=gdal.GDT_Byte))
        copy.GetRasterBand(band).SetColorInterpretation(gdal.GCI_RedBand + band - 1)
    alpha = copy.GetRasterBand(4)
    alpha.SetColorInterpretation(gdal.GCI_AlphaBand)
    if not item.mask:
        alpha.Fill(255)
        return copy
    fx, fy = width / item.width, height / item.height
    ring = ogr.Geometry(ogr.wkbLinearRing)
    for x, y in item.mask:
        ring.AddPoint_2D(x * fx, y * fy)
    ring.CloseRings()
    polygon = ogr.Geometry(ogr.wkbPolygon)
    polygon.AddGeometry(ring)
    # GDAL 3.11 merged the "Memory" vector driver into "MEM".
    driver = "MEM" if int(gdal.VersionInfo()) >= 3110000 else "Memory"
    shapes = ogr.GetDriverByName(driver).CreateDataSource("mask")
    layer = shapes.CreateLayer("mask", _mercator())
    feature = ogr.Feature(layer.GetLayerDefn())
    feature.SetGeometry(polygon)
    layer.CreateFeature(feature)
    # The same system on both sides, so GDAL burns the pixel coordinates as they are.
    copy.SetProjection(_mercator().ExportToWkt())
    gdal.RasterizeLayer(copy, [4], layer, burn_values=[255])
    return copy


def _transform(source, target):
    transform = QgsCoordinateTransform(source, target, QgsProject.instance().transformContext())

    def convert(x, y):
        point = transform.transform(QgsPointXY(x, y))
        return point.x(), point.y()
    return convert


def read_sidecar(points_path):
    image_path = points_path[:-len(".points")] if points_path.endswith(".points") else points_path
    try:
        with open(image_path + SIDECAR, encoding="utf-8") as handle:
            data = json.load(handle)
        return MapItem(**data["map"]), data["image"]
    except (OSError, ValueError, KeyError, TypeError):
        raise IiifError("The map information (.iiif.json) is not next to the points file. "
                        "Download the map with this plugin first.")


def _checked_points(points_path, transformation_name):
    """(map, points as (px, py, lon, lat) on the full image, their numbers)."""
    item, image = read_sidecar(points_path)
    try:
        crs_text, points, numbers = core.read_points(points_path)
    except (OSError, UnicodeDecodeError):
        raise IiifError("The points file could not be read.")
    crs = QgsCoordinateReferenceSystem(crs_text) if crs_text else QgsCoordinateReferenceSystem()
    if not crs.isValid():
        raise IiifError("The points file has no coordinate system. "
                        "Save the points again in the Georeferencer.")
    minimum = core.TRANSFORMATIONS[transformation_name][1]
    if len(points) < minimum:
        raise IiifError("This transformation needs at least {} points; the file has {}.",
                        minimum, len(points))
    convert = _transform(crs, QgsCoordinateReferenceSystem("EPSG:4326"))
    fx, fy = item.width / image["width"], item.height / image["height"]
    gcps = [(sx * fx, -sy * fy, *convert(mx, my)) for mx, my, sx, sy in points]
    return item, gcps, numbers


def annotation(points_path, transformation_name):
    """(annotation, number of points) of a QGIS .points file."""
    item, gcps, _ = _checked_points(points_path, transformation_name)
    transformation = core.TRANSFORMATIONS[transformation_name][0]
    return core.build_annotation(item, gcps, transformation), len(gcps)


def fit(points_path, transformation_name):
    """Fit of the points, or None when the transformation goes through all of them."""
    item, gcps, numbers = _checked_points(points_path, transformation_name)
    transformation, minimum = core.TRANSFORMATIONS[transformation_name]
    if transformation["type"] == "thinPlateSpline" or len(gcps) <= minimum:
        return None
    convert = _transform(QgsCoordinateReferenceSystem("EPSG:4326"),
                         QgsCoordinateReferenceSystem(POINTS_CRS))
    targets = [convert(lon, lat) for _, _, lon, lat in gcps]
    source = gdal.GetDriverByName("MEM").Create("", item.width, item.height, 1)
    source.SetGCPs([gdal.GCP(x, y, 0, px, py)
                    for (px, py, _, _), (x, y) in zip(gcps, targets)], _mercator().ExportToWkt())
    try:
        transformer = gdal.Transformer(source, None, [
            "METHOD=GCP_POLYNOMIAL",
            "MAX_GCP_ORDER={}".format(transformation["options"]["order"])])
        placed = [transformer.TransformPoint(0, px, py) for px, py, _, _ in gcps]
    except (RuntimeError, ValueError):
        placed = [(0, None)]
    if not all(ok for ok, _ in placed):
        raise IiifError("The map could not be georeferenced with these points.")
    errors = []
    for number, (_, place), (x, y), (_, _, _, lat) in zip(numbers, placed, targets, gcps):
        # Web Mercator stretches distances away from the equator.
        errors.append((number, math.hypot(place[0] - x, place[1] - y)
                       * math.cos(math.radians(lat))))
    mean = math.sqrt(sum(e * e for _, e in errors) / len(errors))
    return Fit(mean, sorted(errors, key=lambda e: -e[1]))


def write_annotation(content, output_path):
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(content, handle, ensure_ascii=False, indent=2)
