from kivy.graphics import Color, Rectangle
from kivy.properties import StringProperty
from kivy.uix.widget import Widget


def build_matrix(data):
    """QR-Code als Liste von Zeilen (True = schwarzes Modul); leer bei Fehler."""
    if not data:
        return []
    try:
        import qrcode
        qr = qrcode.QRCode(border=0,
                           error_correction=qrcode.constants.ERROR_CORRECT_M)
        qr.add_data(data)
        qr.make(fit=True)
        return qr.get_matrix()
    except Exception as exc:  # fehlende Bibliothek o. Ä. -> kein Code
        print(f"QR-Code konnte nicht erzeugt werden: {exc}")
        return []


class QRWidget(Widget):
    """Zeichnet einen QR-Code für `data` (weißer Hintergrund + Ruhezone)."""

    data = StringProperty("")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._matrix = []
        self.bind(data=self._rebuild, pos=self._redraw, size=self._redraw)

    def _rebuild(self, *args):
        self._matrix = build_matrix(self.data)
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        side = min(self.width, self.height)
        with self.canvas:
            Color(1, 1, 1, 1)
            Rectangle(pos=self.pos, size=self.size)
            if not self._matrix:
                return
            modules = len(self._matrix)
            quiet = 2  # Ruhezone in Modulen
            cell = side / (modules + 2 * quiet)
            x0 = self.x + (self.width - side) / 2 + quiet * cell
            y0 = self.y + (self.height - side) / 2 + quiet * cell
            Color(0, 0, 0, 1)
            for row_index, row in enumerate(self._matrix):
                y = y0 + (modules - 1 - row_index) * cell
                for col_index, filled in enumerate(row):
                    if filled:
                        # +0.5 gegen sichtbare Ritzen zwischen den Modulen
                        Rectangle(pos=(x0 + col_index * cell, y),
                                  size=(cell + 0.5, cell + 0.5))
