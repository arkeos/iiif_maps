"""The plugin's actions, without any user interface."""
import json
import os
from dataclasses import asdict

from osgeo import gdal, ogr, osr
from qgis.core import (
    Qgis, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsPointXY, QgsProject)
from qgis.PyQt.QtCore import QUrl

from . import core, net
from .core import IiifError, MapItem

ALLMAPS = "https://annotations.allmaps.org/?url="
SIDECAR = ".iiif.json"
GEOREF = ".georef.tif"
# Allmaps fits its transformations in Web Mercator, so points are written in it.
POINTS_CRS = "EPSG:3857"
MAX_SEARCHES = 50


def load(url, feedback=None):
    return core.parse_resource(net.get_iiif(url.strip(), feedback))


def search_allmaps(items, feedback=None):
    """Maps that Allmaps knows for the images in items."""
    found, last_error, answered = [], None, False
    labels = {i.service: i.label for i in items}
    for service in list(labels)[:MAX_SEARCHES]:
        if feedback and feedback.isCanceled():
            break
        address = ALLMAPS + bytes(QUrl.toPercentEncoding(service)).decode()
        try:
            maps = core.parse_resource(net.get_json(address, feedback))
        except IiifError as error:
            # Allmaps answers 404 or an empty page for images it does not know.
            if getattr(error, "status", None) == 404 or error.message.startswith("No georeferenced"):
                answered = True
            else:
                last_error = error
            continue
        answered = True
        for item in maps:
            item.label = _best_label(labels[service], item)
        found += maps
    if last_error and not answered:
        raise last_error
    return found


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
    info = net.get_json(item.service + "/info.json", feedback)
    if not (isinstance(info, dict) and info.get("width") and info.get("height")):
        raise IiifError("This address did not return a IIIF document.")
    full_w, full_h = int(info["width"]), int(info["height"])
    # Points may have been placed on another declared size of the same image.
    sx = full_w / item.width if item.width else 1.0
    sy = full_h / item.height if item.height else 1.0
    gcps = [(x * sx, y * sy, lon, lat) for x, y, lon, lat in item.gcps]
    mask = [(x * sx, y * sy) for x, y in item.mask] if item.mask else None
    info.setdefault("@id" if "@id" in info else "id", item.service)
    data = net.get(core.image_url(info, max_edge), feedback)

    os.makedirs(folder, exist_ok=True)
    path = _unused_path(folder, core.safe_name(item.label))
    with open(path, "wb") as handle:
        handle.write(data)
    try:
        dataset = gdal.Open(path)
    except RuntimeError:
        dataset = None
    if dataset is None:
        os.remove(path)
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
    return path


def add_to_project(item, folder, max_edge, feedback=None):
    """Download a map that has points and warp it. Returns (GeoTIFF path, exact).

    exact is False when the transformation of the annotation had to be replaced.
    Runs in the background, so the layer itself is added by the dialog.
    """
    name, exact = core.warp_transformation(item.transformation)
    minimum = core.TRANSFORMATIONS[name][1]
    if len(item.gcps) < minimum:
        raise IiifError("This transformation needs at least {} points; the map has {}.",
                        minimum, len(item.gcps))
    path = download(item, folder, max_edge, feedback)
    return georeference(path, name, feedback), exact


def georeference(image_path, transformation_name, feedback=None):
    """Warp a downloaded image with its points and mask. Returns the GeoTIFF path."""
    item, _ = read_sidecar(image_path)
    points = core.read_points(image_path + ".points")[1]
    output = os.path.splitext(image_path)[0] + GEOREF
    if feedback and feedback.isCanceled():
        raise IiifError("Cancelled.")

    def progress(*_):
        return 0 if feedback and feedback.isCanceled() else 1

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
    if not done or (feedback and feedback.isCanceled()):
        if os.path.exists(output):
            os.remove(output)
        raise IiifError("Cancelled." if feedback and feedback.isCanceled()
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


def export(points_path, transformation_name, output_path):
    """Write the points of a QGIS .points file as an annotation. Returns their number."""
    item, image = read_sidecar(points_path)
    try:
        crs_text, points = core.read_points(points_path)
    except (OSError, UnicodeDecodeError):
        raise IiifError("The points file could not be read.")
    crs = QgsCoordinateReferenceSystem(crs_text) if crs_text else QgsCoordinateReferenceSystem()
    if not crs.isValid():
        raise IiifError("The points file has no coordinate system. "
                        "Save the points again in the Georeferencer.")
    transformation, minimum = core.TRANSFORMATIONS[transformation_name]
    if len(points) < minimum:
        raise IiifError("This transformation needs at least {} points; the file has {}.",
                        minimum, len(points))
    convert = _transform(crs, QgsCoordinateReferenceSystem("EPSG:4326"))
    fx, fy = item.width / image["width"], item.height / image["height"]
    gcps = [(sx * fx, -sy * fy, *convert(mx, my)) for mx, my, sx, sy in points]
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(core.build_annotation(item, gcps, transformation), handle,
                  ensure_ascii=False, indent=2)
    return len(gcps)
