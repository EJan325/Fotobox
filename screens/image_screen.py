from widgets.rounded_button import RoundedButton

from kivy.clock import Clock
from kivy.uix.image import Image
from kivy.uix.screenmanager import Screen
from kivy.uix.floatlayout import FloatLayout
from kivy.metrics import dp
from widgets.qr_widget import QRWidget

import os, time

import durable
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

        # QR-Code zum direkten Download, dauerhaft oben links sichtbar
        self.qr_widget = QRWidget(size_hint=(None, None),
                                  size=(dp(180), dp(180)),
                                  pos_hint={'x': 0.02, 'top': 0.97})
        self.layout.add_widget(self.qr_widget)

        self.add_widget(self.layout)

        self._idle_event = None
        self.current_path = None
        self.pending_name = None
        self.temp = False
        self.from_gallery = False
        self.gallery_images = []  # Liste aller Gallery-Bilder
        self.current_image_index = 0  # Index des aktuellen Bildes
        
        # Swipe-Erkennung
        self.touch_start_x = None
        self.min_swipe_distance = 10  # Mindestdistanz für Swipe

    # --- Automatisch zurück zur Kamera ---
    def on_enter(self):
        self._restart_idle_timer()

    def on_leave(self):
        self._cancel_idle_timer()

    def _cancel_idle_timer(self):
        if self._idle_event is not None:
            self._idle_event.cancel()
            self._idle_event = None

    def _restart_idle_timer(self):
        """Startet den Timer neu (bei jedem Betreten und jeder Berührung)."""
        self._cancel_idle_timer()
        if settings.get("auto_return_enabled"):
            self._idle_event = Clock.schedule_once(
                self._idle_timeout, settings.get("auto_return_seconds"))

    def _idle_timeout(self, dt):
        self._idle_event = None
        if self.manager is None or self.manager.current != self.name:
            return
        if self.from_gallery:
            self.manager.current = "photo"
        else:
            # Neues Foto wird behalten (nie stillschweigend verlieren)
            self.save_photo(None)

    def _update_qr(self):
        """QR-Code zum Download, wenn der Webserver läuft."""
        link = None
        name = self.pending_name if self.temp else (
            os.path.basename(self.current_path) if self.current_path else None)
        if name:
            link = webserver.download_url(name)
        self.qr_widget.data = link or ""
        self.qr_widget.opacity = 1 if link else 0

    def set_image(self, path, temp=False, from_gallery=False, gallery_images=None, image_index=0):
        print(f"set_image aufgerufen - from_gallery: {from_gallery}, path: {path}")
        
        self.image_widget.source = path
        self.image_widget.reload()
        self.current_path = path
        self.temp = temp
        self.from_gallery = from_gallery

        # Neues Foto: endgültigen Dateinamen jetzt festlegen, damit der
        # Download-Link (QR-Code) auch nach dem Speichern gültig bleibt.
        if temp:
            self.pending_name = time.strftime("photo_%Y%m%d_%H%M%S.jpg")
            webserver.set_pending(self.pending_name, path)
        else:
            self.pending_name = None
            webserver.clear_pending()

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
        self._update_qr()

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
                    self.pending_name or time.strftime("photo_%Y%m%d_%H%M%S.jpg")
                )
                durable.move_durably(self.current_path, filename)
            webserver.clear_pending()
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
        
        webserver.clear_pending()

        # Zurück zur Herkunft: Gallery oder Kamera
        if self.from_gallery:
            print("Gehe zurück zur Gallery nach Löschen")
            self.manager.current = "gallery"
        else:
            print("Gehe zurück zur Kamera nach Löschen")
            self.manager.current = "photo"

    def on_touch_down(self, touch):
        self._restart_idle_timer()
        # Prüfe nur die spezifischen Buttons (nicht alle Widgets)
        if (self.btn_save.collide_point(*touch.pos) or 
            self.btn_delete.collide_point(*touch.pos)):
            print(f"Touch auf Button erkannt")
            return super().on_touch_down(touch)
        
        # Swipe-Handling für Gallery-Modus
        if self.from_gallery and self.gallery_images:
            self.touch_start_x = touch.x
            print(f"Swipe-Start erkannt bei x={touch.x}")
            return True
        
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        self._restart_idle_timer()
        # Prüfe nur die spezifischen Buttons (nicht alle Widgets)
        if (self.btn_save.collide_point(*touch.pos) or 
            self.btn_delete.collide_point(*touch.pos)):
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
            self._update_qr()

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
            self._update_qr()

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