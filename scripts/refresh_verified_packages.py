"""Publish packages only from the exact successful native build, with rollback."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)

def api(path):
    return json.loads(gh("api", path))

plan = json.loads(Path("scripts/verified-package-update.json").read_text())
repo, app, tag = plan["repo"], plan["app"], plan["tag"]
run = api(f"repos/{repo}/actions/runs/{plan['run']}")
assert run["repository"]["full_name"] == repo and run["head_sha"] == plan["commit"]
assert run["head_branch"] == "main" and run["event"] == "push"
assert run["status"] == "completed" and run["conclusion"] == "success", "Native build is not green"
release = api(f"repos/{repo}/releases/tags/{tag}")
assert release["id"] == plan["release_id"] and not release["draft"]
before = {asset["name"]:asset for asset in release["assets"]}
assert {name:asset["digest"] for name,asset in before.items()} == plan["previous"]
artifacts = Path("verified-packages")
artifacts.mkdir(exist_ok=True)
for name in plan["packages"]:
    artifact_name = name.removesuffix(".tar.gz").removesuffix(".zip")
    gh("run", "download", str(plan["run"]), "--repo", repo, "--name", artifact_name, "--dir", str(artifacts))
gui_response = api(f"repos/{repo}/contents/{plan['gui']}?ref={plan['commit']}")
expected_gui = base64.b64decode(gui_response["content"])
for name in plan["packages"]:
    path = artifacts / name
    if name.endswith(".zip"):
        archive = zipfile.ZipFile(path)
        members = {n.replace("\\","/"):n for n in archive.namelist()}
        read = lambda n: archive.read(members[n])
    else:
        archive = tarfile.open(path, "r:gz")
        members = {n.name.replace("\\","/"):n for n in archive.getmembers()}
        read = lambda n: archive.extractfile(members[n]).read()
    try:
        roots = {n.split("/")[0] for n in members}
        assert roots <= {app,"__MACOSX"} and app in roots, (name, roots)
        packaged_gui = read(f"{app}/source/{plan['gui']}")
        assert packaged_gui.replace(b"\r\n", b"\n") == expected_gui.replace(b"\r\n", b"\n"), "Packaged source differs from tested source"
        info = json.loads(read(f"{app}/BUILD_INFO.json"))
        assert info["commit"] == plan["commit"], info
        forbidden = {f"{app}/settings.json",f"{app}/presets.json"}
        assert not forbidden.intersection(members), "Package contains local preferences"
        if app == "AnaChroma":
            originals = [n for n in members if n.endswith("/assets/anachroma.jpg")]
            assert originals
            for n in originals:
                data = read(n)
                git_hash = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
                assert git_hash == plan["image_blob"], "Original SBS asset changed"
        print(name, "stable root, exact tested source and build commit verified", flush=True)
    finally:
        archive.close()
# Use the release publisher that stages and verifies every download before
# switching the existing public names. It also updates the matching source tag.
publish_plan = {
    "repository": repo,
    "branch": "main",
    "tag": tag,
    "release_id": plan["release_id"],
    "previous_tag": plan["previous_tag"],
    "assets": plan["previous"],
    "replace": plan["packages"] + ["SHA256SUMS.txt"],
    "checksums": "SHA256SUMS.txt",
    "notes_file": plan["notes"],
}
config = Path("verified-publication.json")
config.write_text(json.dumps(publish_plan), encoding="utf-8")
subprocess.run(["python", "scripts/publish_title_bar_update.py", "--root", str(artifacts),
                "--config", str(config)], check=True)
