"""
Builds "RTGS Bill.exe" — a single-file Windows app, no installer.

    pip install pyinstaller pillow
    python build_exe.py

Output: dist/RTGS Bill.exe

The .exe is a launcher, not a browser. It copies the app into
%LOCALAPPDATA%\\RTGS Bill\\ and opens it in Edge or Chrome in app mode, so it
gets its own window with no address bar. That keeps the download at ~8 MB
instead of the ~150 MB an Electron bundle would need, and it keeps using the
shop's normal browser profile, where their saved bills already live.
"""
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).parent.resolve()
APP_FILES = [
    "index.html",
    "manifest.webmanifest",
    "sw.js",
    "icon-192.png",
    "icon-512.png",
    "icon-maskable-512.png",
]


def make_icon() -> pathlib.Path:
    """Multi-resolution .ico so Windows has a crisp icon at every size."""
    ico = HERE / "icon.ico"
    try:
        from PIL import Image
    except ImportError:
        if ico.exists():
            print("Pillow missing — reusing the existing icon.ico")
            return ico
        sys.exit("Pillow is required to build the icon: pip install pillow")
    img = Image.open(HERE / "icon-512.png").convert("RGBA")
    img.save(ico, format="ICO",
             sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print(f"icon.ico  {ico.stat().st_size:,} bytes")
    return ico


def main() -> int:
    missing = [f for f in APP_FILES if not (HERE / f).exists()]
    if missing:
        sys.exit("missing app files: " + ", ".join(missing))

    ico = make_icon()
    for stale in ("build", "dist"):
        shutil.rmtree(HERE / stale, ignore_errors=True)

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", "RTGS Bill",
        "--icon", str(ico),
    ]
    for f in APP_FILES:
        cmd += ["--add-data", f"{f};."]
    cmd.append("launcher.py")

    print("building…")
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-3000:], file=sys.stderr)
        return r.returncode

    exe = HERE / "dist" / "RTGS Bill.exe"
    if not exe.exists():
        return 1
    print(f"\nOK  {exe}")
    print(f"    {exe.stat().st_size / 1024 / 1024:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
