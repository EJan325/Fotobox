"""Sicheres Speichern: Daten erst auf die SD-Karte zwingen (fsync), dann umbenennen.

Ohne fsync liegt eine frisch geschriebene Datei nur im Arbeitsspeicher (Page-Cache).
Wird der Strom hart getrennt, kann die Datei danach im Ordner stehen, aber leer
oder halb geschrieben sein.
"""
import errno
import os
import shutil


def fsync_file(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def fsync_dir(path):
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def move_durably(src, dst):
    """Verschiebt src nach dst so, dass dst nach einem Stromausfall vollständig ist."""
    fsync_file(src)                      # 1. Inhalt der Quelldatei sichern
    try:
        os.rename(src, dst)              # 2. atomar umbenennen (gleiches Dateisystem)
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise
        part = dst + ".part"             # anderes Dateisystem: erst kopieren
        shutil.copyfile(src, part)
        fsync_file(part)
        os.replace(part, dst)
        os.remove(src)
    fsync_dir(os.path.dirname(os.path.abspath(dst)) or ".")  # 3. Eintrag sichern


def is_valid_image(path):
    """True, wenn die Bilddatei vollständig dekodierbar ist."""
    try:
        from PIL import Image
        with Image.open(path) as image:
            image.load()
        return True
    except Exception:
        return False
