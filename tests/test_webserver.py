import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import webserver


class WebserverTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        with open(os.path.join(self.tmp.name, "a.jpg"), "wb") as f:
            f.write(b"JPEGDATA")
        with open(os.path.join(self.tmp.name, "notes.txt"), "w") as f:
            f.write("geheim")
        self.server = webserver.create_server("127.0.0.1", 0, self.tmp.name)
        self.base = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, b""

    def test_index_lists_images_only(self):
        status, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn(b"a.jpg", body)
        self.assertNotIn(b"notes.txt", body)

    def test_image_served(self):
        self.assertEqual(self.get("/img/a.jpg"), (200, b"JPEGDATA"))

    def test_thumb_falls_back_to_original(self):
        self.assertEqual(self.get("/thumb/a.jpg"), (200, b"JPEGDATA"))

    def test_non_image_and_traversal_blocked(self):
        self.assertEqual(self.get("/img/notes.txt")[0], 404)
        self.assertEqual(self.get("/img/..%2Fwebserver.py")[0], 404)
        self.assertEqual(self.get("/img/%2e%2e/config.py")[0], 404)


if __name__ == "__main__":
    unittest.main()
