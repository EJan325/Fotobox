import os
import sys
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("KIVY_NO_CONSOLELOG", "1")
os.environ.setdefault("KIVY_NO_ARGS", "1")

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from widgets.camera_widget import CameraWidget


class CameraWidgetTests(unittest.TestCase):
    def test_initializes_without_camera(self):
        with patch("widgets.camera_widget.Picamera2", side_effect=IndexError("list index out of range")):
            widget = CameraWidget()
            self.assertFalse(widget.camera_available)
            self.assertIsNone(widget.picam2)


if __name__ == "__main__":
    unittest.main()
