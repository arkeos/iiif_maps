"""Tests that need no QGIS: python3 -m unittest tests.test_core"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from map_georeferencer_for_iiif import core  # noqa: E402

SERVICE = "https://example.org/iiif/1"


def canvas(service, **more):
    return dict({"type": "Canvas", "label": {"en": ["Sheet 1"]}, "items": [{"items": [{
        "body": {"type": "Image", "width": 8000, "height": 6000, "service": [service]}}]}]}, **more)


class Documents(unittest.TestCase):
    def test_manifest_3(self):
        service = {"id": SERVICE, "type": "ImageService3", "profile": "level2"}
        item, = core.parse_resource(
            {"type": "Manifest", "label": {"en": ["Atlas"]}, "items": [canvas(service)]})
        self.assertEqual(item.label, "Atlas – Sheet 1")
        self.assertEqual((item.width, item.height), (8000, 6000))
        self.assertEqual(item.thumbnail, SERVICE + "/full/150,112/0/default.jpg")

    def test_manifest_2(self):
        service = {"@id": SERVICE, "@context": "http://iiif.io/api/image/2/context.json",
                   "profile": "http://iiif.io/api/image/2/level2.json"}
        item, = core.parse_resource({"@type": "sc:Manifest", "label": "Atlas", "sequences": [{
            "canvases": [{"label": "1", "images": [{"resource": {
                "width": 8000, "height": 6000, "service": service}}]}]}]})
        self.assertEqual(item.service, SERVICE)
        self.assertEqual(item.thumbnail, SERVICE + "/full/150,/0/default.jpg")

    def test_thumbnail_of_the_library(self):
        service = {"id": SERVICE, "type": "ImageService3", "profile": "level0"}
        address = "https://example.org/small.jpg"
        for given, expected in (([{"id": address, "width": 200}], address),
                                (address, address),
                                ([{"id": address, "width": 8000}], ""),
                                (None, "")):
            item, = core.parse_resource(
                {"type": "Manifest", "items": [canvas(service, thumbnail=given)]})
            self.assertEqual(item.thumbnail, expected)

    def test_collections(self):
        three = {"type": "Collection", "label": {"en": ["Maps"]}, "items": [
            {"id": "https://example.org/a", "type": "Manifest", "label": {"en": ["A"]}},
            {"id": "https://example.org/b", "type": "Collection"}]}
        two = {"@type": "sc:Collection", "label": "Maps",
               "collections": [{"@id": "https://example.org/b", "@type": "sc:Collection"}],
               "manifests": [{"@id": "https://example.org/a", "label": "A"}]}
        entries = {("A", "https://example.org/a"),
                   ("https://example.org/b", "https://example.org/b")}
        for data in (three, two):
            collection = core.parse_resource(data)
            self.assertEqual(collection.label, "Maps")
            self.assertEqual(set(collection.entries), entries)

    def test_collection_in_pages(self):
        page = {"@type": "sc:Collection", "@label": "Maps", "next": "https://example.org/2",
                "members": [{"@id": "https://example.org/a", "@type": "sc:Manifest",
                             "@label": "A"}]}
        collection = core.parse_resource(page)
        self.assertEqual(collection.label, "Maps")
        self.assertEqual(collection.entries, [("A", "https://example.org/a")])
        self.assertEqual(collection.next_page, "https://example.org/2")
        first = core.parse_resource(
            {"@type": "sc:Collection", "first": "https://example.org/1", "total": 40})
        self.assertEqual((first.entries, first.next_page), ([], "https://example.org/1"))

    def test_empty_collection(self):
        with self.assertRaises(core.IiifError):
            core.parse_resource({"type": "Collection", "items": []})

    def test_annotation_round_trip(self):
        gcps = [(10.0, 20.0, -9.1, 38.7), (30.0, 40.0, -9.0, 38.8), (50.0, 10.0, -8.9, 38.6)]
        original = core.MapItem(SERVICE, "", 8000, 6000, "ImageService3", gcps,
                                mask=[(0.0, 0.0), (100.0, 0.0), (100.0, 90.0)])
        data = core.build_annotation(original, gcps, {"type": "thinPlateSpline"})
        self.assertEqual(core.parse_resource(data)[0].allmaps_id, "")
        data["id"] = core.ALLMAPS_MAPS + "e32d71cdead20461@abc"
        item, = core.parse_resource(data)
        self.assertEqual((item.service, item.gcps, item.mask), (SERVICE, gcps, original.mask))
        self.assertEqual(item.allmaps_id, "e32d71cdead20461")


class Pages(unittest.TestCase):
    def test_address_of_the_page_is_enough(self):
        viewer = "https://example.org/viewer?manifest=https%3A%2F%2Fexample.org%2Fa%2Fmanifest&p=2"
        for page, manifest in (
                ("https://archive.org/details/some_map/page/n1?view=theater",
                 "https://iiif.archive.org/iiif/some_map/manifest.json"),
                ("https://www.davidrumsey.com/luna/servlet/detail/RUMSEY~8~1~298~900:Map-of-Omaha",
                 "https://www.davidrumsey.com/luna/servlet/iiif/m/RUMSEY~8~1~298~900/manifest"),
                ("https://gallica.bnf.fr/ark:/12148/btv1b8449043q/f49.item",
                 "https://openapi.bnf.fr/iiif/presentation/v3/ark:/12148/btv1b8449043q"
                 "/manifest.json"),
                ("https://www.digitalcommonwealth.org/search/commonwealth:js956j09k",
                 "https://www.digitalcommonwealth.org/search/commonwealth:js956j09k/manifest"),
                ("https://www.digitalcommonwealth.org/search/commonwealth:js956j09k/manifest", ""),
                ("https://www.e-rara.ch/zut/content/titleinfo/8787968",
                 "https://www.e-rara.ch/i3f/v20/8787968/manifest"),
                (viewer, "https://example.org/a/manifest"),
                ("https://example.org/a/manifest", ""),
                ("https://www.davidrumsey.com/luna/servlet/iiif/m/RUMSEY~8~1~298~900/manifest", "")):
            self.assertEqual(core.manifest_of_page(page), manifest)

    def test_links_in_the_page(self):
        page = """<link rel="manifest" href="/manifest.json">
            <link rel="alternate" title="IIIF Manifest" href="/map/1/manifest">
            <a href="https://example.org/map/1/manifest">IIIF</a> <a href="/about/manifesto">x</a>
            <a href="https://viewer.org/?manifest=https://example.org/map/2/manifest.json&amp;c=1">
            <script>var a = {"manifest": "https:\\/\\/example.org\\/map\\/3\\/manifest"}</script>"""
        self.assertEqual(core.manifests_in_page(page, "https://example.org/map/1"), [
            "https://example.org/map/1/manifest", "https://example.org/map/2/manifest.json",
            "https://example.org/map/3/manifest"])


class Images(unittest.TestCase):
    INFO = {"id": SERVICE, "type": "ImageService3", "profile": "level2",
            "width": 8000, "height": 6000}

    def test_sizes(self):
        for more, edge, size in (({}, 4000, "4000,3000"), ({}, 9000, "max"),
                                 ({"maxWidth": 2000}, 4000, "2000,1500"),
                                 ({"profile": "level0", "sizes": [
                                     {"width": 1000, "height": 750},
                                     {"width": 2000, "height": 1500}]}, 1200, "1000,750")):
            self.assertEqual(core.image_url(dict(self.INFO, **more), edge),
                             "{}/full/{}/0/default.jpg".format(SERVICE, size))

    def test_transformations(self):
        self.assertEqual(core.warp_transformation(None), ("Polynomial 1", True))
        self.assertEqual(core.warp_transformation({"type": "helmert"}), ("Polynomial 1", False))
        self.assertEqual(core.warp_transformation({"type": "thinPlateSpline"}),
                         ("Thin Plate Spline", True))


class Points(unittest.TestCase):
    def test_disabled_points_keep_their_number(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "a.points")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("#CRS: EPSG:3857\nmapX,mapY,sourceX,sourceY,enable,dX,dY,residual\n"
                             "1,2,3,-4,1,0,0,0\n5,6,7,-8,0,0,0,0\n9,10,11,-12,1,0,0,0\n")
            crs, points, numbers = core.read_points(path)
        self.assertEqual(crs, "EPSG:3857")
        self.assertEqual(points, [(1, 2, 3, -4), (9, 10, 11, -12)])
        self.assertEqual(numbers, [0, 2])


if __name__ == "__main__":
    unittest.main()
