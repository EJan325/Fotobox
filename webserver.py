"""Kleiner, schreibgeschützter Webserver: zeigt alle Fotos im lokalen Netzwerk.

Nur Standardbibliothek, läuft als Hintergrund-Thread neben der Kivy-App.
"""
import html
import mimetypes
import os
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlparse

from config import BILDER_DIR

HOST = "0.0.0.0"
PORT = 8080
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg")

PAGE = """<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fotobox</title>
<style>
 body{{margin:0;font-family:sans-serif;background:#5c4c3e;color:#fff}}
 h1{{margin:0;padding:16px;background:rgba(0,0,0,.35);font-size:1.4rem}}
 .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:10px;padding:10px}}
 .grid a{{display:block;aspect-ratio:1;overflow:hidden;border-radius:8px;background:#000}}
 .grid img{{width:100%;height:100%;object-fit:cover}}
 .empty{{padding:20px}}
</style></head><body>
<h1>Fotobox &ndash; {count} Fotos</h1>
{body}
</body></html>"""


def list_images(directory=None):
    directory = directory or BILDER_DIR
    if not os.path.isdir(directory):
        return []
    names = [n for n in os.listdir(directory)
             if n.lower().endswith(IMAGE_EXTENSIONS)
             and os.path.isfile(os.path.join(directory, n))]
    return sorted(names, reverse=True)


# Foto, das gerade aufgenommen wurde und noch nicht gespeichert ist:
# wird unter seinem späteren Dateinamen ausgeliefert (nicht in der Galerie-Liste).
_pending = {"name": None, "path": None}


def set_pending(name, path):
    _pending["name"], _pending["path"] = name, path


def clear_pending():
    _pending["name"] = _pending["path"] = None


def resolve_image(name, directory=None, thumbs=False):
    """Pfad zu einem Bild oder None. Verhindert Pfad-Tricks wie ../."""
    if (directory is None and name and name == _pending["name"]
            and _pending["path"] and os.path.isfile(_pending["path"])
            and not os.path.isfile(os.path.join(BILDER_DIR, name))):
        return _pending["path"]
    directory = directory or BILDER_DIR
    if (not name or name != os.path.basename(name) or name.startswith(".")
            or not name.lower().endswith(IMAGE_EXTENSIONS)):
        return None
    full = os.path.join(directory, name)
    if not os.path.isfile(full):
        return None
    if thumbs:
        thumb = os.path.join(directory, ".thumbs", name)
        if os.path.isfile(thumb):
            return thumb
    return full


class Handler(BaseHTTPRequestHandler):
    directory = None  # None -> BILDER_DIR (für Tests überschreibbar)

    def log_message(self, fmt, *args):  # Konsole der App nicht zumüllen
        pass

    def _send(self, status, body, content_type, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_file(self, path, download=False):
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            return self._send(404, b"Nicht gefunden", "text/plain; charset=utf-8")
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        extra = {"Cache-Control": "max-age=60"}
        if download:
            extra["Content-Disposition"] = 'attachment; filename="%s"' % os.path.basename(path)
        self._send(200, data, ctype, extra)

    def do_GET(self):
        url = urlparse(self.path)
        path = unquote(url.path)

        if path == "/":
            names = list_images(self.directory)
            if names:
                items = "".join(
                    '<a href="/img/{q}"><img loading="lazy" src="/thumb/{q}" alt="{n}"></a>'
                    .format(q=quote(n), n=html.escape(n)) for n in names)
                body = '<div class="grid">%s</div>' % items
            else:
                body = '<p class="empty">Noch keine Fotos vorhanden.</p>'
            page = PAGE.format(count=len(names), body=body)
            return self._send(200, page.encode("utf-8"), "text/html; charset=utf-8")

        for prefix, thumbs in (("/img/", False), ("/thumb/", True)):
            if path.startswith(prefix):
                file_path = resolve_image(path[len(prefix):], self.directory, thumbs)
                if not file_path:
                    break
                dl = parse_qs(url.query).get("dl") == ["1"]
                return self._send_file(file_path, download=dl)

        self._send(404, b"Nicht gefunden", "text/plain; charset=utf-8")

    do_HEAD = do_GET


def create_server(host=HOST, port=PORT, directory=None):
    handler = type("BoundHandler", (Handler,), {"directory": directory})
    return ThreadingHTTPServer((host, port), handler)


_server = None
_lock = threading.Lock()


def is_running():
    return _server is not None


def start_in_background(host=HOST, port=PORT):
    """Startet den Server als Daemon-Thread. Gibt True zurück, wenn er läuft."""
    global _server
    with _lock:
        if _server is not None:
            return True
        try:
            server = create_server(host, port)
        except OSError as exc:
            print(f"Webserver konnte nicht starten (Port {port}): {exc}")
            return False
        threading.Thread(target=server.serve_forever, daemon=True).start()
        _server = server
        print(f"Webserver läuft auf Port {port}")
        return True


def stop():
    """Beendet den Server und gibt den Port frei."""
    global _server
    with _lock:
        server, _server = _server, None
    if server is not None:
        server.shutdown()
        server.server_close()
        print("Webserver gestoppt")


def local_ip():
    """IP-Adresse im lokalen Netzwerk (None, wenn keine ermittelbar)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("10.255.255.255", 1))  # sendet nichts, wählt nur die Route
        ip = sock.getsockname()[0]
    except OSError:
        return None
    finally:
        sock.close()
    return None if ip.startswith("127.") else ip


def url(port=PORT):
    ip = local_ip()
    return f"http://{ip}:{port}" if ip else None


def download_url(filename, port=PORT):
    """Direkter Download-Link für ein gespeichertes Foto (None, wenn nicht möglich)."""
    base = url(port)
    if not base or not is_running() or resolve_image(filename) is None:
        return None
    return f"{base}/img/{quote(filename)}?dl=1"
