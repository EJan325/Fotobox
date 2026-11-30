from kivy.uix.image import Image
from kivy.clock import Clock
from kivy.graphics.texture import Texture

from picamera2 import Picamera2
from libcamera import Transform

import time

import durable


class CameraWidget(Image):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.picam2 = None
        self.camera_available = False
        self.update_event = None

        try:
            self.picam2 = Picamera2()

            preview_config = self.picam2.create_preview_configuration(
                main={"format": "RGB888", "size": (2304, 1296)},
                transform=Transform(hflip=1)
            )

            self.picam2.configure(preview_config)
            self.picam2.start()
            time.sleep(0.1)
            self.camera_available = True
        except Exception as exc:
            print(f"Camera unavailable: {exc}")
            self.picam2 = None
            self.camera_available = False
            return

        self.update_event = Clock.schedule_interval(
            self.update,
            1 / 25.0
        )

    def update(self, dt):
        if not self.camera_available or self.picam2 is None:
            return

        try:
            frame = self.picam2.capture_array()

            buf = frame.tobytes()

            h, w = frame.shape[:2]

            if not self.texture:
                self.texture = Texture.create(
                    size=(w, h),
                    colorfmt='rgb'
                )

                self.texture.flip_vertical()

            self.texture.blit_buffer(
                buf,
                colorfmt='bgr',
                bufferfmt='ubyte'
            )

            self.canvas.ask_update()

        except Exception as e:
            print(e)

    def capture(self, path):
        if not self.camera_available or self.picam2 is None:
            return

        self.picam2.capture_file(path)
        durable.fsync_file(path)  # Foto sofort auf die SD-Karte schreiben