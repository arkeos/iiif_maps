"""Tests of the window and of the work behind it, without network.

They need the Python of QGIS: QT_QPA_PLATFORM=offscreen python3 -m unittest
"""
import json
import os
import sys
import tempfile
import time
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QGIS_CUSTOM_CONFIG_PATH", tempfile.mkdtemp())

try:
    from osgeo import gdal
    from qgis.core import QgsApplication, QgsProject, QgsSettings
    from qgis.PyQt.QtCore import QEventLoop, Qt
    from qgis.PyQt.QtGui import QColor, QImage
    from qgis.PyQt.QtTest import QTest
except ImportError:
    raise unittest.SkipTest("QGIS is not available")

from map_georeferencer_for_iiif import core, dialog, net, thumbnails, workflow  # noqa: E402

APP = QgsApplication([], True)
APP.initQgis()
QgsSettings().setValue("locale/userLocale", "en_US")

REAL_GET_JSON = net.get_json  # the tests of the window replace it
SERVICE = "https://example.org/iiif/{}"
GCPS = [(1000.0, 1000.0, -9.0, 39.0), (7000.0, 1000.0, -8.0, 39.0),
        (1000.0, 5000.0, -9.0, 38.0), (7000.0, 5000.0, -8.0, 38.0)]


def tearDownModule():
    APP.exitQgis()


def maps(count):
    return [core.MapItem(SERVICE.format(i), "Sheet {}".format(i), 8000, 6000)
            for i in range(1, count + 1)]


def jpeg(width, height):
    folder = tempfile.mkdtemp()
    path = os.path.join(folder, "a.jpg")
    source = gdal.GetDriverByName("MEM").Create("", width, height, 3)
    gdal.GetDriverByName("JPEG").CreateCopy(path, source)
    with open(path, "rb") as handle:
        return handle.read()


