# Map Georeferencer for IIIF

A QGIS plugin (3.28 to 4.x) for the maps that digital libraries publish with IIIF. It opens
them in QGIS, adds the ones that are already georeferenced in Allmaps to your project, and
exchanges control points between the QGIS Georeferencer and Allmaps.

**Guide: [English](docs/guide.en.md) · [Português](docs/guia.pt.md)**

![A map from Digital Commonwealth, added to a QGIS project](docs/img/project-en.png)

## What it does

- Opens a map from the address of its page in several libraries.
- Opens manifests, collections, `info.json` files and Georeference Annotations.
- Finds maps that someone has already georeferenced in Allmaps, and adds them to the project
  as a GeoTIFF or as an online layer.
- Opens a map in the Georeferencer, with its points.
- Exports the points as a IIIF Georeference Annotation.

## Privacy

**Search Allmaps** sends the IIIF addresses in the list to annotations.allmaps.org.
**View online** gets its tiles from allmaps.xyz. Nothing else is sent, apart from the
requests to the library itself.

## Development

The tests need the Python of QGIS, and no network. `tests.test_core` alone needs no QGIS.

    QT_QPA_PLATFORM=offscreen python3 -m unittest tests.test_core tests.test_dialog

Licence: GPL-2.0-or-later. The maps in the pictures are from
[Digital Commonwealth](https://ark.digitalcommonwealth.org/ark:/50959/js956j09k).
