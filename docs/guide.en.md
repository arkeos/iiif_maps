# Map Georeferencer for IIIF: guide

[Português](guia.pt.md)

## 1. Find the IIIF address of a map

First try the address of the page of the map, as it is in your browser. The plugin looks for the
manifest there. It works with these libraries: Digital Commonwealth, David Rumsey, Stanford
(`purl.stanford.edu`), Internet Archive, Gallica, the Vatican Library, e-rara and the Bavarian
State Library. It also works with any page that links to its manifest and lets QGIS open it.

If that fails, look on the page for the IIIF logo or for a link called *IIIF manifest*, and copy
the address of that link.

The plugin opens these kinds of address:

| Address | What you get |
| --- | --- |
| Page of a map | the map, when the plugin finds its manifest |
| Manifest | the images of one map, atlas or book |
| Collection | a list of manifests to choose from |
| `info.json` | a single image |
| Georeference Annotation | a map with its control points |

To try it, use this one:
`https://ark.digitalcommonwealth.org/ark:/50959/js956j09k/manifest`

## 2. Open the map

1. Choose **Raster > Map Georeferencer for IIIF > Open IIIF map…**.
2. Paste the address and press **Load**.
3. Press **Search Allmaps for existing points**. If someone has already georeferenced the map,
   the list shows how many points it has. This sends the addresses in the list to
   annotations.allmaps.org.

![The list of maps, with the points found in Allmaps](img/open-en.png)

In a collection, select a row and press **Open**. Long collections come in pages: the last
row opens the next one.

## 3. A map that already has points

- **Add to project** downloads the map and adds it as a georeferenced layer. It makes a
  GeoTIFF (`.georef.tif`, EPSG:3857) in the folder you chose, cut to the outline drawn in
  Allmaps.
- **View online** adds the layer without downloading anything. It needs an internet
  connection, and its tiles come from allmaps.xyz.

![The map in the QGIS project](img/project-en.png)

**Longest side** sets the size of the download. A larger image shows more detail and takes more
memory.

## 4. Place or correct the points yourself

1. Press **Download map**, and go to the **Export points** tab.
2. Press **Open in the Georeferencer**. Points that came with the map load on their own.
3. Place or correct the points.
4. Use **File > Save GCP Points as…** and keep the suggested name.

![The map and its points in the Georeferencer](img/georeferencer-en.png)

Back in the plugin, **Error of the points** shows how far the points are from the
transformation, and which ones are furthest. A point with a much larger error than the others
is probably in the wrong place.

## 5. Export to Allmaps

Choose the transformation and press **Export annotation…**. To see the result, open
[viewer.allmaps.org](https://viewer.allmaps.org) and drag the file to the address box.

![The Export points tab](img/export-en.png)

Keep the `.iiif.json` file next to the image: the export needs it.

## When something does not work

**The library does not let QGIS open the address, or answers with a web page.** Some libraries
only answer to a browser. In our tests, the Library of Congress was one of them. Open the manifest address
in your browser, save it as a `.json` file, and choose it with **File…**. This works when the
images themselves are open to QGIS.

**The library sent a smaller image than you asked for.** Some libraries limit the size of each
download. The National Library of Scotland sends about 500 pixels, which is too little to
place points. If the map is in Allmaps, **View online** shows it with all its detail.

**The manifest has no IIIF images.** Some manifests only describe a PDF.

**The security certificate could not be verified.** The server of the library is not set up
correctly. Only the library can correct this.
