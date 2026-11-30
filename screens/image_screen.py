from widgets.rounded_button import RoundedButton

from kivy.uix.image import Image
from kivy.uix.screenmanager import Screen
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from widgets.qr_widget import QRWidget

import os, time, shutil

import settings
import webserver
from config import BILDER_DIR

class ImageViewScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = FloatLayout()
        self.image_widget = Image(allow_stretch=True, keep_ratio=False)
        self.layout.add_widget(self.image_widget)

        self.btn_save = RoundedButton(
            text="Speichern",
            font_size=32,
            size_hint=(0.25, 0.15),
            pos_hint={'right': 0.95, 'y': 0.05},
            background_color=(0, 0, 0, 0.5)
        )
        self.btn_save.bind(on_release=self.save_photo)
        # Test-Event zusätzlich binden
        self.btn_save.bind(on_press=lambda x: print("Speichern/Zurück-Button gedrückt"))
        self.layout.add_widget(self.btn_save)
        print("Speichern/Zurück-Button erstellt und gebunden")

        self.btn_delete = RoundedButton(
            text="Löschen",
            font_size=32,
            size_hint=(0.3, 0.15),
            pos_hint={'x': 0.05, 'y': 0.05},
            background_color=(0, 0, 0, 0.5)
        )
        self.btn_delete.bind(on_release=self.delete_photo)
        # Test-Event zusätzlich binden
        self.btn_delete.bind(on_press=lambda x: print("Löschen-Button gedrückt"))
        self.layout.add_widget(self.btn_delete)
        print("Löschen-Button erstellt und gebunden")

        self.btn_qr = RoundedButton(
            text="QR",
            font_size=32,
            size_hint=(0.2, 0.15),
            pos_hint={'center_x': 0.5, 'y': 0.05},
            background_color=(0, 0, 0, 0.5)
        )
        self.btn_qr.bind(on_release=self.show_qr)
        self.layout.add_widget(self.btn_qr)

        self.qr_overlay = self._build_qr_overlay()

        self.add_widget(self.layout)

        self.current_path = None
        self.temp = False
        self.from_gallery = False
        self.gallery_images = []  # Liste aller Gallery-Bilder
        self.current_image_index = 0  # Index des aktuellen Bildes
        
        # Swipe-Erkennung
        self.touch_start_x = None
        self.min_swipe_distance = 10  # Mindestdistanz für Swipe

    def _build_qr_overlay(self):
        overlay = FloatLayout()
        with overlay.canvas.before:
            Color(0, 0, 0, 0.8)
            rect = Rectangle(pos=overlay.pos, size=overlay.size)
        overlay.bind(pos=lambda w, v: setattr(rect, 'pos', v),
                     size=lambda w, v: setattr(rect, 'size', v))
        overlay.add_widget(Label(
            text="Zum Herunterladen scannen", font_size=34,
            size_hint=(1, None), height=dp(50),
            pos_hint={'center_x': 0.5, 'top': 0.97}))
        self.qr_widget = QRWidget(size_hint=(None, None),
                                  size=(dp(300), dp(300)),
                                  pos_hint={'center_x': 0.5, 'center_y': 0.5})
        overlay.add_widget(self.qr_widget)
        overlay.add_widget(Label(
            text="Tippen zum Schließen", font_size=26,
            size_hint=(1, None), height=dp(40),
            pos_hint={'center_x': 0.5, 'y': 0.03}))
        return overlay

    def show_qr(self, *args):
        link = webserver.download_url(os.path.basename(self.current_path or ""))
        if not link or not self.from_gallery:
            return
        self.qr_widget.data = link
        if self.qr_overlay.parent is None:
            self.layout.add_widget(self.qr_overlay)

    def hide_qr(self):
        if self.qr_overlay.parent is not None:
            self.layout.remove_widget(self.qr_overlay)

    def _update_qr_button(self):
        """QR nur für gespeicherte Fotos, wenn der Webserver läuft."""
        available = (self.from_gallery and bool(self.current_path)
                     and webserver.download_url(os.path.basename(self.current_path)) is not None)
        self.btn_qr.disabled = not available
        self.btn_qr.opacity = 1 if available else 0

    def set_image(self, path, temp=False, from_gallery=False, gallery_images=None, image_index=0):
        print(f"set_image aufgerufen - from_gallery: {from_gallery}, path: {path}")
        
        self.image_widget.source = path
        self.image_widget.reload()
        self.current_path = path
        self.temp = temp
        self.from_gallery = from_gallery
        
        # Gallery-Navigation Setup
        if from_gallery and gallery_images:
            self.gallery_images = gallery_images
            self.current_image_index = image_index
            print(f"Gallery-Modus: {len(gallery_images)} Bilder, Index: {image_index}")
        else:
            self.gallery_images = []
            self.current_image_index = 0
            print("Foto-Modus")
        
        # Button-Text je nach Herkunft anpassen
        if from_gallery:
            # Aus Gallery: Zurück-Button statt Speichern
            self.btn_save.text = "Zurück"
            self.btn_delete.text = "Löschen"
            print("Buttons auf 'Zurück' und 'Löschen' gesetzt")
        else:
            # Neues Foto: Speichern und Löschen
            self.btn_save.text = "Speichern"
            self.btn_delete.text = "Löschen"
            print("Buttons auf 'Speichern' und 'Löschen' gesetzt")

        self._apply_delete_permission()
        self.hide_qr()
        self._update_qr_button()

    def save_photo(self, instance):
        print(f"save_photo aufgerufen - from_gallery: {self.from_gallery}, Button-Text: {self.btn_save.text}")
        
        if self.from_gallery:
            # Zurück zur Gallery
            print("Gehe zurück zur Gallery")
            self.manager.current = "gallery"
        else:
            # Foto speichern (nur bei neuen Fotos)
            print("Speichere neues Foto")
            if self.temp and os.path.exists(self.current_path):
                os.makedirs(BILDER_DIR, exist_ok=True)
                filename = os.path.join(
                    BILDER_DIR,
                    time.strftime("photo_%Y%m%d_%H%M%S.jpg")
                )
                shutil.move(self.current_path, filename)
            self.manager.current = "photo"

    def _apply_delete_permission(self):
        """Gespeicherte Fotos aus der Galerie nur löschbar, wenn erlaubt.
        Ein neues, noch nicht gespeichertes Foto lässt sich immer verwerfen."""
        allowed = (not self.from_gallery) or settings.get("allow_delete")
        self.btn_delete.disabled = not allowed
        self.btn_delete.opacity = 1 if allowed else 0

    def delete_photo(self, instance):
        if self.btn_delete.disabled:
            return
        print(f"delete_photo aufgerufen - from_gallery: {self.from_gallery}, Pfad: {self.current_path}")
        
        if os.path.exists(self.current_path):
            os.remove(self.current_path)
            print(f"Datei gelöscht: {self.current_path}")
        else:
            print(f"Datei existiert nicht: {self.current_path}")
        
        # Zurück zur Herkunft: Gallery oder Kamera
        if self.from_gallery:
            print("Gehe zurück zur Gallery nach Löschen")
            self.manager.current = "gallery"
        else:
            print("Gehe zurück zur Kamera nach Löschen")
            self.manager.current = "photo"

    def on_touch_down(self, touch):
        # Offener QR-Code: Tippen schließt ihn (und löst nichts darunter aus)
        if self.qr_overlay.parent is not None:
            self.hide_qr()
            return True

        # Prüfe nur die spezifischen Buttons (nicht alle Widgets)
        if (self.btn_save.collide_point(*touch.pos) or 
            self.btn_delete.collide_point(*touch.pos) or
            (not self.btn_qr.disabled and self.btn_qr.collide_point(*touch.pos))):
            print(f"Touch auf Button erkannt")
            return super().on_touch_down(touch)
        
        # Swipe-Handling für Gallery-Modus
        if self.from_gallery and self.gallery_images:
            self.touch_start_x = touch.x
            print(f"Swipe-Start erkannt bei x={touch.x}")
            return True
        
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        # Prüfe nur die spezifischen Buttons (nicht alle Widgets)
        if (self.btn_save.collide_point(*touch.pos) or 
            self.btn_delete.collide_point(*touch.pos) or
            (not self.btn_qr.disabled and self.btn_qr.collide_point(*touch.pos))):
            print(f"Touch-Release auf Button")
            return super().on_touch_up(touch)
        
        # Swipe-Handling für Gallery-Modus
        if (self.from_gallery and self.gallery_images and 
            self.touch_start_x is not None):
            
            # Berechne Swipe-Distanz
            swipe_distance = touch.x - self.touch_start_x
            print(f"Swipe-Distanz: {swipe_distance} (Start: {self.touch_start_x}, Ende: {touch.x})")
            
            if abs(swipe_distance) > self.min_swipe_distance:
                if swipe_distance > 0:
                    # Swipe nach rechts = vorheriges Bild
                    print("Swipe rechts - vorheriges Bild")
                    self.show_previous_image()
                else:
                    # Swipe nach links = nächstes Bild
                    print("Swipe links - nächstes Bild")
                    self.show_next_image()
            else:
                print(f"Swipe zu kurz: {abs(swipe_distance)} < {self.min_swipe_distance}")
            
            self.touch_start_x = None
            return True
        
        return super().on_touch_up(touch)

    def show_next_image(self):
        """Zeige nächstes Bild in der Gallery"""
        if self.current_image_index < len(self.gallery_images) - 1:
            self.current_image_index += 1
            new_path = self.gallery_images[self.current_image_index]
            self.current_path = new_path
            self.image_widget.source = new_path
            self.image_widget.reload()
            # Stelle sicher, dass Buttons korrekt bleiben
            self._update_button_texts()
            self.hide_qr()
            self._update_qr_button()

    def show_previous_image(self):
        """Zeige vorheriges Bild in der Gallery"""
        if self.current_image_index > 0:
            self.current_image_index -= 1
            new_path = self.gallery_images[self.current_image_index]
            self.current_path = new_path
            self.image_widget.source = new_path
            self.image_widget.reload()
            # Stelle sicher, dass Buttons korrekt bleiben
            self._update_button_texts()
            self.hide_qr()
            self._update_qr_button()

    def _update_button_texts(self):
        """Aktualisiert Button-Texte basierend auf Herkunft"""
        print(f"_update_button_texts - from_gallery: {self.from_gallery}")
        if self.from_gallery:
            self.btn_save.text = "Zurück"
            self.btn_delete.text = "Löschen"
            print("Buttons auf Gallery-Modus gesetzt")
        else:
            self.btn_save.text = "Speichern"
            self.btn_delete.text = "Löschen"
            print("Buttons auf Foto-Modus gesetzt")