class WindowTest(unittest.TestCase):
    def setUp(self):
        self.loads = []
        self.allmaps = "answers"
        self.replace(workflow, "load", self.load)
        self.replace(net, "get_json", self.get_json)
        self.replace(net, "get", lambda url, feedback=None: jpeg(2000, 1500))
        self.folder = tempfile.mkdtemp()
        self.window = dialog.BridgeDialog()
        self.window.folder.setFilePath(self.folder)
        self.window.show()
        self.window.activateWindow()
        APP.processEvents()

    def tearDown(self):
        self.wait()
        self.window.shutdown()
        QgsProject.instance().removeAllMapLayers()
        APP.processEvents()

    def replace(self, module, name, value):
        self.addCleanup(setattr, module, name, getattr(module, name))
        setattr(module, name, value)

    def load(self, url, feedback=None):
        self.loads.append(url)
        if url.endswith("collection"):
            return core.Collection("Maps", [("Atlas", "https://example.org/atlas"),
                                            ("More", "https://example.org/more/collection")])
        return maps(5)

    def get_json(self, url, feedback=None):
        """Allmaps knows two maps on image 3. Image servers send at most 2000 px."""
        if url.endswith("/info.json"):
            return {"id": url[:-len("/info.json")], "type": "ImageService3",
                    "profile": "level2", "width": 8000, "height": 6000, "maxWidth": 2000}
        number = int(url.rsplit("%2F", 1)[1])
        if self.allmaps == "slow":
            time.sleep(0.05)
        if self.allmaps == "down" or (self.allmaps == "unstable" and number % 2 == 0):
            raise core.IiifError("{} refused this request.", "annotations.allmaps.org")
        if number != 3:
            error = core.IiifError("{} refused this request.", "annotations.allmaps.org")
            error.status = 404
            raise error
        return [core.build_annotation(core.MapItem(SERVICE.format(3), "", 8000, 6000),
                                      gcps, {"type": "helmert"}) for gcps in (GCPS, GCPS[:3])]

    def wait(self, seconds=20):
        end = time.time() + seconds
        while self.window.job and time.time() < end:
            APP.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
        APP.processEvents()
        self.assertIsNone(self.window.job)

    def spin(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            APP.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 20)

    def rows(self):
        return [self.window.list.item(i).text() for i in range(self.window.list.count())]

    @staticmethod
    def read(path):
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)

    def files(self):
        return sorted(os.listdir(self.folder))

    def open_and_search(self, count=5):
        self.window._fill(maps(count))
        self.window.search()
        self.wait()

    # -- opening

    def test_enter_loads_only_from_the_address(self):
        window = self.window
        window.url.setText("https://example.org/atlas")
        window.url.setFocus()
        QTest.keyClick(window.url, Qt.Key.Key_Return)
        self.wait()
        self.assertEqual(len(self.loads), 1)
        self.assertIs(APP.focusWidget(), window.url)
        for field in (window.edge, window.folder.lineEdit(), window.list):
            field.setFocus()
            QTest.keyClick(field, Qt.Key.Key_Return)
            self.wait()
        self.assertEqual(len(self.loads), 1)

    def test_collection(self):
        window = self.window
        window.url.setText("https://example.org/collection")
        window.load()
        self.wait()
        self.assertEqual(self.rows(), ["Atlas", "More"])
        self.assertTrue(window.open_button.isVisible())
        self.assertFalse(window.back_button.isVisible())
        for button in (window.search_button, window.download_button, window.add_button,
                       window.online_button):
            self.assertFalse(button.isEnabled())
        window.list.setCurrentRow(1)
        window.open_button.setFocus()
        window.open_button.click()
        self.wait()
        self.assertIs(APP.focusWidget(), window.list)
        window.list.setFocus()
        QTest.keyClick(window.list, Qt.Key.Key_Return)
        self.wait()
        self.assertEqual(len(self.rows()), 5)
        self.assertEqual(window.url.text(), "https://example.org/atlas")
        window.back_button.click()
        window.back_button.click()
        self.assertEqual(window.url.text(), "https://example.org/collection")
        self.assertEqual(window.list.currentRow(), 1)
        self.assertFalse(window.back_button.isVisible())

    def test_failed_load_says_what_the_list_is(self):
        def fail(url, feedback=None):
            raise core.IiifError("{} refused this request.", "example.org")
        self.replace(workflow, "load", fail)
        self.assertIs(APP.focusWidget(), self.window.url)
        self.window.load()
        self.wait()
        self.assertNotIn("The list still", self.window.status.text())
        self.window._fill(maps(2))
        self.window.load()
        self.wait()
        self.assertIn("The list still shows", self.window.status.text())

    def test_filter(self):
        window = self.window
        window._show_collection(core.Collection("Maps", [
            ("Évora, folha {}".format(i) if i % 2 else "Lisboa, folha {}".format(i),
             "https://example.org/{}".format(i)) for i in range(30)]))
        self.assertTrue(window.filter.isVisible())
        window.filter.setText("EVORA 27")
        shown = [i for i in range(30) if not window.list.item(i).isHidden()]
        self.assertEqual(shown, [27])
        self.assertEqual(window.list.currentRow(), 27)
        window.filter.setText("nothing")
        self.assertFalse(window.open_button.isEnabled())
        window._open_entry()
        self.assertIsNone(window.job)
        window.filter.clear()
        window.list.setCurrentRow(27)
        window.open_button.click()
        self.wait()
        self.assertFalse(window.filter.isVisible())
        self.assertEqual(self.loads, ["https://example.org/27"])
        window.back_button.click()
        self.assertEqual(window.list.currentRow(), 27)

    # -- searching

    def test_search_keeps_the_list(self):
        window = self.window
        window._fill(maps(5))
        window.list.setCurrentRow(4)
        for _ in range(2):  # a second search adds nothing
            window.search()
            self.wait()
            self.assertEqual(self.rows(), [
                "Sheet 1", "Sheet 2", "Sheet 3 · map 1 of 2 (4 points)",
                "Sheet 3 · map 2 of 2 (3 points)", "Sheet 4", "Sheet 5"])
            self.assertEqual(window.items[window.list.currentRow()].label, "Sheet 5")
        window.only_points.setChecked(True)
        self.assertEqual([window.list.item(i).isHidden() for i in range(6)],
                         [True, True, False, False, True, True])
        self.assertEqual(window.list.currentRow(), 2)

    def test_search_says_when_it_is_incomplete(self):
        self.allmaps = "unstable"
        self.open_and_search(60)
        self.assertIn("only 30 of 60", self.window.status.text())

    def test_cancelled_search_keeps_what_it_found(self):
        self.allmaps = "slow"
        self.window._fill(maps(100))
        self.window.search()
        self.spin(1)
        self.window.reject()  # what Escape does
        self.assertTrue(self.window.isVisible())
        self.wait()
        self.assertEqual(self.window.list.count(), 101)
        self.assertIn("incomplete", self.window.status.text())

    # -- adding and downloading

    def test_add_to_project(self):
        self.open_and_search()
        self.window.list.setCurrentRow(2)
        self.window.add_to_project()
        self.wait()
        self.assertEqual(len(QgsProject.instance().mapLayers()), 1)
        self.assertIn("Polynomial 1 was used", self.window.status.text())
        self.assertIn("only sent 2000 × 1500", self.window.status.text())

    def test_failed_or_cancelled_add_leaves_no_files(self):
        self.open_and_search()
        self.window.list.setCurrentRow(2)
        self.window.items[2].gcps = [(1.0, 1.0, 1.0, 1.0)] * 4
        self.window.add_to_project()
        self.wait()
        self.assertEqual(self.files(), [])

        def slow(url, feedback=None):
            while not feedback.isCanceled():
                time.sleep(0.02)
            raise core.IiifError("{} refused this request.", "example.org")
        self.replace(net, "get", slow)
        self.window.add_to_project()
        self.spin(0.3)
        self.window.close()
        self.wait()
        self.assertEqual(self.window.status.text(), "Cancelled.")
        self.assertEqual(self.files(), [])
        self.assertEqual(QgsProject.instance().mapLayers(), {})

    def test_warning_about_memory(self):
        self.open_and_search()
        window = self.window
        window.edge.setValue(30000)
        window.list.setCurrentRow(2)
        self.assertFalse(window.memory.isVisible())  # the image has only 8000 px
        window.items[2].width, window.items[2].height = 30000, 30000
        window._update_buttons()
        self.assertTrue(window.memory.isVisible())
        self.assertIn("3.6", window.memory.text())
        window.edge.setValue(5000)
        self.assertFalse(window.memory.isVisible())

    def test_view_online(self):
        window = self.window
        self.open_and_search()
        window.list.setCurrentRow(2)
        self.assertFalse(window.online_button.isEnabled())
        window.items[2].allmaps_id = "abc"
        window._update_buttons()
        tiles = "https://allmaps.xyz/maps/abc/{z}/{x}/{y}.webp?a=1&b=2"
        self.replace(net, "get_json", lambda *_: {
            "tiles": [tiles], "bounds": [-9, 38, -8, 39], "maxzoom": 18})
        window.online_button.click()
        self.wait()
        layer, = QgsProject.instance().mapLayers().values()
        self.assertTrue(layer.isValid())
        self.assertIn("{z}/{x}/{y}.png%3Fa%3D1%26b%3D2", layer.source())
        self.assertEqual(self.files(), [])
        window.online_button.click()
        self.wait()
        self.assertEqual(len(QgsProject.instance().mapLayers()), 1)
        self.assertIn("already in the project", window.status.text())
        for answer in ({}, [], {"tiles": [], "bounds": []}, {"tiles": ["file:///a"], "bounds": [0] * 4}):
            self.replace(net, "get_json", lambda *_, answer=answer: answer)
            window.view_online()
            self.wait()
            self.assertEqual(window.status.text(), "Allmaps cannot show this map online.")

    def test_window_fits_a_small_screen(self):
        window = self.window
        window._fill([core.MapItem(SERVICE.format(i), "Sheet", 30000, 30000, gcps=GCPS)
                      for i in range(20)])
        window.edge.setValue(30000)
        window._message("Something went wrong. " * 8, detail="detail")
        window.details_button.click()
        self.spin(0.1)
        self.assertLess(window.minimumSizeHint().height(), 600)
        self.assertLessEqual(window.height(), 700)

    # -- points

    def points(self, gcps, transformation=None):
        """Path of a .points file next to the information of its map."""
        self.replace(net, "get", lambda url, feedback=None: jpeg(2000, 1500))
        item = core.MapItem(SERVICE.format(1), "Sheet", 8000, 6000, gcps=gcps,
                            transformation=transformation)
        return workflow.download(item, self.folder, 5000) + ".points"

    def test_error_of_the_points(self):
        good = [(500.0 + 700 * i, 500.0 + 900 * (i * 3 % 5), 0.0, 0.0) for i in range(10)]
        good = [(x, y, -9 + x / 1e5, 0.05 - y / 1e5) for x, y, _, _ in good]
        path = self.points(good)
        self.assertLess(workflow.fit(path, "Polynomial 1").mean, 1)
        bad = list(good)
        bad[4] = (bad[4][0], bad[4][1], bad[4][2] + 0.01, bad[4][3])  # about 1.1 km
        path = self.points(bad)
        fit = workflow.fit(path, "Polynomial 1")
        self.assertEqual(fit.worst[0][0], 4)
        self.assertTrue(500 < fit.worst[0][1] < 1113, fit)
        self.assertTrue(fit.mean < fit.worst[0][1])
        self.window.points.setFilePath(path)
        self.assertIn("Largest: point 4", self.window.quality.text())
        self.assertIsNone(workflow.fit(path, "Thin Plate Spline"))
        self.assertIsNone(workflow.fit(path, "Polynomial 3"))
        self.assertIsNotNone(workflow.fit(path, "Polynomial 2"))

    def test_error_is_in_metres_on_the_ground(self):
        north = [(x, y, 10 + x / 1e5, 60 - y / 2e5) for x, y in (
            (0.0, 0.0), (6000.0, 0.0), (0.0, 5000.0), (6000.0, 5000.0))]
        north[0] = (0.0, 0.0, 10.004, 60.0)
        # One corner moved by d leaves d / 4 in each corner; 0.004 degrees are 223 m at 60 N.
        self.assertAlmostEqual(workflow.fit(self.points(north), "Polynomial 1").mean, 223 / 4,
                               delta=1)

    def test_transformation_follows_the_map(self):
        window = self.window
        window.points.setFilePath(self.points(GCPS, {"type": "thinPlateSpline"}))
        self.assertEqual(window.transformation.currentData(), "Thin Plate Spline")
        window.points.setFilePath(self.points(GCPS, {"type": "helmert"}))
        self.assertEqual(window.transformation.currentData(), "Polynomial 1")
        self.assertIn("does not have", window.replaced.text())
        self.assertFalse(window.replaced.isHidden())

    def test_looking_for_mistakes_keeps_the_transformation(self):
        window = self.window
        gcps = GCPS + [(4000.0, 3000.0, -8.45, 38.5)]  # the last one is off
        window.points.setFilePath(self.points(gcps, {"type": "thinPlateSpline"}))
        self.assertIn("Largest: point 4", window.quality.text())
        self.assertIn("Checked with Polynomial 1", window.quality.text())
        self.assertEqual(window.transformation.currentData(), "Thin Plate Spline")
        self.assertTrue(window.replaced.isHidden())
        window.transformation.setCurrentIndex(0)
        self.assertEqual(window.replaced.text(), "The map came with Thin Plate Spline, but the "
                                                 "export will use Polynomial 1.")
        self.assertFalse(window.replaced.isHidden())

    def test_going_back_to_an_earlier_map(self):
        window = self.window
        window._fill(maps(2))
        window.download()
        self.wait()
        first = window.points.filePath()
        window.list.setCurrentRow(1)
        window.download()
        self.wait()
        self.assertIn("To go back to Sheet_1.jpg", window.status.text())
        self.assertIn("Sheet_2", window.points.filePath())
        window.image.setCurrentIndex(0)
        self.assertEqual(window.points.filePath(), first)
        opened = []
        window.georef_button.click()  # there is no Georeferencer outside QGIS itself
        self.assertEqual(APP.clipboard().text() + ".points", first)
        self.assertIn("could not be opened", window.status.text())
        window.georeferencer = types.SimpleNamespace(open=lambda path: opened.append(path) or True)
        window.georef_button.click()
        self.assertEqual(opened, [window.image.currentData()])
        self.assertTrue(window.status.isHidden())
        os.remove(opened[0])
        window.georef_button.click()
        self.assertIn("Download the map again", window.status.text())
        window.points.setFilePath("")
        self.assertEqual(window.image.currentIndex(), -1)
        self.assertFalse(window.georef_button.isEnabled())

    def test_collection_in_pages(self):
        window = self.window
        pages = {"1": core.Collection("Maps", [("A", "a"), ("B", "b")], "2"),
                 "2": core.Collection("Maps", [("C", "c")])}
        self.replace(workflow, "load", lambda url, feedback=None: pages[url])
        window.url.setText("1")
        window.load()
        self.wait()
        self.assertEqual(self.rows(), ["A", "B", "Next page…"])
        window.list.setCurrentRow(2)
        window.filter.setText("a")
        self.assertEqual([window.list.item(i).isHidden() for i in range(3)], [False, True, False])
        window.list.setCurrentRow(2)
        window._open_entry()
        self.wait()
        self.assertEqual(self.rows(), ["C"])
        window._back()
        self.assertEqual(window.list.currentRow(), 2)

    def test_saved_manifest(self):
        path = os.path.join(self.folder, "manifest.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"id": SERVICE.format(1), "type": "ImageService3", "width": 10,
                       "height": 10}, handle)
        self.assertEqual(net.get_iiif(path)["width"], 10)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("<!DOCTYPE html>")
        with self.assertRaises(core.IiifError):
            net.get_iiif(path)

    def test_web_page_instead_of_a_document(self):
        self.replace(net, "get_json", REAL_GET_JSON)
        self.replace(net, "get", lambda url, feedback=None: b"\n<!DOCTYPE html>")
        with self.assertRaises(core.IiifError) as caught:
            net.get_iiif("https://example.org/viewer")
        self.assertIn("No IIIF manifest was found in the page that example.org sent",
                      str(caught.exception))

    def test_page_of_a_map(self):
        link = '<a href="/{}/manifest">IIIF</a>'
        pages = {"https://example.org/one": link.format("a"),
                 "https://example.org/two": link.format("a") + link.format("b"),
                 "https://example.org/a/manifest": '{"type": "Manifest"}'}
        self.replace(net, "get_json", REAL_GET_JSON)
        self.replace(net, "get", lambda url, feedback=None: pages[url].encode())
        self.assertEqual(net.get_iiif("https://example.org/one"), {"type": "Manifest"})
        both = core.parse_resource(net.get_iiif("https://example.org/two"))
        self.assertEqual([address for _, address in both.entries],
                         ["https://example.org/a/manifest", "https://example.org/b/manifest"])

    def test_refused_document(self):
        def refuse(url, feedback=None):
            error = core.IiifError("{} does not allow access to this address.", "example.org")
            error.status = 403
            raise error
        self.replace(net, "get_json", refuse)
        with self.assertRaises(core.IiifError) as caught:
            net.get_iiif("https://example.org/manifest.json")
        self.assertIn("save the page there as a .json file", str(caught.exception))

    def test_export(self):
        asked = []
        target = os.path.join(self.folder, "out.json")
        self.replace(dialog.QFileDialog, "getSaveFileName",
                     staticmethod(lambda *args: (asked.append(args) or target, "")))
        self.window.export()
        self.window.points.setFilePath(os.path.join(self.folder, "missing.points"))
        self.window.export()
        self.assertEqual(asked, [])
        path = self.points(GCPS)
        self.window.points.setFilePath(path)
        self.window.export()
        self.assertEqual(len(asked), 1)
        item, = core.parse_resource(self.read(target))
        for given, exported in zip(GCPS, item.gcps):
            for a, b in zip(given, exported):
                self.assertAlmostEqual(a, b, places=2)


