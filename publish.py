"""Build the GitHub Pages artifact from the approved, already-public website release."""
import concurrent.futures
import hashlib
import json
import pathlib
import subprocess
from urllib.parse import quote

release = json.loads(pathlib.Path("release.json").read_text())
origin = "https://futurenihao.pages.dev/"
root = pathlib.Path("site")
root.mkdir(exist_ok=True)

def fetch(item):
    name, digest = item
    relative = pathlib.PurePosixPath(name)
    if relative.is_absolute() or ".." in relative.parts:
        raise RuntimeError("Invalid asset path")
    destination = root / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    url = origin + quote(name, safe="/") + "?v=" + release["version"]
    subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "120", url, "-o", str(destination)], check=True)
    if hashlib.sha256(destination.read_bytes()).hexdigest() != digest:
        raise RuntimeError("Unexpected published file version: " + name)
    return name

with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    for _ in pool.map(fetch, release["files"].items()):
        pass
(root / ".nojekyll").touch()
print("Verified release:", release["version"], "files:", len(release["files"]))
