"""
RTGS Bill — Windows launcher.

PyInstaller bundles this together with the app files into one .exe. Running it:

  1. copies the app to %LOCALAPPDATA%\\RTGS Bill\\  (so it survives, and so a new
     .exe simply replaces the old files)
  2. opens it in Edge or Chrome in "app mode" — its own window, no address bar,
     no tabs, so it looks like an ordinary desktop program

It deliberately uses the browser's NORMAL profile rather than a private one:
saved bills live in that profile's localStorage, and a separate profile would
hide every bill the shop had already made.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import webbrowser

APP_NAME = "RTGS Bill"
FILES = [
    "index.html",
    "manifest.webmanifest",
    "sw.js",
    "icon-192.png",
    "icon-512.png",
    "icon-maskable-512.png",
]

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]


def app_dir() -> pathlib.Path:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    return pathlib.Path(base if base else pathlib.Path.home()) / APP_NAME


def bundled(name: str) -> pathlib.Path:
    """Where PyInstaller unpacked our data files (or the source dir when run raw)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return pathlib.Path(base) / name


def install() -> pathlib.Path:
    target = app_dir()
    target.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        src = bundled(name)
        if not src.exists():
            continue
        try:
            shutil.copy2(src, target / name)
        except OSError:
            # A previous window may still hold the file open; the old copy works.
            pass
    return target / "index.html"


def find_browser():
    for path in BROWSERS:
        if os.path.exists(path):
            return path
    # fall back to whatever is registered for .html
    for var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        root = os.environ.get(var)
        if not root:
            continue
        for rel in (r"Microsoft\Edge\Application\msedge.exe",
                    r"Google\Chrome\Application\chrome.exe"):
            cand = os.path.join(root, rel)
            if os.path.exists(cand):
                return cand
    return None


def main() -> int:
    index = install()
    if not index.exists():
        # Nothing to show: make the failure visible rather than exiting silently.
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                0, f"Could not set up the app in:\n{index.parent}", APP_NAME, 0x10)
        except Exception:
            print("Could not set up the app in", index.parent, file=sys.stderr)
        return 1

    url = index.as_uri()
    browser = find_browser()
    if browser:
        subprocess.Popen(
            [browser, "--app=" + url, "--window-size=1500,1000"],
            close_fds=True,
        )
    else:
        webbrowser.open(url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
