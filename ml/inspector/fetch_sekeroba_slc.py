"""Download the two ASF Sentinel-1 SLCs that cover the Şekeroba pilot."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests

from case_paths import ROOT, source_manifest
RAW = ROOT / "data/raw/sekeroba_pilot"
SCENE_DATES = {"2023-01-28", "2023-02-09"}
ASF_HOSTS = {"datapool.asf.alaska.edu", "sentinel1.asf.alaska.edu"}
CDN_HOST = "dy4owt9f80bz7.cloudfront.net"


def open_archive(url, token):
    for _ in range(4):
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.username or parsed.password
                or parsed.hostname not in ASF_HOSTS | {CDN_HOST}):
            raise ValueError("Unexpected ASF download host")
        headers = {"Authorization": f"Bearer {token}"} if parsed.hostname in ASF_HOSTS else {}
        try:
            response = requests.get(url, headers=headers, stream=True, timeout=(30, 60),
                                    allow_redirects=False)
        except requests.RequestException as error:
            raise RuntimeError(f"ASF connection failed: {type(error).__name__}") from None
        if response.is_redirect:
            url = urljoin(url, response.headers["Location"])
            response.close()
            continue
        if response.status_code != 200:
            response.close()
            raise RuntimeError(f"ASF download returned HTTP {response.status_code}")
        return response
    raise RuntimeError("Too many ASF download redirects")


def download(scene, token, folder):
    name = scene["fileName"]
    if Path(name).name != name or not name.endswith(".zip"):
        raise ValueError("Unexpected SLC archive name")
    target = folder / name
    size, md5 = int(scene["bytes"]), scene["md5sum"].lower()
    if target.exists():
        with target.open("rb") as cached:
            if target.stat().st_size == size and hashlib.file_digest(cached, "md5").hexdigest() == md5:
                print(f"Verified cached {name}", flush=True)
                return
    temp = target.with_suffix(f".{os.getpid()}.part")
    digest = hashlib.md5()
    total = 0
    progress = 512 * 1024 ** 2
    print(f"Fetching {name}", flush=True)
    try:
        with open_archive(scene["url"], token) as response, temp.open("wb") as dest:
            for chunk in response.iter_content(chunk_size=4 * 1024 ** 2):
                dest.write(chunk)
                digest.update(chunk)
                total += len(chunk)
                if total >= progress:
                    print(f"{name}: {total / 1e9:.1f}/{size / 1e9:.1f} GB", flush=True)
                    progress += 512 * 1024 ** 2
        if total != size or digest.hexdigest() != md5:
            raise RuntimeError(f"ASF size or checksum mismatch for {name}")
        temp.replace(target)
        print(f"Verified {name}", flush=True)
    except requests.RequestException as error:
        raise RuntimeError(f"ASF transfer failed for {name}: {type(error).__name__}") from None
    finally:
        temp.unlink(missing_ok=True)


def main():
    token = os.environ.get("EDL_TOKEN", "").strip()
    if not token and (filename := os.environ.get("EDL_TOKEN_FILE")):
        token = Path(filename).read_text(encoding="utf-8-sig").strip()
    if not token:
        raise SystemExit("Set EDL_TOKEN or EDL_TOKEN_FILE for the ASF download")
    inventory = json.loads(source_manifest(RAW, "asf_slc_manifest.geojson").read_text())["features"]
    scenes = [entry["properties"] for entry in inventory]
    event = [s for s in scenes if s["frameNumber"] == 119 and s["startTime"][:10] in SCENE_DATES]
    if len(event) != 2 or {s["startTime"][:10] for s in event} != SCENE_DATES:
        raise ValueError("Expected one frame 119 scene per event date")
    folder = RAW / "slc"
    folder.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda scene: download(scene, token, folder), event))


if __name__ == "__main__":
    main()
