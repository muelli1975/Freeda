"""Bundle an allowlisted source snapshot and installed runtime license material."""
import importlib.metadata as metadata
from pathlib import Path
import shutil
import subprocess


RUNTIME = ("numpy", "Pillow", "customtkinter", "darkdetect", "packaging")


def collect_notices(directory, dependencies):
    for name in dependencies:
        dist = metadata.distribution(name)
        for relative in dist.files or ():
            if "__pycache__" in relative.parts and relative.suffix.lower() in {".pyc", ".pyo"}:
                continue
            if any(part.lower().startswith(("license", "copying", "notice", "copyright")) for part in relative.parts):
                source = Path(dist.locate_file(relative))
                if source.is_file():
                    target = directory / name / Path(*[part for part in relative.parts if part not in ("..", ".")])
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target)


def prepare(root, package):
    from package_guard import copy_sources
    copy_sources(package / 'source')
    collect_notices(package / "licenses", RUNTIME + ("pyinstaller",))
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