class ThumbnailTest(unittest.TestCase):
    def test_only_rows_in_view_are_asked_for(self):
        from qgis.PyQt.QtCore import QSize
        from qgis.PyQt.QtWidgets import QListWidget
        folder = tempfile.mkdtemp()
        image = QImage(20, 10, QImage.Format.Format_RGB32)
        image.fill(QColor("red"))
        addresses = []
        for number in range(50):
            path = os.path.join(folder, "{}.png".format(number))
            image.save(path)
            addresses.append("file://" + path)
        view = QListWidget()
        view.setIconSize(QSize(56, 56))
        view.resize(200, 200)
        loader = thumbnails.Thumbnails(view)
        view.addItems([str(n) for n in range(50)])
        loader.show(addresses[:1] + ["file:///missing.png"] + addresses[2:49] + [""])
        view.show()

        def spin():
            end = time.time() + 1
            while time.time() < end:
                APP.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 20)
        spin()
        self.assertTrue(0 < len(loader.icons) < 10, len(loader.icons))
        pixel = view.item(0).icon().pixmap(56, 56).toImage().pixelColor(28, 28)
        self.assertEqual(pixel.name(), "#ff0000")
        self.assertEqual(loader.failed, {"file:///missing.png"})
        frame = view.item(1).icon().pixmap(56, 56).toImage().pixelColor(28, 8)
        self.assertNotEqual(frame.alpha(), 0)
        view.scrollToBottom()
        spin()
        self.assertIn(addresses[48], loader.icons)
        self.assertNotIn(addresses[20], loader.icons)
        loader.schedule()
        loader.clear()
        view.clear()
        spin()


class Translations(unittest.TestCase):
    def tearDown(self):
        QgsSettings().setValue("locale/userLocale", "en_US")

    def test_languages_are_complete(self):
        from map_georeferencer_for_iiif.i18n import LANGUAGES
        for code, texts in LANGUAGES.items():
            self.assertEqual(set(texts), set(LANGUAGES["pt"]), code)
            for english, translated in texts.items():
                self.assertTrue(translated, (code, english))
                for mark in ("{}", "\n", ".iiif.json", ".json", "allmaps.org", "allmaps.xyz"):
                    self.assertEqual(english.count(mark), translated.count(mark), (code, english))

    def test_language_of_qgis(self):
        from map_georeferencer_for_iiif.i18n import tr
        for locale, text in (("pt_PT", "Carregar"), ("pt_BR", "Carregar"), ("fr", "Charger"),
                             ("es_MX", "Cargar"), ("zh-Hans", "加载"), ("zh_CN", "加载"),
                             ("zh-Hant", "Load"), ("zh_TW", "Load"), ("de", "Load")):
            QgsSettings().setValue("locale/userLocale", locale)
            self.assertEqual(tr("Load"), text, locale)


if __name__ == "__main__":
    unittest.main()
