import subprocess

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.app import App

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

        buttons = BoxLayout(
            orientation='vertical', spacing=20,
            size_hint=(0.6, 0.55),
            pos_hint={'center_x': 0.5, 'center_y': 0.4},
        )
        for text, color, callback in (
            ("App beenden", (0, 0, 0, 0.5), self.confirm_quit),
            ("Neustarten", (0.8, 0.5, 0.1, 0.8), self.confirm_reboot),
            ("Ausschalten", (0.75, 0.15, 0.15, 0.8), self.confirm_shutdown),
        ):
            btn = RoundedButton(text=text, font_size=36, background_color=color)
            btn.bind(on_release=callback)
            buttons.add_widget(btn)
        root.add_widget(buttons)

        self.add_widget(root)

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
