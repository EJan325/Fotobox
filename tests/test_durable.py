import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import durable


class DurableTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.tmp.name, "temp.jpg")
        os.makedirs(os.path.join(self.tmp.name, "bilder"))
        self.dst = os.path.join(self.tmp.name, "bilder", "photo.jpg")
        with open(self.src, "wb") as f:
            f.write(b"DATA")

    def tearDown(self):
        self.tmp.cleanup()

    def test_move_keeps_content_and_syncs_file_before_rename_and_dir_after(self):
        events = []
        real_rename = os.rename
        with patch("durable.os.fsync", side_effect=lambda fd: events.append("fsync")), \
             patch("durable.os.rename",
                   side_effect=lambda a, b: (events.append("rename"), real_rename(a, b))):
            durable.move_durably(self.src, self.dst)
        self.assertEqual(events, ["fsync", "rename", "fsync"])
        self.assertFalse(os.path.exists(self.src))
        with open(self.dst, "rb") as f:
            self.assertEqual(f.read(), b"DATA")

    def test_cross_filesystem_fallback(self):
        import errno
        with patch("durable.os.rename", side_effect=OSError(errno.EXDEV, "x")):
            durable.move_durably(self.src, self.dst)
        self.assertTrue(os.path.exists(self.dst))
        self.assertFalse(os.path.exists(self.src))
        self.assertFalse(os.path.exists(self.dst + ".part"))

    def test_is_valid_image(self):
        from PIL import Image
        good = os.path.join(self.tmp.name, "good.jpg")
        Image.new("RGB", (64, 64), "red").save(good)
        self.assertTrue(durable.is_valid_image(good))
        truncated = os.path.join(self.tmp.name, "cut.jpg")
        with open(good, "rb") as f:
            data = f.read()
        with open(truncated, "wb") as f:
            f.write(data[: len(data) // 2])
        self.assertFalse(durable.is_valid_image(truncated))
        empty = os.path.join(self.tmp.name, "empty.jpg")
        open(empty, "wb").close()
        self.assertFalse(durable.is_valid_image(empty))


if __name__ == "__main__":
    unittest.main()
