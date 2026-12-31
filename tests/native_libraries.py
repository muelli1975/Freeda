"""Report native dependencies of the authenticated Linux package without executing it."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile


def scan(path, sha256):
    with path.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == sha256
    consumers = {}
    libraries = set()
    with tempfile.TemporaryDirectory() as temp, tarfile.open(path, "r:gz") as archive:
        binary = Path(temp) / "inspect"
        for member in archive:
            if not member.isfile():
                continue
            with archive.extractfile(member) as src:
                if src.read(4) != b"\x7fELF":
                    continue
                binary.write_bytes(b"\x7fELF" + src.read())
            libraries.add(Path(member.name).name)
            info = subprocess.check_output(["readelf", "-d", binary], text=True)
            for lib in re.findall(r"\(NEEDED\).*?\[([^]]+)\]", info):
                consumers.setdefault(lib, []).append(member.name)
    assert libraries and consumers
    print("ELF", path.name, len(libraries), "linked names", len(consumers))
    print("UUID", path.name, "local", "libuuid.so.1" in libraries,
          "consumers", consumers.get("libuuid.so.1", []))
    return libraries, consumers


if __name__ == "__main__":
    with gzip.open("inventory.json.gz") as stream:
        report = json.load(stream)
    results = []
    for key in ("previous", "candidate"):
        path, sha = report["spec"][key]["files"][0]
        results.append(scan(Path(path), sha))
    (old, before), (new, after) = results
    external = (set(after) - new) - (set(before) - old)
    print("NEW EXTERNAL DEPENDENCIES", {name: after[name] for name in sorted(external)})
    assert not external
