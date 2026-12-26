# IIIF Maps

Prototype QGIS plugin (3.28 to 4.x). It opens maps published with IIIF by digital
libraries and exchanges control points between the QGIS Georeferencer and Allmaps.

1. **Raster > IIIF Maps**: paste a manifest, `info.json` or Georeference
   Annotation address, choose a map and download it.
2. Optional: **Search Allmaps** finds maps that someone has already georeferenced.
   This sends the IIIF addresses in the list to annotations.allmaps.org.
3. If the map already has points, **Add to project** makes a georeferenced GeoTIFF
   (`.georef.tif`, EPSG:3857) next to the image, cut to the outline drawn in Allmaps,
   and opens it as a layer.
4. To place or correct points, copy the image path from the **Export points** tab and
   open it in **Layer > Georeferencer**. Imported points load on their own.
5. Save the points there, keeping the suggested name, and use the **Export points** tab.

Keep the `.iiif.json` file next to the image: the export needs it.

Licence: GPL-2.0-or-later.
