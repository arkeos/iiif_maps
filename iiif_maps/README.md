# IIIF Maps

Prototype QGIS plugin (3.28 to 4.x). It opens maps published with IIIF by digital
libraries and exchanges control points between the QGIS Georeferencer and Allmaps.

1. **Raster > IIIF Maps**: paste a manifest, `info.json` or Georeference
   Annotation address, choose a map and download it. A collection opens as a list
   of manifests to choose from.
2. Optional: **Search Allmaps** finds maps that someone has already georeferenced.
   This sends the IIIF addresses in the list to annotations.allmaps.org.
3. If the map already has points, **Add to project** makes a georeferenced GeoTIFF
   (`.georef.tif`, EPSG:3857) next to the image, cut to the outline drawn in Allmaps,
   and opens it as a layer.
   For a map stored in Allmaps, **View online** adds a layer without downloading
   anything. Its tiles come from allmaps.xyz.
4. To place or correct points, copy the image path from the **Export points** tab and
   open it in **Layer > Georeferencer**. Imported points load on their own.
5. Save the points there, keeping the suggested name, and use the **Export points** tab.

Keep the `.iiif.json` file next to the image: the export needs it.

Tests, with the Python of QGIS and no network (`tests.test_core` alone needs no QGIS):
`QT_QPA_PLATFORM=offscreen python3 -m unittest tests.test_core tests.test_dialog`

Licence: GPL-2.0-or-later.
