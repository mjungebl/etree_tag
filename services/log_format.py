import logging
import os
import re
from pathlib import Path


_WINDOWS_PROFILE = re.compile(
    r"(?P<root>(?<!\w)[a-z]:[\\/]+users[\\/]+)"
    r"(?:[^\\/:\r\n\"'<>|?*]+(?=[\\/\"'])|[^\\/:\s\"'<>|?*,;)]+)",
    re.IGNORECASE,
)
_UNIX_PROFILE = re.compile(r"(?P<root>(?<![\w/])/(?:home|Users)/)[\w.@+-]+")


class PrivatePathFormatter(logging.Formatter):
    """Shorten private paths in rendered messages, including exception chains."""

    def __init__(self, fmt: str):
        super().__init__(fmt)
        home = str(Path.home())
        roots = [(home, "%USERPROFILE%" if os.name == "nt" else "~")]
        if os.name == "nt":
            roots.extend((os.environ.get(name, ""), f"%{name}%") for name in (
                "APPDATA", "LOCALAPPDATA",
            ))

        self._shortcuts = []
        for root, shortcut in sorted(roots, key=lambda entry: len(entry[0]), reverse=True):
            if not root or Path(root).parent == Path(root):
                continue
            if os.name == "nt":
                path = r"[\\/]+".join(re.escape(part) for part in re.split(r"[\\/]", root))
                flags = re.IGNORECASE
            else:
                path = re.escape(root)
                flags = 0
            pattern = re.compile(rf"(?<![\w/\\]){path}(?=[\\/\s\"':,;)\]]|$)", flags)
            self._shortcuts.append((pattern, shortcut))

    def format(self, record: logging.LogRecord) -> str:
        rendered = super().format(record)
        for pattern, shortcut in self._shortcuts:
            rendered = pattern.sub(shortcut, rendered)
        rendered = _WINDOWS_PROFILE.sub(r"\g<root><user>", rendered)
        return _UNIX_PROFILE.sub(r"\g<root><user>", rendered)
