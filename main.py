from kivy.config import Config

# Bildschirmtastatur für Texteingaben (z. B. Hex-Farbcode in den Einstellungen)
Config.set('kivy', 'keyboard_mode', 'systemanddock')

from kivy.app import App
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager
from kivy.factory import Factory

from screens.cam_screen import PhotoBoothScreen
from screens.image_screen import ImageViewScreen
from screens.gallery_screen import GalleryScreen
from screens.settings_screen import SettingsScreen
from widgets.gallery_thumbnail import GalleryThumbnail
import webserver

# Registriere GalleryThumbnail in der Factory
Factory.register("GalleryThumbnail", cls=GalleryThumbnail)


class PhotoBoothApp(App):

    def build(self):

        self.web_server = webserver.start_in_background()

        Window.fullscreen = 'auto'

        sm = ScreenManager()

        sm.add_widget(
            PhotoBoothScreen(name="photo")
        )

        sm.add_widget(
            ImageViewScreen(name="imageview")
        )

        sm.add_widget(
            GalleryScreen(name="gallery")
        )

        sm.add_widget(
            SettingsScreen(name="settings")
        )

        return sm

    def on_stop(self):
        if getattr(self, 'web_server', None):
            self.web_server.shutdown()


PhotoBoothApp().run()