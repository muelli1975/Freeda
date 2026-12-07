"""Fetch the official, checksum-pinned ExifTool distribution used by StereoFine."""
import hashlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

VERSION = "13.66"
ROOT = Path(__file__).resolve().parents[1]
ARCHIVES = {
    "windows": (f"exiftool-{VERSION}_64.zip", "b9c8cefa6884698f645bca9f676596c9f06840b25261f43f32dd2b823856788c"),
    "unix": (f"Image-ExifTool-{VERSION}.tar.gz", "be9c8de50a16c122b19737d3793db9c4b8846aaaa6443f75ad358e3b405e3acc"),
}


def main():
    windows = sys.platform.startswith("win")
    name, checksum = ARCHIVES["windows" if windows else "unix"]
    downloads = ROOT / "downloads"
    downloads.mkdir(exist_ok=True)
    archive = downloads / name
    if not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest() != checksum:
        with tempfile.TemporaryDirectory(dir=downloads) as folder:
            candidate = Path(folder) / name
            subprocess.run(
                ["curl.exe" if windows else "curl", "-fL", "--retry", "3", "--retry-all-errors",
                 "--connect-timeout", "15", "--max-time", "180",
                 f"https://downloads.sourceforge.net/project/exiftool/{name}", "-o", str(candidate)],
                check=True,
            )
            if hashlib.sha256(candidate.read_bytes()).hexdigest() != checksum:
                raise RuntimeError("Official ExifTool archive checksum mismatch.")
            candidate.replace(archive)
    tools = ROOT / "tools"
    tools.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=downloads) as folder:
        if windows:
            with zipfile.ZipFile(archive) as package:
                package.extractall(folder)
        else:
            with tarfile.open(archive) as package:
                package.extractall(folder, filter="data")
        source = next(path for path in Path(folder).iterdir() if path.is_dir())
        shutil.copytree(source, tools, dirs_exist_ok=True)
    if windows:
        (tools / "exiftool(-k).exe").replace(tools / "exiftool.exe")
        command = [str(tools / "exiftool.exe"), "-ver"]
    else:
        (tools / "exiftool").chmod(0o755)
        command = ["perl", str(tools / "exiftool"), "-ver"]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    if result.stdout.strip() != VERSION:
        raise RuntimeError("Unexpected bundled ExifTool version.")
    print(f"Verified official ExifTool {VERSION} in tools/ (distribution and notices preserved).")


if __name__ == "__main__":
    main()
