"""Lettura di collegamenti Internet, senza eseguirli o contattare i siti."""
import configparser
import plistlib
from xml.parsers.expat import ExpatError

from pydantic import AnyHttpUrl

EXTENSIONS = {".url", ".webloc"}
MAX_BYTES = 64 * 1024


def _shortcut(data: bytes):
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = data.decode("utf-16")
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252")
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(text)
    for section in config.sections():
        if section.casefold() == "internetshortcut":
            return config.get(section, "URL", fallback=None)
    return None


def read_url(stream, extension: str) -> str | None:
    data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return None
    try:
        if extension == ".webloc":
            plist = plistlib.loads(data)
            value = plist.get("URL") if isinstance(plist, dict) else None
        else:
            value = _shortcut(data)
        if not isinstance(value, str) or not value.lower().startswith(("https://", "http://")):
            return None
        if "\\" in value or any(ord(char) < 32 for char in value):
            return None
        url = AnyHttpUrl(value)
        if url.username or url.password:
            return None
        return str(url)
    except (ValueError, TypeError, OverflowError, IndexError, configparser.Error,
            plistlib.InvalidFileException, ExpatError, RecursionError):
        return None
