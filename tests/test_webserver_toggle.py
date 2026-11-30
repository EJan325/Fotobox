import os
import socket
import sys
import unittest
import urllib.request

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("KIVY_NO_CONSOLELOG", "1")
os.environ.setdefault("KIVY_NO_ARGS", "1")

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import webserver


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class StartStopTests(unittest.TestCase):
    def tearDown(self):
        webserver.stop()

    def test_start_and_stop_release_port(self):
        port = free_port()
        self.assertTrue(webserver.start_in_background("127.0.0.1", port))
        self.assertTrue(webserver.is_running())
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as r:
            self.assertEqual(r.status, 200)
        webserver.stop()
        self.assertFalse(webserver.is_running())
        with self.assertRaises(OSError):
            urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2)
        # Port ist wieder frei -> erneuter Start klappt
        self.assertTrue(webserver.start_in_background("127.0.0.1", port))


class DownloadUrlTests(unittest.TestCase):
    def tearDown(self):
        webserver.stop()

    def test_download_url_needs_running_server_and_existing_image(self):
        images = webserver.list_images()
        if not images:
            self.skipTest("keine Fotos vorhanden")
        self.assertIsNone(webserver.download_url(images[0]))  # Server aus
        webserver.start_in_background("127.0.0.1", free_port())
        link = webserver.download_url(images[0])
        if webserver.local_ip():
            self.assertTrue(link.endswith("/img/%s?dl=1" % images[0]))
        self.assertIsNone(webserver.download_url("../config.py"))
        self.assertIsNone(webserver.download_url("fehlt.jpg"))


class QRTests(unittest.TestCase):
    def test_qr_matrix_built(self):
        from widgets.qr_widget import build_matrix
        matrix = build_matrix("http://192.168.178.124:8080")
        self.assertGreater(len(matrix), 20)
        self.assertEqual(len(matrix), len(matrix[0]))
        self.assertEqual(build_matrix(""), [])


if __name__ == "__main__":
    unittest.main()
