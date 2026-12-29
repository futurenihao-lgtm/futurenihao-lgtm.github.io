"""Build the GitHub Pages artifact from the approved, already-public website release."""
import concurrent.futures
import hashlib
import json
import pathlib
import subprocess
import time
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
    # Pages serves index documents at directory URLs. Verify each exact digest;
    # retry a stale edge cache without weakening the release manifest.
    route = name[:-len("index.html")] if relative.name == "index.html" else name
    url = origin + quote(route, safe="/") + "?v=" + release["version"]
    for attempt in range(5):
        retry_url = url if attempt == 0 else url + "&refresh=" + str(attempt)
        subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "120",
                        "-H", "Cache-Control: no-cache", retry_url, "-o", str(destination)], check=True)
        if hashlib.sha256(destination.read_bytes()).hexdigest() == digest:
            return name
        time.sleep(2 ** attempt)
    raise RuntimeError("Unexpected published file version: " + name)

with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    for _ in pool.map(fetch, release["files"].items()):
        pass
(root / ".nojekyll").touch()
print("Verified release:", release["version"], "files:", len(release["files"]))
