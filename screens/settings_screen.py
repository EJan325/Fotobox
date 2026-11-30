import subprocess

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.app import App

import settings
import webserver
from widgets.qr_widget import QRWidget
from widgets.rounded_button import RoundedButton


def run_power_command(action):
    """Führt 'poweroff' oder 'reboot' aus (erst ohne, dann mit sudo)."""
    for cmd in (["systemctl", action], ["sudo", "-n", "systemctl", action]):
        try:
            subprocess.run(cmd, check=True, timeout=10,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except (subprocess.SubprocessError, OSError):
            continue
    return False


class SettingsScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        with self.canvas.before:
            Color(0.3608, 0.2980, 0.2431, 1)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        root = FloatLayout()

        root.add_widget(Label(
            text="Einstellungen", font_size=48,
            size_hint=(0.6, 0.15),
            pos_hint={'center_x': 0.5, 'top': 0.95},
        ))

        back_button = RoundedButton(
            text="Zurück", font_size=32,
            size_hint=(0.25, 0.15),
            pos_hint={'x': 0.05, 'top': 0.95},
            background_color=(0, 0, 0, 0.5),
        )
        back_button.bind(on_release=self.go_back)
        root.add_widget(back_button)

        content = BoxLayout(
            orientation='vertical', spacing=dp(14), padding=dp(10),
            size_hint_y=None,
        )
        content.bind(minimum_height=content.setter('height'))

        # --- Countdown ---------------------------------------------------
        row = self._row("Countdown (Sekunden)")
        btn_minus = RoundedButton(text="-", font_size=40, size_hint_x=None,
                                  width=dp(70), background_color=(0, 0, 0, 0.5))
        self.countdown_label = Label(text="", font_size=40, size_hint_x=None,
                                     width=dp(80))
        btn_plus = RoundedButton(text="+", font_size=40, size_hint_x=None,
                                 width=dp(70), background_color=(0, 0, 0, 0.5))
        btn_minus.bind(on_release=lambda *_: self._change_countdown(-1))
        btn_plus.bind(on_release=lambda *_: self._change_countdown(+1))
        for w in (btn_minus, self.countdown_label, btn_plus):
            row.add_widget(w)
        content.add_widget(row)

        # --- Löschen erlaubt ----------------------------------------------
        row = self._row("Fotos löschen erlaubt")
        self.delete_button = RoundedButton(text="", font_size=32,
                                           size_hint_x=None, width=dp(220),
                                           background_color=(0, 0, 0, 0.5))
        self.delete_button.bind(on_release=self._toggle_delete)
        row.add_widget(self.delete_button)
        content.add_widget(row)

        # --- Automatisch zurück zur Kamera --------------------------------------
        row = self._row("Bild automatisch schließen")
        self.auto_button = RoundedButton(text="", font_size=32,
                                         size_hint_x=None, width=dp(220),
                                         background_color=(0, 0, 0, 0.5))
        self.auto_button.bind(on_release=self._toggle_auto_return)
        row.add_widget(self.auto_button)
        content.add_widget(row)

        row = self._row("   nach (Sekunden)")
        auto_minus = RoundedButton(text="-", font_size=40, size_hint_x=None,
                                   width=dp(70), background_color=(0, 0, 0, 0.5))
        self.auto_seconds_label = Label(text="", font_size=40, size_hint_x=None,
                                        width=dp(80))
        auto_plus = RoundedButton(text="+", font_size=40, size_hint_x=None,
                                  width=dp(70), background_color=(0, 0, 0, 0.5))
        auto_minus.bind(on_release=lambda *_: self._change_auto_seconds(-1))
        auto_plus.bind(on_release=lambda *_: self._change_auto_seconds(+1))
        for w in (auto_minus, self.auto_seconds_label, auto_plus):
            row.add_widget(w)
        content.add_widget(row)

        # --- Hintergrundfarbe Galerie ---------------------------------------
        row = self._row("Galerie-Hintergrund (Hex)")
        self.hex_input = TextInput(
            multiline=False, font_size=32, size_hint_x=None, width=dp(200),
            write_tab=False, input_filter=lambda t, u: t if t in "#0123456789abcdefABCDEF" else "",
            padding=[dp(10), dp(12)],
        )
        self.hex_input.bind(text=self._on_hex_text, focus=self._on_hex_focus)
        self.color_preview = Label(text="", size_hint_x=None, width=dp(70))
        with self.color_preview.canvas.before:
            self._preview_color = Color(1, 1, 1, 1)
            self._preview_rect = Rectangle(pos=self.color_preview.pos,
                                           size=self.color_preview.size)
        self.color_preview.bind(
            pos=lambda w, v: setattr(self._preview_rect, 'pos', v),
            size=lambda w, v: setattr(self._preview_rect, 'size', v))
        row.add_widget(self.hex_input)
        row.add_widget(self.color_preview)
        content.add_widget(row)

        # --- Webserver ---------------------------------------------------------
        row = self._row("Webserver (Fotos im Netzwerk)")
        self.web_button = RoundedButton(text="", font_size=32,
                                        size_hint_x=None, width=dp(220),
                                        background_color=(0, 0, 0, 0.5))
        self.web_button.bind(on_release=self._toggle_webserver)
        row.add_widget(self.web_button)
        content.add_widget(row)

        # Container bleibt immer im Layout; der Inhalt wird ein-/ausgehängt,
        # die Höhen berechnet Kivy selbst (kein Überlappen mit den Buttons).
        self.web_wrap = BoxLayout(orientation='vertical', size_hint_y=None)
        self.web_wrap.bind(minimum_height=self.web_wrap.setter('height'))
        content.add_widget(self.web_wrap)

        self.web_box = BoxLayout(orientation='vertical', spacing=dp(10),
                                 size_hint_y=None)
        self.web_box.bind(minimum_height=self.web_box.setter('height'))
        self.web_url_label = Label(text="", font_size=28, size_hint_y=None,
                                   height=dp(50))
        self.qr_widget = QRWidget(size_hint=(None, None),
                                  size=(dp(260), dp(260)),
                                  pos_hint={'center_x': 0.5, 'center_y': 0.5})
        self.qr_holder = FloatLayout(size_hint_y=None, height=dp(260))
        self.qr_holder.add_widget(self.qr_widget)
        self.web_box.add_widget(self.web_url_label)
        self.web_box.add_widget(self.qr_holder)

        # --- System ------------------------------------------------------------
        for text, color, callback in (
            ("App beenden", (0, 0, 0, 0.5), self.confirm_quit),
            ("Neustarten", (0.8, 0.5, 0.1, 0.8), self.confirm_reboot),
            ("Ausschalten", (0.75, 0.15, 0.15, 0.8), self.confirm_shutdown),
        ):
            btn = RoundedButton(text=text, font_size=32, size_hint_y=None,
                                height=dp(80), background_color=color)
            btn.bind(on_release=callback)
            content.add_widget(btn)

        scroll = ScrollView(size_hint=(0.9, 0.72),
                            pos_hint={'center_x': 0.5, 'y': 0.03},
                            do_scroll_x=False, bar_width=dp(8))
        scroll.add_widget(content)
        root.add_widget(scroll)

        self.add_widget(root)

    def _row(self, title):
        row = BoxLayout(spacing=dp(15), size_hint_y=None, height=dp(80))
        row.add_widget(Label(text=title, font_size=30, halign='left',
                             valign='middle'))
        row.children[0].bind(size=lambda w, s: setattr(w, 'text_size', s))
        return row

    def on_pre_enter(self):
        self.countdown_label.text = str(settings.get("countdown_seconds"))
        self._refresh_delete_button()
        self._refresh_auto_return()
        self.hex_input.text = settings.get("gallery_bg_color")
        self._update_preview(settings.get("gallery_bg_color"))
        self._refresh_webserver()

    def on_leave(self):
        self.hex_input.focus = False

    # --- Countdown ---
    def _change_countdown(self, delta):
        value = max(settings.COUNTDOWN_MIN,
                    min(settings.COUNTDOWN_MAX,
                        settings.get("countdown_seconds") + delta))
        settings.set("countdown_seconds", value)
        self.countdown_label.text = str(value)

    # --- Löschen ---
    def _refresh_delete_button(self):
        allowed = settings.get("allow_delete")
        self.delete_button.text = "Ja" if allowed else "Nein"
        self.delete_button.custom_bg_color = (0.2, 0.55, 0.25, 0.8) if allowed else (0.75, 0.15, 0.15, 0.8)
        self.delete_button.bg_color.rgba = self.delete_button.custom_bg_color

    def _toggle_delete(self, *args):
        settings.set("allow_delete", not settings.get("allow_delete"))
        self._refresh_delete_button()

    # --- Automatisch zurück zur Kamera ---
    def _refresh_auto_return(self):
        enabled = settings.get("auto_return_enabled")
        self.auto_button.text = "An" if enabled else "Aus"
        color = (0.2, 0.55, 0.25, 0.8) if enabled else (0.75, 0.15, 0.15, 0.8)
        self.auto_button.custom_bg_color = color
        self.auto_button.bg_color.rgba = color
        self.auto_seconds_label.text = str(settings.get("auto_return_seconds"))
        self.auto_seconds_label.opacity = 1 if enabled else 0.4

    def _toggle_auto_return(self, *args):
        settings.set("auto_return_enabled", not settings.get("auto_return_enabled"))
        self._refresh_auto_return()

    def _change_auto_seconds(self, direction):
        value = settings.get("auto_return_seconds") + direction * settings.AUTO_RETURN_STEP
        value = max(settings.AUTO_RETURN_MIN, min(settings.AUTO_RETURN_MAX, value))
        settings.set("auto_return_seconds", value)
        self._refresh_auto_return()

    # --- Hex-Farbe ---
    def _update_preview(self, hex_text):
        valid = settings.normalize_hex(hex_text)
        self._preview_color.rgba = settings.hex_to_rgba(valid) if valid else (0.3, 0.3, 0.3, 1)
        self.hex_input.foreground_color = (0, 0, 0, 1) if valid else (0.8, 0, 0, 1)

    def _on_hex_text(self, widget, text):
        self._update_preview(text)
        valid = settings.normalize_hex(text)
        if valid and valid != settings.get("gallery_bg_color"):
            settings.set("gallery_bg_color", valid)

    def _on_hex_focus(self, widget, focused):
        if not focused:  # unvollständige Eingabe -> letzten gültigen Wert zeigen
            widget.text = settings.get("gallery_bg_color")

    # --- Webserver ---
    def _toggle_webserver(self, *args):
        enable = not settings.get("webserver_enabled")
        settings.set("webserver_enabled", enable)
        if enable:
            webserver.start_in_background()
        else:
            webserver.stop()
        self._refresh_webserver()

    def _refresh_webserver(self):
        enabled = settings.get("webserver_enabled")
        self.web_button.text = "An" if enabled else "Aus"
        color = (0.2, 0.55, 0.25, 0.8) if enabled else (0.75, 0.15, 0.15, 0.8)
        self.web_button.custom_bg_color = color
        self.web_button.bg_color.rgba = color

        if not enabled:
            self.web_url_label.text = ""
            self.qr_widget.data = ""
        elif not webserver.is_running():
            self.web_url_label.text = "Webserver konnte nicht starten"
            self.qr_widget.data = ""
        else:
            address = webserver.url()
            if address:
                self.web_url_label.text = address
                self.qr_widget.data = address
            else:
                self.web_url_label.text = "Kein Netzwerk verbunden"
                self.qr_widget.data = ""
        has_qr = bool(self.qr_widget.data)
        if has_qr:
            if self.qr_holder.parent is None:
                self.web_box.add_widget(self.qr_holder)
        elif self.qr_holder.parent is not None:
            self.web_box.remove_widget(self.qr_holder)

        visible = bool(self.web_url_label.text)
        if visible and self.web_box.parent is None:
            self.web_wrap.add_widget(self.web_box)
        elif not visible and self.web_box.parent is not None:
            self.web_wrap.remove_widget(self.web_box)

    def _update_bg(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

    def go_back(self, *args):
        self.manager.current = "photo"

    # --- Bestätigungsdialog ---------------------------------------------
    def _confirm(self, question, on_yes):
        content = BoxLayout(orientation='vertical', spacing=20, padding=20)
        content.add_widget(Label(text=question, font_size=32))

        row = BoxLayout(spacing=20, size_hint_y=0.4)
        no_btn = RoundedButton(text="Abbrechen", font_size=28,
                               background_color=(0, 0, 0, 0.6))
        yes_btn = RoundedButton(text="Ja", font_size=28,
                                background_color=(0.75, 0.15, 0.15, 0.9))
        row.add_widget(no_btn)
        row.add_widget(yes_btn)
        content.add_widget(row)

        popup = Popup(title="", separator_height=0, content=content,
                      size_hint=(0.7, 0.5), auto_dismiss=False)
        no_btn.bind(on_release=popup.dismiss)

        def _yes(*_):
            popup.dismiss()
            on_yes()

        yes_btn.bind(on_release=_yes)
        popup.open()

    def confirm_quit(self, *args):
        self._confirm("App wirklich beenden?", self.quit_app)

    def confirm_reboot(self, *args):
        self._confirm("Raspberry Pi neu starten?",
                      lambda: self._power("reboot"))

    def confirm_shutdown(self, *args):
        self._confirm("Raspberry Pi ausschalten?",
                      lambda: self._power("poweroff"))

    # --- Aktionen --------------------------------------------------------
    def quit_app(self):
        App.get_running_app().stop()

    def _power(self, action):
        # kurz warten, damit der Dialog sauber geschlossen wird
        Clock.schedule_once(lambda dt: run_power_command(action), 0.3)
